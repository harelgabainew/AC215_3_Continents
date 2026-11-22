"""Calendar-safe feature preparation for the offline and on-demand diagnostics.

This module deliberately performs no acquisition, interpolation or calendar
aggregation. The ADF transform policy reproduces Martin's exploratory method;
it is not a universal semantic definition of inflation or other metrics.
"""

import re

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller

from .errors import EREDataError

PERIODS = {"MS": ("M", "monthly"), "QS": ("Q", "quarterly"), "YS": ("Y", "annual")}


def _positive_integer(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise EREDataError("invalid_input", f"{name} must be a positive integer.")


def validate_monthly_frame(frame, *, min_observations=60):
    return validate_period_frame(frame, min_observations=min_observations)


def validate_period_frame(frame, *, min_observations=60, frequency="MS"):
    """Return an independent numeric frame on a complete period-start calendar.

    A missing row and a missing value are both rejected before any lag creation.
    Sorting, filling gaps and silently discarding interior months are forbidden.
    """
    _positive_integer(min_observations, "min_observations")
    if frequency not in PERIODS:
        raise EREDataError("unsupported_frequency", "Unsupported model calendar.")
    period, label = PERIODS[frequency]
    if not isinstance(frame, pd.DataFrame) or not len(frame.columns):
        raise EREDataError("invalid_input", "Provide a nonempty dataframe of series.")
    if not frame.columns.is_unique or any(
        not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", name)
        for name in frame.columns
    ):
        raise EREDataError("invalid_input", "Series names must be unique lowercase identifiers.")
    index = frame.index
    if (
        not isinstance(index, pd.DatetimeIndex)
        or index.tz is not None
        or index.hasnans
        or not index.is_unique
        or not index.is_monotonic_increasing
        or not index.equals(index.to_period(period).to_timestamp())
    ):
        raise EREDataError("invalid_calendar", f"Use ordered, unique, timezone-free {label} period starts.")
    if len(frame) < min_observations:
        raise EREDataError("insufficient_history", f"Too few {label} observations for this profile.")
    expected = pd.date_range(index[0], index[-1], freq=frequency)
    if not index.equals(expected):
        code = "missing_month" if frequency == "MS" else "missing_period"
        raise EREDataError(code, f"The {label} history has a calendar gap; it cannot be compressed.")
    if frame.isna().any().any():
        raise EREDataError("missing_data", "History contains missing observations; no filling is permitted.")
    try:
        numeric = frame.astype(float).copy()
    except (TypeError, ValueError, OverflowError):
        raise EREDataError("invalid_input", "History must contain finite numerical observations.") from None
    if not np.isfinite(numeric.to_numpy()).all():
        raise EREDataError("nonfinite_data", "History contains a non-finite observation.")
    if any(numeric[name].nunique() < 2 for name in numeric.columns):
        raise EREDataError("constant_series", "Constant series cannot use the ADF selection profile.")
    return numeric


def _adf_pvalue(values):
    if values.nunique() < 2:
        raise EREDataError("constant_series", "A transformed series is constant.")
    try:
        result = adfuller(values, regression="c", autolag="AIC", result_object=True)
        pvalue = float(result.pvalue)
    except (ValueError, np.linalg.LinAlgError):
        raise EREDataError("adf_failed", "ADF could not assess this series.") from None
    if not np.isfinite(pvalue) or not 0 <= pvalue <= 1:
        raise EREDataError("adf_failed", "ADF returned an invalid result.")
    return pvalue


def prepare_stationary(frame, *, alpha=0.05, min_observations=60, frequency="MS"):
    """Apply levels-or-one-period-percentage-change ADF policy.

    No second transformation is attempted. A failed final ADF test rejects the
    diagnostic. This is an in-sample transform-selection policy; future temporal
    evaluation must call it only on the permitted training data.
    """
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not 0 < alpha < 1:
        raise EREDataError("invalid_input", "ADF alpha must lie strictly between zero and one.")
    history = validate_period_frame(frame, min_observations=min_observations, frequency=frequency)
    data = history.copy()
    rows = []
    warmup = 0
    for variable in history.columns:
        values = history[variable]
        p_level = _adf_pvalue(values)
        percentage_change = p_level >= alpha
        p_final = p_level
        if percentage_change:
            if (values.iloc[:-1] <= 0).any():
                raise EREDataError(
                    "invalid_percentage_base",
                    "This percentage-change profile requires positive denominator observations.",
                )
            transformed = 100 * values.pct_change(fill_method=None)
            if not np.isfinite(transformed.iloc[1:].to_numpy()).all():
                raise EREDataError("nonfinite_data", "Percentage transformation produced non-finite values.")
            p_final = _adf_pvalue(transformed.iloc[1:])
            data[variable] = transformed
            warmup = 1
        if p_final >= alpha:
            raise EREDataError("nonstationary", "ADF did not reject after the permitted transformation; review this profile.")
        rows.append(
            {
                "variable": variable,
                "p_level": p_level,
                "percentage_change": percentage_change,
                "transformation": (
                    ("monthly_percentage_change" if frequency == "MS" else "period_percentage_change")
                    if percentage_change else "level"
                ),
                "p_final": p_final,
                "flagged": False,
            }
        )
    # Only the known leading percentage-change warmup is removed, never an
    # arbitrary missing row. All series consequently retain the same calendar.
    return data.iloc[warmup:].copy(), rows


def build_lagged_sample(frame, target, *, max_lags=6, min_residual_df=10, frequency="MS"):
    """Build all candidate lag blocks on one common sample."""
    _positive_integer(max_lags, "max_lags")
    _positive_integer(min_residual_df, "min_residual_df")
    data = validate_period_frame(frame, min_observations=max_lags + 2, frequency=frequency)
    if target not in data.columns:
        raise EREDataError("invalid_input", "The target must identify an input series.")
    blocks = {
        variable: [f"{variable}_lag{lag}" for lag in range(1, max_lags + 1)]
        for variable in data.columns
    }
    features = {
        column: data[variable].shift(lag)
        for variable, names in blocks.items()
        for lag, column in enumerate(names, start=1)
    }
    X = pd.DataFrame(features, index=data.index).iloc[max_lags:].copy()
    y = data[target].iloc[max_lags:].copy()
    if len(y) - (len(X.columns) + 1) < min_residual_df:
        raise EREDataError("insufficient_history", "The largest lag design has insufficient residual degrees of freedom.")
    return y, X, blocks
