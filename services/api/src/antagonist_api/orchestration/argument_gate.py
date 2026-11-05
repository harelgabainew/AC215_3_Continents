"""Factual prerequisites only; never establishes a relationship or causation."""

from antagonist_contracts.argument import RelationshipAssessment


def assess_relationships(graph, results):
    by = {s.id: s for s in graph.statements}
    factual = {r.claim.claim_id: r for r in results}
    assessments = []
    for link in graph.links:
        required = [*link.premise_ids, link.conclusion_id]
        unsupported = (
            link.premise_combination != "all_of"
            or link.polarity != "positive"
            or link.relation != "asserted_inference"
            or any(sid in graph.disjunction for sid in required)
            or any(
                by[sid].negated
                or by[sid].assertion_mode != "asserted"
                or by[sid].statement_type != "historical_numeric"
                for sid in required
            )
        )
        if unsupported:
            gate, reason = (
                "unsupported",
                "This relationship structure is not supported for factual gating.",
            )
        elif (
            graph.coverage.get("model_assessment") != "complete"
            or graph.uncertainties
            or any(
                by[sid].subject_context == "unresolved"
                or by[sid].date_context == "unresolved"
                for sid in required
            )
        ):
            gate, reason = (
                "unresolved",
                "Extraction or relationship structure needs review before assessing this argument.",
            )
        else:
            failed = [
                sid
                for sid in required
                if sid in factual
                and factual[sid].eligibility == "in_scope"
                and factual[sid].verdict == "REFUTED"
            ]
            unknown = [
                sid
                for sid in required
                if sid not in factual
                or factual[sid].eligibility != "in_scope"
                or factual[sid].verdict not in ("SUPPORTED", "REFUTED")
            ]
            if failed:
                gate, reason = (
                    "failed",
                    "Argument not supported as stated: required factual checks failed for "
                    + ", ".join(failed)
                    + ". Other claims retain their own verdicts.",
                )
            elif unknown:
                gate, reason = (
                    "unresolved",
                    "Required claims lack sufficient evidence: "
                    + ", ".join(unknown)
                    + ".",
                )
            else:
                gate, reason = (
                    "passed",
                    "Factual claims supported; the asserted relationship is not established by those facts. Statistical context, when eligible and available, is reported separately.",
                )
        assessments.append(
            RelationshipAssessment(
                link_id=link.id,
                required_statement_ids=required,
                gate=gate,
                reason=reason,
                ere_status={
                    "passed": "unavailable",
                    "failed": "blocked",
                    "unresolved": "blocked",
                    "unsupported": "unsupported",
                }[gate],
            )
        )
    return assessments
