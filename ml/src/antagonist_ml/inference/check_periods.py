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
    }
    if check.operator not in expected[check.kind]:
        raise ValueError("Operator does not match the interpretation.")
    if check.kind in ("value", "change") and check.quantity is None:
        raise ValueError("A quantity is required.")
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
            for period in check.periods:
                result.update((sid, d) for d in reading_days(sid, period, metric.transform, catalog))
    return sorted(result)
