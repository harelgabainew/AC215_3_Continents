# LIVE, opt-in: the local Compose services are up.
"""Opt-in live smoke test of the local Compose stack: web, API, RAG and optional ERE.

Start the stack first (``docker compose up --build -d``), then run with
``ANTAGONIST_LIVE_TESTS=1``. Without that variable every test is skipped and no
network access happens, including at import and collection time.

Liveness is checked separately from readiness: web ``/healthz`` and API
``/api/v1/health`` only show the process answers; API ``/api/v1/ready`` runs a
small live Jev/RAG/FRED analysis and RAG ``/ready`` checks the complete index.
A not-ready service must answer 503 with ``ready: false`` and never 200.

Default addresses are the host ports in ``compose.yaml`` and can be overridden:
ANTAGONIST_BASE_URL (web, 5175), ANTAGONIST_API_URL (8002), ANTAGONIST_RAG_URL
(8001). ERE publishes no host port, so ANTAGONIST_ERE_URL (for example from a
port-forward or an override file) must be set to run its test.
"""

import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        os.getenv("ANTAGONIST_LIVE_TESTS") != "1",
        reason="Start Docker, then opt in with ANTAGONIST_LIVE_TESTS=1",
    ),
]

ROOT = Path(__file__).resolve().parents[2]
SECRET_NAME = re.compile(
    r"""(?:FRED|JEV)_API_KEY|API_KEY["']?\s*[=:]|BEGIN [A-Z ]*PRIVATE KEY""", re.I
)
SECRET_ENV_KEY = re.compile(r"(?:KEY|TOKEN|SECRET|PASSWORD)$")
MIN_SECRET_LENGTH = 8  # shorter values would match ordinary text by accident


def _url(variable, default):
    return os.getenv(variable, default).rstrip("/")


def _web():
    return _url("ANTAGONIST_BASE_URL", "http://127.0.0.1:5175")


def _api():
    return _url("ANTAGONIST_API_URL", "http://127.0.0.1:8002")


def _rag():
    return _url("ANTAGONIST_RAG_URL", "http://127.0.0.1:8001")


def _get(url, timeout=15):
    """Return (status, content type, body text); HTTP errors are returned, not raised."""
    try:
        with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=timeout) as response:
            status, headers, body = response.status, response.headers, response.read()
    except HTTPError as error:
        status, headers, body = error.code, error.headers, error.read()
    return status, headers.get("Content-Type", ""), body.decode("utf-8", "replace")


def _get_json(url, timeout=15):
    status, content_type, text = _get(url, timeout)
    assert "json" in content_type, f"{url} answered {status} with {content_type!r}, not JSON"
    return status, json.loads(text), text


def _configured_secrets():
    """Secret values from the environment and the ignored root .env; never printed."""
    values = {}
    for name, value in os.environ.items():
        if SECRET_ENV_KEY.search(name):
            values[name] = value
    env_file = ROOT / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8", errors="replace").splitlines():
            name, separator, value = line.partition("=")
            name = name.strip().removeprefix("export ").strip()
            if separator and SECRET_ENV_KEY.search(name):
                values.setdefault(name, value.strip().strip("'\""))
    return {name: value for name, value in values.items() if len(value) >= MIN_SECRET_LENGTH}


def _describe(status, text):
    """HTTP status and a short body for assertion messages, with secret values removed."""
    for value in _configured_secrets().values():
        text = text.replace(value, "[redacted]")
    return f"HTTP {status}: {text[:300]!r}"


def _assert_no_secrets(where, text):
    # Report only the variable name, never the value.
    leaked = [name for name, value in _configured_secrets().items() if value in text]
    assert not leaked, f"{where} contains the configured value of: {', '.join(sorted(leaked))}"
    assert not SECRET_NAME.search(text), f"{where} mentions a secret variable name or private key"


def test_web_liveness_and_frontend():
    status, content_type, text = _get(f"{_web()}/healthz")
    assert status == 200 and text.strip() == "ok" and "text/plain" in content_type
    status, content_type, page = _get(f"{_web()}/")
    assert status == 200 and "text/html" in content_type and "<html" in page.lower()
    _assert_no_secrets("web index page", page)


def test_api_health_is_liveness_only_and_reaches_through_web_proxy():
    for base in (_api(), f"{_web()}"):
        status, body, text = _get_json(f"{base}/api/v1/health")
        assert status == 200 and body == {"status": "ok"}, base
        _assert_no_secrets(f"{base}/api/v1/health", text)


def test_rag_ready_reports_complete_index_and_reranker_status():
    status, body, text = _get_json(f"{_rag()}/ready", timeout=60)
    if status == 503:
        # The documented not-ready shape; the stack is up but ingestion is incomplete.
        assert body["ready"] is False and body["reason"]
        pytest.fail(f"RAG is up but not ready: {body['reason']}")
    assert status == 200 and body["ready"] is True
    assert isinstance(body["count"], int) and body["count"] > 0
    assert isinstance(body["chunk_count"], int) and body["chunk_count"] >= body["count"]
    for key in ("document_version", "embedding_revision", "catalog_fingerprint"):
        assert body[key], key
    reranker = body["reranker"]
    assert reranker["mode"] in {"off", "shadow", "active"}
    assert isinstance(reranker["available"], bool) and reranker["policy_version"]
    _assert_no_secrets("RAG /ready", text)


def test_api_ready_is_separate_from_health_and_never_ready_with_a_failure():
    # Runs a small live Jev/RAG/FRED analysis, so allow the proxy's 330 second ceiling.
    status, body, text = _get_json(f"{_api()}/api/v1/ready", timeout=330)
    assert body.get("ready") is (status == 200), f"/ready shape contradicts status; {_describe(status, text)}"
    assert body.get("mode") == "live", _describe(status, text)
    if status != 200:
        assert status == 503 and body.get("reason"), _describe(status, text)
        pytest.fail(f"API is live but not ready: {body['reason']}")
    assert isinstance(body["series_count"], int) and body["series_count"] > 0
    assert isinstance(body["natural_language_series"], list)
    assert all(isinstance(key, str) and key for key in body["natural_language_series"])
    _assert_no_secrets("API /api/v1/ready", text)


@pytest.mark.skipif(
    not os.getenv("ANTAGONIST_ERE_URL"),
    reason="ERE has no host port; set ANTAGONIST_ERE_URL after starting the ere profile",
)
def test_ere_health_and_readiness_are_reported_separately():
    base = _url("ANTAGONIST_ERE_URL", "")
    status, body, text = _get_json(f"{base}/api/v1/health")
    assert status == 200 and body == {"status": "ok", "service": "ere"}
    _assert_no_secrets("ERE health", text)
    status, body, text = _get_json(f"{base}/api/v1/ready")
    assert body.get("ready") is (status == 200), f"/ready shape contradicts status; {_describe(status, text)}"
    if status != 200:
        assert status == 503 and body.get("code"), _describe(status, text)
        pytest.fail(f"ERE is live but not ready: {body['code']}")
    assert body["mode"] == "frozen_diagnostic"
    assert body["profile_id"] and body["run_id"]
    assert re.fullmatch(r"[0-9a-f]{64}", body["report_sha256"])
    _assert_no_secrets("ERE /api/v1/ready", text)
