"""Exact arithmetic for explicitly grounded thresholds, changes and multiple readings."""

from datetime import date
from decimal import Decimal
from fractions import Fraction
from itertools import product

from antagonist_contracts import Calculation, ClaimResult, Reason
from antagonist_ml.inference.check_periods import (
    range_periods,
    reading_days,
    required_observations,
)

from ..catalog import CATALOG, valid_value
from .quantitative_verifier import abstain, decimal_text


def check_problem(claim):
    check = claim.verification_check
    try:
        required_observations(check, CATALOG["series"])
        if Fraction(check.scale) <= 0 or (check.kind == "change" and Fraction(check.quantity) <= 0):
            raise ValueError("Change quantities and unit scales must be positive.")
        if check.quantity is not None and Decimal(check.quantity).as_tuple().exponent < -6:
            raise ValueError("Quantities allow at most six decimal places.")
        if claim.series_id != check.left.series[0]:
            raise ValueError("The displayed metric differs from the grounded interpretation.")
        meta = CATALOG["series"][claim.series_id]
        if (claim.unit, claim.geography) != (meta["units"], meta["geography"]):
            raise ValueError("Displayed units or population differ from the metric.")
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        return Reason(code="UNSUPPORTED_INTERPRETATION", message="Use valid catalog metrics, operations, quantities and matching observation periods.")
    return None


def unit_scale(meta):
    units = meta["units"].lower()
    return Fraction(10**9 if "billions" in units else 10**6 if "millions" in units else 1000 if "thousands" in units else 1)


def predicate(value, operator, quantity):
    q = Fraction(quantity)
    if operator == "about":
        half = Fraction(Decimal(5).scaleb(Decimal(quantity).as_tuple().exponent - 1))
        return q - half <= value < q + half
    return {"above": value > q, "below": value < q, "equal": value == q,
            "more": value > q, "less": 0 < value < q}[operator]


def quantity_units(check, meta):
    if check.measure in ("percent", "pp") or check.left.transform == "yoy":
        return "percentage points" if check.measure == "pp" else "percent"
    units = meta["units"]
    base = "U.S. dollars" if units in ("Millions of Dollars", "Billions of Dollars", "Millions of U.S. Dollars") else "persons" if units == "Thousands of Persons" else units
    prefix = {"1": "", "1000": "thousands of ", "1000000": "millions of ", "1000000000": "billions of ", "1000000000000": "trillions of "}.get(check.scale)
    return prefix + base if prefix is not None else "units stated in the claim"


