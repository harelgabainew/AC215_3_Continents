# Contract: ERE schemas cannot claim factual or causal results.
"""Standalone diagnostic contracts cannot claim factual or causal conclusions."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from antagonist_contracts import ERERequest, EREResponse, ERESelectionResult


@pytest.mark.parametrize(("name", "model"), [("ere_request", ERERequest), ("ere_response", EREResponse)])
def test_service_exported_schemas_match_canonical_models(name, model):
    root = Path(__file__).resolve().parents[2]
    assert json.loads((root / f"packages/contracts/schemas/{name}.json").read_text()) == model.model_json_schema()


def request_data():
    return {
        "analysis_id": "analysis-1", "link_id": "L1",
        "premise_statement_id": "C1", "conclusion_statement_id": "C2",
        "profile_id": "martin-monthly-cpi-unrate-diagnostic-v1",
        "target": {"series_id": "UNRATE", "transform": "level"},
        "predictor": {"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"},
        "claim_window": {"start": "2001-01-01", "end": "2002-01-01"},
    }


def result_data():
    request = request_data()
    return {
        "profile_id": request["profile_id"],
        "run_id": "a" * 64, "snapshot_id": "b" * 64,
        "report_sha256": "c" * 64, "data_vintage": "2020-01-01",
        "method_version": "monthly-adf-bic-1",
        "target": request["target"], "predictor": request["predictor"],
        "target_variable": "unemployment", "predictor_variable": "cpi",
        "sample": {"start": "2000-01-01", "end": "2009-12-01", "nobs": 120},
        "selected_lags": 3, "predictor_retained": False,
        "controls": [{"variable": "policy_rate", "metric": {"series_id": "FEDFUNDS", "transform": "level"}}],
        "retained_predictors": ["policy_rate"],
        "selection_history": [
            {"removed": "start", "bic": "505.4", "nobs": 120},
            {"removed": "cpi", "bic": "489.2", "nobs": 120},
        ],
        "bic": "489.2",
        "limitations": ["Selection uses the fitted sample and does not establish causation."],
    }


def response_data():
    request = request_data()
    return {
        name: request[name] for name in (
            "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id"
        )
    } | {"status": "completed", "code": "completed", "message": "Diagnostic available.", "result": result_data()}


def test_completed_diagnostic_roundtrips_with_explicit_interpretation_limits():
    request = ERERequest.model_validate(request_data())
    assert request.schema_version == "ere-service-1.0"
    response = EREResponse.model_validate(response_data())
    assert EREResponse.model_validate_json(response.model_dump_json()) == response
    result = response.result
    assert result.evaluation_mode == "in_sample"
    assert result.causal_status == "not_established"
    assert result.direction_status == "not_assessed"
    assert result.uncertainty_status == "not_evaluated"
    assert result.context_only is True
    assert result.bic == "489.2"


@pytest.mark.parametrize("status", ["unsupported", "unavailable", "error"])
def test_noncompleted_status_never_carries_selection_evidence(status):
    value = response_data()
    value["status"] = status
    with pytest.raises(ValidationError, match="Only completed"):
        EREResponse.model_validate(value)
    value["result"] = None
    assert EREResponse.model_validate(value).result is None


def test_completed_requires_result_and_matching_profile():
    value = response_data()
    value["result"] = None
    with pytest.raises(ValidationError, match="Only completed"):
        EREResponse.model_validate(value)
    value["result"] = result_data()
    value["result"]["profile_id"] = "another-profile"
    with pytest.raises(ValidationError, match="same profile"):
        EREResponse.model_validate(value)


@pytest.mark.parametrize("date_window", [
    {"start": "2002-01-01", "end": "2001-01-01"},
    {"start": "2001-01-15", "end": "2002-01-01"},
    {"start": "2001-02-30", "end": "2002-01-01"},
])
def test_request_requires_real_ordered_months(date_window):
    value = request_data()
    value["claim_window"] = date_window
    with pytest.raises(ValidationError):
        ERERequest.model_validate(value)


def test_request_requires_distinct_statement_and_metric_references():
    value = request_data()
    value["conclusion_statement_id"] = value["premise_statement_id"]
    with pytest.raises(ValidationError, match="distinct statement"):
        ERERequest.model_validate(value)
    value = request_data()
    value["target"] = value["predictor"]
    with pytest.raises(ValidationError, match="different metrics"):
        ERERequest.model_validate(value)


def test_well_formed_unknown_profile_or_yoy_reaches_service_eligibility():
    value = request_data()
    value["profile_id"] = "unreleased-profile"
    value["predictor"]["transform"] = "yoy"
    request = ERERequest.model_validate(value)
    assert request.profile_id == "unreleased-profile"
    assert request.predictor.transform == "yoy"


@pytest.mark.parametrize("invalid", ["NaN", "Infinity", "-Infinity", "1e100", 489.2])
def test_statistical_estimates_are_finite_decimal_strings(invalid):
    value = result_data()
    value["bic"] = invalid
    with pytest.raises(ValidationError):
        ERESelectionResult.model_validate(value)


@pytest.mark.parametrize(("field", "invalid"), [
    ("causal_status", "established"),
    ("evaluation_mode", "held_out"),
    ("direction_status", "positive"),
    ("uncertainty_status", "calibrated"),
    ("context_only", False),
    ("verdict", "SUPPORTED"),
])
def test_diagnostic_cannot_impersonate_a_factual_or_causal_assessment(field, invalid):
    value = result_data()
    value[field] = invalid
    with pytest.raises(ValidationError):
        ERESelectionResult.model_validate(value)


def test_sample_and_selection_history_use_matching_months_and_observations():
    value = result_data()
    value["sample"]["nobs"] = 119
    with pytest.raises(ValidationError, match="contiguous window"):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["selection_history"][1]["nobs"] = 119
    with pytest.raises(ValidationError, match="same sample"):
        ERESelectionResult.model_validate(value)


def test_retention_and_removal_history_cannot_disagree():
    value = result_data()
    value["predictor_retained"] = True
    with pytest.raises(ValidationError, match="retention disagrees"):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["selection_history"][1]["removed"] = "unemployment"
    with pytest.raises(ValidationError, match="excluded candidate"):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["retained_predictors"] = ["policy_rate", "policy_rate"]
    with pytest.raises(ValidationError, match="distinct declared"):
        ERESelectionResult.model_validate(value)


def test_bic_history_requires_improvement_and_matching_final_value():
    value = result_data()
    value["selection_history"][1]["bic"] = "505.4"
    value["bic"] = "505.4"
    with pytest.raises(ValidationError, match="strictly improve"):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["bic"] = "1"
    with pytest.raises(ValidationError, match="Final BIC"):
        ERESelectionResult.model_validate(value)


def test_duplicate_controls_and_invalid_provenance_are_rejected():
    value = result_data()
    value["controls"].append(deepcopy(value["controls"][0]))
    with pytest.raises(ValidationError, match="unique"):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["run_id"] = "not-a-checksum"
    with pytest.raises(ValidationError):
        ERESelectionResult.model_validate(value)
    value = result_data()
    value["data_vintage"] = "1999-01-01"
    with pytest.raises(ValidationError, match="cannot precede"):
        ERESelectionResult.model_validate(value)
