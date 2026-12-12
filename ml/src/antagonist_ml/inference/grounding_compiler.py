"""Separate model selections, native contract construction, and eligibility.

Compilation never calls ClaimGrounder.ground or CompositionalGrounder.ground.
It consumes model choices and invokes shared typed constructors/date helpers.
No labels are accepted by any function in this module.
"""

from datetime import date

from antagonist_contracts import ClaimSpec, VerificationMetric
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import (
    observation_day,
    range_periods,
    required_observations,
)
from antagonist_ml.inference.time_resolution import observation_date, resolve_period
from antagonist_ml.periods import ANNUAL_MEAN

from . import jev_questions as v3
from .check_construction import make_check, period, shift
from .confidence import minimum_probability
from .model_extraction import decode_extraction

VERSION = "jev-separated-layers-v3-bounded-ranges"


def decode(payload, request):
    """Retain model-selected fields regardless of probabilities or eligibility."""
    answers, questions = payload.get("answers", {}), request["questions"]
    if set(answers) != set(questions):
        raise ValueError("Answer keys do not match questions")
    decisions = {}
    for name, q in questions.items():
        a = answers[name]
        probs = a.get("probabilities", {})
        if (
            a.get("type") != "choice"
            or a.get("choice") not in q["criteria"]
            or set(probs) != set(q["criteria"])
        ):
            raise ValueError("Invalid Choice shape: " + name)
        if (
            not all(
                isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1
                for v in probs.values()
            )
            or abs(sum(probs.values()) - 1) > 0.001
        ):
            raise ValueError("Invalid probabilities: " + name)
        if probs[a["choice"]] < max(probs.values()):
            raise ValueError("Selected option is not an argmax")
        decisions[name] = {"choice": a["choice"], "probability": probs[a["choice"]]}
    for key, val in v3.CALCULATIONS[decisions["calculation"]["choice"]].items():
        decisions[key] = {
            "choice": val,
            "probability": decisions["calculation"]["probability"],
            "derived_from": "calculation",
        }
    count = {"none": 0, "one": 1, "two": 2}.get(decisions["period_count"]["choice"])
    extraction = decode_extraction(
        answers,
        request["state"]["claim"],
        request["state"]["reference_date"],
        request["state"]["time_zone"],
        active_periods=count if count is not None else 2,
    )
    return {
        "decisions": decisions,
        "extraction": extraction,
        "source_dates": [
            p["period"] for p in extraction["periods"] if p["status"] == "resolved"
        ],
        "quantity": extraction["quantity"],
        "scale": extraction["scale"],
        "unit": extraction["unit"],
        "scope": decisions["scope"]["choice"],
        "metric0": request["state"]["metric_options"][decisions["metric0"]["choice"]][
            "series"
        ],
        "metric1": request["state"]["metric_options"][decisions["metric1"]["choice"]][
            "series"
        ],
    }


def normalize_period(source, meta):
    """Keep unexecutable periods intact; eligibility reports incompatibility later."""
    value = source["period"]
    if source["kind"] == "year_end":
        return (
            value + "Q4"
            if meta["frequency_short"] == "Q"
            else value + "-12"
            if meta["frequency_short"] == "M"
            else value
            if meta["frequency_short"] == "A"
            else value + "-12-31"
        )
    if source["kind"] == "day" and meta["frequency_short"] in ("M", "Q", "A"):
        d = date.fromisoformat(value)
        if meta["frequency_short"] == "M" and d.day == 1:
            # Reuse the production monthly exact-date check before reformatting.
            observation_date(resolve_period(value), meta)
            return value[:7]
        if meta["frequency_short"] == "Q" and d.day == 1 and d.month in (1, 4, 7, 10):
            candidate = f"{d.year}Q{(d.month - 1) // 3 + 1}"
            if observation_day(meta["id"], candidate, CATALOG["series"]) == value:
                return candidate
        if meta["frequency_short"] == "A":
            try:
                if observation_day(meta["id"], value[:4], CATALOG["series"]) == value:
                    return value[:4]
            except ValueError:
                pass
    # Reuse production period parsing for normalized source forms.
    return period(value)