def verify_check(claim, evidence):
    check, catalog = claim.verification_check, CATALOG["series"]
    required = required_observations(check, catalog)
    by_key = {(o.series_id, o.date): o for o in evidence}
    def stop(code, message):
        return abstain(claim, Reason(code=code, message=message), evidence)
    # A derived year-over-year rate is already in percent, regardless of the
    # count/currency scale of the underlying observations.
    if check.left.transform == "yoy" and check.kind in {"value", "change"}:
        if Fraction(check.scale) != 1 or (check.kind == "change" and check.measure == "absolute"):
            return stop("UNIT_MISMATCH", "Derived rates require an unscaled percentage value or an explicit percent/percentage-point change.")
    if len(by_key) != len(evidence) or len({o.observation_id for o in evidence}) != len(evidence):
        return stop("INVALID_EVIDENCE", "Evidence series/date pairs and identifiers must be unique.")
    if set(by_key) != set(required):
        return stop("MISSING_OBSERVATIONS", "Every exact observation is required; nearby dates are never substituted.")
    for o in evidence:
        meta = catalog[o.series_id]
        if (o.units, o.frequency, o.seasonal_adjustment, o.geography) != (meta["units"], meta["frequency"], meta["seasonal_adjustment"], meta["geography"]):
            return stop("SEMANTIC_MISMATCH", "Observation metadata differs from the grounded metric.")
        try:
            if date.fromisoformat(o.realtime_start) > date.fromisoformat(o.realtime_end):
                raise ValueError()
        except (ValueError, TypeError):
            return stop("INVALID_PROVENANCE", "Valid FRED realtime intervals are required.")
        if o.value is not None and not valid_value(Decimal(o.value), meta):
            return stop("INVALID_EVIDENCE", "Observation is not a valid finite value for this metric.")
    if len({(o.acquired_at, o.realtime_start, o.realtime_end) for o in evidence}) != 1:
        return stop("INCONSISTENT_RETRIEVAL", "All observations must share one retrieval and provider realtime interval.")
    if any(o.value is None for o in evidence):
        return stop("MISSING_OBSERVATIONS", "FRED reports a missing value for a required observation.")

    def read(sid, period, metric):
        days = reading_days(sid, period, metric.transform, catalog)
        values = [Fraction(by_key[sid, day].value) for day in days]
        if metric.transform == "yoy":
            if values[0] <= 0:
                raise ValueError("Year-over-year rates need a positive baseline.")
            value = 100 * (values[1] / values[0] - 1)
        else:
            value = values[0]
        return -value if metric.magnitude else value

    outcomes, explanations, displayed_values = [], [], []
    for left, right in product(check.left.series, check.right.series if check.right else [None]):
        if (check.right and len(check.left.series) > 1 and len(check.right.series) > 1
                and catalog[left]["seasonal_adjustment"] != catalog[right]["seasonal_adjustment"]):
            continue
        try:
            if check.kind in {"range_high", "range_low"}:
                periods = range_periods(check, catalog)
                values = [read(left, p, check.left) for p in periods]
                extreme = (max if check.kind == "range_high" else min)(values[:-1])
                target = values[-1]
                holds = target >= extreme if check.kind == "range_high" else target <= extreme
                if check.range_ties == "strict":
                    holds = holds and target != extreme
                competing = [p for p, v in zip(periods[:-1], values[:-1]) if v == extreme]
                outcomes.append(holds)
                explanations.append(
                    f"{left} {check.left.transform}: checked all {len(periods)} periods "
                    f"from {periods[0]} through {periods[-1]} inclusive; target {decimal_text(target)}; "
                    f"prior {'maximum' if check.kind == 'range_high' else 'minimum'} {decimal_text(extreme)} "
                    f"at {', '.join(competing)}; ties {check.range_ties}"
                )
                displayed_values.append((target, "percent" if check.left.transform == "yoy" else catalog[left]["units"]))
                continue
            if check.kind == "value":
                value = read(left, check.periods[0], check.left)
                if check.measure == "absolute" and check.left.transform == "level":
                    value *= unit_scale(catalog[left]) / Fraction(check.scale)
                holds = predicate(value, check.operator, check.quantity)
                outcomes.append(holds)
                explanations.append(f"{left} {check.periods[0]}: {decimal_text(value)} {check.operator} {check.quantity}")
                displayed_values.append((value, quantity_units(check, catalog[left])))
                continue
            if check.kind == "cross":
                difference_units = catalog[left]["difference_unit"]
                b, a = read(left, check.periods[0], check.left), read(right, check.periods[0], check.right)
                if check.left.transform != check.right.transform:
                    return stop("UNIT_MISMATCH", "Cross-series readings require compatible transformations.")
                if check.left.transform == "level" and catalog[left]["units"] != catalog[right]["units"]:
                    units = [catalog[s]["units"].lower() for s in (left, right)]
                    if all(u in ("millions of dollars", "billions of dollars") for u in units):
                        b *= unit_scale(catalog[left])
                        a *= unit_scale(catalog[right])
                        difference_units = "U.S. dollars"
                    elif {left, right} != {"JTSJOL", "UNEMPLOY"}:
                        return stop("UNIT_MISMATCH", "Cross-series unit conversion is not reviewed for these metrics.")
            else:
                difference_units = catalog[left]["difference_unit"]
                a, b = [read(left, p, check.left) for p in check.periods]
            if check.kind in ("compare", "cross"):
                holds = {"higher": b > a, "lower": b < a, "same": b == a}[check.operator]
                outcomes.append(holds)
                explanations.append(f"{left}{' versus ' + right if right else ''} {', '.join(check.periods)}: {decimal_text(b)} {check.operator} {decimal_text(a)}")
                displayed_values.append((b - a, "percentage points" if check.left.transform == "yoy" else difference_units))
                continue
            measures = ("percent", "pp") if check.measure == "percent_or_pp" else (check.measure,)
            for measure in measures:
                if measure == "percent":
                    if a <= 0:
                        return stop("ZERO_BASELINE" if a == 0 else "NEGATIVE_BASELINE_UNSUPPORTED", "Relative percent change requires a positive baseline.")
                    change = 100 * (b - a) / a
                elif measure == "pp":
                    if catalog[left]["units"] != "Percent" and check.left.transform != "yoy":
                        return stop("UNIT_MISMATCH", "Percentage points require a percentage-valued metric.")
                    change = b - a
                else:
                    change = (b - a) * unit_scale(catalog[left]) / Fraction(check.scale)
                size = check.direction * change
                holds = size > 0 and predicate(size, check.operator, check.quantity)
                outcomes.append(holds)
                explanations.append(f"{left} {', '.join(check.periods)}: directed change {decimal_text(size)} {check.operator} {check.quantity} ({measure}); observations {decimal_text(a)} to {decimal_text(b)}")
                displayed_values.append((change, "percent change" if measure == "percent" else "percentage points" if measure == "pp" else quantity_units(check, catalog[left])))
        except ValueError:
            return stop("NEGATIVE_BASELINE_UNSUPPORTED", "Year-over-year rates require a positive baseline.")
    # These strings describe predicates being tested, not assertions that they hold.
    explanations = [f"{description} — {'holds' if holds else 'does not hold'}"
                    for description, holds in zip(explanations, outcomes)]
    if not outcomes or len(set(outcomes)) != 1:
        return stop("AMBIGUOUS_READING", "Reviewed interpretations do not agree: " + "; ".join(explanations))
    explanation = "All reviewed readings agree: the claim is " + ("supported. " if outcomes[0] else "refuted. ") + "; ".join(explanations)
    ordered = [by_key[key] for key in required]
    value, units = displayed_values[0]
    return ClaimResult(claim=claim, eligibility="in_scope", verdict="SUPPORTED" if outcomes[0] else "REFUTED",
                       observations=ordered, explanation=explanation,
                       calculation=Calculation(operation="; ".join(explanations), expression="; ".join(explanations),
                                               result=decimal_text(value), unit=units,
                                               evidence_ids=[o.observation_id for o in ordered],
                                               interpretation=explanation + " The numeric result displays the first reading; all readings above determine the verdict."))
