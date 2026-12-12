"""One person's submission -> Jev graph -> factual results -> gates -> ERE context."""

import logging
import os
from time import monotonic
from uuid import uuid4

from pydantic import ValidationError

from antagonist_contracts import AnalysisResponse, ClaimSpec, GroundingInfo
from antagonist_contracts.argument import Argument, StatementExecution
from antagonist_ml.inference.argument_context import resolve_context
from antagonist_ml.inference.argument_extraction import MODEL, extract
from antagonist_ml.inference.grounding_compiler import VERSION
from antagonist_ml.inference.jev_grounding import ground
from antagonist_ml.inference.time_resolution import time_context

from ..catalog import CATALOG, POLICY
from ..ere_client import EREClient, timeout_from_env
from ..errors import DependencyUnavailable
from ..extraction.jev_client import JevClient, JevSession
from ..jobs.repository import JobError
from ..observations import ObservationClient, fred_vintage
from ..preparation.repository import PreparationError
from ..retrieval import SeriesRetriever
from ..verification.quantitative_verifier import (
    QuantitativeVerifier,
    abstain,
    claim_problem,
)
from .argument_gate import assess_relationships
from .ere_adapter import enrich_relationships
from .grounding_feedback import grounding_feedback

LOGGER = logging.getLogger(__name__)
PROMPT_VERSION = "argument-refined-time-2"
RETRIEVAL_CANDIDATES = 20


