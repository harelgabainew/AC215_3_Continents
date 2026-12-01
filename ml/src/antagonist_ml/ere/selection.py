"""ARDL-style lag and predictor-block selection by BIC.

Adapted from Martin's predictor_selection_design.ipynb at 6ae860e.
Retention is an in-sample diagnostic, not causal or factual verification.
"""

import json

import numpy as np
import statsmodels.api as sm

from .errors import EREDataError
from .features import _positive_integer, build_lagged_sample, prepare_stationary

METHOD_VERSION = "monthly-adf-bic-1"


def _fit(y, X, columns, *, min_residual_df=10):
    _positive_integer(min_residual_df, "min_residual_df")
    if not y.index.equals(X.index) or len(y) == 0:
        raise EREDataError("invalid_input", "Target and features must share the same nonempty sample.")
    if len(set(columns)) != len(columns) or not set(columns) <= set(X.columns):
        raise EREDataError("invalid_input", "Lag blocks must reference distinct existing feature columns.")
    design = sm.add_constant(X[columns], has_constant="add")
    values = design.to_numpy(dtype=float)
    if not np.isfinite(values).all() or not np.isfinite(y.to_numpy(dtype=float)).all():
        raise EREDataError("nonfinite_data", "Model input contains non-finite values.")
    if len(y) - len(design.columns) < min_residual_df:
        raise EREDataError("insufficient_history", "The design has insufficient residual degrees of freedom.")
    if np.linalg.matrix_rank(values) != len(design.columns):
        raise EREDataError("singular_design", "Predictor columns are linearly dependent.")
    try:
        model = sm.OLS(y, design, missing="raise").fit()
    except (ValueError, np.linalg.LinAlgError):
        raise EREDataError("fit_failed", "The regression could not be fitted.") from None
    if not np.isfinite(model.bic) or not np.isfinite(model.params.to_numpy()).all():
        raise EREDataError("nonfinite_fit", "The fitted model has invalid coefficients or BIC.")
    return model


def choose_lag_order(y, X, blocks, *, max_lags=6, min_residual_df=10):
    """Choose the lowest-BIC common lag order; exact ties select fewer lags."""
    _positive_integer(max_lags, "max_lags")
    if not blocks or any(len(names) < max_lags for names in blocks.values()):
        raise EREDataError("invalid_input", "Every variable needs all requested lag columns.")
    scores = []
    for lag in range(1, max_lags + 1):
        columns = [column for names in blocks.values() for column in names[:lag]]
        model = _fit(y, X, columns, min_residual_df=min_residual_df)
        scores.append({"lags": lag, "bic": float(model.bic), "nobs": int(model.nobs)})
    return min(scores, key=lambda row: (row["bic"], row["lags"]))["lags"], scores


def backward_bic(y, X, blocks, target, *, min_residual_df=10):
    """Remove whole predictor blocks, retaining target lags at every step.

    An exact tie between candidate removals follows declared input order, as in
    the notebook. A removal is accepted only on a strictly lower BIC.
    """
    if target not in blocks or any(not names for names in blocks.values()):
        raise EREDataError("invalid_input", "All blocks, including the target, need lag columns.")
    remaining = [variable for variable in blocks if variable != target]

    def fit(predictors):
        columns = [column for variable in [target, *predictors] for column in blocks[variable]]
        return _fit(y, X, columns, min_residual_df=min_residual_df)

    model = fit(remaining)
    history = [{"removed": "start", "bic": float(model.bic), "nobs": int(model.nobs)}]
    while remaining:
        candidates = [
            (variable, fit([name for name in remaining if name != variable]))
            for variable in remaining
        ]
        removed, candidate = min(candidates, key=lambda item: item[1].bic)
        if candidate.bic >= model.bic:
            break
        remaining.remove(removed)
        model = candidate
        history.append({"removed": removed, "bic": float(model.bic), "nobs": int(model.nobs)})
    return model, remaining, history


