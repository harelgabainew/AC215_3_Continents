"""On-demand ERE records cannot claim factual or causal conclusions."""

import pytest
from pydantic import ValidationError

from antagonist_contracts.ere import (
    EREHistoricalAssessment,
    EREHistoricalFit,
    EREHistoricalRequest,
    EREHistoricalResponse,
)


def request_data(target="UNRATE", predictors=("CPIAUCSL",)):
    """Premises C1..Cn explain the conclusion C(n+1)."""
    premises = [f"C{index}" for index in range(1, len(predictors) + 1)]
    return {
        "analysis_id": "analysis-1", "link_id": "L1",
        "premise_statement_ids": premises, "conclusion_statement_id": f"C{len(premises) + 1}",
        "target": target, "predictors": list(predictors),
    }


def fit_data(target="UNRATE", predictors=("CPIAUCSL",), relevant=None):
    """A monthly fit shaped like the service's summary; `relevant` defaults to every predictor.

    Each relevant series has lag coefficients 0.2 and -0.3 and the target's own
    lags are 0.5 and -0.1, so its long-run effect is (0.2 - 0.3) / (1 - 0.4) = -1/6.
    """
    relevant = predictors if relevant is None else relevant
    return {
        "explanatory": [
            {"series_id": sid, "relevant": sid in relevant,
             "direction": "negative" if sid in relevant else None,
             "long_run_effect": -1 / 6 if sid in relevant else None}
            for sid in predictors
        ],
        "equation": {
            "target": {"series_id": target, "transform": "level"},
            "constant": 0.1,
            "terms": [
                {"series_id": target, "transform": "level", "coefficients": [0.5, -0.1]},
                *({"series_id": sid, "transform": "monthly_percentage_change", "coefficients": [0.2, -0.3]}
                  for sid in predictors if sid in relevant),
                {"series_id": "FEDFUNDS", "transform": "level", "coefficients": [0.4, -0.35]},
            ],
            "text": f"{target}(t) = 0.1 + 0.5 {target}(t-1) - 0.1 {target}(t-2) + ...",
        },
        "sample": {"start": "2000-08-01", "end": "2025-09-01", "frequency": "MS", "observations": 302},
        "data_vintage": "2026-11-05",
    }


def response_data(target="UNRATE", predictors=("CPIAUCSL",), relevant=None):
    return {
        "status": "completed", "code": "diagnostic_completed",
        "message": "In-sample predictor selection; a relevant series and its direction do not establish a causal effect.",
        "result": fit_data(target, predictors, relevant),
    }


def test_completed_fit_roundtrips():
    assessment = EREHistoricalAssessment(request=request_data(), response=response_data())
    assert EREHistoricalAssessment.model_validate_json(assessment.model_dump_json()) == assessment
    [explanatory] = assessment.response.result.explanatory
    assert (explanatory.series_id, explanatory.relevant, explanatory.direction) == ("CPIAUCSL", True, "negative")
    assert explanatory.long_run_effect == pytest.approx(-1 / 6)


def test_several_explanatory_series_report_relevance_one_by_one():
    predictors = ("CPIAUCSL", "INDPRO", "PCE")
    result = EREHistoricalAssessment(
        request=request_data(predictors=predictors),
        response=response_data(predictors=predictors, relevant=("INDPRO",)),
    ).response.result
    assert [(item.series_id, item.relevant, item.direction) for item in result.explanatory] == [
        ("CPIAUCSL", False, None), ("INDPRO", True, "negative"), ("PCE", False, None),
    ]
    assert [term.series_id for term in result.equation.terms] == ["UNRATE", "INDPRO", "FEDFUNDS"]


@pytest.mark.parametrize("extra", ["bic", "lag_scores", "coefficients", "causal_status"])
def test_the_record_is_closed_to_report_internals(extra):
    value = fit_data()
    value[extra] = 1
    with pytest.raises(ValidationError):
        EREHistoricalFit.model_validate(value)
    assert EREHistoricalFit.model_json_schema()["additionalProperties"] is False


@pytest.mark.parametrize("status", ["unsupported", "unavailable", "error"])
def test_noncompleted_status_never_carries_a_fit(status):
    value = response_data()
    value["status"] = status
    with pytest.raises(ValidationError, match="Only a completed"):
        EREHistoricalResponse.model_validate(value)
    value["result"] = None
    assert EREHistoricalResponse.model_validate(value).result is None


def test_completed_requires_a_fit():
    value = response_data()
    value["result"] = None
    with pytest.raises(ValidationError, match="Only a completed"):
        EREHistoricalResponse.model_validate(value)


@pytest.mark.parametrize("predictors", [("UNRATE",), ("CPIAUCSL", "CPIAUCSL"), ("CPIAUCSL", "UNRATE")])
def test_request_requires_distinct_series(predictors):
    with pytest.raises(ValidationError, match="distinct series"):
        EREHistoricalRequest.model_validate(request_data(predictors=predictors))


