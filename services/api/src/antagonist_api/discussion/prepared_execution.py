"""Prepare and execute source-owned predicates under the Discussion lease."""

from datetime import datetime

from antagonist_contracts import AnalysisResponse, ClaimResult
from antagonist_contracts.argument import StatementExecution
from antagonist_contracts.discussion import (
    DiscussionMention,
    DiscussionRequest,
    DiscussionSourceRecord,
)
from antagonist_contracts.preparation import PreparationResult
from antagonist_ml.inference.preparation import VERSION

from ..catalog import CATALOG
from ..observations import ObservationClient, fred_vintage
from ..orchestration.argument_gate import assess_relationships
from ..orchestration.ere_adapter import enrich_relationships
from ..orchestration.verification_context import VerificationContext
from ..preparation.evidence_first import incomplete_coverage
from ..preparation.repository import execution_fingerprint
from ..verification.quantitative_verifier import QuantitativeVerifier
from .preparation import DiscussionPreparationAdapter


def prepare_source(engine, job, sid, control):
    request = DiscussionRequest.model_validate(job["request"])
    context = job["source_context"].get(sid, [c.model_dump() for c in request.context if c.source_id == sid])
    adapter = engine.preparation_adapter or DiscussionPreparationAdapter()
    return adapter.prepare(job, sid, control, context=context,
        revision=job["source_revisions"].get(sid, 0)).model_dump(mode="json")


def execute_source(engine, job, sid, control):
    request = DiscussionRequest.model_validate(job["request"])
    source = next(s for s in request.sources if s.id == sid)
    classification = job["checkpoints"].get("classify:" + sid, {})
    saved = job["checkpoints"].get("prepare:" + sid, {}).get("preparation")
    record = DiscussionSourceRecord(source=source, classification=classification.get("classification", {}),
        mentions=classification.get("mentions", []), preparation=saved, status="partial")
    if not saved:
        record.error_code = "preparation_unavailable"
        return record.model_dump(mode="json")
    prepared = PreparationResult.model_validate(saved)
    graph = prepared.argument
    if graph is None:
        record.error_code = "preparation_unresolved"
        return record.model_dump(mode="json")
    # A classifier mention can bind multiple distinct predicates sharing a span.
    eligible, bound = set(), []
    for mention in record.mentions:
        matches = [p for p in prepared.predicates if p.status == "ready" and p.interpretation.ownership == "asserted"
            and (p.evidence.start, p.evidence.end, p.evidence.text) == (mention.start, mention.end, mention.text)]
        own = (mention.binding_status == "not_attempted" and mention.attribution == "self"
               and mention.attributed_source_id == sid and mention.endorsement == "asserted")
        if own and matches:
            for p in matches:
                bound.append(DiscussionMention.model_validate({**mention.model_dump(), "id": f"{mention.id}:{p.id}",
                    "statement_id": p.id, "binding_status": "bound"}))
                eligible.add(p.id)
        else:
            bound.append(mention.model_copy(update={"binding_status": "unmatched" if own else "withheld", "statement_id": None}))
    record.mentions = bound
    context = VerificationContext(job, sid, control)
    policy = dict(catalog=CATALOG["fingerprint"], compiler=VERSION, verifier=job["configuration_revision"],
        vintage=fred_vintage(datetime.fromisoformat(job["created_at"].replace("Z", "+00:00"))), acquisition="fred-pinned-date-v1")
    observations = (engine.observations_factory(control, policy) if engine.observations_factory else
        ObservationClient(vintage=policy["vintage"], deadline=context.deadline, max_requests=512,
            cancel_event=context.cancel_event, before_request=context.before_fred))
    facts, executions, reused = [], [], []
    for p in prepared.predicates:
        control.check()
        if p.id not in eligible:
            executions.append(StatementExecution(statement_id=p.id, status="needs_clarification",
                reason="Preparation or source attribution is unresolved; no numerical verdict was assigned."))
            continue
        fingerprint = execution_fingerprint(p, prepared.request, policy)
        stored = job["receipts"].get(sid, {}).get(fingerprint)
        try:
            if stored:
                fact = ClaimResult.model_validate({**stored["result"], "claim": p.claim.model_dump()})
                reused.append(p.id)
            else:
                fact = QuantitativeVerifier().verify(p.claim, observations.observations(p.claim))
                control.repository.save_prepared_receipt(job["job_id"], control.attempt_id, sid, fingerprint, fact)
            facts.append(fact)
            executions.append(StatementExecution(statement_id=p.id, status="verified", result_id=p.id,
                resolved_text=p.claim.claim_text, reason=fact.explanation))
        except Exception:
            control.check()  # Lost lease/cancel must propagate, never publish late output.
            executions.append(StatementExecution(statement_id=p.id, status="provider_error",
                reason="Evidence provider or authorized budget unavailable."))
    assessments = assess_relationships(graph, facts)
    # Recovery first merges these receipts with the unchanged original facts.
    # Fit once on that authoritative graph, not on a temporary partial graph.
    if not (job.get("recovery_originals", {}).get(sid) or {}).get("analysis"):
        assessments = enrich_relationships(analysis_id=context.analysis_id, graph=graph, results=facts,
            assessments=assessments, client=engine.pipeline.ere_client, deadline=context.deadline, cancel_event=context.cancel_event)
    record.analysis = AnalysisResponse(analysis_id=context.analysis_id, execution_mode="live", submitted_text=source.text,
        time_context=context.time_context, catalog_version=CATALOG["version"], verifier_version=policy["verifier"],
        argument=graph, executions=executions, claim_results=facts, relationships=assessments,
        warnings=["Preparation and stance are interpretations. Factual checks do not establish causation."])
    record.reused_statement_ids = reused
    record.status = "completed" if (prepared.status in {"ready", "not_verifiable"}
        and not incomplete_coverage(graph)
        and record.classification.status == "complete" and all(e.status == "verified" for e in executions)
        and all(m.binding_status != "unmatched" for m in bound)) else "partial"
    return DiscussionSourceRecord.model_validate(record.model_dump()).model_dump(mode="json")
