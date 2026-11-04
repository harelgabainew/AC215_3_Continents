"""Offline candidate/decoder checks, not evidence of Jev's semantic accuracy.

Responses below are explicitly fabricated test inputs. No SDK, credentials,
production ML imports, FRED data or network access is used.
"""

from copy import deepcopy
import json

import pytest

from jev_adapter import build_request, interpret_response


@pytest.fixture
def metadata():
    return [
        {"series_id": "UNRATE", "title": "Unemployment Rate", "units": "Percent",
         "frequency": "Monthly", "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
        {"series_id": "PAYEMS", "title": "All Employees, Total Nonfarm", "units": "Thousands of Persons",
         "frequency": "Monthly", "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
        {"series_id": "CPIAUCSL", "title": "Consumer Price Index for All Urban Consumers: All Items in U.S. City Average",
         "units": "Index 1982-1984=100", "frequency": "Monthly",
         "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
    ]


def response_for(request, *, amount=False, selections=None, nouls=None):
    """Create a structurally valid fake response with explicitly chosen outcomes."""
    answers = {}
    for name, question in request["questions"].items():
        if question["type"] == "noul":
            value = 0.01 if name == "unsupported_qualifiers" or (name == "amount_present" and not amount) else 0.99
            answers[name] = {"type": "noul", "noul": (nouls or {}).get(name, value)}
        else:
            candidates = list(question["criteria"])
            default = candidates[1 if name == "period_b" and len(candidates) > 1 else 0]
            selected = (selections or {}).get(name, default)
            answers[name] = {
                "type": "choice", "choice": selected, "confidence": 1.0,
                "probabilities": {key: float(key == selected) for key in candidates},
            }
    return {"model": "jev-1.14.0", "usage": {"input_tokens": 1, "output_tokens": 1}, "answers": answers}


def test_only_allowlisted_metadata_enters_request(metadata):
    for row in metadata:
        row.update(id="private-case-id", expected={"operator": "private-label"},
                   baseline_prediction="private-baseline", score=9876,
                   provenance={"source_id": "private-source"})
    request = build_request("UNRATE rose from May 2024 to June 2024.", metadata)
    wire = json.dumps(request)
    assert not any(marker in wire for marker in (
        "private-case-id", "private-label", "private-baseline", "private-source", "9876",
    ))
    assert set(request) == {"state", "questions"}
    assert set(request["state"]["series_candidates"]) == {"UNRATE", "PAYEMS", "CPIAUCSL"}


def test_literal_candidates_preserve_spans_and_decimal_precision(metadata):
    text = "UNRATE rose by 0.20 percentage points from May 2024 to June 2024."
    request = build_request(text, metadata)
    state = request["state"]
    for group in ("date_candidates", "quantity_candidates", "unit_candidates"):
        for candidate in state[group].values():
            assert text[candidate["start"]:candidate["end"]] == candidate["span"]
    assert [row["decimal"] for row in state["quantity_candidates"].values()] == ["0.20"]
    result = interpret_response(response_for(request, amount=True), request)
    assert result["prediction"] == {
        "series_id": "UNRATE", "period_a": "2024-05-01", "period_b": "2024-06-01",
        "operator": "higher", "claimed_quantity": "0.20", "claimed_quantity_unit": "percentage points",
    }


def test_thousands_grouping_is_normalized_without_rounding(metadata):
    request = build_request("PAYEMS rose by 200,000 jobs from May 2024 to June 2024.", metadata)
    result = interpret_response(response_for(request, amount=True, selections={"series": "PAYEMS"}), request)
    assert result["status"] == "grounded"
    assert result["prediction"]["claimed_quantity"] == "200000"
    assert next(iter(request["state"]["quantity_candidates"].values()))["span"] == "200,000"


def test_year_only_and_relative_periods_do_not_invent_months(metadata):
    request = build_request("UNRATE was higher in 2024 than in 2023.", metadata)
    assert request["state"]["date_candidates"] == {}
    assert request["state"]["quantity_candidates"] == {}
    assert not request["state"]["candidate_coverage"]["two_explicit_monthly_candidates"]
    request = build_request("UNRATE rose from last month to this month.", metadata)
    assert request["state"]["date_candidates"] == {}


def test_irrelevant_forced_quantity_choices_do_not_cause_abstention(metadata):
    request = build_request("UNRATE rose from May 2024 to June 2024.", metadata)
    assert request["state"]["quantity_candidates"] == {}
    result = interpret_response(response_for(request, nouls={"unit_compatible": 0.01}), request)
    assert result["status"] == "grounded"
    assert result["prediction"]["claimed_quantity"] is None
    assert result["prediction"]["claimed_quantity_unit"] is None
    assert "quantity" not in result["model_gates"]["required_choices"]
    assert result["model_gates"]["nouls"]["unit_compatible"] == 0.01


@pytest.mark.parametrize("text", [
    "PAYEMS did not change between May 2024 and June 2024.",
    "PAYEMS had equal values in May 2024 and June 2024.",
])
def test_explicit_mock_unchanged_choice_is_preserved(metadata, text):
    # The mock supplies semantic judgment; this does not test model understanding.
    request = build_request(text, metadata)
    result = interpret_response(response_for(request, selections={"series": "PAYEMS", "operator": "unchanged"}), request)
    assert result["status"] == "grounded"
    assert result["prediction"]["operator"] == "unchanged"


def test_date_mentions_can_be_reversed_without_lexical_direction_override(metadata):
    request = build_request("PAYEMS in June 2024 was higher than in May 2024.", metadata)
    choices = {name: next(key for key, row in request["state"]["date_candidates"].items() if row["date"] == value)
               for name, value in (("period_a", "2024-05-01"), ("period_b", "2024-06-01"))}
    choices.update(series="PAYEMS", operator="higher")
    result = interpret_response(response_for(request, selections=choices), request)
    assert result["prediction"]["period_a"] == "2024-05-01"
    assert result["prediction"]["period_b"] == "2024-06-01"
    assert result["prediction"]["operator"] == "higher"


@pytest.mark.parametrize("gate,value", [("series_fit", 0.79), ("unsupported_qualifiers", 0.21), ("amount_present", 0.5)])
def test_valid_low_or_ambiguous_gates_are_semantic_abstentions(metadata, gate, value):
    request = build_request("UNRATE rose from May 2024 to June 2024.", metadata)
    result = interpret_response(response_for(request, nouls={gate: value}), request)
    assert result["status"] == "abstained"
    assert result["prediction"] is None
    assert result["model_gates"]["nouls"][gate] == value


@pytest.mark.parametrize("damage", ["missing_answer", "invented_choice", "nan_noul", "wrong_type", "bad_probability_sum"])
def test_provider_schema_errors_are_not_abstentions(metadata, damage):
    request = build_request("UNRATE rose from May 2024 to June 2024.", metadata)
    response = response_for(request)
    if damage == "missing_answer":
        del response["answers"]["series"]
    elif damage == "invented_choice":
        response["answers"]["series"]["choice"] = "OUTSIDE_POOL"
    elif damage == "nan_noul":
        response["answers"]["series_fit"]["noul"] = float("nan")
    elif damage == "wrong_type":
        response["answers"]["series_fit"]["type"] = "choice"
    else:
        response["answers"]["series"]["probabilities"]["PAYEMS"] = 0.5
    assert interpret_response(response, request)["status"] == "invalid_response"


@pytest.mark.parametrize("text", [
    "UNRATE rose from 2024-02-30 to 2024-03-01.",
    "UNRATE rose from 2024-05-15 to 2024-06-01.",
    "UNRATE rose from May 2024 to May 2024.",
])
def test_high_model_gates_cannot_override_local_date_errors(metadata, text):
    request = build_request(text, metadata)
    result = interpret_response(response_for(request), request)
    assert result["status"] == "code_rejected"
    assert result["model_gates"]["failed_model_gates"] == []


def test_high_model_unit_gate_cannot_override_reviewed_series_units(metadata):
    request = build_request("CPIAUCSL rose by 2 percentage points from May 2024 to June 2024.", metadata)
    result = interpret_response(response_for(request, amount=True, selections={"series": "CPIAUCSL"}), request)
    assert result["status"] == "code_rejected"


def test_request_candidate_tampering_is_rejected_locally(metadata):
    request = build_request("UNRATE rose from May 2024 to June 2024.", metadata)
    altered = deepcopy(request)
    altered["state"]["date_candidates"]["date_0"]["date"] = "2020-01-01"
    assert interpret_response(response_for(altered), altered)["status"] == "code_rejected"
