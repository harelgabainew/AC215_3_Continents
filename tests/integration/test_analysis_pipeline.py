# Integration: API, parser and verifier together; only external services faked.
"""API, parser and verifier together; only the two external services are mocked."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.main import create_app
from tests.reference.analysis_pipeline import AnalysisPipeline
from tests.reference.grounding import EXAMPLE


@pytest.fixture
def setup(candidate, observations):
    retriever = Mock()
    retriever.retrieve.return_value = [candidate]
    client = Mock()
    client.observations.return_value = observations
    pipeline = AnalysisPipeline(retriever, client)
    return TestClient(create_app(pipeline)), retriever, client


def test_full_request_preserves_text_evidence_and_provenance(setup):
    api, retriever, observations = setup
    response = api.post(
        "/api/v1/analyze", json={"text": EXAMPLE, "input_type": "single_claim"}
    )
    assert response.status_code == 200
    body = response.json()
    result = body["claim_results"][0]
    assert body["execution_mode"] == "live"
    assert body["snapshot_id"] is None
    assert result["claim"]["claim_text"] == EXAMPLE
    assert result["verdict"] == "SUPPORTED"
    assert result["calculation"]["result"] == "0.2"
    assert result["grounding"]["implementation"] == "rule_baseline"
    retriever.retrieve.assert_called_once_with(EXAMPLE)
    observations.observations.assert_called_once()
    readiness = api.get("/api/v1/ready").json()
    assert readiness["ready"] is True
    assert set(readiness["natural_language_series"]) == {
        "UNRATE", "PAYEMS", "CPIAUCSL", "DGS30"
    }


def test_opposite_claim_is_refuted(setup):
    api, _, _ = setup
    result = api.post(
        "/api/v1/analyze", json={"text": EXAMPLE.replace("increased", "decreased")}
    ).json()
    assert result["claim_results"][0]["verdict"] == "REFUTED"


@pytest.mark.parametrize(
    "text",
    [
        "GDP increased from May 2024 to June 2024.",
        "The U.S. unemployment rate increased from 2023 to 2024.",
        "UNRATE increased from June 2024 to May 2024.",
    ],
)
def test_unsupported_claim_never_fetches_numbers(setup, text):
    api, _, observations = setup
    response = api.post("/api/v1/analyze", json={"text": text})
    assert response.status_code == 200
    assert response.json()["claim_results"][0]["verdict"] not in (
        "SUPPORTED",
        "REFUTED",
    )
    observations.observations.assert_not_called()


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"text": ""},
        {"text": "  "},
        {"text": "a" * 8001},
        {"text": 123},
        {"text": EXAMPLE, "unexpected": True},
    ],
)
def test_request_validation(setup, body):
    api, retriever, _ = setup
    assert api.post("/api/v1/analyze", json=body).status_code == 422
    retriever.retrieve.assert_not_called()


def test_discussion_not_implemented(setup):
    api, retriever, _ = setup
    assert (
        api.post(
            "/api/v1/analyze", json={"text": EXAMPLE, "input_type": "discussion"}
        ).status_code
        == 501
    )
    retriever.retrieve.assert_not_called()


@pytest.mark.parametrize("dependency", ["retrieval", "observations"])
def test_service_failure_is_503_never_a_verdict(setup, dependency):
    api, retriever, observations = setup
    if dependency == "retrieval":
        retriever.retrieve.side_effect = DependencyUnavailable("Retrieval unavailable.")
    else:
        observations.observations.side_effect = DependencyUnavailable(
            "FRED unavailable."
        )
    response = api.post("/api/v1/analyze", json={"text": EXAMPLE})
    assert response.status_code == 503
    assert "claim_results" not in response.json()
    assert api.get("/api/v1/ready").status_code == 503
    assert api.get("/api/v1/health").status_code == 200


def test_missing_data_is_abstention_not_outage(setup):
    api, _, observations = setup
    observations.observations.return_value = []
    response = api.post("/api/v1/analyze", json={"text": EXAMPLE})
    assert response.status_code == 200
    assert response.json()["claim_results"][0]["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert api.get("/api/v1/ready").status_code == 503


def test_neural_ranking_cannot_resolve_unreviewed_wording_or_change_verdict(setup):
    from antagonist_contracts import RerankingInfo
    api, retriever, observations = setup
    retriever.retrieve.return_value[0].reranking = RerankingInfo(
        status="applied", model_version="cross-encoder-test", policy_version="test",
        score=1000, original_rank=3, rank=1,
    )
    body = api.post("/api/v1/analyze", json={"text": EXAMPLE.replace("increased", "decreased")}).json()
    assert body["model_version"] == "cross-encoder-test"
    assert body["claim_results"][0]["verdict"] == "REFUTED"
    assert "verdict_model" not in body["claim_results"][0]
    observations.observations.reset_mock()
    body = api.post("/api/v1/analyze", json={"text": "U.S. overall civilian jobless rate increased from May 2024 to June 2024."}).json()
    assert body["claim_results"][0]["claim"]["unresolved_fields"] == ["series_id"]
    assert body["claim_results"][0]["verdict"] is None
    observations.observations.assert_not_called()


def test_reranker_failure_warns_without_changing_deterministic_verdict(setup):
    from antagonist_contracts import RerankingInfo
    api, retriever, _ = setup
    retriever.retrieve.return_value[0].reranking = RerankingInfo(
        status="failed", model_version="cross-encoder-test", policy_version="test", original_rank=1, rank=1,
    )
    body = api.post("/api/v1/analyze", json={"text": EXAMPLE}).json()
    assert body["model_version"] is None
    assert "original retrieval order" in body["warnings"][0]
    assert body["claim_results"][0]["verdict"] == "SUPPORTED"
