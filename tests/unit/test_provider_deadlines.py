# Hard deadlines and cancellation on provider calls.
"""Absolute deadlines/cancellation, including auth, with no real provider calls."""
import asyncio
import json
from datetime import UTC, datetime, timedelta
from threading import Event, Timer
from time import monotonic
from urllib.parse import parse_qs

import httpx
import pytest

from antagonist_api.bounded_http import HTTPInterrupted, HTTPStatusFailure, exchange
from antagonist_api.discussion.generation import (
    GenerationClient,
    GenerationError,
    _adc_token,
)
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.extraction.jev_client import JevClient
from tests.unit.test_jev_client import REQUEST


class StalledStream(httpx.AsyncByteStream):
    def __init__(self):
        self.entered = False
        self.interrupted = False
        self.closed = False
    async def __aiter__(self):
        self.entered = True
        try:
            await asyncio.sleep(3600)
            yield b"unreachable"
        finally:
            self.interrupted = True
    async def aclose(self):
        self.closed = True


class SlowChunks(StalledStream):
    async def __aiter__(self):
        self.entered = True
        try:
            while True:
                await asyncio.sleep(0.02)
                yield b" "
        finally:
            self.interrupted = True


@pytest.mark.parametrize("stream_type", [StalledStream, SlowChunks])
def test_absolute_deadline_interrupts_stalled_and_dribbling_reads(stream_type):
    stream = stream_type()
    started = monotonic()
    with pytest.raises(HTTPInterrupted, match="deadline"):
        exchange("GET", "https://provider.invalid", deadline=started + 0.07, max_bytes=1000,
                 transport=httpx.MockTransport(lambda _: httpx.Response(200, stream=stream)))
    assert monotonic() - started < 1
    assert stream.entered and stream.interrupted and stream.closed


def test_cancellation_closes_and_awaits_active_stream_without_waiting_read_timeout():
    stream, cancelled = StalledStream(), Event()
    timer = Timer(0.07, cancelled.set)
    started = monotonic()
    timer.start()
    try:
        with pytest.raises(HTTPInterrupted, match="cancelled"):
            exchange("POST", "https://provider.invalid", deadline=started + 20, max_bytes=1000, cancel_event=cancelled,
                     transport=httpx.MockTransport(lambda _: httpx.Response(200, stream=stream)))
    finally:
        timer.cancel()
        timer.join()
    assert monotonic() - started < 1
    assert stream.interrupted and stream.closed


def test_jev_respects_shorter_context_deadline_and_releases_slot():
    stream = StalledStream()
    with JevClient("secret", httpx.MockTransport(lambda _: httpx.Response(200, stream=stream))).session() as call:
        with pytest.raises(DependencyUnavailable):
            call(REQUEST, "test", deadline=monotonic() + 0.06)
    assert stream.interrupted and stream.closed
    with JevClient("secret").session():
        pass


class Control:
    def __init__(self, remaining=10):
        self.deadline_at = (datetime.now(UTC) + timedelta(seconds=remaining)).isoformat()
        self.cancel_event = Event()
        self.begun, self.finished = [], []
    def check(self):
        pass
    def begin_call(self, provider, usage):
        self.begun.append((provider, usage))
        return "attempt"
    def finish_call(self, attempt, usage):
        self.finished.append((attempt, usage))


MESSAGES = [{"role": "system", "content": "test"}, {"role": "user", "content": "test"}]
SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}


def adc_file(tmp_path, monkeypatch):
    path = tmp_path / "adc.json"
    path.write_text(json.dumps({"type": "authorized_user", "client_id": "client-sentinel", "client_secret": "secret-sentinel", "refresh_token": "refresh-sentinel", "quota_project_id": "quota-project"}))
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(path))
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.delenv("GOOGLE_CLOUD_QUOTA_PROJECT", raising=False)
    return path


