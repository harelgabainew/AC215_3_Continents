"""Fetch and align fresh FRED histories for the existing selection method."""

import asyncio
from datetime import date, timedelta
from typing import NamedTuple

import httpx
import pandas as pd

from .errors import EREDataError
from .features import PERIODS
from .history import (
    ENDPOINT,
    MAX_OBSERVATIONS,
    MAX_RESPONSE_BYTES,
    SnapshotError,
    parse_history_response,
)
from .selection import select_predictors

# Candidate controls added to every fit unless the claim already uses the series.
MONTHLY_CONTROLS = {
    "industrial_production": "INDPRO",
    "policy_rate": "FEDFUNDS",
    "retail_sales": "RSAFS",
    "business_loans": "BUSLOANS",
    "oil_price": "MCOILWTICO",
}
FRED_FREQUENCIES = {"D": 0, "W": 1, "BW": 1, "M": 2, "Q": 3, "SA": 4, "A": 5}
MODEL_FREQUENCIES = {"M": "MS", "Q": "QS", "A": "YS"}
NATIVE_PERIODS = {"M": "M", "Q": "Q", "A": "Y"}
MAX_PREDICTORS = 3


class Variable(NamedTuple):
    series_id: str
    native_frequency: str
    stock_flow: str


def predictor_names(variables):
    """The claim's explanatory variables, in request order."""
    return [name for name in variables if name.startswith("predictor_")]


def resolve_variables(catalog, target, predictors):
    """Name the target, explanatory series (`predictor_1`...) and remaining controls."""
    predictors = list(predictors)
    if not 1 <= len(predictors) <= MAX_PREDICTORS:
        raise EREDataError("too_many_predictors", f"Use one to {MAX_PREDICTORS} explanatory series.")
    if target in predictors or len(set(predictors)) != len(predictors):
        raise EREDataError("same_series", "The target and explanatory series must all differ.")
    claim = {target, *predictors}
    series = {
        "target": target,
        **{f"predictor_{index}": sid for index, sid in enumerate(predictors, 1)},
        **{name: sid for name, sid in MONTHLY_CONTROLS.items() if sid not in claim},
    }
    variables = {}
    for name, sid in series.items():
        record = catalog.get(sid)
        if record is None:
            raise EREDataError("unknown_series", f"{sid} is not in the pinned FRED catalog.")
        kind, frequency = record.get("stock_flow"), record.get("frequency_short")
        if kind not in {"stock", "flow"}:
            raise EREDataError("unclassified_series", f"{sid} has no valid stock/flow label.")
        if frequency not in FRED_FREQUENCIES:
            raise EREDataError("unsupported_frequency", f"{sid} has no supported FRED frequency.")
        if sid not in claim and frequency != "M":
            raise EREDataError("invalid_control_frequency", f"The configured control {sid} is not monthly.")
        variables[name] = Variable(sid, frequency, kind)
    coarsest = max(
        (variables[name].native_frequency for name in ("target", *predictor_names(variables))),
        key=FRED_FREQUENCIES.__getitem__,
    )
    # A semiannual claim can be aggregated to a yearly model; no six-month
    # alignment policy exists for pairs whose coarsest frequency is semiannual.
    if coarsest not in MODEL_FREQUENCIES:
        raise EREDataError(
            "unsupported_model_frequency",
            "The claim requires a model calendar not yet supported with the monthly controls.",
        )
    return variables, MODEL_FREQUENCIES[coarsest]


def complete_window(start: date, end: date | None, vintage: date, frequency: str) -> tuple[date, date]:
    last = min(end or vintage, vintage - timedelta(days=1))
    if (last - start).days > 366 * 150:
        raise EREDataError("window_too_long", "Request at most 150 years of historical observations.")
    if last < start:
        raise EREDataError("insufficient_history", "The window has no completed historical periods.")
    period = PERIODS[frequency][0]
    first_period, last_period = pd.Period(start, freq=period), pd.Period(last, freq=period)
    if first_period.start_time.date() < start:
        first_period += 1
    if last_period.end_time.date() > last:
        last_period -= 1
    if last_period < first_period:
        raise EREDataError("insufficient_history", "The window has no completed historical periods.")
    return first_period.start_time.date(), last_period.end_time.date()


