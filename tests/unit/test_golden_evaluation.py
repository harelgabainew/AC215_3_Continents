# Golden scoring cannot hide wrong verdicts.
import json
from urllib.error import HTTPError

import pytest

from scripts.evaluate_golden import evaluate, load_cases, prediction, summarize


def response(text, eligibility="in_scope", verdict="SUPPORTED"):
    return {
        "execution_mode": "live",
        "snapshot_id": None,
        "submitted_text": text,
        "model_version": "test-model",
        "claim_results": [
            {
                "claim": {"claim_text": text},
                "eligibility": eligibility,
                "verdict": verdict,
                "reasons": [],
            }
        ],
    }


@pytest.mark.parametrize(
    ("eligibility", "verdict", "expected"),
    [
        ("in_scope", "SUPPORTED", "SUPPORTED"),
        ("in_scope", "REFUTED", "REFUTED"),
        ("in_scope", "INSUFFICIENT_EVIDENCE", "NO_CONCLUSION"),
        ("out_of_scope", None, "OUT_OF_SCOPE"),
        ("ambiguous", None, "ABSTAIN"),
        ("not_verifiable", None, "ABSTAIN"),
    ],
)
def test_label_mapping_keeps_interpretation_abstention_separate(eligibility, verdict, expected):
    assert prediction(response("original", eligibility, verdict), "original")[0] == expected


def test_fixture_or_rewritten_response_cannot_count_as_a_live_success():
    fixture = response("original")
    fixture["execution_mode"] = "fixture"
    with pytest.raises(ValueError):
        prediction(fixture, "original")
    with pytest.raises(ValueError):
        prediction(response("normalized"), "original")
    with pytest.raises(ValueError):
        prediction(response("original", "in_scope", None), "original")


def test_all_rows_stay_in_denominator_and_undefined_decided_accuracy_is_null():
    rows = [
        {"gold_label": "SUPPORTED", "predicted_label": "ABSTAIN", "correct": False},
        {"gold_label": "NO_CONCLUSION", "predicted_label": "ABSTAIN", "correct": False},
        {"gold_label": "NO_CONCLUSION", "predicted_label": "NO_CONCLUSION", "correct": True},
        {"gold_label": "OUT_OF_SCOPE", "predicted_label": "OUT_OF_SCOPE", "correct": True},
        {"gold_label": "REFUTED", "predicted_label": "ERROR", "correct": False},
    ]
    metrics = summarize(rows)
    assert metrics["exact_accuracy_fraction"] == "2/5"
    assert metrics["exact_accuracy"] == 0.4
    assert metrics["decided_count"] == 0
    assert metrics["decided_accuracy"] is None
    assert metrics["confusion_matrix"]["NO_CONCLUSION"]["ABSTAIN"] == 1
    assert sum(sum(row.values()) for row in metrics["confusion_matrix"].values()) == 5


def test_wrong_decided_verdicts_are_not_hidden_by_coverage():
    metrics = summarize(
        [
            {"gold_label": "SUPPORTED", "predicted_label": "REFUTED", "correct": False},
            {"gold_label": "REFUTED", "predicted_label": "REFUTED", "correct": True},
        ]
    )
    assert metrics["decided_accuracy"] == 0.5
    assert metrics["wrong_decided_count"] == 1
    assert metrics["gold_decidable_covered_count"] == 2


def test_http_error_is_sanitized_and_does_not_skip_remaining_claims():
    cases = [
        {"id": "first", "claim": "unchanged first", "label": "SUPPORTED"},
        {"id": "second", "claim": "unchanged second", "label": "REFUTED"},
    ]
    seen = []

    def analyze(text):
        seen.append(text)
        if text == "unchanged first":
            raise HTTPError("https://provider/?api_key=SECRET", 503, "SECRET", {}, None)
        return response(text, verdict="REFUTED")

    rows = evaluate(cases, analyze, "test-model")
    assert seen == [case["claim"] for case in cases]
    assert rows[0]["predicted_label"] == "ERROR"
    assert rows[0]["error"] == {"type": "HTTPError", "http_status": 503}
    assert "SECRET" not in json.dumps(rows)
    assert rows[1]["correct"]
    assert summarize(rows)["exact_accuracy_fraction"] == "1/2"


def test_different_model_is_an_explicit_error():
    rows = evaluate(
        [{"id": "one", "claim": "original", "label": "SUPPORTED"}],
        response,
        "different-model",
    )
    assert rows[0]["predicted_label"] == "ERROR"


def test_dataset_validation_preserves_text_and_rejects_duplicate_ids(tmp_path):
    path = tmp_path / "claims.jsonl"
    case = {"id": "one", "claim": " original punctuation?! ", "label": "SUPPORTED"}
    path.write_text(json.dumps(case) + "\n", encoding="utf-8")
    assert load_cases(path) == [case]
    path.write_text((json.dumps(case) + "\n") * 2, encoding="utf-8")
    with pytest.raises(ValueError, match="Repeated"):
        load_cases(path)


@pytest.mark.parametrize("label", ["ABSTAIN", "ERROR", "unknown"])
def test_unknown_golden_labels_fail_instead_of_silently_scoring(tmp_path, label):
    path = tmp_path / "claims.jsonl"
    path.write_text(json.dumps({"id": "one", "claim": "original", "label": label}), encoding="utf-8")
    with pytest.raises(ValueError):
        load_cases(path)


def test_argument_receipts_are_scored_without_collapsing_multiple_claims():
    from pathlib import Path

    fixtures = json.loads((Path(__file__).parents[1] / "fixtures/jev/responses.json").read_text())
    checked_single = checked_abstention = False
    for receipt in fixtures.values():
        label, _ = prediction(receipt, receipt["submitted_text"])
        graph = receipt["argument"]
        if (graph["coverage"].get("model_assessment") != "complete" or graph["uncertainties"]
                or len(graph["statements"]) != 1 or graph["links"]
                or not receipt["claim_results"]):
            assert label == "ABSTAIN"
            checked_abstention = True
        else:
            assert label in {"SUPPORTED", "REFUTED", "NO_CONCLUSION", "ABSTAIN", "OUT_OF_SCOPE"}
            checked_single = True
    assert checked_single and checked_abstention


def test_argument_contract_mismatch_is_not_scored():
    from pathlib import Path

    receipt = next(iter(json.loads((Path(__file__).parents[1] / "fixtures/jev/responses.json").read_text()).values()))
    receipt["argument"]["submitted_text"] = "different source"
    with pytest.raises(ValueError):
        prediction(receipt, receipt["submitted_text"])