def test_authorized_user_sdk_refresh_retains_quota_project_without_retry_or_secret_logs(tmp_path, monkeypatch, caplog):
    adc_file(tmp_path, monkeypatch)
    calls = []
    def auth(request):
        calls.append(request)
        assert str(request.url) == "https://oauth2.googleapis.com/token"
        assert parse_qs(request.content.decode())["grant_type"] == ["refresh_token"]
        return httpx.Response(200, json={"access_token": "access-sentinel", "expires_in": 3600, "token_type": "Bearer"})
    token = _adc_token(deadline=monotonic() + 2, transport=httpx.MockTransport(auth))
    assert str(token) == "access-sentinel" and token.quota_project_id == "quota-project"
    assert len(calls) == 1
    assert all(secret not in caplog.text for secret in ("secret-sentinel", "refresh-sentinel", "access-sentinel"))


@pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
def test_adc_auth_errors_never_trigger_sdk_retries(tmp_path, monkeypatch, status):
    adc_file(tmp_path, monkeypatch)
    calls = []
    def auth(request):
        calls.append(request)
        return httpx.Response(status, json={"error": "temporarily_unavailable", "secret": "never expose"})
    with pytest.raises(GenerationError, match="vertex_credentials_unavailable") as error:
        _adc_token(deadline=monotonic() + 2, transport=httpx.MockTransport(auth))
    assert len(calls) == 1 and "never expose" not in str(error.value)


def test_generation_checks_deadline_before_authentication():
    calls = []
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project", token_provider=lambda: calls.append("auth"))
    with pytest.raises(GenerationError, match="generation_deadline_exceeded"):
        client.generate(MESSAGES, SCHEMA, Control(-1))
    assert calls == []


def test_auth_stream_and_generation_share_one_stage_deadline(tmp_path, monkeypatch):
    adc_file(tmp_path, monkeypatch)
    stream, generated = StalledStream(), []
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        auth_transport=httpx.MockTransport(lambda _: httpx.Response(200, stream=stream)),
        transport=httpx.MockTransport(lambda request: generated.append(request)))
    control = Control(0.07)
    with pytest.raises(GenerationError, match="generation_deadline_exceeded"):
        client.generate(MESSAGES, SCHEMA, control)
    assert stream.closed and stream.interrupted and not generated and not control.begun


def test_generation_blocked_read_is_cancelled_and_reservation_remains():
    stream, control = StalledStream(), Control(20)
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "token", transport=httpx.MockTransport(lambda _: httpx.Response(200, stream=stream)))
    timer = Timer(0.07, control.cancel_event.set)
    timer.start()
    try:
        with pytest.raises(GenerationError, match="generation_cancelled"):
            client.generate(MESSAGES, SCHEMA, control)
    finally:
        timer.cancel()
        timer.join()
    assert stream.closed and stream.interrupted
    assert len(control.begun) == 1 and not control.finished


def test_cloud_run_metadata_auth_is_one_bounded_request(monkeypatch):
    monkeypatch.setenv("K_SERVICE", "discussion-worker")
    monkeypatch.delenv("GOOGLE_APPLICATION_CREDENTIALS", raising=False)
    calls = []
    def metadata(request):
        calls.append(request)
        assert request.headers["Metadata-Flavor"] == "Google"
        return httpx.Response(200, json={"access_token": "metadata-token", "expires_in": 3600})
    assert _adc_token(deadline=monotonic() + 1, transport=httpx.MockTransport(metadata)) == "metadata-token"
    assert len(calls) == 1


def test_unsupported_adc_never_runs_discovery_or_refresh(tmp_path, monkeypatch):
    path = adc_file(tmp_path, monkeypatch)
    path.write_text(json.dumps({"type": "external_account", "credential_source": {"executable": {"command": "do-not-run"}}}))
    with pytest.raises(GenerationError, match="vertex_credentials_unsupported"):
        _adc_token(transport=httpx.MockTransport(lambda _: pytest.fail("unexpected network")))


