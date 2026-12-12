"""Original Claim executor followed by one explicitly requested preparation round."""
from copy import deepcopy

from antagonist_contracts import AnalysisResponse, ClaimResult
from antagonist_contracts.argument import PreparedArgument

from ..orchestration.argument_gate import assess_relationships


def incomplete_coverage(argument):
    """Only explicit extraction limits; ordinary partial graphs are expected."""
    return bool(argument and (argument.status in {"error", "overflow"}
        or argument.coverage.get("model_assessment") in {"incomplete", "uncertain"}))


def unresolved(analysis):
    if not analysis:
        return True
    a = AnalysisResponse.model_validate(analysis)
    return bool(incomplete_coverage(a.argument)
        or any(e.status in {"needs_clarification", "provider_error"} for e in a.executions)
        or any(f.verdict == "INSUFFICIENT_EVIDENCE" for f in a.claim_results))


def retained_predicates(value, prepared):
    """Completed original checks are not fetched again, even if context differs."""
    original = value.get("initial_analysis")
    if not original:
        return set()
    a = AnalysisResponse.model_validate(original)
    completed = {f.claim.claim_id for f in a.claim_results if f.verdict in {"SUPPORTED", "REFUTED"}}
    spans = {(s.start, s.end, s.text) for s in a.argument.statements if s.id in completed} if a.argument else set()
    return {p.id for p in prepared.predicates if (p.evidence.start, p.evidence.end, p.evidence.text) in spans}


def merge_recovery(value):
    """Replace uniquely matched unresolved checks; preserve unrelated evidence/ERE."""
    original = value.get("initial_analysis")
    if not original:
        return None
    a = AnalysisResponse.model_validate(original)
    if not any(f.verdict in {"SUPPORTED", "REFUTED"} for f in a.claim_results) and value["result"].get("argument"):
        # No completed fact can be invalidated here. Show the reviewed breakdown
        # directly, including multiple predicates sharing the same source span.
        graph = PreparedArgument.model_validate(value["result"]["argument"])
        facts, executions = [], []
        for p in value["result"]["predicates"]:
            fp = value["usable_receipts"].get(p["id"])
            if fp:
                fact = ClaimResult.model_validate({**value["receipts"][fp]["result"], "claim": p["claim"]})
                facts.append(fact)
                executions.append(dict(statement_id=p["id"], status="verified", result_id=p["id"], resolved_text=fact.claim.claim_text, reason=fact.explanation))
            else:
                executions.append(dict(statement_id=p["id"], status="skipped" if p["status"] == "skipped" else "needs_clarification",
                    reason=" ".join(i["message"] for i in p["issues"]) or "Recovery did not complete this check."))
        return AnalysisResponse.model_validate({**a.model_dump(mode="json"), "argument": graph.model_dump(mode="json"),
            "claim_results": [f.model_dump(mode="json") for f in facts], "executions": executions,
            "relationships": [r.model_dump(mode="json") for r in assess_relationships(graph, facts)]}).model_dump(mode="json")
    if not a.argument:
        return original
    data = a.model_dump(mode="json")
    facts = {f.claim.claim_id: f for f in a.claim_results}
    changed = set()
    predicates = value["result"]["predicates"]
    for index, execution in enumerate(a.executions):
        old_fact = facts.get(execution.result_id)
        if old_fact and old_fact.verdict in {"SUPPORTED", "REFUTED"}:
            continue
        node = next((s for s in a.argument.statements if s.id == execution.statement_id), None)
        matches = [p for p in predicates if node and (p["evidence"]["start"], p["evidence"]["end"], p["evidence"]["text"]) == (node.start, node.end, node.text)]
        if len(matches) != 1:
            continue  # Split interpretations remain separately labelled evidence.
        p = matches[0]
        fp = value["usable_receipts"].get(p["id"])
        if not fp:
            continue
        result = deepcopy(value["receipts"][fp]["result"])
        result["claim"]["claim_id"] = node.id
        fact = ClaimResult.model_validate(result)
        if execution.result_id:
            facts.pop(execution.result_id, None)
        facts[node.id] = fact
        data["executions"][index] = dict(statement_id=node.id, status="verified", result_id=node.id,
            resolved_text=node.text, reason=fact.explanation,
            source_context={})
        changed.add(node.id)
    data["claim_results"] = [f.model_dump(mode="json") for f in facts.values()]
    old_relationships = {r.link_id: r for r in a.relationships}
    data["relationships"] = [
        (old_relationships[r.link_id] if r.link_id in old_relationships and not changed.intersection(r.required_statement_ids) else r).model_dump(mode="json")
        for r in assess_relationships(a.argument, list(facts.values()))]
    return AnalysisResponse.model_validate(data).model_dump(mode="json")
