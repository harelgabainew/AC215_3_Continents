"""HTTP service behavior with a synthetic FRED transport, never live FRED."""

import io
import json
import logging
import subprocess
import sys
from datetime import date

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient

from antagonist_contracts.ere import EREHistoricalRequest
from antagonist_ere import main as service
from antagonist_ere.logger import SafeJsonFormatter

VINTAGE = "2010-01-02"
SERIES = ("UNRATE", "CPIAUCSL", "INDPRO", "FEDFUNDS", "RSAFS", "BUSLOANS", "MCOILWTICO")
PAYLOAD = {"target": "UNRATE", "predictors": ["CPIAUCSL"]}


def fred_transport():
    """Ten years of monthly history in which UNRATE follows last month's CPIAUCSL."""
    rng = np.random.default_rng(815)
    values = {sid: 50 + rng.normal(size=120) for sid in SERIES}
    values["UNRATE"][1:] = 50 + 0.8 * (values["CPIAUCSL"][:-1] - 50) + rng.normal(scale=0.25, size=119)

    def fred(request):
        observations = [
            {"date": f"{2000 + i // 12:04d}-{i % 12 + 1:02d}-01", "value": str(value),
             "realtime_start": VINTAGE, "realtime_end": VINTAGE}
            for i, value in enumerate(values[request.url.params["series_id"]])
        ]
        return httpx.Response(200, json={
            "realtime_start": VINTAGE, "realtime_end": VINTAGE,
            "offset": 0, "count": len(observations), "observations": observations,
        })

    return httpx.MockTransport(fred)


def app(key="fixture-key"):
    return service.create_app(
        fred_api_key=key, fred_transport=fred_transport(), today=lambda: date.fromisoformat(VINTAGE),
    )


