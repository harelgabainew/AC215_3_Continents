"""Multi-predictor integration adapted from Martin's 8787e1dd; legacy paths retained."""
import hashlib
import json
from typing import NamedTuple

import numpy as np
import pandas as pd

from .errors import EREDataError
from .live import (
    FRED_FREQUENCIES,
    MODEL_FREQUENCIES,
    MONTHLY_CONTROLS,
    Variable,
    _aggregate,
)
from .selection import select_predictors

MAX_PREDICTORS = 3


class ModelVariable(NamedTuple):
    series_id: str
    native_frequency: str
    stock_flow: str
    aggregation: str
    units: str
    seasonal_adjustment: str


def aggregation_policy(record):
    # Indexes, rates and annualized amounts retain their scale across periods.
    units = record.get("units", "").lower()
    seasonal = record.get("seasonal_adjustment", "").lower()
    if any(token in units for token in ("index", "percent", "ratio")) or "annual rate" in seasonal:
        return "mean"
    return "last" if record["stock_flow"] == "stock" else "sum"


def aggregate_model(rows, variable, frequency):
    policy = getattr(variable, "aggregation", "last" if variable.stock_flow == "stock" else "sum")
    native = Variable(variable.series_id, variable.native_frequency, "stock" if policy == "last" else "flow")
    values = _aggregate(rows, native, frequency)
    if policy == "mean" and {"M": "MS", "Q": "QS", "A": "YS"}.get(variable.native_frequency) != frequency:
        dates = pd.DatetimeIndex([row["date"] for row in rows])
        raw = pd.Series([row["value"] for row in rows], index=dates, dtype=float)
        count = raw.groupby(dates.to_period({"MS":"M", "QS":"Q", "YS":"Y"}[frequency])).count()
        values = values / count.set_axis(count.index.to_timestamp())
    return values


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
        if frequency not in {"M", "Q", "A"}:
            raise EREDataError("unsupported_model_frequency", "This model requires monthly, quarterly or annual native observations.")
        variables[name] = ModelVariable(sid, frequency, kind, aggregation_policy(record),
            record.get("units", ""), record.get("seasonal_adjustment", ""))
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


def fit_histories(histories, variables, *, frequency):
    if any(not histories[name] for name in variables):
        raise EREDataError("insufficient_history", "At least one series has no observations in the window.")
    aggregated = {
        name: aggregate_model(histories[name], variable, frequency).dropna().sort_index()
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
    report = select_predictors(
        frame, target="target", claim_predictors=predictor_names(variables), frequency=frequency,
    )
    report["aggregation_policy"] = "metadata-period-aggregation-1"
    report["series"] = {name: value._asdict() for name, value in variables.items()}
    return report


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
    It is withheld for unstable AR dynamics or a denominator at/below 1e-6.
    This is a signed model quantity on transformed inputs, not causality or correlation.
    """
    report = dict(report)
    report["series"] = {name: value._asdict() for name, value in variables.items()}
    coefficients, lags = report["coefficients"], report["selected_lags"]
    transforms = {row["variable"]: row["transformation"] for row in report["adf"]}
    in_model = {"target", *report["retained_predictors"]}

    def block(name):
        return [coefficients[f"{name}_lag{lag}"] for lag in range(1, lags + 1)]

    own = block("target")
    persistence = 1 - sum(own)
    # Eigenvalues of the AR companion matrix must lie strictly inside the unit circle.
    companion = np.zeros((lags, lags))
    companion[0] = own
    if lags > 1:
        companion[1:, :-1] = np.eye(lags - 1)
    radius = float(np.max(np.abs(np.linalg.eigvals(companion))))
    stable = bool(np.isfinite(radius) and radius < 1 - 1e-8)
    defined = stable and persistence > 1e-6
    explanatory = []
    for name in predictor_names(variables):
        relevant = name in in_model
        effect = sum(block(name)) / persistence if relevant and defined else None
        direction = None if not effect else "positive" if effect > 0 else "negative"
        explanatory.append({
            "series_id": variables[name].series_id, "relevant": relevant,
            "direction": direction, "long_run_effect": effect,
            "direction_reason": ("not_retained" if not relevant else
                "unstable_dynamics" if not stable else "near_zero_denominator" if not defined else
                "zero_effect" if effect == 0 else "estimated"),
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
        "schema_version": "ere-model-fit-1",
        "method_version": report["method_version"],
        "evaluation_mode": "in_sample",
        "causal_status": "not_established",
        "uncertainty_status": "not_evaluated",
        "diagnostics": {
            "selected_lags": lags, "bic": report["bic"], "residual_df": report["residual_df"],
            "ar_spectral_radius": radius, "ar_stable": stable, "effect_denominator": persistence,
            "report_json": json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False),
            "report_sha256": hashlib.sha256(json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
        },
        "explanatory": explanatory,
        "variables": [{"variable": name, "series_id": value.series_id,
            "transform": transforms[name], "native_frequency": value.native_frequency,
            "units": getattr(value, "units", ""),
            "seasonal_adjustment": getattr(value, "seasonal_adjustment", ""),
            "aggregation": "native" if {"M":"MS", "Q":"QS", "A":"YS"}.get(value.native_frequency) == frequency
                else getattr(value, "aggregation", "sum" if value.stock_flow == "flow" else "last")}
            for name,value in variables.items()],
        "equation": equation,
        "sample": {
            "start": sample["start"], "end": sample["end"],
            "frequency": frequency, "observations": sample["nobs"],
        },
        "data_vintage": vintage.isoformat(),
    }
