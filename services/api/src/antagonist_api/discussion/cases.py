"""Deterministic case membership and counts with explicit populations."""

import re

from antagonist_contracts.cases import CaseCoverage, CaseMembership, CoverageMetric


def source_stance_uncertain(classification):
    """Sentence-level uncertainty does not override a separate source decision.

    Unknown stance diagnostics remain conservative. The two excluded forms are
    the classifier's recorded per-proposition fields, not source stance fields.
    """
    for issue in classification.uncertainties:
        field = issue.partition(": ")[0].strip().lower()
        if "stance" in field and not re.fullmatch(
            r"attributes:stance_[1-9]\d*|[a-z][a-z0-9_-]*:c[1-9]\d*:stance", field
        ):
            return True
    return False


def mention_stance_uncertain(classification, mention, number):
    fields = {issue.partition(": ")[0].strip().lower() for issue in classification.uncertainties}
    return mention.stance == "unclear" or bool(fields & {
        f"attributes:stance_{number}", f"{mention.id}:stance".lower(),
    })


def membership(source, main_id):
    c = source.classification
    stance = c.stance if c.status != "unavailable" else "unavailable"
    uncertain = source_stance_uncertain(c)
    if uncertain:
        stance = "unclear"
    points = {side: [m.id for number, m in enumerate(source.mentions, 1) if m.attribution == "self"
        and m.endorsement == "asserted" and m.stance == label
        and not mention_stance_uncertain(c, m, number)]
        for side, label in (("support", "supports"), ("oppose", "refutes"))}
    sides = []
    reason = "Shared context; no unambiguous side assignment."
    if c.relevance != "irrelevant" and not uncertain:
        if stance in {"supports", "refutes"}:
            sides = ["support" if stance == "supports" else "oppose"]
            reason = "Expressed stance, independent of factual status and tone."
        elif stance == "mixed":
            sides = [s for s in points if points[s]]
            reason = "Only explicitly attributed mixed-source points are assigned."
    return CaseMembership(source_id=source.source.id, is_main_post=source.source.id == main_id,
        stance=stance, sides=sides, reason=reason,
        support_mention_ids=points["support"], oppose_mention_ids=points["oppose"])


def build_coverage(record, *, main_id=None, target_origin="user_topic"):
    members = [membership(s, main_id) for s in record.sources]
    metrics = []
    def add(name, unit, population, selected):
        population, selected = sorted(set(population)), sorted(set(selected))
        metrics.append(CoverageMetric(id=name, unit=unit, population_ids=population,
            member_ids=selected, numerator=len(selected), denominator=len(population)))
    comments = [s.source.id for s in record.sources if s.source.id != main_id]
    for stance in ("supports", "refutes", "mixed", "neutral", "unclear", "unavailable"):
        add("stance." + stance, "comments", comments,
            [m.source_id for m in members if m.source_id in comments and m.stance == stance])
    for group in ("discussion", "support", "oppose", "main_post", "shared"):
        selected = [m.source_id for m in members if
            (group == "discussion") or (group in m.sides) or
            (group == "main_post" and m.is_main_post) or (group == "shared" and not m.sides)]
        sources = [s for s in record.sources if s.source.id in selected]
        add(group + ".sources", "sources", [s.source.id for s in record.sources], selected)
        group_comments = [sid for sid in selected if sid in comments]
        for label, value in (("flagged", True), ("not_flagged", False), ("unknown", None)):
            add(group + ".tone." + label, "comments", group_comments,
                [s.source.id for s in sources if s.source.id in group_comments and
                    (None if s.classification.status == "unavailable" or any("inflammatory" in u.lower()
                     for u in s.classification.uncertainties) else s.classification.inflammatory_present) is value])
        for kind in ("argument", "factual_assertion", "opinion", "question", "reaction"):
            add(group + ".content." + kind, "comments", group_comments,
                [s.source.id for s in sources if s.source.id in group_comments and
                    s.classification.status != "unavailable" and kind in s.classification.content_types])
        checks, links = {}, {}
        for source in sources:
            analysis = source.analysis
            if not analysis:
                continue
            bound = {m.statement_id for m in source.mentions if m.binding_status == "bound"}
            assigned = None
            member = next(m for m in members if m.source_id == source.source.id)
            if group in {"support", "oppose"} and member.stance == "mixed":
                points = getattr(member, group + "_mention_ids")
                assigned = {m.statement_id for m in source.mentions if m.id in points and m.binding_status == "bound"}
            facts = {f.claim.claim_id: f for f in analysis.claim_results}
            for execution in analysis.executions:
                if execution.status == "skipped":
                    continue
                sid = execution.statement_id
                if assigned is not None and sid not in assigned:
                    continue
                checks[source.source.id + ":" + sid] = ("withheld" if sid not in bound else
                    facts[sid].verdict if sid in facts else "unexecuted")
            for link in analysis.relationships:
                if assigned is not None and not set(link.required_statement_ids) <= assigned:
                    continue
                links[source.source.id + ":" + link.link_id] = (
                    link.gate if set(link.required_statement_ids) <= bound else "withheld",
                    bool(set(link.required_statement_ids) <= bound and link.ere_status == "completed"
                         and (link.ere_model or link.ere_live or link.ere_response)))
        for status in ("SUPPORTED", "REFUTED", "INSUFFICIENT_EVIDENCE", "unexecuted", "withheld"):
            add(group + ".checks." + status, "checks", checks, [k for k, v in checks.items() if v == status])
        for gate in ("passed", "failed", "unresolved", "unsupported", "withheld"):
            add(group + ".gates." + gate, "relationships", links, [k for k, v in links.items() if v[0] == gate])
        add(group + ".statistical_context", "relationships", links, [k for k, v in links.items() if v[1]])
    return CaseCoverage(evidence_revision=record.evidence_revision, main_source_id=main_id,
        target_origin=target_origin, memberships=members, metrics=metrics)
