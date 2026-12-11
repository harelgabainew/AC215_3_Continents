# Jev client: no retries, timeouts, no secret leaks.
"""Transport limits, identity validation, credential-safe errors and isolation."""

import json
from time import monotonic

import httpx
import pytest

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.extraction.jev_client import SLOTS, JevClient, JevSession
from antagonist_ml.inference.argument_prompts import MODEL

REQUEST = {
    "state": {"claim": "private user wording"},
    "questions": {
        "count": {
            "type": "choice",
            "instructions": "count",
            "criteria": {"0": "none", "1": "one"},
        }
    },
}
GOOD = {
    "model": MODEL,
    "answers": {
        "count": {
            "type": "choice",
            "choice": "1",
            "probabilities": {"0": 0.1, "1": 0.9},
        }
    },
}


def test_wire_protocol_and_no_secret_logs(caplog):
    def handle(request):
        assert str(request.url) == "https://api.typesafe.ai/v1/systemone"
        assert request.headers["authorization"] == "Bearer secret-sentinel"
        assert json.loads(request.content) == {"model": MODEL, **REQUEST}
        return httpx.Response(200, json=GOOD)

    with (
        caplog.at_level("INFO"),
        JevClient("secret-sentinel", httpx.MockTransport(handle)).session() as call,
    ):
        assert call(REQUEST, "count") == GOOD
    assert "secret-sentinel" not in caplog.text
    assert "private user wording" not in caplog.text


@pytest.mark.parametrize("code", [401, 402, 429, 500, 503, 302])
def test_provider_http_errors_no_retry_or_response_leak(code, caplog):
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(code, text="secret-sentinel private user wording")

    with JevClient("secret-sentinel", httpx.MockTransport(handle)).session() as call:
        with pytest.raises(DependencyUnavailable) as failure:
            call(REQUEST, "count")
    assert len(calls) == 1
    assert "secret-sentinel" not in str(failure.value) + caplog.text


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"model": "other", "answers": GOOD["answers"]},
        {"model": MODEL, "answers": {}},
        {
            "model": MODEL,
            "answers": {
                "count": {
                    "type": "choice",
                    "choice": "1",
                    "probabilities": {"0": 0.9, "1": 0.1},
                }
            },
        },
        {
            "model": MODEL,
            "answers": {
                "count": {
                    "type": "choice",
                    "choice": "1",
                    "probabilities": {"0": float("nan"), "1": 0.9},
                }
            },
        },
        {
            "model": MODEL,
            "answers": {
                "count": {
                    "type": "choice",
                    "choice": "1",
                    "probabilities": {"0": False, "1": True},
                }
            },
        },
        None,
    ],
)
def test_malformed_response_is_operational_failure(body):
    with JevClient(
        "test",
        httpx.MockTransport(lambda _: httpx.Response(200, content=json.dumps(body))),
    ).session() as call:
        with pytest.raises(DependencyUnavailable):
            call(REQUEST, "count")


def test_timeout_and_large_response():
    def timeout(request):
        raise httpx.ReadTimeout("private", request=request)

    for handler in [timeout, lambda _: httpx.Response(200, content=b"x" * 2_000_001)]:
        with JevClient("test", httpx.MockTransport(handler)).session() as call:
            with pytest.raises(DependencyUnavailable):
                call(REQUEST, "count")


def test_missing_credentials_and_budget_do_not_send(monkeypatch):
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    with pytest.raises(DependencyUnavailable):
        with JevClient().session():
            pass
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: pytest.fail("unexpected HTTP"))
    ) as client:
        for deadline, calls in [(monotonic() - 1, 0), (monotonic() + 20, 64)]:
            session = JevSession(client, "test", deadline)
            session.calls = calls
            with pytest.raises(DependencyUnavailable):
                session(REQUEST, "count")


def test_bounded_concurrency_releases_after_failure():
    acquired = []
    try:
        for _ in range(3):
            assert SLOTS.acquire(False)
            acquired.append(True)
        with pytest.raises(DependencyUnavailable, match="busy"):
            with JevClient("test").session():
                pass
    finally:
        for _ in acquired:
            SLOTS.release()
    with JevClient("test").session():
        pass
