"""Refresh optional context only after recovery has merged authoritative facts."""

from antagonist_contracts import AnalysisResponse

from ..ere_client import EREClient
from .argument_gate import assess_relationships
from .ere_adapter import enrich_relationships


def refresh_recovered_relationships(previous, current, *, client=None, deadline=None, cancel_event=None):
    current = AnalysisResponse.model_validate(current)
    previous = AnalysisResponse.model_validate(previous) if previous else None
    if not current.argument:
        return current
    old_facts = {f.claim.claim_id: f for f in previous.claim_results} if previous else {}
    new_facts = {f.claim.claim_id: f for f in current.claim_results}
    old_relations = {r.link_id: r for r in previous.relationships} if previous else {}
    same_graph = previous is not None and previous.analysis_id == current.analysis_id and previous.argument == current.argument
    retained, changed = {}, []
    assessments = assess_relationships(current.argument, current.claim_results)
    for assessment in assessments:
        old = old_relations.get(assessment.link_id)
        if (same_graph and old and old.gate == assessment.gate
                and all(old_facts.get(sid) == new_facts.get(sid) for sid in assessment.required_statement_ids)):
            retained[assessment.link_id] = old
        else:
            changed.append(assessment)
    refreshed = enrich_relationships(analysis_id=current.analysis_id, graph=current.argument,
        results=current.claim_results, assessments=changed, client=client or EREClient(),
        deadline=deadline, cancel_event=cancel_event) if changed else []
    retained.update({r.link_id: r for r in refreshed})
    return AnalysisResponse.model_validate({**current.model_dump(),
        "relationships": [retained[r.link_id].model_dump() for r in assessments]})
