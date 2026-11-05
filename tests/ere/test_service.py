"""HTTP service integration with verified synthetic bundles, never live FRED."""

import json
from pathlib import Path
import subprocess
import sys

import httpx
import pytest
from fastapi.testclient import TestClient

from antagonist_contracts import ERERequest, EREResponse
from antagonist_ere import main as service
from antagonist_ml.ere.artifacts import load_bundle
from tests.ml.test_ere_artifacts import synthetic_bundle

ROOT = Path(__file__).resolve().parents[2]


def request_payload(profile):
    return {
        "analysis_id": "analysis-1", "link_id": "L1",
        "premise_statement_id": "C1", "conclusion_statement_id": "C2",
        "profile_id": profile["profile_id"],
        "target": {"series_id": "UNRATE", "transform": "level"},
        "predictor": {"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"},
        "claim_window": {"start": "2020-01-01", "end": "2021-01-01"},
    }


def test_real_loader_service_exposes_exact_capability_and_completed_context(synthetic_bundle):
    directory, profile, report, manifest = synthetic_bundle
    client = TestClient(service.create_app(artifact_dir=directory))
    assert client.get("/api/v1/health").json() == {"status": "ok", "service": "ere"}
    ready = client.get("/api/v1/ready")
    assert ready.status_code == 200
    assert ready.json()["run_id"] == manifest["run_id"]
    capabilities = client.get("/api/v1/capabilities").json()
    assert capabilities["ready"]
    assert not capabilities["forecast_available"]
    assert not capabilities["causal_identification_available"]
    assert len(capabilities["profiles"]) == 1
    advertised = capabilities["profiles"][0]
    assert advertised["profile_id"] == profile["profile_id"]
    assert advertised["target"] == {"series_id": "UNRATE", "transform": "level"}
    assert advertised["predictor"] == {"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"}
    assert advertised["experimental"] and advertised["context_only"]
    response = client.post("/api/v1/relationships/analyze", json=request_payload(profile))
    assert response.status_code == 200
    parsed = EREResponse.model_validate(response.json())
    assert parsed.status == "completed"
    assert parsed.result.run_id == manifest["run_id"]
    assert parsed.result.snapshot_id == report["snapshot_id"]
    assert parsed.result.predictor_retained is False
    assert parsed.result.causal_status == "not_established"
    assert parsed.result.sample.nobs == 302
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-request-id"]


@pytest.mark.parametrize("failure", ["missing", "tampered"])
def test_missing_or_corrupt_artifact_keeps_liveness_but_not_readiness(synthetic_bundle, failure):
    directory, profile, _, _ = synthetic_bundle
    if failure == "missing":
        directory = directory / "private-path-must-not-leak"
    else:
        (directory / "report.json").write_text('{"secret": "must-not-leak"}')
    client = TestClient(service.create_app(artifact_dir=directory))
    assert client.get("/api/v1/health").status_code == 200
    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    assert not response.json()["ready"]
    assert str(directory) not in response.text
    capabilities = client.get("/api/v1/capabilities").json()
    assert capabilities["profiles"] == []
    response = client.post("/api/v1/relationships/analyze", json=request_payload(profile))
    parsed = EREResponse.model_validate(response.json())
    assert response.status_code == 503
    assert parsed.status == "unavailable"
    assert parsed.result is None
    assert parsed.analysis_id == "analysis-1"
    assert "must-not-leak" not in response.text


@pytest.mark.parametrize(("mutation", "code"), [
    ("yoy", "metric_mismatch"),
    ("reverse", "metric_mismatch"),
    ("profile", "profile_not_available"),
    ("before", "period_out_of_scope"),
    ("after", "period_out_of_scope"),
])
def test_incompatible_requests_are_typed_unsupported_not_false(synthetic_bundle, mutation, code):
    directory, profile, _, _ = synthetic_bundle
    payload = request_payload(profile)
    if mutation == "yoy":
        payload["predictor"]["transform"] = "yoy"
    elif mutation == "reverse":
        payload["target"], payload["predictor"] = payload["predictor"], payload["target"]
    elif mutation == "profile":
        payload["profile_id"] = "unreleased-profile"
    elif mutation == "before":
        payload["claim_window"]["start"] = "2000-01-01"
    else:
        payload["claim_window"]["end"] = "2026-01-01"
    response = TestClient(service.create_app(artifact_dir=directory)).post(
        "/api/v1/relationships/analyze", json=payload
    )
    assert response.status_code == 200
    parsed = EREResponse.model_validate(response.json())
    assert parsed.status == "unsupported"
    assert parsed.code == code
    assert parsed.result is None
    assert parsed.profile_id == payload["profile_id"]


