"""One explicit post-evidence recovery round; successful facts are immutable."""
from copy import deepcopy

from antagonist_contracts import ClaimResult
from antagonist_contracts.discussion import DiscussionSourceRecord
from antagonist_contracts.preparation import PreparationContext

from ..jobs.repository import JobError
from ..orchestration.argument_gate import assess_relationships
from ..orchestration.preparation import PreparationEngine
from ..preparation.evidence_first import incomplete_coverage
from .preparation import DiscussionPreparationAdapter


def needs_recovery(record):
    record = DiscussionSourceRecord.model_validate(record)
    if record.error_code:
        return True
    analysis = record.analysis
    return bool(analysis and (
        any(e.status in {"needs_clarification", "provider_error"} for e in analysis.executions)
        or any(r.verdict == "INSUFFICIENT_EVIDENCE" for r in analysis.claim_results)
        or (analysis.argument and analysis.argument.status == "error")
    ))


def apply_recovery_action(repo, job, action):
    if action["kind"] not in {"recover", "continue"} or not job.get("recovery_review"):
        raise JobError("NOT_AWAITING_RECOVERY")
    if action["kind"] == "recover":
        if job.get("recovery_attempted"):
            raise JobError("RECOVERY_ALREADY_ATTEMPTED")
        contexts = [PreparationContext.model_validate(c) for c in action.get("corrections", [])]
        eligible = {s["source"]["id"] for s in job["result"]["sources"] if needs_recovery(s)}
        if not contexts or len({c.source_id for c in contexts}) != len(contexts) or any(c.source_id not in eligible or c.origin != "user_answer" for c in contexts):
            raise JobError("INVALID_RECOVERY_SOURCE", 422)
        job["recovery_attempted"] = True
        job["recovery_originals"] = {}
        for c in contexts:
            sid = c.source_id
            job["recovery_originals"][sid] = deepcopy(job["checkpoints"].get("verify:" + sid))
            job["source_context"][sid] = [c.model_dump(mode="json")]
        reset = {*("verify:" + c.source_id for c in contexts), "assemble", "support", "oppose", "arbiter"}
        for stage in job["stages"]:
            if stage["id"] in reset:
                stage.update(status="pending", error_code=None)
                # Keep the old source checkpoint visible until its replacement commits.
                if not stage["id"].startswith("verify:"):
                    job["checkpoints"].pop(stage["id"], None)
        job["evidence_revision"] += 1
    job["recovery_review"] = False
    job["recovery_decided"] = True


def recover_source(engine, job, sid, control):
    """Use the new engine only here, with one proposal and no hidden repair loop."""
    from .prepared_execution import execute_source
    adapter = engine.preparation_adapter or DiscussionPreparationAdapter(
        engine_factory=lambda c: PreparationEngine(control=c, enabled=True, max_attempts=1))
    prepared = adapter.prepare(job, sid, control, context=job["source_context"][sid], revision=1)
    candidate = deepcopy(job)
    candidate["checkpoints"]["prepare:" + sid] = prepared.model_dump(mode="json")
    recovered = DiscussionSourceRecord.model_validate(execute_source(engine, candidate, sid, control))
    original = job.get("recovery_originals", {}).get(sid)
    if not original or not original.get("analysis"):
        return recovered.model_dump(mode="json")
    baseline = DiscussionSourceRecord.model_validate(original)
    old = baseline.analysis
    new = recovered.analysis
    from ..orchestration.ere_recovery import refresh_recovered_relationships
    from ..orchestration.verification_context import VerificationContext
    context = VerificationContext(job, sid, control)

    def refresh(value):
        result = refresh_recovered_relationships(old, value,
            client=getattr(engine.pipeline, "ere_client", None), deadline=context.deadline, cancel_event=context.cancel_event)
        control.check()
        return result

    if (not old.argument or old.argument.status == "error") and not any(
            f.verdict in {"SUPPORTED", "REFUTED"} for f in old.claim_results):
        if new:
            recovered.analysis = refresh(new)
        return recovered.model_dump(mode="json")
    if not new or not new.argument or not old.argument:
        baseline.error_code = "RECOVERY_UNRESOLVED"
        return baseline.model_dump(mode="json")
    # Match exact original spans. Never replace a completed supported/refuted fact,
    # borrow an unrelated predicate, or silently rewrite the participant's argument.
    value = old.model_dump(mode="json")
    facts = {f.claim.claim_id: f for f in old.claim_results}
    replacements = {}
    for execution in old.executions:
        fact = facts.get(execution.result_id)
        if fact and fact.verdict in {"SUPPORTED", "REFUTED"}:
            continue
        node = next((n for n in old.argument.statements if n.id == execution.statement_id), None)
        matches = [n for n in new.argument.statements if node and (n.start, n.end, n.text) == (node.start, node.end, node.text)]
        if len(matches) != 1:
            continue
        updated = next((e for e in new.executions if e.statement_id == matches[0].id and e.status == "verified"), None)
        result = next((r for r in new.claim_results if updated and r.claim.claim_id == updated.result_id), None)
        if not result:
            continue
        replacements[execution.statement_id] = (updated, result)
    for index, execution in enumerate(old.executions):
        pair = replacements.get(execution.statement_id)
        if not pair:
            continue
        updated, result = pair
        if execution.result_id:
            facts.pop(execution.result_id, None)
        result_value = result.model_dump(mode="json")
        result_value["claim"]["claim_id"] = execution.statement_id
        facts[execution.statement_id] = ClaimResult.model_validate(result_value)
        value["executions"][index] = {**updated.model_dump(mode="json"), "statement_id": execution.statement_id, "result_id": execution.statement_id}
    value["claim_results"] = [f.model_dump(mode="json") for f in facts.values()]
    # Changed dependent relationships must not retain stale ERE output.
    value["relationships"] = [a.model_dump(mode="json") for a in assess_relationships(old.argument, list(facts.values()))]
    value["warnings"] = [*old.warnings, "One reviewer-requested recovery was attempted. Original wording and unaffected factual receipts were retained."]
    baseline.analysis = refresh(value)
    baseline.status = "partial" if (needs_recovery(baseline)
        or incomplete_coverage(baseline.analysis.argument)) else "completed"
    return baseline.model_dump(mode="json")
