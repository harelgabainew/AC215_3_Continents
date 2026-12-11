# API logs timings and outcomes but never the claim text.
import hashlib
import io
import json
import logging
from unittest.mock import Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.logger import (
    REQUEST_ID_HEADER,
    SafeJsonFormatter,
    correlation_id_ctx,
    setup_logging,
)
from antagonist_api.main import create_app
from antagonist_api.observations import ObservationClient
from antagonist_api.retrieval import SeriesRetriever
from tests.reference.analysis_pipeline import AnalysisPipeline
from tests.reference.grounding import EXAMPLE


@pytest.fixture
def logs():
    """Capture every log line as the production JSON formatter writes it."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(
        SafeJsonFormatter("%(levelname)s %(name)s %(message)s", service="api")
    )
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


@pytest.fixture
def pipeline(candidate, observations):
    retriever = Mock()
    retriever.retrieve.return_value = [candidate]
    client = Mock()
    client.observations.return_value = observations
    return AnalysisPipeline(retriever, client)


def test_analysis_logs_outcome_and_timings_without_claim_text(pipeline, logs):
    api = TestClient(create_app(pipeline))
    response = api.post(
        "/api/v1/analyze",
        json={"text": EXAMPLE, "input_type": "single_claim"},
        headers={REQUEST_ID_HEADER: "req-123"},
    )
    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER] == "req-123"
    [done] = lines(logs, "analysis_completed")
    assert done["service"] == "api"
    assert done["correlation_id"] == "req-123"
    assert done["analysis_id"] == response.json()["analysis_id"]
    assert done["claim_sha256"] == hashlib.sha256(EXAMPLE.encode()).hexdigest()
    assert done["claim_chars"] == len(EXAMPLE)
    assert done["verdict"] == response.json()["claim_results"][0]["verdict"]
    assert done["series_id"] == "UNRATE"
    assert {"retrieval_ms", "observations_ms", "duration_ms"} <= done.keys()
    [request] = lines(logs, "request_completed")
    assert request["levelname"] == request["severity"] == "INFO"
    assert (request["method"], request["path"], request["status_code"]) == (
        "POST",
        "/api/v1/analyze",
        200,
    )
    assert request["correlation_id"] == "req-123"
    assert EXAMPLE not in logs.getvalue()


def test_unsafe_request_id_is_replaced(pipeline, logs):
    api = TestClient(create_app(pipeline))
    response = api.get("/api/v1/examples", headers={REQUEST_ID_HEADER: "not safe!"})
    request_id = response.headers[REQUEST_ID_HEADER]
    assert request_id != "not safe!" and len(request_id) == 32
    assert lines(logs, "request_completed")[0]["correlation_id"] == request_id


def test_probes_log_only_at_debug(pipeline, logs):
    TestClient(create_app(pipeline)).get("/api/v1/health")
    assert lines(logs, "request_completed")[0]["levelname"] == "DEBUG"


def test_dependency_failure_logs_stage_and_error(pipeline, logs):
    pipeline.observations.observations.side_effect = DependencyUnavailable(
        "FRED could not return valid observations."
    )
    response = TestClient(create_app(pipeline)).post(
        "/api/v1/analyze", json={"text": EXAMPLE, "input_type": "single_claim"}
    )
    assert response.status_code == 503
    assert lines(logs, "analysis_failed")[0]["stage"] == "observations"
    assert lines(logs, "dependency_unavailable")[0]["levelname"] == "ERROR"
    request = lines(logs, "request_completed")[0]
    assert (request["levelname"], request["status_code"]) == ("ERROR", 503)
    assert EXAMPLE not in logs.getvalue()


def test_unhandled_error_is_logged_with_traceback_and_still_raised(pipeline, logs):
    pipeline.retriever.retrieve.side_effect = RuntimeError("boom")
    api = TestClient(create_app(pipeline))
    with pytest.raises(RuntimeError, match="boom"):
        api.post(
            "/api/v1/analyze",
            json={"text": EXAMPLE, "input_type": "single_claim"},
            headers={REQUEST_ID_HEADER: "req-500"},
        )
    [failed] = lines(logs, "request_failed")
    assert (failed["error_type"], failed["status_code"]) == ("RuntimeError", 500)
    assert failed["correlation_id"] == "req-500"
    assert "boom" in failed["exc_info"]


def test_rag_search_forwards_request_id(monkeypatch):
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs)
        return httpx.Response(200, json=[], request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    token = correlation_id_ctx.set("req-9")
    try:
        SeriesRetriever("http://rag").retrieve("claim")
    finally:
        correlation_id_ctx.reset(token)
    assert calls[0]["headers"] == {REQUEST_ID_HEADER: "req-9"}


def test_fred_failure_never_logs_api_key(monkeypatch, claim, logs):
    def get(url, **kwargs):
        request = httpx.Request("GET", url, params=kwargs["params"])
        return httpx.Response(500, request=request)

    monkeypatch.setattr("antagonist_api.observations.observation_get", get)
    with pytest.raises(DependencyUnavailable):
        ObservationClient("top-secret-key").observations(claim)
    [failed] = lines(logs, "fred_request_failed")
    assert (failed["series_id"], failed["status_code"]) == ("UNRATE", 500)
    assert failed["error_type"] == "HTTPStatusError"
    assert "top-secret-key" not in logs.getvalue()


@pytest.fixture
def clean_root_logger():
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    uvicorn = logging.getLogger("uvicorn")
    uvicorn_handlers, uvicorn_propagate = list(uvicorn.handlers), uvicorn.propagate
    yield root
    root.handlers[:] = handlers
    root.setLevel(level)
    uvicorn.handlers[:] = uvicorn_handlers
    uvicorn.propagate = uvicorn_propagate


def test_setup_routes_uvicorn_through_one_json_handler(clean_root_logger, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "warning")
    logging.getLogger("uvicorn").addHandler(logging.NullHandler())
    logging.getLogger("uvicorn").propagate = False
    setup_logging("api")
    [handler] = clean_root_logger.handlers
    assert isinstance(handler.formatter, SafeJsonFormatter)
    assert clean_root_logger.level == logging.WARNING
    assert logging.getLogger("uvicorn").handlers == []
    assert logging.getLogger("uvicorn").propagate is True


def test_setup_silences_http_client_request_urls(clean_root_logger, monkeypatch):
    # FRED request URLs include api_key; httpx would log them at INFO.
    monkeypatch.setenv("LOG_LEVEL", "debug")
    setup_logging("api")
    for name in ("httpx", "httpcore"):
        assert not logging.getLogger(name).isEnabledFor(logging.INFO)
