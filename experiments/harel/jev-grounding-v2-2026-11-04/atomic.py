"""H1 development arm: revise semantic questions, retain v1 literal candidates.

This narrow arm deliberately returns v1's six slots for apples-to-apples diagnosis.
It is not the full catalog/richer-check adapter. No reference answers are inputs.
"""
import importlib.util
from pathlib import Path

V1 = Path(__file__).resolve().parent.parent / "jev-grounding-2026-11-04/jev_adapter.py"
spec = importlib.util.spec_from_file_location("frozen_v1_adapter", V1)
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)

VERSION = "atomic-v3"
PROBABILITY_MIN = 0.70


def choice(instructions, options):
    return {"type": "choice", "instructions": instructions, "criteria": options}


def build_request(text, candidate_context):
    state = v1.build_request(text, candidate_context)["state"]
    prefix = "Read the wording of claim only. Do not judge whether the economic assertion is true. "
    subject_policy = (
        "Match the whole measure including geography, demographic and seasonal qualifiers. "
        "Bare unemployment rate means US overall unemployment. Bare employment is ambiguous. "
        "A price index level and an inflation rate are different measures. "
    )
    q = {
        "scope": choice(prefix + "Which description preserves the complete assertion? Explicit equality or 'did not change' is a simple assertion.", {
            "simple": "One historical endpoint comparison, with or without a specified magnitude of change.",
            "causal": "Asserts a cause, consequence or explanatory link between claims.",
            "continuous": "Asserts something at every intermediate period, continuously or monotonically.",
            "vintage": "Requires an original release, first estimate or historical data vintage.",
            "negation": "Only says something did not rise/fall, without specifying equality or the opposite direction.",
            "other": "A forecast, multiple independent assertions, a single-time level/threshold, or something else outside endpoint comparison.",
        }),
        "series": choice(prefix + subject_policy + "Which series exactly represents the complete subject? Choose none when none fits or the subject is ambiguous.",
                         {**state["series_candidates"], "none": "No unambiguous matching candidate."}),
        "period_scope": choice(prefix + "What time comparison is actually stated? Named months refer to their monthly first-day observations; year-only periods are not months.", {
            "two_months": "Two explicit different monthly observations; both have dates in date_candidates.",
            "other": "Missing or ambiguous dates, other frequencies/aggregations, or a year-over-year calculation.",
        }),
        "period_a": choice(prefix + "Choose the earlier baseline observation among the two explicitly compared periods.", state["date_candidates"] or {"none": "No date candidate."}),
        "period_b": choice(prefix + "Choose the later target observation among the two explicitly compared periods.", state["date_candidates"] or {"none": "No date candidate."}),
        "operator": choice(prefix + "What is the LATER value relative to the EARLIER value? 'Did not change' and 'same value' mean equality. Account for reversed wording.", {
            "higher": "Later value is greater.", "lower": "Later value is smaller.",
            "unchanged": "Values are equal.", "none": "The relationship is not uniquely stated.",
        }),
        "amount": choice(prefix + "Select an EXPLICIT NUMERIC MAGNITUDE OF CHANGE. No change/unchanged without a numeral means none; do not invent zero. Dates and series-definition numbers are not change amounts.",
                         {"none": "No explicit numeric magnitude of change is stated.", **state["quantity_candidates"]}),
        "amount_unit": choice(prefix + "Select the source unit attached to the explicit change magnitude. Ignore the native measurement unit of the series. If no amount is stated choose none.",
                              {"none": "No stated amount unit.", **state["unit_candidates"]}),
        "amount_semantics": choice(prefix + "Which mathematical form does the stated amount have? An explicitly stated percent/percent sign denotes RELATIVE percentage change even when the series counts people or is an index. This asks meaning, not factual plausibility.", {
            "none": "No numeric change amount is stated.",
            "absolute": "An exact change measured in jobs/persons, index points or percentage points.",
            "relative_percent": "A relative percent change (or approximately that relative percent), measured against the baseline.",
            "unsupported": "An inequality amount, approximate absolute/percentage-point amount, or a reversed-in-time relative-percent baseline.",
        }),
    }
    return {"state": state, "questions": q}