def test_health_readiness_and_a_completed_fit():
    client = TestClient(app())
    assert client.get("/api/v1/health").json() == {"status": "ok", "service": "ere"}
    assert client.get("/api/v2/ready").json() == {"ready": True, "mode": "on_demand"}
    response = client.post("/api/v2/relationships/analyze", json=PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert (body["status"], body["code"]) == ("completed", "diagnostic_completed")
    result = body["result"]
    assert set(result) == {"explanatory", "equation", "sample", "data_vintage"}
    [explanatory] = result["explanatory"]
    assert (explanatory["series_id"], explanatory["relevant"], explanatory["direction"]) == ("CPIAUCSL", True, "positive")
    assert result["equation"]["target"]["series_id"] == "UNRATE"
    assert result["equation"]["text"].startswith(f"{result['equation']['terms'][0]['series_id']}")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-request-id"]


def test_several_explanatory_series_enter_one_fit_and_replace_a_matching_control():
    client = TestClient(app())
    response = client.post("/api/v2/relationships/analyze",
                           json={"target": "UNRATE", "predictors": ["CPIAUCSL", "INDPRO"]})
    result = response.json()["result"]
    assert [item["series_id"] for item in result["explanatory"]] == ["CPIAUCSL", "INDPRO"]
    assert result["explanatory"][0]["relevant"] is True
    terms = [term["series_id"] for term in result["equation"]["terms"]]
    assert terms[:2] == ["UNRATE", "CPIAUCSL"] and terms.count("INDPRO") <= 1
    # Each series' relevance is exactly its presence in the final equation.
    assert all(item["relevant"] == (item["series_id"] in terms) for item in result["explanatory"])


@pytest.mark.parametrize(("predictors", "code"), [
    (["CPIAUCSL", "INDPRO", "FEDFUNDS", "RSAFS"], "too_many_predictors"),
    (["CPIAUCSL", "UNRATE"], "same_series"),
    (["CPIAUCSL", "CPIAUCSL"], "same_series"),
])
def test_invalid_explanatory_sets_are_typed_refusals(predictors, code):
    response = TestClient(app()).post("/api/v2/relationships/analyze",
                                      json={"target": "UNRATE", "predictors": predictors})
    assert (response.status_code, response.json()["status"], response.json()["code"]) == (200, "unsupported", code)


def test_without_a_fred_key_the_service_is_live_but_not_ready():
    client = TestClient(app(key=""))
    assert client.get("/api/v1/health").status_code == 200
    ready = client.get("/api/v2/ready")
    assert (ready.status_code, ready.json()) == (503, {"ready": False, "mode": "on_demand", "code": "fred_unconfigured"})
    response = client.post("/api/v2/relationships/analyze", json=PAYLOAD)
    assert (response.status_code, response.json()["code"], response.json()["result"]) == (503, "fred_unconfigured", None)


@pytest.mark.parametrize("path", ["/api/v1/ready", "/api/v1/capabilities", "/api/v1/relationships/analyze"])
def test_the_frozen_report_endpoints_are_gone(path):
    client = TestClient(app())
    response = client.post(path, json={}) if path.endswith("analyze") else client.get(path)
    assert response.status_code == 404


def test_invalid_input_is_sanitized_and_body_size_is_bounded():
    client = TestClient(app())
    response = client.post("/api/v2/relationships/analyze", json={**PAYLOAD, "private_extra": "private-input-marker"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert "private-input-marker" not in response.text
    response = client.post(
        "/api/v2/relationships/analyze",
        content=b"private-input-marker" + b"x" * service.MAX_BODY_BYTES,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"
    assert "private-input-marker" not in response.text


@pytest.fixture
def logs():
    """Capture every log line as the production JSON formatter writes it."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(SafeJsonFormatter("%(levelname)s %(name)s %(message)s", service="ere"))
    root = logging.getLogger()
    level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    yield stream
    root.removeHandler(handler)
    root.setLevel(level)


def lines(stream, message=None):
    parsed = [json.loads(line) for line in stream.getvalue().splitlines()]
    return [line for line in parsed if message is None or line["message"] == message]


def test_service_logs_caller_request_id_without_body_query_or_credentials(logs):
    client = TestClient(app())
    response = client.post(
        "/api/v2/relationships/analyze?token=private-query-marker",
        json={**PAYLOAD, "private_extra": "private-body-marker"},
        headers={"X-Request-ID": "api-request-42", "Authorization": "Bearer private-credential-marker"},
    )
    assert response.status_code == 422
    assert response.headers["x-request-id"] == "api-request-42"
    assert response.headers["cache-control"] == "no-store"
    [invalid] = lines(logs, "ere_request_invalid")
    assert (invalid["severity"], invalid["error_count"]) == ("WARNING", 1)
    [request] = lines(logs, "request_completed")
    assert (request["service"], request["severity"], request["levelname"]) == ("ere", "WARNING", "WARNING")
    assert (request["path"], request["status_code"]) == ("/api/v2/relationships/analyze", 422)
    assert request["duration_ms"] >= 0
    assert invalid["correlation_id"] == request["correlation_id"] == "api-request-42"
    for marker in ("private-body-marker", "private-query-marker", "private-credential-marker", "fixture-key"):
        assert marker not in logs.getvalue()


def test_unsafe_request_id_is_replaced_and_refusals_keep_headers(logs):
    client = TestClient(app())
    response = client.post(
        "/api/v2/relationships/analyze", content=b"x" * (service.MAX_BODY_BYTES + 1),
        headers={"Content-Type": "application/json", "X-Request-ID": "not safe!"},
    )
    assert response.status_code == 413
    request_id = response.headers["x-request-id"]
    assert request_id != "not safe!" and len(request_id) == 32
    assert response.headers["cache-control"] == "no-store"
    [request] = lines(logs, "request_completed")
    assert (request["correlation_id"], request["status_code"]) == (request_id, 413)
    assert "not safe!" not in logs.getvalue()


def test_probes_log_at_debug_and_completed_fits_are_logged(logs):
    client = TestClient(app())
    client.get("/api/v2/ready")
    client.get("/api/v1/health")
    assert [line["severity"] for line in lines(logs, "request_completed")] == ["DEBUG", "DEBUG"]
    client.post("/api/v2/relationships/analyze", json=PAYLOAD, headers={"X-Request-ID": "api-request-43"})
    [done] = lines(logs, "ere_live_analysis_completed")
    assert done == {**done, "severity": "INFO", "correlation_id": "api-request-43",
                    "target": "UNRATE", "predictors": ["CPIAUCSL"],
                    "status": "completed", "code": "diagnostic_completed"}
    assert "fixture-key" not in logs.getvalue()


def test_service_start_without_a_key_loads_no_scientific_or_acquisition_modules():
    script = """
import builtins
original=builtins.__import__
def guarded(name,*args,**kwargs):
    assert name.split('.')[0] not in {'numpy','pandas','scipy','statsmodels'}, name
    assert not name.startswith('antagonist_ml.ere'), name
    return original(name,*args,**kwargs)
builtins.__import__=guarded
from antagonist_ere.main import create_app
create_app(fred_api_key='')
"""
    completed = subprocess.run([sys.executable, "-I", "-c", script], capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr


def bridge(server):
    """Route the API client's HTTP request into the in-process service."""
    def send(request):
        assert (request.method, request.url.path) == ("POST", "/api/v2/relationships/analyze")
        response = server.post(request.url.path, content=request.content, headers={
            "Content-Type": "application/json", "X-Request-ID": request.headers.get("X-Request-ID", ""),
        })
        return httpx.Response(response.status_code, content=response.content, headers=response.headers)
    return httpx.MockTransport(send)


def test_real_service_response_passes_application_client_validation():
    from antagonist_api.ere_client import EREClient

    request = EREHistoricalRequest(
        analysis_id="analysis-1", link_id="L1", premise_statement_ids=["C1"],
        conclusion_statement_id="C2", **PAYLOAD,
    )
    response = EREClient("http://ere", transport=bridge(TestClient(app()))).analyze(request)
    assert (response.status, response.code) == ("completed", "diagnostic_completed")
    assert response.result.explanatory[0].relevant is True
    assert response.result.equation.target.series_id == "UNRATE"


def test_api_request_id_reaches_service_logs_through_the_client(logs):
    from antagonist_api.ere_client import EREClient
    from antagonist_api.logger import correlation_id_ctx

    request = EREHistoricalRequest(
        analysis_id="analysis-1", link_id="L1", premise_statement_ids=["C1"],
        conclusion_statement_id="C2", **PAYLOAD,
    )
    client = EREClient("http://ere", transport=bridge(TestClient(app())))
    token = correlation_id_ctx.set("api-request-44")
    try:
        assert client.analyze(request).status == "completed"
    finally:
        correlation_id_ctx.reset(token)
    [done] = lines(logs, "ere_live_analysis_completed")
    [served] = lines(logs, "request_completed")
    assert done["correlation_id"] == served["correlation_id"] == "api-request-44"