class ArgumentPipeline:
    def __init__(
        self,
        retriever=None,
        observations=None,
        provider=None,
        extractor=extract,
        grounder=ground,
        context_resolver=resolve_context,
        ere_client=None,
    ):
        self.retriever = retriever
        self.observations = observations
        self.provider = provider if provider is not None else JevClient()
        self.extractor, self.grounder, self.context_resolver = (
            extractor,
            grounder,
            context_resolver,
        )
        self.verifier = QuantitativeVerifier()
        self.ere_client = ere_client if ere_client is not None else EREClient(
            os.getenv("ERE_API_URL"), auth=os.getenv("ERE_AUTH"),
            on_demand=os.getenv("ERE_ON_DEMAND", "false").lower() == "true",
            model_context=os.getenv("ERE_MODEL_CONTEXT", "false").lower() == "true",
            timeout=timeout_from_env(os.getenv("ERE_TIMEOUT_SECONDS")),
        )

    def analyze(
        self, text, *, reference_date=None, time_zone="UTC", now=None, cancel_event=None,
        execution_context=None,
    ):
        started = monotonic()
        context = (execution_context.time_context if execution_context is not None
                   else time_context(reference_date, time_zone, now))
        deadline = min(started + 300, execution_context.deadline) if execution_context else started + 300
        if execution_context is not None:
            cancel_event = execution_context.cancel_event
        analysis_id = execution_context.analysis_id if execution_context else str(uuid4())
        results, executions = [], []
        reranker_models = set()
        reranking_unavailable = False
        # Per-analysis acquisition policy: all production reads request the same
        # current vintage, dated in FRED's time zone (a UTC date can be ahead of
        # FRED's "today" and is rejected). User reference_date controls
        # interpretation, not vintage.
        observations = (
            self.observations
            if self.observations is not None
            else ObservationClient(
                vintage=fred_vintage(context.analyzed_at),
                deadline=deadline,
                max_requests=256,
                cancel_event=cancel_event,
                before_request=execution_context.before_fred if execution_context else None,
            )
        )

        retriever = (
            self.retriever
            if self.retriever is not None
            else SeriesRetriever(deadline=deadline, cancel_event=cancel_event)
        )

        def check_budget():
            if execution_context is not None:
                execution_context.check()
            if (
                cancel_event is not None and cancel_event.is_set()
            ) or monotonic() > deadline:
                raise DependencyUnavailable(
                    "Argument analysis was cancelled or exceeded its time budget."
                )

        check_budget()
        with self.provider.session() as provider_call:

            def call(request, stage):
                check_budget()
                if execution_context is not None:
                    return execution_context.call_jev(provider_call, request, stage)
                if isinstance(provider_call, JevSession):
                    return provider_call(request, stage, deadline=deadline, cancel_event=cancel_event)
                return provider_call(request, stage)

            try:
                raw = (self.extractor(text, call, context=context)
                       if self.extractor is extract else self.extractor(text, call))
                graph = Argument.model_validate(raw)
            except (JobError, PreparationError):
                # Durable quota/lease failures are not invalid model output.
                raise
            except DependencyUnavailable:
                LOGGER.info("argument_extraction_failed", extra={"analysis_id": analysis_id,
                    "stage": "extraction", "issue_code": "dependency_unavailable",
                    "duration_ms": round((monotonic() - started) * 1000),
                    "prompt_version": PROMPT_VERSION, "compiler_version": VERSION})
                raise
            except (ValueError, KeyError, TypeError, IndexError):
                LOGGER.info("argument_extraction_failed", extra={"analysis_id": analysis_id,
                    "stage": "extraction", "issue_code": "invalid_argument",
                    "duration_ms": round((monotonic() - started) * 1000),
                    "prompt_version": PROMPT_VERSION, "compiler_version": VERSION})
                raise DependencyUnavailable(
                    "The extracted argument structure could not be validated. Please retry or clarify the wording."
                ) from None
            raw = graph.model_dump(mode="json")
            for node in raw["statements"]:
                statement_started = stage_started = monotonic()
                stage, issue_code, candidate_count = "eligibility", "none", 0
                stage_durations_ms = {}

                def enter_stage(next_stage, durations=stage_durations_ms):
                    nonlocal stage, stage_started
                    current = monotonic()
                    durations[stage] = round((current - stage_started) * 1000)
                    stage, stage_started = next_stage, current

                record = dict(
                    statement_id=node["id"], status="needs_clarification", reason=""
                )
                try:
                    # A later deadline must not discard already completed facts.
                    # Remaining statements receive their own unavailable result.
                    check_budget()
                    routing_fields = {node["id"] + "_" + name for name in ("type", "mode", "negated")}
                    uncertain_routing = any(
                        issue.partition(":")[2] in routing_fields
                        for issue in raw.get("uncertainties", [])
                    )
                    if uncertain_routing:
                        issue_code = "classification_uncertain"
                        record["reason"] = "The statement's factual type or assertion scope is uncertain. Clarify what is being asserted before verification."
                    elif (
                        node["assertion_mode"] != "asserted"
                        or node["statement_type"] != "historical_numeric"
                        or node["id"] in raw["disjunction"]
                    ):
                        issue_code = "not_eligible_factual_statement"
                        record.update(
                            status="skipped",
                            reason="Only asserted historical numerical claims outside OR alternatives can use the factual verifier.",
                        )
                    elif node["negated"]:
                        issue_code = "negation_requires_review"
                        record["reason"] = (
                            "Explicit negation needs review; it is not converted to the opposite comparison."
                        )
                    else:
                        enter_stage("context")
                        resolved = self.context_resolver(raw, node, call)
                        if resolved["status"] != "resolved":
                            issue_code = "context_unresolved"
                            record["reason"] = resolved["reason"]
                        else:
                            query = resolved["query"]
                            record.update(
                                resolved_text=query,
                                source_context=resolved["source_context"],
                            )
                            check_budget()
                            enter_stage("retrieval")
                            candidates = retriever.retrieve(query, top_k=RETRIEVAL_CANDIDATES)
                            candidate_count = len(candidates)
                            for candidate in candidates:
                                rank = candidate.reranking
                                if rank and rank.status == "applied":
                                    reranker_models.add(rank.model_version)
                                elif rank and rank.status in {
                                    "unavailable",
                                    "busy",
                                    "failed",
                                }:
                                    reranking_unavailable = True
                            enter_stage("grounding")
                            compiled, policy = self.grounder(
                                query, candidates, context, raw, node, resolved, call
                            )
                            if not policy["eligible"]:
                                issue_code = "grounding_ineligible"
                                record["reason"] = grounding_feedback(policy)
                            else:
                                enter_stage("claim_validation")
                                check_budget()
                                claim = ClaimSpec.model_validate(compiled["claim"])
                                claim.claim_id = node["id"]
                                issue = claim_problem(claim)
                                if issue:
                                    issue_code = "invalid_claim"
                                    result = abstain(claim, issue)
                                else:
                                    enter_stage("observations")
                                    evidence = observations.observations(claim)
                                    enter_stage("verification")
                                    result = self.verifier.verify(claim, evidence)
                                    if result.verdict == "INSUFFICIENT_EVIDENCE":
                                        issue_code = "insufficient_evidence"
                                result.selected_series = next(
                                    (
                                        c
                                        for c in candidates
                                        if c.series_id == claim.series_id
                                    ),
                                    None,
                                )
                                result.grounding = GroundingInfo(
                                    implementation="jev",
                                    version=VERSION,
                                    model=MODEL,
                                    prompt_version=PROMPT_VERSION,
                                )
                                results.append(result)
                                record.update(
                                    status="verified",
                                    reason=result.explanation,
                                    result_id=node["id"],
                                )
                except DependencyUnavailable as exc:
                    issue_code = "dependency_unavailable"
                    record.update(status="provider_error", reason=str(exc))
                except (JobError, PreparationError) as exc:
                    # A provider allowance can stop one subclaim after another
                    # has completed. Lease loss and cancellation still propagate.
                    code = exc.code if isinstance(exc, JobError) else str(exc)
                    if code not in {"BUDGET_EXHAUSTED", "RECOVERY_REPORT_BUDGET_RESERVED", "REPORT_BUDGET_RESERVED"}:
                        raise
                    issue_code = code.lower()
                    record.update(status="provider_error", reason="The provider allowance for this analysis is exhausted.")
                except (ValueError, KeyError, TypeError, IndexError, ValidationError):
                    issue_code = "invalid_interpretation"
                    # Model ambiguity is not a false statement; never expose provider payloads.
                    record.update(
                        status="needs_clarification",
                        reason="The selected interpretation could not be validated. Clarify this claim.",
                    )
                executions.append(StatementExecution(**record))
                stage_durations_ms[stage] = round((monotonic() - stage_started) * 1000)
                LOGGER.info("argument_statement_completed", extra={
                    "analysis_id": analysis_id, "statement_id": node["id"],
                    "stage": stage, "status": record["status"], "issue_code": issue_code,
                    "candidate_count": candidate_count, "requested_candidates": RETRIEVAL_CANDIDATES,
                    "stage_durations_ms": stage_durations_ms,
                    "duration_ms": round((monotonic() - statement_started) * 1000),
                    "prompt_version": PROMPT_VERSION, "compiler_version": VERSION,
                })
            graph.provenance.update(
                prompt_version=PROMPT_VERSION,
                compiler_version=VERSION,
                model_calls=getattr(provider_call, "calls", None),
                input_tokens=getattr(provider_call, "input_tokens", None),
                output_tokens=getattr(provider_call, "output_tokens", None),
            )
        if executions and all(e.status == "provider_error" for e in executions):
            raise DependencyUnavailable(
                "The dependencies needed to check this argument are unavailable. Please retry."
            )
        relationships = enrich_relationships(
            analysis_id=analysis_id, graph=graph, results=results,
            assessments=assess_relationships(graph, results), client=self.ere_client,
            deadline=deadline, cancel_event=cancel_event,
        )
        response = AnalysisResponse(
            analysis_id=analysis_id,
            execution_mode="live",
            submitted_text=text,
            time_context=context,
            verifier_version=POLICY["version"],
            model_version=next(iter(reranker_models))
            if len(reranker_models) == 1
            else None,
            catalog_version=CATALOG["version"],
            claim_results=results,
            argument=graph,
            executions=executions,
            relationships=relationships,
            warnings=(
                [
                    "Candidate reranking was unavailable for part of this argument; retrieval order was retained."
                ]
                if reranking_unavailable
                else []
            )
            + [
                "Extraction may omit or misinterpret a claim. Review the extracted statements against your original argument.",
                "Factual verdicts concern individual claims. Optional statistical context is an in-sample diagnostic; it does not establish the asserted relationship, causation, the asserted relationship's direction or forecast accuracy.",
                "FRED observations use the current acquisition vintage and may include revisions; user reference dates do not request historical releases.",
            ],
        )
        LOGGER.info(
            "argument_completed",
            extra={
                "analysis_id": analysis_id,
                "statement_count": len(executions),
                "result_count": len(results),
                "extraction_status": graph.status,
                "coverage_assessment": graph.coverage.get("model_assessment")
                if graph.coverage.get("model_assessment") in {"complete", "incomplete", "uncertain"} else "unreported",
                "duration_ms": round((monotonic() - started) * 1000),
            },
        )
        return response
