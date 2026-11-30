"""Exact FRED observation dates required by a compositional interpretation."""

import re
from datetime import date


def observation_day(series_id, period, catalog):
    meta = catalog[series_id]
    frequency = meta["frequency_short"]
    if frequency == "M" and re.fullmatch(r"\d{4}-\d{2}", period):
        value = period + "-01"
    elif frequency == "Q" and re.fullmatch(r"\d{4}Q[1-4]", period):
        value = f"{period[:4]}-{int(period[-1]) * 3 - 2:02}-01"
    elif frequency == "A" and re.fullmatch(r"\d{4}", period):
        # Never infer today's fiscal calendar from the first historical observation.
        if int(period) < meta.get("annual_first_year", 1):
            raise ValueError("The annual observation calendar is not reviewed for this year.")
        anchor = meta.get("annual_observation_day", "01-01")
        if "Fiscal" in meta["frequency"] and "annual_observation_day" not in meta:
            raise ValueError("Fiscal-year dates require a reviewed observation calendar.")
        value = period + "-" + anchor
    elif frequency in ("D", "W") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        value = period
    else:
        raise ValueError(f"{series_id} needs a period matching its {meta['frequency']} frequency.")
    return date.fromisoformat(value).isoformat()


def reading_days(series_id, period, transform, catalog):
    day = observation_day(series_id, period, catalog)
    if transform == "level":
        return [day]
    if transform != "yoy" or catalog[series_id]["frequency_short"] != "M":
        raise ValueError("Year-over-year rates require monthly level observations.")
    return [date.fromisoformat(day).replace(year=int(day[:4]) - 1).isoformat(), day]


def range_periods(check, catalog):
    """Inclusive comparison interval, bounded before any observation requests."""
    if len(check.periods) != 2 or check.range_ties not in {"allowed", "strict"}:
        raise ValueError("Range checks need explicit boundaries and tie semantics.")
    frequency = catalog[check.left.series[0]]["frequency_short"]
    if frequency not in {"M", "Q"}:
        raise ValueError("Range checks support monthly or quarterly observations.")
    a, b = [date.fromisoformat(observation_day(check.left.series[0], p, catalog)) for p in check.periods]
    step = 1 if frequency == "M" else 3
    start, end = a.year * 12 + a.month - 1, b.year * 12 + b.month - 1
    if not 0 < end - start <= 119 * step:
        raise ValueError("Range checks require 2 to 120 complete periods.")
    result = []
    for value in range(start, end + 1, step):
        year, month = divmod(value, 12)
        result.append(f"{year:04}-{month + 1:02}" if frequency == "M" else f"{year:04}Q{month // 3 + 1}")
    return result


def required_observations(check, catalog):
    if check.kind in ("value", "cross"):
        if len(check.periods) != 1:
            raise ValueError("A value or cross-series comparison requires one period.")
    elif len(check.periods) != 2:
        raise ValueError("A temporal comparison requires two periods.")
    if (check.kind == "cross") != (check.right is not None):
        raise ValueError("Only cross-series comparisons have a second metric.")
    expected = {
        "compare": {"higher", "lower", "same"}, "cross": {"higher", "lower", "same"},
        "value": {"above", "below", "equal", "about"}, "change": {"more", "less", "about"},
        "range_high": {"higher"}, "range_low": {"lower"},
    }
    if check.operator not in expected[check.kind]:
        raise ValueError("Operator does not match the interpretation.")
    if check.kind in ("value", "change") and check.quantity is None:
        raise ValueError("A quantity is required.")
    is_range = check.kind in {"range_high", "range_low"}
    if is_range and (check.quantity is not None or check.scale != "1" or len(check.left.series) != 1):
        raise ValueError("Range checks compare one unscaled measure without a threshold.")
    if not is_range and check.range_ties is not None:
        raise ValueError("Tie semantics apply only to range checks.")
    periods = range_periods(check, catalog) if is_range else check.periods
    result = set()
    for metric in (check.left, check.right):
        if metric is None:
            continue
        if len(set(metric.series)) != len(metric.series):
            raise ValueError("Duplicate metric alternatives.")
        for sid in metric.series:
            if sid not in catalog:
                raise ValueError("Unknown catalog series.")
            if metric.magnitude and sid not in ("FYFSD", "BOPGSTB"):
                raise ValueError("Signed deficit views are reviewed only for fiscal and trade balances.")
            days = [observation_day(sid, p, catalog) for p in check.periods]
            if check.kind == "change" and days[0] >= days[1]:
                raise ValueError("Changes require chronological, different periods.")
            if check.kind == "compare" and days[0] == days[1]:
                raise ValueError("A temporal comparison needs two different periods.")
            for period in periods:
                result.update((sid, d) for d in reading_days(sid, period, metric.transform, catalog))
    return sorted(result)