def interpret_response(payload, request):
    answers = payload.get("answers", {}) if isinstance(payload, dict) else {}
    diagnostics = {}
    local_guards = []

    def result(status, reason, prediction=None):
        return {"status": status, "prediction": prediction, "reason": reason,
                "decisions": diagnostics, "local_guards": local_guards}

    if not isinstance(answers, dict) or set(answers) != set(request["questions"]):
        return result("invalid_response", "Answer IDs do not match requested questions")
    for name, question in request["questions"].items():
        a = answers[name]
        if not isinstance(a, dict) or a.get("type") != "choice" or not isinstance(a.get("choice"), str) or a["choice"] not in question["criteria"]:
            return result("invalid_response", "Invalid choice answer")
        probabilities = a.get("probabilities", {})
        if not isinstance(probabilities, dict) or set(probabilities) != set(question["criteria"]) or not all(v1._probability(p) for p in probabilities.values()):
            return result("invalid_response", "Invalid choice probabilities")
        if abs(sum(probabilities.values()) - 1) > 0.001:
            return result("invalid_response", "Choice probabilities do not sum to one")
        diagnostics[name] = {"choice": a["choice"], "probability": probabilities[a["choice"]]}
    pick = lambda name: diagnostics[name]["choice"]
    active = ["scope", "series", "period_scope", "period_a", "period_b", "operator", "amount"]
    if pick("scope") != "simple" or pick("series") == "none" or pick("period_scope") != "two_months" or pick("operator") == "none":
        return result("abstained", "Scope, subject, period or direction is not supported")
    amount = pick("amount") != "none"
    if amount:
        active += ["amount_unit", "amount_semantics"]
        if pick("amount_semantics") in {"none", "unsupported"} or pick("amount_unit") == "none":
            return result("abstained", "Unsupported change magnitude semantics or missing unit")
    weak = [key for key in active if diagnostics[key]["probability"] < PROBABILITY_MIN]
    if weak:
        return result("abstained", "Uncertain choices: " + ", ".join(weak))
    state = request["state"]
    try:
        sid, operator = pick("series"), pick("operator")
        a = state["date_candidates"][pick("period_a")]["date"]
        b = state["date_candidates"][pick("period_b")]["date"]
        day_a, day_b = v1.date.fromisoformat(a), v1.date.fromisoformat(b)
        if day_a.day != 1 or day_b.day != 1 or day_a >= day_b:
            return result("code_rejected", "Dates must be distinct chronological monthly observations")
        quantity, unit = None, None
        if amount:
            quantity = state["quantity_candidates"][pick("amount")]["decimal"]
            unit = state["unit_candidates"][pick("amount_unit")]["unit"]
            if not isinstance(quantity, str) or not v1.re.fullmatch(r"-?\d+(?:\.\d+)?", quantity):
                return result("code_rejected", "Quantity is not a supported exact decimal literal")
            number = v1.Decimal(quantity)
            if not number.is_finite() or number <= 0 or operator == "unchanged":
                return result("code_rejected", "Positive change magnitude requires higher/lower")
            # This is a declared local representation policy, not a learned
            # confidence judgment. Relative change is representable for each
            # fixed measure; calculating it still requires a nonzero baseline.
            # Absolute differences must retain a compatible native unit.
            compatible = unit in v1.SERIES_UNITS[sid]
            local_guards.append({
                "guard": "unit_compatibility", "source": "deterministic_local_policy",
                "status": "passed" if compatible else "rejected",
                "series_id": sid, "selected_unit": unit,
                "selected_amount_semantics": pick("amount_semantics"),
                "rule": "fixed_three_series_unit_allowlist",
                "allowed_units": sorted(v1.SERIES_UNITS[sid]),
                "note": "Percent changes are representable for all three fixed measures; percentage points require a percentage-valued series. No observations or baseline values were evaluated.",
            })
            if not compatible:
                return result("abstained", "Local unit compatibility guard rejected the selected series/unit combination")
        prediction = {"series_id": sid, "period_a": a, "period_b": b, "operator": operator,
                      "claimed_quantity": quantity, "claimed_quantity_unit": unit}
        if amount and ((prediction["claimed_quantity_unit"] == "percent") != (pick("amount_semantics") == "relative_percent")):
            return result("code_rejected", "Amount meaning contradicts the selected literal unit")
        return result("grounded", "Atomic choices and deterministic slot checks passed", prediction)
    except (KeyError, TypeError, ValueError):
        return result("code_rejected", "Selected candidate cannot be represented")
