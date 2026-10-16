"""Model loading, scope, failure behavior and API integration without networking."""

import json
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
from antagonist_ml.catalog import CATALOG
from antagonist_ml.features import (
    DIMENSION,
    FEATURE_VERSION,
    EmbeddingClient,
    FeatureUnavailable,
)
from antagonist_ml.data.dataset import content_hash, REJECT
from antagonist_ml.baseline.classifier_baseline import subject_in_scope
from antagonist_ml.inference.loader import load_selector
from antagonist_ml.inference.grounding import ClaimGrounder
from antagonist_api.main import create_app
from antagonist_api.orchestration.analysis_pipeline import AnalysisPipeline


def artifact():
    return {
        "format_version": 1,
        "labels": ["UNRATE", "PAYEMS", "CPIAUCSL", REJECT],
        "weights": [[0.0] * DIMENSION for _ in range(4)],
        "intercept": [10, 0, 0, 0],
        "dimension": DIMENSION,
        "feature_version": FEATURE_VERSION,
        "embedding_revision": CATALOG["embedding_revision"],
        "catalog_fingerprint": CATALOG["fingerprint"],
        "catalog_policy_version": CATALOG["version"],
        "threshold": 0.5,
        "margin": 0.1,
    }


def write_artifact(path, value):
    value = {**value, "model_version": "linear-series-" + content_hash(value)[:16]}
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.mark.parametrize(
    "field,value",
    [
        ("dimension", 2),
        ("feature_version", "wrong"),
        ("embedding_revision", "wrong"),
        ("catalog_fingerprint", "wrong"),
        ("catalog_policy_version", "wrong"),
        ("labels", ["UNRATE"]),
        ("weights", [[1.0]]),
        ("intercept", [0]),
        ("threshold", 1.5),
        ("margin", -1),
    ],
)
def test_loader_rejects_incompatible_artifact(tmp_path, field, value):
    path = tmp_path / "model.json"
    write_artifact(path, {**artifact(), field: value})
    with pytest.raises(ValueError, match="incompatible"):
        load_selector(path)


def test_loader_checks_checksum_and_missing_file(tmp_path):
    path = tmp_path / "model.json"
    with pytest.raises(ValueError):
        load_selector(path)
    write_artifact(path, artifact())
    body = json.loads(path.read_text())
    body["intercept"][0] = 5
    path.write_text(json.dumps(body))
    with pytest.raises(ValueError):
        load_selector(path)


@pytest.mark.parametrize(
    "subject",
    [
        "California unemployment rate",
        "U.S. youth unemployment rate",
        "U.S. male unemployment rate",
        "U.S. not seasonally adjusted unemployment rate",
        "unemployment rate",
        "U.S. unemployment rate excluding California",
        "first estimate of U.S. unemployment rate",
        "U.S. unemployment rate and consumer price index",
        "U.S. unemployment count",
        "U.S. urban consumers unemployment rate",
        "U.S. unemployment rate 16",
    ],
)
def test_scope_guards_preserve_population_and_meaning(subject):
    assert not subject_in_scope(subject, "UNRATE")


def test_exported_selector_and_real_pipeline(tmp_path, candidate, observations):
    path = tmp_path / "model.json"
    write_artifact(path, artifact())
    encoder = Mock()
    encoder.encode.return_value = [[1.0] + [0.0] * (DIMENSION - 1)]
    selector = load_selector(path, encoder)
    retriever, client = Mock(), Mock()
    # Simulate the semantic search missing UNRATE. The selected ID is resolved
    # through the real retrieval interface before a verdict is allowed.
    retriever.retrieve.side_effect = [[], [candidate]]
    client.observations.return_value = observations
    pipeline = AnalysisPipeline(retriever, client, ClaimGrounder(selector=selector))
    text = "U.S. headline unemployment rate increased from May 2024 to June 2024."
    response = pipeline.analyze(text)
    result = response.claim_results[0]
    assert result.verdict == "SUPPORTED"
    assert result.grounding.implementation == "trained_model"
    assert result.grounding.version == selector.version
    assert result.selected_series == candidate
    assert retriever.retrieve.call_args_list[1].args == ("UNRATE",)


def test_model_cannot_override_explicit_ids(candidate):
    selector = Mock()
    result = ClaimGrounder(selector=selector).ground(
        "UNRATE increased from May 2024 to June 2024.", [candidate]
    )
    assert result.series_id == "UNRATE"
    selector.select.assert_not_called()


def test_missing_artifact_fails_readiness_without_silent_rule_fallback(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("GROUNDING_MODEL_PATH", str(tmp_path / "absent.json"))
    app = TestClient(create_app(AnalysisPipeline(Mock(), Mock())))
    assert app.get("/api/v1/health").status_code == 200
    assert app.get("/api/v1/ready").status_code == 503


def test_embedding_outage_is_not_a_verdict(candidate):
    selector, retriever = Mock(), Mock()
    selector.version = "test-version"
    selector.select.side_effect = FeatureUnavailable("Encoder unavailable")
    retriever.retrieve.return_value = [candidate]
    pipeline = AnalysisPipeline(retriever, Mock(), ClaimGrounder(selector=selector))
    app = TestClient(create_app(pipeline))
    response = app.post(
        "/api/v1/analyze",
        json={
            "text": "U.S. headline unemployment rate increased from May 2024 to June 2024."
        },
    )
    assert response.status_code == 503 and "claim_results" not in response.json()


def test_bad_feature_revision_is_rejected(monkeypatch):
    import httpx

    monkeypatch.setattr(
        httpx,
        "post",
        lambda *a, **k: httpx.Response(
            200,
            request=httpx.Request("POST", "http://localhost/embed"),
            json={"embedding_revision": "wrong"},
        ),
    )
    with pytest.raises(FeatureUnavailable):
        EmbeddingClient().encode(["U.S. unemployment rate"])


def test_null_artifact_is_reported_as_invalid(tmp_path):
    path = tmp_path / "model.json"
    path.write_text("null")
    with pytest.raises(ValueError, match="incompatible"):
        load_selector(path)
