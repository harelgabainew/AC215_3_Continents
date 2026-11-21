"""Experiment-only exact arithmetic audit; never imports production verifiers.

The original compare/value/cross auditor is test code. This extension audits
level-to-level changes independently from decimal observation strings. It does
not establish that the selected metric/period is the intended interpretation.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction
import re

from tests.argument_arithmetic import audit as legacy_audit


class UnsupportedAudit(ValueError):
    """The check is outside this auditor's explicit coverage, not a pass."""


def _rounded(value):
    with localcontext() as context:
        context.prec = 60
        return str((Decimal(value.numerator) / Decimal(value.denominator)).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP))


def _day(period, metadata):
    frequency = metadata["frequency_short"]
    if frequency == "M" and re.fullmatch(r"\d{4}-\d{2}", period):
        day = period + "-01"
    elif frequency == "Q" and re.fullmatch(r"\d{4}Q[1-4]", period):
        day = f"{period[:4]}-{3 * int(period[-1]) - 2:02}-01"
    elif frequency == "A" and re.fullmatch(r"\d{4}", period):
        day = period + "-" + metadata.get("annual_observation_day", "01-01")
    elif frequency in ("D", "W") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        day = period
    else:
        raise UnsupportedAudit("Unsupported change period/frequency")
    date.fromisoformat(day)
    return day


def _predicate(size, operator, quantity):
    if size <= 0:
        return False  # Direction is part of an asserted increase/decrease.
    target = Fraction(quantity)
    if operator == "about":
        # Decimal wording determines a half-open rounding interval.
        half = Fraction(Decimal(5).scaleb(Decimal(quantity).as_tuple().exponent - 1))
        return target - half <= size < target + half
    if operator in ("more", "above"):
        return size > target
    if operator in ("less", "below"):
        return size < target
    if operator == "equal":
        return size == target
    raise UnsupportedAudit("Unsupported change predicate")


def audit(claim, evidence, catalog):
    """Return independent verdict/readings, or explicitly reject unsupported checks.

    Missing or duplicate evidence, incompatible pp units, and nonpositive percent
    baselines produce INSUFFICIENT_EVIDENCE; unsupported transforms raise
    UnsupportedAudit so callers count them as unscored instead of successful.
    """
    check = claim.get("verification_check") or {}
    if check.get("kind") in ("compare", "cross", "value"):
        return legacy_audit(claim, evidence, catalog)
    if check.get("kind") != "change":
        raise UnsupportedAudit("No independent auditor for this operation")
    metric = check.get("left") or {}
    if metric.get("transform") != "level" or metric.get("daily") or check.get("right"):
        raise UnsupportedAudit("Change auditing covers exact level observations only")
    if len(check.get("periods", [])) != 2 or not metric.get("series"):
        raise UnsupportedAudit("Change requires two periods and at least one series")
    if check.get("measure") not in ("percent", "absolute", "pp", "percent_or_pp"):
        raise UnsupportedAudit("Unsupported change measure")
    if check.get("operator") not in ("more", "less", "above", "below", "equal", "about"):
        raise UnsupportedAudit("Unsupported change predicate")
    if check.get("direction") not in (-1, 1) or isinstance(check.get("direction"), bool):
        raise UnsupportedAudit("Invalid change direction")
    if Fraction(check.get("quantity", "0")) <= 0 or Fraction(check.get("scale", "0")) <= 0:
        raise UnsupportedAudit("Positive quantity and scale required")
    readings = []

    def insufficient(reason):
        return {"verdict": "INSUFFICIENT_EVIDENCE", "reason": reason,
                "readings": readings, "displayed_result": None}

    by_key = {(o["series_id"], o["date"]): o["value"] for o in evidence}
    if len(by_key) != len(evidence):
        return insufficient("duplicate_observations")
    required = {(sid, _day(period, catalog[sid])) for sid in metric["series"]
                for period in check["periods"]}
    if set(by_key) != required or any(by_key[key] is None for key in required):
        return insufficient("missing_or_extra_observations")
    for sid in metric["series"]:
        days = [_day(period, catalog[sid]) for period in check["periods"]]
        a, b = (Fraction(by_key[(sid, day)]) for day in days)
        if metric.get("magnitude"):
            a, b = -a, -b
        measures = ("percent", "pp") if check["measure"] == "percent_or_pp" else (check["measure"],)
        for measure in measures:
            if measure == "percent":
                if a <= 0:
                    return insufficient("nonpositive_baseline")
                change = (b / a - 1) * 100
            elif measure == "pp":
                if catalog[sid]["units"] != "Percent":
                    return insufficient("unit_mismatch")
                change = b - a
            else:
                units = catalog[sid]["units"].lower()
                multiplier = 10**9 if "billions" in units else 10**6 if "millions" in units else 1000 if "thousands" in units else 1
                change = (b - a) * multiplier / Fraction(check["scale"])
            size = change * check["direction"]
            readings.append({"left_series": sid, "right_series": None,
                             "measure": measure, "a": str(a), "b": str(b),
                             "result_exact": str(change), "result_rounded": _rounded(change),
                             "directed_size_exact": str(size),
                             "holds": _predicate(size, check["operator"], check["quantity"]),
                             "observations": [{"series_id": sid, "date": day,
                                               "value": by_key[(sid, day)]} for day in days]})
    if len({reading["holds"] for reading in readings}) != 1:
        return insufficient("ambiguous_readings")
    return {"verdict": "SUPPORTED" if readings[0]["holds"] else "REFUTED",
            "readings": readings, "displayed_result": readings[0]["result_rounded"]}