async def _fetch_window(client, variable, *, start, end, vintage, api_key):
    start, end, vintage = start.isoformat(), end.isoformat(), vintage.isoformat()
    params = {
        "series_id": variable.series_id, "observation_start": start, "observation_end": end,
        "realtime_start": vintage, "realtime_end": vintage, "api_key": api_key,
        "file_type": "json", "sort_order": "asc", "offset": 0, "limit": MAX_OBSERVATIONS,
    }
    raw = bytearray()
    async with client.stream("GET", ENDPOINT, params=params) as response:
        if response.status_code != 200:
            raise SnapshotError("provider_failure", "FRED did not return a successful history response.")
        async for chunk in response.aiter_bytes():
            if len(raw) + len(chunk) > MAX_RESPONSE_BYTES:
                raise SnapshotError("response_too_large", "A FRED history exceeded its response limit.")
            raw.extend(chunk)
    return parse_history_response(bytes(raw), start=start, end=end, vintage=vintage, allow_empty=True)


async def _fetch(client, variable, *, start, end, vintage, api_key):
    rows = []
    while start <= end:
        # A daily FRED response might have an observation on each calendar day.
        stop = min(end, start + timedelta(days=MAX_OBSERVATIONS - 1)) if variable.native_frequency == "D" else end
        rows.extend(await _fetch_window(
            client, variable, start=start, end=stop, vintage=vintage, api_key=api_key,
        ))
        start = stop + timedelta(days=1)
    return rows


ACQUISITION_TIMEOUT_SECONDS = 8


async def fetch_histories(
    variables, *, start, end, vintage, api_key, transport=None,
    timeout=ACQUISITION_TIMEOUT_SECONDS,
):
    """Fetch every variable concurrently; ``timeout`` bounds the whole acquisition."""
    async with httpx.AsyncClient(transport=transport, follow_redirects=False, timeout=timeout) as client:
        try:
            async with asyncio.timeout(timeout):
                results = await asyncio.gather(*(
                    _fetch(client, variable, start=start, end=end, vintage=vintage, api_key=api_key)
                    for variable in variables.values()
                ), return_exceptions=True)
        except TimeoutError:
            raise SnapshotError("acquisition_timeout", "Fresh FRED acquisition exceeded its time limit.") from None
    histories = {}
    for name, rows in zip(variables, results, strict=True):
        if isinstance(rows, httpx.TimeoutException):
            raise SnapshotError("acquisition_timeout", "Fresh FRED acquisition exceeded its time limit.") from None
        if isinstance(rows, httpx.HTTPError):
            raise SnapshotError("provider_failure", "FRED history acquisition failed.") from None
        if isinstance(rows, BaseException):
            raise rows
        histories[name] = rows
    return histories


def _aggregate(rows, variable, frequency):
    native = variable.native_frequency
    period = PERIODS[frequency][0]
    dates = pd.DatetimeIndex([row["date"] for row in rows])
    values = pd.Series([row["value"] for row in rows], index=dates, dtype=float)
    if native in NATIVE_PERIODS:
        native_periods = dates.to_period(NATIVE_PERIODS[native])
        if not native_periods.is_unique:
            raise EREDataError("duplicate_period", f"{variable.series_id} has duplicate native periods.")
        if NATIVE_PERIODS[native] == period:
            return values.set_axis(native_periods.to_timestamp())
    if native == "SA":
        native_periods = dates.to_period("Q")
        half_year = (native_periods.quarter - 1) // 2
        if pd.MultiIndex.from_arrays([native_periods.year, half_year]).has_duplicates:
            raise EREDataError("duplicate_period", f"{variable.series_id} has duplicate semiannual periods.")
    groups = values.groupby(dates.to_period(period))
    aggregated = groups.last() if variable.stock_flow == "stock" else groups.sum(min_count=1)
    expected = {("M", "Q"): 3, ("M", "Y"): 12, ("Q", "Y"): 4, ("SA", "Y"): 2}
    count = expected.get((native, period))
    if count is not None:
        aggregated = aggregated.where(groups.count() == count)
    elif variable.stock_flow == "flow":
        aggregated = aggregated.where(groups.count() == groups.size())
    return aggregated.set_axis(aggregated.index.to_timestamp())