def select_predictors(
    frame,
    *,
    target,
    claim_predictor=None,
    claim_predictors=None,
    max_lags=6,
    adf_alpha=0.05,
    min_observations=60,
    min_residual_df=10,
    frequency="MS",
):
    """Run the in-sample method and return a finite JSON-safe report.

    All claim predictors and controls enter together; the report says which
    survive backward selection. This function does not infer a forecast or
    truth verdict.
    """
    data, adf = prepare_stationary(
        frame, alpha=adf_alpha, min_observations=min_observations, frequency=frequency,
    )
    legacy = claim_predictors is None
    if legacy:
        claim_predictors = [claim_predictor]
    elif claim_predictor is not None:
        raise EREDataError("invalid_input", "Use a single predictor or a predictor list, not both.")
    claim_predictors = list(claim_predictors) if isinstance(claim_predictors, (list, tuple)) else []
    if (
        not claim_predictors or len(set(claim_predictors)) != len(claim_predictors)
        or target not in data or target in claim_predictors
        or any(name not in data for name in claim_predictors)
    ):
        raise EREDataError("invalid_input", "Target and claim predictors must identify distinct input series.")
    y, X, blocks = build_lagged_sample(
        data, target, max_lags=max_lags, min_residual_df=min_residual_df, frequency=frequency,
    )
    lag_order, lag_scores = choose_lag_order(y, X, blocks, max_lags=max_lags, min_residual_df=min_residual_df)
    selected_blocks = {variable: names[:lag_order] for variable, names in blocks.items()}
    model, retained, history = backward_bic(y, X, selected_blocks, target, min_residual_df=min_residual_df)
    report = {
        "schema_version": "ere-selection-1.0",
        "method_version": METHOD_VERSION if frequency == "MS" else "period-adf-bic-1",
        "status": "completed",
        "operation": "predictor_selection",
        "evaluation_mode": "in_sample",
        "causal_status": "not_established",
        "direction_status": "not_assessed",
        "uncertainty_status": "not_evaluated",
        "target": target,
        **({"claim_predictor": claim_predictor, "claim_predictor_retained": claim_predictor in retained}
           if legacy else {"claim_predictors": claim_predictors,
                           "claim_predictors_retained": [name for name in claim_predictors if name in retained]}),
        "variables": list(data.columns),
        "retained_predictors": retained,
        "removed_predictors": [name for name in data.columns if name != target and name not in retained],
        "selected_lags": lag_order,
        "adf": adf,
        "lag_scores": lag_scores,
        "selection_history": history,
        "sample": {
            "raw_start": frame.index[0].date().isoformat(),
            "raw_end": frame.index[-1].date().isoformat(),
            "raw_count": len(frame),
            "transformed_start": data.index[0].date().isoformat(),
            "transformation_warmup_rows": len(frame) - len(data),
            "lag_warmup_rows": max_lags,
            "start": y.index[0].date().isoformat(),
            "end": y.index[-1].date().isoformat(),
            "nobs": int(model.nobs),
        },
        "coefficients": {name: float(value) for name, value in model.params.items()},
        "feature_order": list(model.params.index),
        "bic": float(model.bic),
        "residual_df": int(model.df_resid),
        "diagnostics": {
            "residual_variance": float(model.scale),
            "condition_number": float(model.condition_number),
            "adf_alpha": adf_alpha,
            "adf_regression": "c",
            "adf_autolag": "AIC",
            "max_lags": max_lags,
            "lag_tie_rule": "lowest_lag",
            "removal_tie_rule": "declared_variable_order",
            "min_observations": min_observations,
            "min_residual_df": min_residual_df,
        },
    }
    try:
        json.dumps(report, allow_nan=False)
    except ValueError:
        raise EREDataError("nonfinite_fit", "The fitted diagnostic contains a non-finite result.") from None
    return report
