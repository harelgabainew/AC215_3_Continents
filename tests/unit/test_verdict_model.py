"""Evidence features, labels, split isolation and shadow-mode boundaries."""

import json
from fractions import Fraction
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.main import create_app
from antagonist_api.orchestration.analysis_pipeline import AnalysisPipeline
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_ml.catalog import CATALOG
from antagonist_ml.data.dataset import content_hash
from antagonist_ml.data.verdict_dataset import audit, generate, read_verdict_dataset
from antagonist_ml.inference.grounding import ClaimGrounder, EXAMPLE
from antagonist_ml.verdict import (
    FEATURE_NAMES,
    FEATURE_VERSION,
    LABELS,
    evidence_features,
    load_verdict_model,
    rounded_fraction,
    scope_features,
)


def artifact():
    return {
        "format_version": 1,
        "feature_version": FEATURE_VERSION,
        "features": list(FEATURE_NAMES),
        "labels": sorted(LABELS),
        "catalog_fingerprint": CATALOG["fingerprint"],
        "catalog_policy_version": CATALOG["version"],
        "nodes": [{"feature": -1, "scores": [0, 0, 1, 0]}],
    }


def save(path, body):
    path.write_text(
        json.dumps(
            {**body, "model_version": "tree-verdict-" + content_hash(body)[:16]}
        ),
        encoding="utf-8",
    )


def test_reference_labels_agree_with_exact_verifier_and_saved_generation():
    rows = read_verdict_dataset()
    assert rows == generate()
    report = audit(rows)
    assert [report[s]["families"] for s in ("train", "validation", "test")] == [8, 2, 2]
    for row in rows:
        result = QuantitativeVerifier().verify(row.claim, row.observations)
        if row.label in ("SUPPORTED", "REFUTED"):
            assert result.verdict == row.label, row.example_id
        elif row.label == "NO_CONCLUSION":
            assert result.calculation is None and not any(scope_features(row.claim)), (
                row.example_id
            )
        else:
            assert result.calculation is None and any(scope_features(row.claim)), (
                row.example_id
            )
        if row.evidence_origin == "synthetic" and row.observations:
            assert all(
                o.source.startswith("Synthetic") and o.source_url is None
                for o in row.observations
            )


@pytest.mark.parametrize(
    "field", ["family_id", "source_pair", "example_id", "text", "observations"]
)
def test_verdict_dataset_rejects_split_leakage(field):
    rows = read_verdict_dataset()
    held_out = next(r for r in rows if r.split == "test")
    if field == "text":
        held_out.claim.claim_text = rows[0].claim.claim_text
    else:
        setattr(held_out, field, getattr(rows[0], field))
    with pytest.raises(ValueError):
        audit(rows)


def test_exact_features_preserve_tiny_direction_changes(claim, observations):
    observations[1].value = "3.90000000000000000000000000001"
    vector = evidence_features(claim, observations, calculation_available=True)
    assert dict(zip(FEATURE_NAMES, vector))["observed_change_sign"] == 1
    opposite = claim.model_copy(update={"operator": "lower"})
    flipped = evidence_features(opposite, observations, calculation_available=True)
    # Numerical evidence does not change when the assertion changes direction.
    assert vector[-3:] == flipped[-3:]
    assert vector != flipped


@pytest.mark.parametrize(
    "number,places,expected",
    [("1.005", 2, "1.01"), ("-1.005", 2, "-1.01"), ("0.0000005", 6, "0.000001")],
)
def test_exact_half_up_features(number, places, expected):
    assert rounded_fraction(Fraction(number), places) == Fraction(expected)


def test_unclear_claim_is_not_automatically_out_of_scope():
    grounder = ClaimGrounder()
    for text in (
        "Unemployment went up recently.",
        "An unknown economic series increased.",
    ):
        assert not any(scope_features(grounder.ground(text, [])))
    assert any(
        scope_features(grounder.ground("Policy caused unemployment to rise.", []))
    )
    assert any(scope_features(grounder.ground("UNRATE will increase next year.", [])))
    assert any(
        scope_features(
            grounder.ground("GDP annual average increased from 2023 to 2024.", [])
        )
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("feature_version", "wrong"),
        ("features", []),
        ("labels", ["UNRATE"]),
        ("catalog_fingerprint", "wrong"),
        ("nodes", []),
        ("nodes", [{"feature": 0, "threshold": 0, "left": 0, "right": 0}]),
        ("nodes", [{"feature": -1, "scores": [0, 0, float("nan"), 0]}]),
    ],
)
def test_invalid_verdict_artifacts_rejected(tmp_path, field, value):
    path = tmp_path / "model.json"
    save(path, {**artifact(), field: value})
    with pytest.raises(ValueError, match="incompatible"):
        load_verdict_model(path)


def test_shadow_prediction_cannot_override_exact_verdict(
    tmp_path, candidate, observations
):
    path = tmp_path / "model.json"
    save(path, artifact())  # Deliberately always predicts REFUTED.
    model = load_verdict_model(path)
    retriever, client = Mock(), Mock()
    retriever.retrieve.return_value = [candidate]
    client.observations.return_value = observations
    app = TestClient(
        create_app(AnalysisPipeline(retriever, client, ClaimGrounder(), model))
    )
    body = app.post("/api/v1/analyze", json={"text": EXAMPLE}).json()
    result = body["claim_results"][0]
    assert body["model_version"] == model.version
    assert result["verdict"] == "SUPPORTED"
    assert result["verdict_model"] == {
        "verdict": "REFUTED",
        "model_version": model.version,
        "mode": "shadow",
    }
    client.observations.side_effect = DependencyUnavailable("FRED unavailable")
    response = app.post("/api/v1/analyze", json={"text": EXAMPLE})
    assert response.status_code == 503 and "claim_results" not in response.json()


def test_missing_verdict_artifact_fails_readiness(monkeypatch, tmp_path):
    monkeypatch.setenv("VERDICT_MODEL_PATH", str(tmp_path / "missing.json"))
    app = TestClient(create_app(AnalysisPipeline(Mock(), Mock(), ClaimGrounder())))
    assert app.get("/api/v1/health").status_code == 200
    assert app.get("/api/v1/ready").status_code == 503
