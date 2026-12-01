"""Bounded preparation engine used by the durable opt-in worker.

The caller supplies budget control; provider reservations are never optional.
"""

import json
import os
from time import monotonic
from uuid import uuid4

from antagonist_contracts.preparation import (
    PreparationProposal,
    PreparationRequest,
    PreparationResult,
)
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.preparation import (
    SYSTEM,
    VERSION,
    assemble,
    issue,
    review_decisions,
    review_request,
    validate_proposal,
)

from ..discussion.generation import GenerationClient, GenerationError
from ..errors import DependencyUnavailable
from ..extraction.jev_client import JevClient, JevSession
from ..jobs.repository import JobError
from ..preparation.repository import PreparationError
from ..retrieval import SeriesRetriever
from ..verification.quantitative_verifier import QuantitativeVerifier, claim_problem


class PreparationEngine:
    def __init__(
        self, *, control, generator=None, jev=None, retriever=None, enabled=None, max_attempts=2
    ):
        self.control = control
        if max_attempts not in (1, 2):
            raise ValueError("Preparation supports one or two attempts")
        self.max_attempts = max_attempts
        self.generator = (
            generator if generator is not None else GenerationClient.from_env()
        )
        self.jev = jev if jev is not None else JevClient()
        self.retriever = retriever
        self.enabled = (
            enabled
            if enabled is not None
            else os.getenv("CLAIM_PREPARATION_ENABLED", "false").lower() == "true"
        )

    def prepare(self, request):
        if not self.enabled:
            raise DependencyUnavailable("Claim preparation is disabled.")
        request = PreparationRequest.model_validate(request)
        deadline = monotonic() + 300
        retriever = (
            self.retriever
            if self.retriever is not None
            else SeriesRetriever(
                deadline=deadline,
                cancel_event=getattr(self.control, "cancel_event", None),
            )
        )
        preparation_id, previous, feedback = str(uuid4()), None, []
        proposal = None
        candidates = {}
        query = "\n".join(
            [request.source.text, *(context.text for context in request.context)]
        )[:8000]

        def check():
            self.control.check()
            if monotonic() >= deadline:
                raise DependencyUnavailable("Preparation time budget exhausted.")

        def review(call, payload):
            check()
            reservation = {
                "jev_calls": 1,
                "input_tokens": len(json.dumps(payload, ensure_ascii=False).encode())
                + 512,
                "output_tokens": 8192,
            }
            call_id = self.control.begin_call("jev", reservation)
            response = (
                call(
                    payload,
                    "preparation_review",
                    deadline=deadline,
                    cancel_event=getattr(self.control, "cancel_event", None),
                )
                if isinstance(call, JevSession)
                else call(payload, "preparation_review")
            )
            usage = response.get("usage", {})
            measured = {
                k: usage[k]
                for k in ("input_tokens", "output_tokens")
                if type(usage.get(k)) is int and usage[k] >= 0
            }
            self.control.finish_call(call_id, measured)
            check()
            return review_decisions(response, payload)

        for attempt in range(1, self.max_attempts + 1):
            try:
                check()
                # At most two real searches; never manufacture catalog records.
                for candidate in retriever.retrieve(query, top_k=10):
                    candidates[candidate.series_id] = candidate
                if len(candidates) > 40:
                    raise ValueError("Preparation candidate bound exceeded")
                pool = [
                    {
                        "series_id": sid,
                        **{
                            k: (CATALOG["series"].get(sid) or vars(candidates[sid])).get(k)
                            for k in (
                                "title",
                                "units",
                                "frequency",
                                "seasonal_adjustment",
                                "geography",
                            )
                        },
                        "definition": (CATALOG["series"].get(sid, {}).get("notes") or "")[:1500],
                    }
                    for sid in candidates
                ]
                messages = [
                    {"role": "system", "content": SYSTEM},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "request": request.model_dump(mode="json"),
                                "candidates": pool,
                                "repair_feedback": feedback,
                                "previous_proposal": proposal.model_dump()
                                if attempt == 2 and previous
                                else None,
                            }
                        ),
                    },
                ]
                raw, _usage = self.generator.generate(
                    messages, PreparationProposal.model_json_schema(), self.control
                )
                check()
                proposal = validate_proposal(request, raw, set(candidates))
                payload = review_request(request, proposal)
                with self.jev.session() as call:
                    reviews = review(call, payload)
                # A malformed predicate must not erase other valid preparations.
                result = assemble(
                    request,
                    proposal,
                    reviews,
                    preparation_id=preparation_id,
                    attempts=attempt,
                    claim_validator=claim_problem,
                )
                previous = result
                repairable = [
                    i
                    for i in [
                        *result.issues,
                        *(i for p in result.predicates for i in p.issues),
                    ]
                    if i.kind in {"interpretation_failure", "retrieval_gap"}
                ]
                if not repairable or attempt == self.max_attempts:
                    return result
                feedback = [i.model_dump() for i in repairable]
                # Description is only a search proposal. Original source/context
                # remains the sole authority for the next semantic review.
                query = (
                    "\n".join(
                        [
                            *(
                                p.interpretation.description
                                for p in result.predicates
                                if p.status != "ready"
                            ),
                            *(c.text for c in request.context),
                        ]
                    )
                    or request.source.text
                )
                if len(query) > 8000:
                    query = request.source.text
            except (GenerationError, DependencyUnavailable, JobError, PreparationError) as error:
                code = getattr(error, "code", "")
                kind = (
                    "budget_exhausted"
                    if "budget" in str(code).lower() or "budget" in str(error).lower()
                    else "provider_unavailable"
                )
                failure = issue(
                    kind,
                    "preparation_provider_stopped",
                    "Preparation stopped because a provider or its authorized budget was unavailable.",
                )
                if previous:
                    return PreparationResult.model_validate(
                        {
                            **previous.model_dump(),
                            "attempts": attempt,
                            "issues": [*previous.issues, failure],
                            "status": "partial_ready"
                            if any(p.status == "ready" for p in previous.predicates)
                            else "needs_input" if previous.questions else "failed",
                        }
                    )
                return PreparationResult(
                    id=preparation_id,
                    revision=0,
                    request=request,
                    status="failed",
                    issues=[failure],
                    attempts=attempt,
                    implementation=VERSION,
                )
            except (ValueError, KeyError, TypeError, IndexError):
                feedback = [
                    {
                        "kind": "interpretation_failure",
                        "code": "invalid_proposal",
                        "message": "Repair source spans, duplicate predicates, literal quantities, candidate IDs and executable operation shape. Preserve all original assertions.",
                    }
                ]
                if attempt == self.max_attempts:
                    failure = issue(
                        "interpretation_failure",
                        "repair_exhausted",
                        "The bounded interpretation repair could not produce a valid plan.",
                    )
                    if previous:
                        return PreparationResult.model_validate(
                            {
                                **previous.model_dump(),
                                "attempts": attempt,
                                "issues": [*previous.issues, failure],
                                "status": "partial_ready"
                                if any(p.status == "ready" for p in previous.predicates)
                                else "needs_input" if previous.questions else "failed",
                            }
                        )
                    return PreparationResult(
                        id=preparation_id,
                        revision=0,
                        request=request,
                        status="failed",
                        issues=[failure],
                        attempts=attempt,
                        implementation=VERSION,
                    )
        raise AssertionError("Bounded preparation did not terminate")


def verify_prepared(result, observations, control):
    """Milestone-A execution adapter. The supplied client must charge FRED reads.

    Returns existing factual results; this is not the future durable answer API.
    Only server-side preparation results should be passed by a trusted caller.
    """
    result = PreparationResult.model_validate(result)
    if result.status not in {"ready", "partial_ready"}:
        raise ValueError("Preparation cannot be executed in its current state")
    verifier = QuantitativeVerifier()
    facts = {}
    for predicate in result.predicates:
        if predicate.status != "ready":
            continue
        control.check()
        if claim_problem(predicate.claim):
            raise ValueError("Invalid prepared execution")
        facts[predicate.id] = verifier.verify(
            predicate.claim, observations.observations(predicate.claim)
        )
    return facts
