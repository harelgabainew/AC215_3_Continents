"""Seeded synthetic diagnostics; no FRED history or causal truth labels."""

import json

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from antagonist_ml.ere.features import EREDataError, build_lagged_sample
from antagonist_ml.ere.selection import (
    backward_bic,
    choose_lag_order,
    select_predictors,
)


def synthetic_relationship(periods=480):
    rng = np.random.default_rng(817)
    driver = 10 + rng.normal(size=periods)
    irrelevant = 10 + rng.normal(size=periods)
    target = np.full(periods, 20.0)
    for t in range(2, periods):
        target[t] = (
            20 + 0.4 * (target[t - 1] - 20) - 0.2 * (target[t - 2] - 20)
            + 1.9 * (driver[t - 1] - 10) - 0.9 * (driver[t - 2] - 10)
            + rng.normal(scale=0.15)
        )
    return pd.DataFrame(
        {"target": target, "driver": driver, "irrelevant": irrelevant},
        index=pd.date_range("1980-01-01", periods=periods, freq="MS"),
    )


def test_lag_search_compares_bic_on_same_maximum_lag_calendar():
    frame = synthetic_relationship()
    y, X, blocks = build_lagged_sample(frame, "target", max_lags=6)
    lag, scores = choose_lag_order(y, X, blocks, max_lags=6)
    assert lag == 2
    assert [row["lags"] for row in scores] == list(range(1, 7))
    assert {row["nobs"] for row in scores} == {len(frame) - 6}
    # A one-lag candidate must still discard the six-month common warmup.
    columns = [names[0] for names in blocks.values()]
    reference = sm.OLS(y, sm.add_constant(X[columns])).fit()
    assert scores[0]["bic"] == pytest.approx(reference.bic)
    assert y.index[0] == frame.index[6]


def test_backward_selection_retains_signal_and_complete_target_lag_block():
    frame = synthetic_relationship()
    y, X, all_blocks = build_lagged_sample(frame, "target", max_lags=6)
    lag, _ = choose_lag_order(y, X, all_blocks, max_lags=6)
    blocks = {variable: names[:lag] for variable, names in all_blocks.items()}
    fitted, retained, history = backward_bic(y, X, blocks, "target")
    assert "driver" in retained
    assert "irrelevant" not in retained
    expected = {"const", *blocks["target"], *blocks["driver"]}
    assert set(fitted.params.index) == expected
    assert all(row["removed"] != "target" for row in history)
    assert any(row["removed"] == "irrelevant" for row in history)
    assert {row["nobs"] for row in history} == {len(y)}
    assert all(after["bic"] < before["bic"] for before, after in zip(history, history[1:]))
    # Removals discard the entire block; no isolated irrelevant lag survives.
    assert not set(blocks["irrelevant"]) & set(fitted.params.index)


def test_duplicate_predictor_history_rejects_singular_design():
    frame = synthetic_relationship()
    frame["duplicate_driver"] = frame["driver"]
    y, X, blocks = build_lagged_sample(frame, "target", max_lags=6)
    with pytest.raises(EREDataError) as error:
        choose_lag_order(y, X, blocks, max_lags=6)
    assert error.value.code == "singular_design"


def test_report_is_deterministic_serializable_and_explicitly_not_causal():
    frame = synthetic_relationship()
    original = frame.copy(deep=True)
    first = select_predictors(frame, target="target", claim_predictors=["driver"])
    second = select_predictors(frame, target="target", claim_predictors=["driver"])
    assert first == second
    assert json.loads(json.dumps(first, allow_nan=False)) == first
    assert first["claim_predictors_retained"] == ["driver"]
    assert first["operation"] == "predictor_selection"
    assert first["evaluation_mode"] == "in_sample"
    assert first["causal_status"] == "not_established"
    assert first["direction_status"] == "not_assessed"
    assert first["uncertainty_status"] == "not_evaluated"
    assert first["target"] == "target"
    assert first["claim_predictors"] == ["driver"]
    assert first["sample"]["nobs"] == len(frame) - 6
    assert "forecast" not in first
    assert "verdict" not in first
    pd.testing.assert_frame_equal(frame, original)


def test_several_claim_predictors_enter_together_and_only_survivors_are_reported():
    frame = synthetic_relationship()
    report = select_predictors(frame, target="target", claim_predictors=["driver", "irrelevant"])
    assert report["claim_predictors"] == ["driver", "irrelevant"]
    assert report["claim_predictors_retained"] == ["driver"]
    assert report["retained_predictors"] == ["driver"]
    # Both explanatory blocks were candidates in the starting model.
    assert report["selection_history"][0]["removed"] == "start"
    assert [step["removed"] for step in report["selection_history"][1:]] == ["irrelevant"]


@pytest.mark.parametrize("claim", [["target"], ["driver", "target"], [], ["driver", "driver"], ["missing"], "driver"])
def test_claim_predictors_must_be_distinct_existing_non_target_series(claim):
    with pytest.raises(EREDataError) as error:
        select_predictors(synthetic_relationship(), target="target", claim_predictors=claim)
    assert error.value.code == "invalid_input"


def test_exact_lag_score_tie_prefers_smaller_lag(monkeypatch):
    from types import SimpleNamespace

    from antagonist_ml.ere import selection

    y, X, blocks = build_lagged_sample(synthetic_relationship(), "target", max_lags=6)
    monkeypatch.setattr(
        selection, "_fit",
        lambda y, X, columns, **kwargs: SimpleNamespace(bic=100.0, nobs=len(y)),
    )
    lag, _ = choose_lag_order(y, X, blocks, max_lags=6)
    assert lag == 1


def test_equal_removal_scores_use_declared_order_then_stop_without_improvement(monkeypatch):
    from types import SimpleNamespace

    from antagonist_ml.ere import selection

    y, X, blocks = build_lagged_sample(synthetic_relationship(), "target", max_lags=1)

    def fit(y, X, columns, **kwargs):
        # Either predictor's removal helps equally; removing the second adds nothing.
        return SimpleNamespace(bic=100.0 if len(columns) == 3 else 90.0, nobs=len(y))

    monkeypatch.setattr(selection, "_fit", fit)
    _, retained, history = backward_bic(y, X, blocks, "target")
    assert retained == ["irrelevant"]
    assert [row["removed"] for row in history] == ["start", "driver"]