def test_invalid_input_is_sanitized_and_body_size_is_bounded(synthetic_bundle):
    directory, profile, _, _ = synthetic_bundle
    client = TestClient(service.create_app(artifact_dir=directory))
    payload = request_payload(profile)
    payload["private_extra"] = "private-input-marker"
    response = client.post("/api/v1/relationships/analyze", json=payload)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert "private-input-marker" not in response.text
    response = client.post(
        "/api/v1/relationships/analyze",
        content=b"private-input-marker" + b"x" * service.MAX_BODY_BYTES,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"
    assert "private-input-marker" not in response.text


def test_loaded_report_is_reused_until_restart_even_if_disk_changes(synthetic_bundle):
    directory, profile, _, _ = synthetic_bundle
    loads = []

    def counted_loader(path):
        loads.append(path)
        return load_bundle(path)

    client = TestClient(service.create_app(artifact_dir=directory, loader=counted_loader))
    original = client.post("/api/v1/relationships/analyze", json=request_payload(profile)).json()
    (directory / "report.json").write_text("corrupt-after-start")
    repeated = client.post("/api/v1/relationships/analyze", json=request_payload(profile)).json()
    assert repeated == original
    assert len(loads) == 1
    restarted = TestClient(service.create_app(artifact_dir=directory))
    assert restarted.get("/api/v1/ready").status_code == 503


def test_service_logs_status_and_server_request_id_without_body_or_paths(synthetic_bundle, caplog):
    directory, profile, _, _ = synthetic_bundle
    client = TestClient(service.create_app(artifact_dir=directory))
    payload = request_payload(profile)
    payload["private_extra"] = "private-body-marker"
    service.LOGGER.addHandler(caplog.handler)
    try:
        response = client.post(
            "/api/v1/relationships/analyze?token=private-query-marker", json=payload,
            headers={"X-Request-ID": "untrusted-caller-request-id"},
        )
    finally:
        service.LOGGER.removeHandler(caplog.handler)
    records = [json.loads(record.getMessage()) for record in caplog.records
               if record.name == service.LOGGER.name]
    assert len(records) == 1
    event = records[0]
    assert event["event"] == "ere_request"
    assert event["status"] == 422
    assert event["request_id"] == response.headers["x-request-id"]
    assert event["duration_ms"] >= 0
    encoded = json.dumps(records)
    for marker in ("private-body-marker", "private-query-marker", "untrusted-caller-request-id", str(directory)):
        assert marker not in encoded


def test_service_load_needs_no_scientific_or_acquisition_modules(synthetic_bundle):
    script = """
import builtins,sys
original=builtins.__import__
def guarded(name,*args,**kwargs):
    assert name.split('.')[0] not in {'numpy','pandas','scipy','statsmodels'}, name
    assert name not in {'antagonist_ml.ere.history','antagonist_ml.ere.runner','antagonist_ml.ere.selection'}, name
    return original(name,*args,**kwargs)
builtins.__import__=guarded
from antagonist_ere.main import create_app
assert create_app(artifact_dir=sys.argv[1]).state.result is not None
"""
    completed = subprocess.run(
        [sys.executable, "-I", "-c", script, str(synthetic_bundle[0])],
        capture_output=True, text=True,
    )
    assert completed.returncode == 0, completed.stderr


def test_real_service_response_passes_application_client_validation(synthetic_bundle):
    from antagonist_api.ere_client import EREClient

    directory, profile, report, manifest = synthetic_bundle
    server = TestClient(service.create_app(artifact_dir=directory))

    def bridge(request):
        assert request.method == "POST"
        assert request.url.path == "/api/v1/relationships/analyze"
        response = server.post(request.url.path, content=request.content,
                               headers={"Content-Type": "application/json"})
        return httpx.Response(response.status_code, content=response.content, headers=response.headers)

    client = EREClient("http://ere", transport=httpx.MockTransport(bridge))
    request = ERERequest.model_validate(request_payload(profile))
    response = client.analyze(request)
    assert response.status == "completed"
    assert response.link_id == "L1"
    assert response.result.run_id == manifest["run_id"]
    assert response.result.snapshot_id == report["snapshot_id"]