@pytest.mark.parametrize("status", [302, 400, 401, 403, 429, 500, 503])
def test_generation_http_status_is_safe_and_default_does_not_read_error_body(status, caplog):
    stream, control = StalledStream(), Control()
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "access-secret", transport=httpx.MockTransport(lambda _: httpx.Response(status, stream=stream)))
    with pytest.raises(GenerationError, match=f"^generation_http_{status}$"):
        client.generate(MESSAGES, SCHEMA, control)
    assert not stream.entered and stream.closed
    assert len(control.begun) == 1 and not control.finished
    assert "access-secret" not in caplog.text


def test_opt_in_provider_diagnostic_selects_bounded_fields_and_redacts_credentials(caplog):
    diagnostics, control = [], Control()
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        api_key="key-sentinel", token_provider=lambda: "access-sentinel", diagnostic_observer=diagnostics.append,
        transport=httpx.MockTransport(lambda _: httpx.Response(400, headers={"Set-Cookie": "cookie-sentinel"}, json={
            "error": {"status": "INVALID_ARGUMENT", "message": "Schema too complex: access-sentinel key-sentinel Bearer other-secret refresh_token=refresh-secret " + "x" * 3000,
                      "details": {"private": "details-sentinel"}}})))
    with pytest.raises(GenerationError, match="^generation_http_400$") as caught:
        client.generate(MESSAGES, SCHEMA, control)
    assert len(diagnostics) == 1
    assert diagnostics[0]["provider_status"] == "INVALID_ARGUMENT"
    assert len(diagnostics[0]["message"]) == 2048
    text = json.dumps(diagnostics)
    assert all(secret not in text for secret in ("access-sentinel", "key-sentinel", "other-secret", "refresh-secret", "cookie-sentinel", "details-sentinel"))
    assert "Schema too complex" not in str(caught.value) + caplog.text
    assert len(control.begun) == 1 and not control.finished


def test_non_json_error_still_reports_safe_status_and_observer_failure_cannot_mask_it():
    diagnostics = []
    client = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "token", diagnostic_observer=diagnostics.append,
        transport=httpx.MockTransport(lambda _: httpx.Response(502, text="not JSON")))
    with pytest.raises(GenerationError, match="^generation_http_502$"):
        client.generate(MESSAGES, SCHEMA, Control())
    assert diagnostics == [{"provider": "vertex", "http_status": 502}]
    from dataclasses import replace
    def fail(_):
        raise RuntimeError("diagnostic-sentinel")
    with pytest.raises(GenerationError, match="^generation_http_502$"):
        replace(client, diagnostic_observer=fail).generate(MESSAGES, SCHEMA, Control())


def test_error_diagnostic_stream_bound_closes_early():
    class ErrorChunks(StalledStream):
        async def __aiter__(self):
            self.entered = True
            yield b"x" * 100
            pytest.fail("Error body must stop at diagnostic bound")
    stream = ErrorChunks()
    with pytest.raises(HTTPStatusFailure) as caught:
        exchange("GET", "https://provider.invalid", deadline=monotonic() + 1, max_bytes=100,
                 error_body_limit=32, transport=httpx.MockTransport(lambda _: httpx.Response(400, stream=stream)))
    assert caught.value.status == 400 and caught.value.data == b"x" * 32
    assert str(caught.value) == "HTTP status 400" and stream.closed


def test_verification_transport_watcher_uses_heartbeat_event_without_store_reads():
    from antagonist_api.orchestration.verification_context import VerificationContext
    from antagonist_contracts import TimeContext
    now, control = datetime.now(UTC), Control()
    checks = []
    control.check = lambda: checks.append("store")
    job = {"id": "job", "input_revision": "revision", "deadline_at": control.deadline_at,
           "time_context": TimeContext(analyzed_at=now, reference_date="2026-10-18", time_zone="UTC", reference_source="user_supplied").model_dump(mode="json")}
    context = VerificationContext(job, "post", control)
    assert context.cancel_event is control.cancel_event
    for _ in range(200):
        assert not context.cancel_event.is_set()
    assert checks == []
    context.check()
    assert checks == ["store"]
    control.cancel_event.set()
    assert context.cancel_event.is_set()