def compile_frame(frame, request):
    d, e, state = frame["decisions"], frame["extraction"], request["state"]

    def pick(k):
        return d[k]["choice"]

    if pick("scope") != "single":
        return {"status": "unsupported_scope", "reason": pick("scope"), "claim": None}
    if pick("form") == "other":
        return {"status": "unsupported_calculation", "reason": "calculation_not_supported", "claim": None}
    if not frame["metric0"] or (pick("form") == "cross" and not frame["metric1"]):
        return {"status": "unresolved_selection", "reason": "metric", "claim": None}
    if e["status"] != "decoded":
        return {
            "status": "unresolved_selection",
            "reason": "; ".join(e["issues"]),
            "claim": None,
        }
    required = ["scope", "calculation", "metric0", "period_count"] + e[
        "used_components"
    ]
    form = pick("form")
    is_range = form in {"range_high", "range_low"}
    if "range_bounds" in d and not is_range:
        return {"status": "unsupported_calculation", "reason": "range_calculation_required", "claim": None}
    if is_range:
        required += ["comparison_target", "range_bounds", "range_ties"]
    if (
        form in ("compare", "cross")
        and pick("aggregation") != "year_over_year_endpoints"
    ):
        required += ["comparison_target", "relation"]
    if form == "cross":
        required += ["metric1"]
    if form in ("value", "change"):
        required += (
            ["amount_comparator"] if e["quantity"] is not None else ["implicit_amount"]
        )
    if form == "change":
        required += ["change_baseline", "change_direction"]
    if pick("aggregation") == "year_over_year_endpoints":
        required += ["change_direction"]
    weak = [k for k in dict.fromkeys(required) if d[k]["probability"] < minimum_probability()]

    def metric(i):
        view = pick(f"view{i}")
        return VerificationMetric(
            series=frame[f"metric{i}"],
            transform="yoy" if "yoy" in view else "level",
            magnitude="magnitude" in view,
        )

    left, right = metric(0), metric(1) if form == "cross" else None
    sid = left.series[0]
    meta = CATALOG["series"][sid]
    stated = [p for p in e["periods"] if p["status"] == "resolved"]
    if not stated:
        return {"status": "unresolved_selection", "reason": "period", "claim": None}
    base = dict(
        claim_text=state["claim"],
        parser_version=VERSION,
        series_id=sid,
        metric=meta["title"],
        unit=meta["units"],
        geography=meta["geography"],
        aggregation=meta["aggregation"],
        unresolved_fields=[],
        resolved_periods=[
            dict(expression=p["source_span"]["text"], start=p["start"], end=p["end"], granularity="month")
            for p in stated if p.get("relative_anchor")
        ],
    )
    if pick("aggregation") == "annual_mean":
        if (
            form != "compare"
            or len(stated) != 2
            or any(p["kind"] != "year" for p in stated)
            or e["quantity"] is not None
            or len(left.series) != 1
            or left.transform != "level"
            or left.magnitude
        ):
            return {
                "status": "unresolved_selection",
                "reason": "annual mean shape",
                "claim": None,
            }
        target = pick("comparison_target")
        if target not in ("p0", "p1"):
            return {
                "status": "unresolved_selection",
                "reason": "comparison role",
                "claim": None,
            }
        ordered = list(reversed(stated)) if target == "p0" else stated
        op = pick("relation")
        if ordered[0]["period"] > ordered[1]["period"]:
            ordered.reverse()
            op = {"higher": "lower", "lower": "higher", "same": "same"}.get(op, op)
        claim = ClaimSpec(
            **base,
            period_a=ordered[0]["period"] + "-01-01",
            period_b=ordered[1]["period"] + "-01-01",
            operator="unchanged" if op == "same" else op,
        )
        claim.aggregation = ANNUAL_MEAN
        return {
            "status": "constructed",
            "claim": claim.model_dump(mode="json"),
            "weak_fields": weak,
            "calendar_notes": [],
        }
    periods = [normalize_period(p, {**meta, "id": sid}) for p in stated]
    if is_range:
        if (pick("period_count") != "two" or len(periods) != 2
                or pick("comparison_target") not in {"p0", "p1"}):
            return {"status": "unresolved_selection", "reason": "range periods", "claim": None}
        if pick("range_bounds") not in {"inclusive", "exclusive"}:
            return {"status": "unresolved_selection", "reason": "range boundary", "claim": None}
        if pick("range_ties") not in {"allowed", "strict"}:
            return {"status": "unresolved_selection", "reason": "range ties", "claim": None}
        if (e["quantity"] is not None or e["scale"] != "1" or len(left.series) != 1
                or left.magnitude):
            return {"status": "unresolved_selection", "reason": "range measure or amount", "claim": None}
        if pick("comparison_target") == "p0":
            periods.reverse()
        check = make_check(form, left, None, periods,
                           "higher" if form == "range_high" else "lower")
        check.range_ties = pick("range_ties")
        # Reuse the existing calendar and 120-period bound before expanding data.
        try:
            interval = range_periods(check, CATALOG["series"])
            if pick("range_bounds") == "exclusive":
                check.periods = [interval[1], interval[-1]]
                range_periods(check, CATALOG["series"])
        except ValueError:
            return {"status": "unsupported_calculation", "reason": "range calendar", "claim": None}
        claim = ClaimSpec(**base, verification_check=check, operator=check.operator,
                          period_a=observation_day(sid, check.periods[0], CATALOG["series"]),
                          period_b=observation_day(sid, check.periods[-1], CATALOG["series"]))
        return {"status": "constructed", "claim": claim.model_dump(mode="json"),
                "weak_fields": weak, "calendar_notes": []}
    if (
        form in ("compare", "cross")
        and pick("aggregation") != "year_over_year_endpoints"
    ):
        if pick("comparison_target") not in ("p0", "p1"):
            return {
                "status": "unresolved_selection",
                "reason": "comparison role",
                "claim": None,
            }
        if form == "compare" and pick("comparison_target") == "p0":
            periods.reverse()
        if form == "cross" and pick("comparison_target") == "p1":
            left, right = right, left
            sid = left.series[0]
            meta = CATALOG["series"][sid]
            base.update(
                series_id=sid,
                metric=meta["title"],
                unit=meta["units"],
                geography=meta["geography"],
                aggregation=meta["aggregation"],
            )
    if pick("aggregation") == "year_over_year_endpoints":
        if len(periods) != 1:
            return {
                "status": "unresolved_selection",
                "reason": "year-earlier operands",
                "claim": None,
            }
        periods = [shift(periods[0], -12), periods[0]]
    if form == "change":
        if pick("change_baseline") == "p1":
            periods.reverse()
        elif pick("change_baseline") == "previous_month" and len(periods) == 1:
            periods = [shift(periods[0], -1), periods[0]]
        elif pick("change_baseline") != "p0":
            return {
                "status": "unresolved_selection",
                "reason": "change baseline",
                "claim": None,
            }
    quantity, scale, unit = e["quantity"], e["scale"], e["unit"]
    if quantity is not None and form in ("compare", "cross"):
        return {
            "status": "unresolved_selection",
            "reason": "would discard source amount",
            "claim": None,
        }
    if form in ("compare", "cross"):
        operator = pick("relation")
        if pick("aggregation") == "year_over_year_endpoints":
            operator = {
                "increase": "higher",
                "decrease": "lower",
                "unchanged": "same",
            }.get(pick("change_direction"), "none")
    else:
        operator = {
            "gt": "more" if form == "change" else "above",
            "lt": "less" if form == "change" else "below",
            "measured": "equal"
            if form == "value" and left.series == ["DFEDTARU"]
            else "about",
        }.get(pick("amount_comparator"), pick("amount_comparator"))
    measure = "absolute"
    if form == "change":
        if unit == "relative_percent":
            measure = (
                "percent_or_pp"
                if meta["units"] == "Percent"
                and "%" in state["claim"]
                and "relative" not in state["claim"].lower()
                else "percent"
            )
        elif unit == "percentage_points":
            measure = "pp"
    if quantity is None and form in ("value", "change"):
        implicit = pick("implicit_amount")
        if form == "value" and implicit in ("zero_below", "zero_above", "binary_one"):
            quantity = "1" if implicit == "binary_one" else "0"
            operator = {
                "zero_below": "below",
                "zero_above": "above",
                "binary_one": "equal",
            }[implicit]
        elif form == "change" and implicit in ("double", "half"):
            quantity = "100" if implicit == "double" else "50"
            measure = "percent"
        else:
            return {
                "status": "unresolved_selection",
                "reason": "quantity",
                "claim": None,
            }
    if operator == "none":
        return {"status": "unresolved_selection", "reason": "operator", "claim": None}
    check = make_check(
        form,
        left,
        right,
        periods,
        operator,
        quantity,
        measure,
        scale,
        -1 if pick("change_direction") == "decrease" else 1,
    )
    # Typed schema construction is independent of calendar/execution eligibility.
    claim = ClaimSpec(
        **base,
        verification_check=check,
        operator=operator,
        claimed_quantity=quantity,
        claimed_quantity_unit=measure if quantity is not None else None,
    )
    calendar_notes = []
    try:
        claim.period_a = observation_day(sid, periods[0], CATALOG["series"])
        claim.period_b = observation_day(sid, periods[-1], CATALOG["series"])
    except (ValueError, IndexError) as error:
        calendar_notes.append(str(error))
    return {
        "status": "constructed",
        "claim": claim.model_dump(mode="json"),
        "weak_fields": weak,
        "calendar_notes": calendar_notes,
    }


