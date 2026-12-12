"""Explain recorded grounding blockers without exposing provider text or guessing."""

_REASONS = {
    "period": "Specify the observation month or quarter and year; the reference date is not an article's publication date.",
    "range periods": "Specify both the starting period and the target period, including their years.",
    "range boundary": "Say whether the starting month or quarter is included in 'since'.",
    "range ties": "Say whether an equal earlier value counts as highest or lowest, or a strict record is required.",
    "range measure or amount": "A range check needs one unambiguous measure without an additional numerical assertion; state those claims separately.",
    "metric": "Specify the economic measure and its population, geography or adjustment where relevant; the retrieved definitions did not resolve it.",
    "comparison role": "Identify which period or measure is the comparison target and which is the baseline.",
    "change baseline": "Specify the starting period for the claimed change.",
    "quantity": "Specify the claimed numerical amount and its unit.",
    "Amount unit unclear": "Specify the amount's unit, such as percent, percentage points or a count.",
    "would discard source amount": "State the numerical amount as a separate claim so the comparison does not discard it.",
    "operator": "Specify the intended comparison, such as above, below or equal.",
}
_UNSUPPORTED = {
    "continuous": "The verifier cannot check a continuously increasing or decreasing path.",
    "vintage": "The verifier cannot check a first-release or historical-vintage assertion against current data.",
    "causal": "A factual comparison cannot establish the claimed causal explanation.",
    "multiple": "This statement contains multiple assertions that need separate checks.",
    "range calendar": "Range checks require 2 to 120 monthly or quarterly observations in chronological order.",
    "range_calculation_required": "A highest/lowest assertion needs a whole-interval check; an endpoint comparison cannot replace it.",
}


def grounding_feedback(policy):
    """Use only known issue codes and field names, never arbitrary model prose."""
    issues = policy.get("issues", [])
    unsupported = any(i.get("kind") in {"unsupported_scope", "unsupported_calculation"} for i in issues)
    messages = []
    for issue in issues:
        kind, detail = issue.get("kind"), issue.get("detail")
        if isinstance(detail, str):
            if kind in {"unsupported_scope", "unsupported_calculation"}:
                messages.append(_UNSUPPORTED.get(detail,
                    "This statement requires a scope or calculation the verifier does not support."))
            elif kind == "no_schema":
                for reason in detail.split("; "):
                    if reason in _REASONS:
                        messages.append(_REASONS[reason])
                    elif reason in {"p0: source date absent or unresolved", "p1: source date absent or unresolved"}:
                        messages.append(_REASONS["period"])
                    elif reason == "Dates must remain distinct and in source order":
                        messages.append("Make the two observation periods and their comparison roles explicit.")
                    elif reason == "An explicit numeric amount must not be discarded or replaced by an implicit operation":
                        messages.append(_REASONS["would discard source amount"])
        if kind in {"definition", "explicit_id"}:
            messages.append("Clarify the measure's definition and any series identifier; the proposed series does not reliably match the stated qualifiers.")
        elif kind == "retrieval":
            messages.append("The selected measure was absent from the retrieved candidates; the system has no grounded series to verify.")
        elif kind in {"units", "source_unit"}:
            messages.append("Clarify the units; the proposed calculation has an unsupported or ambiguous unit conversion.")
        elif kind == "future":
            messages.append("The requested observations are after the reference date; historical data cannot verify this request yet.")
        elif kind == "calendar":
            messages.append("Specify observation periods that match the selected series' frequency and supported calculation.")
        elif kind == "confidence" and isinstance(detail, list):
            for field in detail:
                if field in {"extract_p0_date", "extract_p1_date", "period_count"}:
                    messages.append(_REASONS["period"])
                elif field in {"metric0", "metric1"}:
                    messages.append(_REASONS["metric"])
                elif field in {"range_bounds", "range_ties"}:
                    messages.append(_REASONS["range boundary" if field == "range_bounds" else "range ties"])
                elif field == "comparison_target":
                    messages.append(_REASONS["comparison role"])
                elif field in {"extract_quantity", "extract_unit_concept"}:
                    messages.append(_REASONS["quantity"])
    if messages:
        return " ".join(dict.fromkeys(messages))
    if unsupported:
        return "This statement requires a scope or calculation the verifier does not support."
    return "The claim could not be safely grounded. Clarify its measure, dates or calculation."
