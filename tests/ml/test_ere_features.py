"""Offline calendar and transformation checks for the ERE diagnostic."""

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from antagonist_ml.ere import features
from antagonist_ml.ere.features import (
    EREDataError,
    build_lagged_sample,
    prepare_stationary,
    validate_monthly_frame,
)


def monthly_frame(periods=90):
    rng = np.random.default_rng(54)
    return pd.DataFrame(
        {
            "target": 8 + rng.normal(size=periods),
            "predictor": 100 + np.arange(periods) + rng.normal(size=periods),
        },
        index=pd.date_range("2000-01-01", periods=periods, freq="MS"),
    )


def assert_rejected(code, call):
    with pytest.raises(EREDataError) as error:
        call()
    assert error.value.code == code

# It removes April 2003 and checks that ERE raises missing_month. That prevents May from treating March as its one-month lag.
def test_missing_month_is_rejected_before_lagging_can_compress_time():
    frame = monthly_frame().drop(pd.Timestamp("2003-04-01"))
    assert_rejected("missing_month", lambda: validate_monthly_frame(frame))
    assert_rejected(
        "missing_month", lambda: build_lagged_sample(frame, "target")
    )


@pytest.mark.parametrize("index_problem", ["duplicate", "out_of_order", "midmonth"])
def test_calendar_requires_unique_ordered_month_starts(index_problem):
    frame = monthly_frame()
    index = list(frame.index)
    if index_problem == "duplicate":
        index[20] = index[19]
    elif index_problem == "out_of_order":
        index[20], index[21] = index[21], index[20]
    else:
        index[20] += pd.Timedelta(days=1)
    frame.index = pd.DatetimeIndex(index)
    assert_rejected("invalid_calendar", lambda: validate_monthly_frame(frame))


@pytest.mark.parametrize(
    ("bad_value", "reason"),
    [(np.nan, "missing_data"), (np.inf, "nonfinite_data"), (-np.inf, "nonfinite_data")],
)
def test_missing_or_nonfinite_values_are_not_filled_or_dropped(bad_value, reason):
    frame = monthly_frame()
    frame.iloc[25, 1] = bad_value
    assert_rejected(reason, lambda: prepare_stationary(frame))


def test_short_and_constant_histories_are_explicitly_rejected():
    assert_rejected(
        "insufficient_history", lambda: prepare_stationary(monthly_frame(20))
    )
    frame = monthly_frame()
    frame["predictor"] = 100.0
    assert_rejected("constant_series", lambda: prepare_stationary(frame))


def test_stationarity_transform_keeps_units_and_removes_only_warmup(monkeypatch):
    frame = monthly_frame()
    original = frame.copy(deep=True)
    pvalues = iter([0.01, 0.7, 0.02])
    seen = []

    def adf(values, **kwargs):
        seen.append(values.copy())
        return SimpleNamespace(pvalue=next(pvalues))

    monkeypatch.setattr(features, "adfuller", adf)
    transformed, diagnostics = prepare_stationary(frame)
    assert transformed.index.equals(frame.index[1:])
    pd.testing.assert_series_equal(transformed["target"], frame["target"].iloc[1:])
    expected = 100 * frame["predictor"].pct_change(fill_method=None)
    pd.testing.assert_series_equal(transformed["predictor"], expected.iloc[1:])
    assert len(seen) == 3
    assert len(seen[-1]) == len(frame) - 1
    assert {d["variable"] for d in diagnostics} == {"target", "predictor"}
    pd.testing.assert_frame_equal(frame, original)


def test_stationary_levels_are_preserved_including_first_month(monkeypatch):
    frame = monthly_frame()
    monkeypatch.setattr(
        features, "adfuller", lambda *a, **k: SimpleNamespace(pvalue=0.01)
    )
    transformed, _ = prepare_stationary(frame)
    pd.testing.assert_frame_equal(transformed, frame)


@pytest.mark.parametrize("bad_base", [0.0, -1.0])
def test_percentage_transform_rejects_nonpositive_base(monkeypatch, bad_base):
    frame = monthly_frame()[["predictor"]]
    frame.iloc[20, 0] = bad_base
    monkeypatch.setattr(
        features, "adfuller", lambda *a, **k: SimpleNamespace(pvalue=0.8)
    )
    assert_rejected("invalid_percentage_base", lambda: prepare_stationary(frame))


def test_failed_adf_retest_stops_after_one_transform(monkeypatch):
    calls = []

    def adf(values, **kwargs):
        calls.append(values.copy())
        return SimpleNamespace(pvalue=0.9)

    monkeypatch.setattr(features, "adfuller", adf)
    assert_rejected(
        "nonstationary", lambda: prepare_stationary(monthly_frame()[["predictor"]])
    )
    assert len(calls) == 2
    assert len(calls[1]) == len(calls[0]) - 1


def test_lags_reference_actual_prior_months_and_share_one_sample():
    frame = monthly_frame()
    y, X, blocks = build_lagged_sample(frame, "target", max_lags=6)
    assert y.index.equals(frame.index[6:])
    assert X.index.equals(y.index)
    assert len(y) == len(frame) - 6
    for variable, columns in blocks.items():
        assert len(columns) == 6
        for lag, column in enumerate(columns, start=1):
            np.testing.assert_allclose(X[column], frame[variable].shift(lag).iloc[6:])
    np.testing.assert_allclose(y, frame["target"].iloc[6:])


def test_lag_design_requires_residual_degrees_of_freedom():
    frame = monthly_frame(30)
    assert_rejected(
        "insufficient_history",
        lambda: build_lagged_sample(frame, "target", max_lags=6, min_residual_df=20),
    )
