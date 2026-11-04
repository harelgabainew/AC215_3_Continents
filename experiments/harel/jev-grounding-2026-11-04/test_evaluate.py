"""Offline checks of evaluation validity; these do not establish model accuracy."""

import json

import pytest

from evaluate import error_status, exact, metrics, write_new


def test_sdk_status_is_used_for_fatal_provider_errors():
    class ProviderError(Exception):
        status = 429
    assert error_status(ProviderError()) == 429


@pytest.mark.parametrize("status", ["error", "not_attempted", "invalid_response", "code_rejected", "unrepresentable"])
def test_failed_outputs_are_not_correct_negative_predictions(status):
    assert not exact(None, {"status": status, "prediction": None})


def test_only_explicit_abstention_receives_negative_credit():
    assert exact(None, {"status": "abstained", "prediction": None})


def test_errors_remain_in_metric_denominator():
    prediction = dict(series_id="UNRATE", period_a="2024-05-01", period_b="2024-06-01",
                      operator="higher", claimed_quantity=None, claimed_quantity_unit=None)
    cases = [{"expected": prediction}, {"expected": None}, {"expected": None}]
    outputs = [{"status": "grounded", "prediction": prediction, "latency_ms": 10},
               {"status": "error", "prediction": None, "latency_ms": 20},
               {"status": "not_attempted", "prediction": None, "latency_ms": None}]
    result = metrics(cases, outputs)
    assert result["cases"] == 3
    assert result["exact_correct"] == 1
    assert result["negative_correct_abstentions"] == 0
    assert result["latency_ms"]["samples"] == 2


def test_metrics_cannot_silently_drop_outputs():
    with pytest.raises(ValueError):
        metrics([{"expected": None}], [])


def test_persisted_results_are_immutable_and_reject_credentials(tmp_path):
    output = tmp_path / "result.json"
    write_new(output, {"safe": 1})
    with pytest.raises(FileExistsError):
        write_new(output, {"safe": 2})
    assert json.loads(output.read_text()) == {"safe": 1}
    with pytest.raises(ValueError):
        write_new(tmp_path / "bad.json", {"content": "secret-example-value"}, "secret-example-value")
    assert not (tmp_path / "bad.json").exists()