def fit_histories(histories, variables, *, frequency):
    if any(not histories[name] for name in variables):
        raise EREDataError("insufficient_history", "At least one series has no observations in the window.")
    aggregated = {
        name: _aggregate(histories[name], variable, frequency).dropna().sort_index()
        for name, variable in variables.items()
    }
    if any(series.empty for series in aggregated.values()):
        raise EREDataError("insufficient_history", "At least one series has no usable periods.")
    first = max(series.index[0] for series in aggregated.values())
    last = min(series.index[-1] for series in aggregated.values())
    if first > last:
        raise EREDataError("insufficient_history", "The series have no common historical periods.")
    # Reindex rather than inner-joining: an interior gap must not compress lags.
    frame = pd.DataFrame(aggregated).reindex(pd.date_range(first, last, freq=frequency))
    return select_predictors(
        frame, target="target", claim_predictors=predictor_names(variables), frequency=frequency,
    )


def _label(series_id, transform):
    return series_id if transform == "level" else f"{series_id} % change"


def equation_text(equation):
    """One readable line, e.g. `INDPRO % change(t) = 0.118 - 0.176 INDPRO % change(t-1) + ...`."""
    parts = [f"{equation['constant']:.3g}"]
    for term in equation["terms"]:
        for lag, value in enumerate(term["coefficients"], 1):
            sign = "-" if value < 0 else "+"
            parts.append(f"{sign} {abs(value):.3g} {_label(term['series_id'], term['transform'])}(t-{lag})")
    target = equation["target"]
    return f"{_label(target['series_id'], target['transform'])}(t) = " + " ".join(parts)


def summarize(report, variables, *, frequency, vintage):
    """Keep what a reader needs: relevance, long-run direction and the final equation.

    The long-run effect of an explanatory series is the sum of its lag
    coefficients divided by (1 - the sum of the target's own lag coefficients).
    It is undefined, and no direction is given, when that denominator is not positive.
    """
    coefficients, lags = report["coefficients"], report["selected_lags"]
    transforms = {row["variable"]: row["transformation"] for row in report["adf"]}
    in_model = {"target", *report["retained_predictors"]}

    def block(name):
        return [coefficients[f"{name}_lag{lag}"] for lag in range(1, lags + 1)]

    persistence = 1 - sum(block("target"))
    explanatory = []
    for name in predictor_names(variables):
        relevant = name in in_model
        effect = sum(block(name)) / persistence if relevant and persistence > 0 else None
        direction = None if not effect else "positive" if effect > 0 else "negative"
        explanatory.append({
            "series_id": variables[name].series_id, "relevant": relevant,
            "direction": direction, "long_run_effect": effect,
        })
    equation = {
        "target": {"series_id": variables["target"].series_id, "transform": transforms["target"]},
        "constant": coefficients["const"],
        "terms": [
            {"series_id": variables[name].series_id, "transform": transforms[name], "coefficients": block(name)}
            for name in report["variables"] if name in in_model
        ],
    }
    equation["text"] = equation_text(equation)
    sample = report["sample"]
    return {
        "explanatory": explanatory,
        "equation": equation,
        "sample": {
            "start": sample["start"], "end": sample["end"],
            "frequency": frequency, "observations": sample["nobs"],
        },
        "data_vintage": vintage.isoformat(),
    }