def eligibility(compiled, frame, request):
    """Metadata/static policy only. Does not fetch data or issue a truth verdict."""
    if compiled["status"] != "constructed":
        return {
            "eligible": False,
            "issues": [
                {
                    "kind": compiled["status"] if compiled["status"] in {
                        "unsupported_scope", "unsupported_calculation"
                    } else "no_schema",
                    "detail": compiled.get("reason", compiled["status"]),
                }
            ],
        }
    raw = compiled["claim"]
    check = raw.get("verification_check")
    state = request["state"]
    issues = []

    def add(kind, detail):
        issues.append({"kind": kind, "detail": detail})

    if compiled.get("weak_fields"):
        add("confidence", compiled["weak_fields"])
    fit = frame["decisions"].get("definition_fit")
    if fit and (fit["choice"] != "yes" or fit["probability"] < minimum_probability()):
        add("definition", fit)
    selected = set(frame["metric0"]) | (
        set(frame["metric1"]) if check and check["kind"] == "cross" else set()
    )
    ids = set(state["user_explicit_series_ids"])
    if not ids <= selected or any(
        ids & set(m) and len(m) > 1 for m in (frame["metric0"], frame["metric1"])
    ):
        add(
            "explicit_id", "Proposed series substitute or expand an explicit identifier"
        )
    if not selected <= set(state["series_candidates"]):
        add("retrieval", "Selected series absent from retrieval context")
    if (
        check
        and check["kind"] == "change"
        and check["measure"] in ("pp", "percent_or_pp")
    ):
        if any(
            CATALOG["series"][sid]["units"] != "Percent"
            for sid in check["left"]["series"]
        ):
            add("units", "Percentage points require a percentage-valued series")
    if check and check["kind"] == "cross":
        left, right = check["left"], check["right"]
        if left["transform"] != right["transform"]:
            add("units", "Cross-series transforms differ")
        elif left["transform"] == "level":
            for a in left["series"]:
                for b in right["series"]:
                    x, y = CATALOG["series"][a]["units"], CATALOG["series"][b]["units"]
                    if x != y and not (
                        {x.lower(), y.lower()}
                        <= {"millions of dollars", "billions of dollars"}
                        or {a, b} == {"JTSJOL", "UNEMPLOY"}
                    ):
                        add("units", "Unreviewed cross-series conversion")
    try:
        days = (
            required_observations(VerificationCheck_proxy(check), CATALOG["series"])
            if check
            else [(raw["series_id"], raw["period_b"])]
        )
        if any(day > state["reference_date"] for _, day in days):
            add("future", "Historical observations requested after reference date")
        if (
            not check
            and raw["aggregation"] == ANNUAL_MEAN
            and raw["period_b"][:4] + "-12-31" > state["reference_date"]
        ):
            add("future", "Annual mean year incomplete")
    except (ValueError, TypeError, KeyError) as error:
        add("calendar", str(error))
    # The following source-unit checks are adapter policy, explicitly distinct
    # from production contract validation; basis-point conversion is not defined.
    unit = frame["unit"]
    native = CATALOG["series"][raw["series_id"]]["units"].lower()
    transformed = bool(check and check["left"]["transform"] == "yoy")
    if unit in ("basis_points", "unclear", "other"):
        add("source_unit", "Unsupported or ambiguous source unit: " + unit)
    if unit == "currency" and not any(
        w in native for w in ("dollar", "yen", "euro", "pound", "currency")
    ):
        add("source_unit", "Currency/native unit mismatch")
    if unit == "count" and not any(
        w in native
        for w in (
            "person",
            "people",
            "employee",
            "number",
            "unit",
            "job",
            "claim",
            "vehicle",
            "house",
        )
    ):
        add("source_unit", "Count/native unit mismatch")
    if unit == "index_points" and "index" not in native:
        add("source_unit", "Index-point/native unit mismatch")
    if unit == "percentage_points" and native != "percent" and not transformed:
        add("source_unit", "Percentage points require a percentage-valued metric")
    if (
        unit == "relative_percent"
        and check
        and check["kind"] == "value"
        and "percent" not in native
        and not transformed
    ):
        add("source_unit", "Percent/native level mismatch")
    if unit == "physical":
        span = (frame["extraction"].get("unit_span") or {}).get("text", "").lower()
        if not any(
            w in native and w in span
            for w in ("hour", "barrel", "gallon", "ton", "mile", "watt")
        ):
            add("source_unit", "Unreviewed physical unit")
    return {"eligible": not issues, "issues": issues}


def VerificationCheck_proxy(check):
    from antagonist_contracts import VerificationCheck

    return VerificationCheck.model_validate(check)