@pytest.mark.parametrize("predictors", [(), ("CPIAUCSL", "INDPRO", "PCE", "RSAFS")])
def test_request_carries_one_to_three_explanatory_series(predictors):
    with pytest.raises(ValidationError):
        EREHistoricalRequest.model_validate(request_data(predictors=predictors))


def test_request_requires_distinct_statements():
    value = request_data(predictors=("CPIAUCSL", "INDPRO"))
    value["conclusion_statement_id"] = value["premise_statement_ids"][1]
    with pytest.raises(ValidationError, match="distinct premise and conclusion"):
        EREHistoricalRequest.model_validate(value)


@pytest.mark.parametrize("field", ["profile_id", "predictor", "premise_statement_id"])
def test_request_has_no_single_predictor_or_frozen_profile_fields(field):
    with pytest.raises(ValidationError):
        EREHistoricalRequest.model_validate({**request_data(), field: "C1"})


@pytest.mark.parametrize("change", [
    {"direction": "positive"},
    {"direction": None},
    {"long_run_effect": 0.0},
    {"long_run_effect": float("inf")},
    {"long_run_effect": float("nan")},
    {"relevant": False},
    {"relevant": "yes"},
])
def test_direction_must_follow_the_sign_of_a_relevant_series_long_run_effect(change):
    value = fit_data()
    value["explanatory"][0].update(change)
    with pytest.raises(ValidationError):
        EREHistoricalFit.model_validate(value)


def test_a_relevant_series_without_a_defined_long_run_effect_has_no_direction():
    value = fit_data()
    value["explanatory"][0].update(long_run_effect=None, direction=None)
    assert EREHistoricalFit.model_validate(value).explanatory[0].relevant is True


@pytest.mark.parametrize("mutation", [
    lambda eq: eq["terms"].reverse(),
    lambda eq: eq["terms"][0].update(transform="monthly_percentage_change"),
    lambda eq: eq["terms"].append(dict(eq["terms"][-1])),
    lambda eq: eq["terms"][1]["coefficients"].pop(),
    lambda eq: eq["terms"][1]["coefficients"].__setitem__(0, float("nan")),
    lambda eq: eq.update(constant=float("inf")),
    lambda eq: eq.update(text=""),
])
def test_equation_starts_with_target_lags_and_shares_one_lag_order(mutation):
    value = fit_data()
    mutation(value["equation"])
    with pytest.raises(ValidationError):
        EREHistoricalFit.model_validate(value)


@pytest.mark.parametrize("mutation", [
    lambda fit: fit["equation"]["terms"].pop(1),
    lambda fit: fit["explanatory"].append(dict(fit["explanatory"][0])),
    lambda fit: fit["explanatory"][0].update(series_id="UNRATE"),
    lambda fit: fit.update(data_vintage="2025-08-01"),
])
def test_explanatory_series_must_match_the_equation(mutation):
    value = fit_data()
    mutation(value)
    with pytest.raises(ValidationError):
        EREHistoricalFit.model_validate(value)


def test_a_series_left_out_of_the_model_cannot_be_reported_relevant():
    value = fit_data(relevant=())
    value["explanatory"][0].update(relevant=True)
    with pytest.raises(ValidationError, match="do not match the equation"):
        EREHistoricalFit.model_validate(value)


@pytest.mark.parametrize("change", [
    {"observations": 301},
    {"start": "1999-12-01", "observations": 310},
    {"frequency": "QS"},
])
def test_sample_must_match_its_calendar_window(change):
    value = fit_data()
    value["sample"].update(change)
    with pytest.raises(ValidationError, match="default window"):
        EREHistoricalFit.model_validate(value)


def test_quarterly_fit_counts_quarters():
    value = fit_data()
    value["sample"] = {"start": "2000-04-01", "end": "2025-07-01", "frequency": "QS", "observations": 102}
    assert EREHistoricalFit.model_validate(value).sample.observations == 102


@pytest.mark.parametrize("response", [
    response_data(target="PAYEMS"),
    response_data("CPIAUCSL", ("UNRATE",)),
    response_data(predictors=("CPIAUCSL", "INDPRO")),
])
def test_assessment_requires_a_fit_for_the_requested_series(response):
    with pytest.raises(ValidationError, match="requested series"):
        EREHistoricalAssessment(request=request_data(), response=response)


def test_assessment_requires_the_requested_order():
    with pytest.raises(ValidationError, match="requested series"):
        EREHistoricalAssessment(
            request=request_data(predictors=("CPIAUCSL", "INDPRO")),
            response=response_data(predictors=("INDPRO", "CPIAUCSL")),
        )
