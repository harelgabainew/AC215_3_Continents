# ERE multi-predictor math and stability check.
"""Independent arithmetic, legacy parity and joint-model checks for Phase 6."""

import copy
from datetime import date

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from antagonist_contracts.ere_model import EREModelFit
from antagonist_ml.ere.live import Variable
from antagonist_ml.ere.multivariate import resolve_variables, summarize
from antagonist_ml.ere.selection import select_predictors


def report(own=(0.5,), predictor=(0.25,)):
    lags = len(own)
    return {
        "coefficients": {
            "const": 2.0,
            **{f"target_lag{i}": x for i, x in enumerate(own, 1)},
            **{f"predictor_1_lag{i}": x for i, x in enumerate(predictor, 1)},
        },
        "selected_lags": lags,
        "adf": [
            {"variable": "target", "transformation": "level"},
            {"variable": "predictor_1", "transformation": "level"},
        ],
        "retained_predictors": ["predictor_1"],
        "variables": ["target", "predictor_1"],
        "method_version": "monthly-adf-bic-1",
        "bic": 25.0,
        "residual_df": 100,
        "sample": {"start": "2000-01-01", "end": "2009-12-01", "nobs": 120},
    }


def summary(value):
    variables = {
        "target": Variable("INDPRO", "M", "flow"),
        "predictor_1": Variable("PCE", "M", "flow"),
    }
    return summarize(value, variables, frequency="MS", vintage=date(2010, 1, 1))


@pytest.mark.parametrize(
    "coefficient,direction", [(0.25, "positive"), (-0.25, "negative"), (0, None)]
)
def test_effect_arithmetic_and_canonical_receipt(coefficient, direction):
    value = summary(report(predictor=(coefficient,)))
    fit = EREModelFit.model_validate(value)
    assert fit.explanatory[0].long_run_effect == 2 * coefficient
    assert fit.explanatory[0].direction == direction
    assert fit.equation.terms[1].coefficients == [coefficient]
    altered = copy.deepcopy(value)
    altered["explanatory"][0]["long_run_effect"] = 99
    with pytest.raises(ValidationError):
        EREModelFit.model_validate(altered)
    altered = copy.deepcopy(value)
    altered["diagnostics"]["report_json"] += " "
    with pytest.raises(ValidationError):
        EREModelFit.model_validate(altered)


@pytest.mark.parametrize(
    "own,predictor,reason",
    [
        ((1.0,), (0.25,), "unstable_dynamics"),
        ((1.1,), (0.25,), "unstable_dynamics"),
        ((-1.2,), (0.25,), "unstable_dynamics"),
        ((0.9999995,), (0.25,), "near_zero_denominator"),
        ((-1.2, -0.5), (0.25, 0.1), None),
        ((0.5, -1.2), (0.25, 0.1), "unstable_dynamics"),
    ],
)
def test_root_stability_not_just_positive_denominator(own, predictor, reason):
    fit = EREModelFit.model_validate(summary(report(own, predictor)))
    item = fit.explanatory[0]
    if reason:
        assert item.direction is None and item.long_run_effect is None
        assert item.direction_reason == reason
    else:
        assert item.direction == "positive"


def test_joint_selection_preserves_legacy_single_predictor_results():
    rng = np.random.default_rng(118)
    n = 240
    x = rng.normal(size=n)
    z = rng.normal(size=n)
    y = np.zeros(n)
    for i in range(1, n):
        y[i] = 0.2 * y[i - 1] + 0.9 * x[i - 1] - 0.7 * z[i - 1] + rng.normal(scale=0.15)
    frame = pd.DataFrame(
        {"target": y, "predictor_1": x, "predictor_2": z},
        index=pd.date_range("2000-01-01", periods=n, freq="MS"),
    )
    old = select_predictors(frame, target="target", claim_predictor="predictor_1")
    new = select_predictors(
        frame, target="target", claim_predictors=["predictor_1", "predictor_2"]
    )
    assert new["claim_predictors_retained"] == ["predictor_1", "predictor_2"]
    assert old["coefficients"] == new["coefficients"] and old["bic"] == new["bic"]
    assert (
        old["sample"] == new["sample"]
        and old["selection_history"] == new["selection_history"]
    )
    assert "claim_predictors" not in old and "claim_predictor" not in new


def test_deduplicates_controls_and_rejects_target_overlap():
    from antagonist_ml.catalog import CATALOG
    from antagonist_ml.ere.errors import EREDataError

    variables, freq = resolve_variables(CATALOG["series"], "UNRATE", ["INDPRO", "PCE"])
    ids = [v.series_id for v in variables.values()]
    assert (
        len(ids) == len(set(ids))
        and ids[:3] == ["UNRATE", "INDPRO", "PCE"]
        and freq == "MS"
    )
    with pytest.raises(EREDataError):
        resolve_variables(CATALOG["series"], "UNRATE", ["UNRATE"])


def test_period_aggregation_preserves_index_and_annualized_units():
    from antagonist_ml.catalog import CATALOG
    from antagonist_ml.ere.multivariate import aggregate_model

    variables, _ = resolve_variables(CATALOG["series"], "GDP", ["PCE", "INDPRO"])
    rows = [
        {"date": date(2000, i, 1).isoformat(), "value": str(i)} for i in range(1, 7)
    ]
    for name in ("predictor_1", "predictor_2"):
        assert variables[name].aggregation == "mean"
        assert aggregate_model(rows, variables[name], "QS").tolist() == [2, 5]
    assert aggregate_model(rows[:-1], variables["predictor_1"], "QS").isna().iloc[-1]


@pytest.mark.parametrize("frequency", ["D", "W"])
def test_stock_aggregation_preserves_a_missing_terminal_value(frequency):
    from antagonist_ml.ere.live import _aggregate
    from antagonist_ml.ere.multivariate import ModelVariable, aggregate_model

    rows = [{"date": "2020-01-24", "value": 123}, {"date": "2020-01-31", "value": None}]
    legacy = Variable("SYNTHETIC", frequency, "stock")
    modern = ModelVariable("SYNTHETIC", frequency, "stock", "last", "Units", "Not Seasonally Adjusted")
    assert pd.isna(_aggregate(rows, legacy, "MS").iloc[0])
    assert pd.isna(aggregate_model(rows, modern, "MS").iloc[0])
    rows[-1]["value"] = 124
    assert _aggregate(rows, legacy, "MS").iloc[0] == 124
    assert aggregate_model(rows, modern, "MS").iloc[0] == 124
