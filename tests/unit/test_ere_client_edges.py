# ERE client timeout limits and failure edges.
"""Failure edges of the bounded ERE client that tests/unit/test_ere_client.py leaves open.

Every failure here must become a typed outcome with no report attached, so that the
application keeps its completed factual results. Offline: httpx mock transports and
fake clocks only; the metadata server and ERE are never contacted.
"""

import asyncio
import copy
import json
import logging
from threading import Event
from time import time

import httpx
import pytest

from antagonist_api.ere_client import (
    DEFAULT_TIMEOUT_SECONDS,
    MAX_TIMEOUT_SECONDS,
    EREClient,
    timeout_from_env,
)
from antagonist_api.orchestration.ere_adapter import (
    STAGE_TIMEOUT_SECONDS,
    _stage_budget,
)
from antagonist_contracts import ERERequest
from tests.integration.test_argument_ere import completed_response
from tests.unit.test_ere_client import (
    ERE_URL,
    StalledStream,
    id_token,
    refusal,
)
from tests.unit.test_ere_client import request as ere_request

LOGGER_NAME = "antagonist_api.ere_client"


@pytest.mark.parametrize("timeout", [0, -1, MAX_TIMEOUT_SECONDS + 0.001, float("nan"), float("inf")])
def test_timeout_outside_zero_to_maximum_is_rejected(timeout):
    with pytest.raises(ValueError, match=f"at most {MAX_TIMEOUT_SECONDS} seconds"):
        EREClient("http://ere:8003", timeout=timeout)


@pytest.mark.parametrize("timeout", [0.001, 10, 30, MAX_TIMEOUT_SECONDS])
def test_timeout_bounds_are_inclusive_of_maximum_and_exclusive_of_zero(timeout):
    assert EREClient("http://ere:8003", timeout=timeout).timeout == timeout


def test_default_timeout_is_unchanged():
    assert DEFAULT_TIMEOUT_SECONDS == 10
    assert EREClient("http://ere:8003").timeout == DEFAULT_TIMEOUT_SECONDS


@pytest.mark.parametrize(("raw", "expected"), [(None, 10), ("", 10), ("  ", 10), ("30", 30.0), (" 45.5 ", 45.5)])
def test_timeout_from_env_parses_seconds_and_defaults_when_blank(raw, expected):
    assert timeout_from_env(raw) == expected


def test_timeout_from_env_rejects_non_numbers():
    with pytest.raises(ValueError, match="ERE_TIMEOUT_SECONDS"):
        timeout_from_env("thirty")


def test_configured_timeout_beyond_maximum_fails_at_construction():
    with pytest.raises(ValueError, match="at most"):
        EREClient("http://ere:8003", timeout=timeout_from_env("600"))


def test_stage_budget_follows_the_client_timeout():
    assert _stage_budget(EREClient("http://ere:8003", timeout=45)) == 45


@pytest.mark.parametrize("client", [object(), type("C", (), {"timeout": True})(), type("C", (), {"timeout": "30"})(),
                                    type("C", (), {"timeout": float("inf")})(), type("C", (), {"timeout": 0})()])
def test_stage_budget_falls_back_for_clients_without_a_usable_timeout(client):
    assert _stage_budget(client) == STAGE_TIMEOUT_SECONDS


@pytest.mark.parametrize("base_url", [
    "http://user:secret@ere:8003",
    "http://ere:8003?token=secret",
    "http://ere:8003/api/v1",
    "http://ere:8003/#secret",
    "ftp://ere:8003",
    "ere:8003",
    "http:///",
])
def test_service_origin_must_be_a_bare_http_origin(base_url):
    with pytest.raises(ValueError, match="without credentials, query or path") as error:
        EREClient(base_url)
    assert "secret" not in str(error.value)


@pytest.mark.parametrize("base_url", ["https://u:secret@ere.run.app", "https://ere.run.app/x"])
def test_authenticated_origin_gets_the_same_origin_check(base_url):
    with pytest.raises(ValueError) as error:
        EREClient(base_url, auth="google-id-token")
    assert "secret" not in str(error.value)


def test_trailing_slash_origin_is_normalized_to_the_analyze_endpoint():
    seen = []

    def serve(r):
        seen.append(str(r.url))
        return httpx.Response(200, json=refusal())

    assert EREClient("http://ere:8003/", transport=httpx.MockTransport(serve)).analyze(ere_request()).code == "metric_mismatch"
    assert seen == ["http://ere:8003/api/v1/relationships/analyze"]


def test_metadata_timeout_is_a_timeout_not_a_credential_failure(caplog):
    """A slow metadata server is a latency problem; only unusable tokens are credential failures."""
    def serve(r):
        if r.url.host != "metadata.google.internal":
            pytest.fail("ERE must not be called without credentials")
        raise httpx.ReadTimeout("metadata stalled secret", request=r)

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        result = EREClient(ERE_URL, transport=httpx.MockTransport(serve), auth="google-id-token").analyze(ere_request())
    assert (result.status, result.code, result.result) == ("error", "timeout", None)
    assert "credentials" not in result.message and "secret" not in result.model_dump_json()
    [record] = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert record.reason_code == "timeout" and record.http_status is None
    assert "secret" not in caplog.text


@pytest.mark.parametrize("interruption", ["deadline", "cancel"])
def test_interruption_while_fetching_the_token_never_sends_the_request(interruption):
    now, cancel = [0.0], Event()

    def serve(r):
        if r.url.host != "metadata.google.internal":
            pytest.fail("ERE must not be called after the budget is gone")
        if interruption == "deadline":
            now[0] += 100
        else:
            cancel.set()
        return httpx.Response(200, text=id_token(time() + 3600))

    client = EREClient(ERE_URL, transport=httpx.MockTransport(serve), auth="google-id-token", clock=lambda: now[0])
    result = client.analyze(ere_request(), cancel_event=cancel)
    expected = "timeout" if interruption == "deadline" else "cancelled"
    assert (result.status, result.code, result.result) == ("error", expected, None)


class ScriptedStream(httpx.AsyncByteStream):
    """Yield byte chunks; a callable step runs between chunks (for example, to move a fake clock)."""

    def __init__(self, steps):
        self.steps = steps

    async def __aiter__(self):
        for step in self.steps:
            if callable(step):
                step()
            else:
                yield step


@pytest.mark.parametrize(("moment", "code"), [
    ("never", "metric_mismatch"),
    ("between_chunks", "timeout"),
    ("after_last_chunk", "timeout"),
])
def test_a_deadline_passed_while_reading_discards_even_a_valid_body(moment, code):
    body = json.dumps(refusal()).encode()
    now = [0.0]

    def advance():
        now[0] += 100

    steps = {
        "never": [body],
        "between_chunks": [body[:20], advance, body[20:]],
        "after_last_chunk": [body, advance],
    }[moment]
    transport = httpx.MockTransport(lambda _: httpx.Response(200, stream=ScriptedStream(steps)))
    result = EREClient("http://ere:8003", transport=transport, clock=lambda: now[0]).analyze(ere_request())
    assert result.code == code
    assert (result.status, result.result) == (("unsupported" if code == "metric_mismatch" else "error"), None)


@pytest.mark.parametrize("cancel_when", ["between_chunks", "after_last_chunk"])
def test_cancellation_while_reading_discards_even_a_valid_body(cancel_when):
    body = json.dumps(refusal()).encode()
    cancel = Event()
    steps = {"between_chunks": [body[:20], cancel.set, body[20:]], "after_last_chunk": [body, cancel.set]}[cancel_when]
    transport = httpx.MockTransport(lambda _: httpx.Response(200, stream=ScriptedStream(steps)))
    result = EREClient("http://ere:8003", transport=transport).analyze(ere_request(), cancel_event=cancel)
    assert (result.status, result.code, result.result) == ("error", "cancelled", None)


def test_an_unset_cancel_event_does_not_change_the_outcome_or_leak_its_watcher():
    async def scenario():
        transport = httpx.MockTransport(lambda _: httpx.Response(200, json=refusal()))
        result = await EREClient("http://ere:8003", transport=transport).analyze_async(
            ere_request(), cancel_event=Event())
        assert result.code == "metric_mismatch"
        assert asyncio.all_tasks() == {asyncio.current_task()}

    asyncio.run(scenario())


@pytest.mark.parametrize("cancel_event", [None, Event()], ids=["no-event", "with-event"])
def test_task_cancellation_propagates_cleans_upstream_and_logs_a_cancelled_outcome(cancel_event, caplog):
    async def scenario():
        entered, cancelled = asyncio.Event(), asyncio.Event()

        async def serve(_):
            return httpx.Response(200, stream=StalledStream(entered, cancelled))

        client = EREClient("http://ere", transport=httpx.MockTransport(serve), timeout=5)
        task = asyncio.create_task(client.analyze_async(ere_request(), cancel_event=cancel_event))
        await asyncio.wait_for(entered.wait(), 0.5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert cancelled.is_set()
        assert asyncio.all_tasks() == {asyncio.current_task()}

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        asyncio.run(scenario())
    [record] = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert (record.status, record.reason_code, record.http_status) == ("error", "cancelled", 200)


def unavailable_body(**overrides):
    return {**refusal(), "status": "unavailable", "code": "artifact_unconfigured",
            "message": "No validated diagnostic artifact is available.", **overrides}


@pytest.mark.parametrize("status", ["unavailable", "error"])
def test_a_503_carrying_an_unavailable_or_error_body_is_preserved(status, caplog):
    transport = httpx.MockTransport(lambda _: httpx.Response(503, json=unavailable_body(status=status)))
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        result = EREClient("http://ere:8003", transport=transport).analyze(ere_request())
    assert (result.status, result.code, result.result) == (status, "artifact_unconfigured", None)
    [record] = [r for r in caplog.records if r.name == LOGGER_NAME]
    assert (record.reason_code, record.http_status) == ("artifact_unconfigured", 503)


@pytest.mark.parametrize("body", [
    refusal(),
    unavailable_body(status="completed"),
    {"status": "unavailable"},
    "<html>bad gateway</html>",
], ids=["unsupported-status", "completed-without-result", "missing-identity", "not-json"])
def test_a_503_that_is_not_a_typed_outage_is_an_invalid_response(body):
    content = body if isinstance(body, str) else json.dumps(body)
    transport = httpx.MockTransport(lambda _: httpx.Response(503, content=content))
    result = EREClient("http://ere:8003", transport=transport).analyze(ere_request())
    assert (result.status, result.code, result.result) == ("error", "invalid_response", None)


def reply_with(req, mutate=lambda payload: None):
    payload = copy.deepcopy(completed_response(req))
    mutate(payload)
    return httpx.MockTransport(lambda _: httpx.Response(200, json=payload))


def window(start, end):
    return {**ere_request().model_dump(mode="json"), "claim_window": {"start": start, "end": end}}


@pytest.mark.parametrize(("start", "end"), [
    ("2000-01-01", "2025-12-01"),
    ("2020-01-01", "2021-01-01"),
])
def test_a_report_whose_sample_covers_the_claim_window_is_accepted(start, end):
    req = ERERequest.model_validate(window(start, end))
    result = EREClient("http://ere:8003", transport=reply_with(req)).analyze(req)
    assert result.status == "completed" and result.result.sample.start.isoformat() == "2000-01-01"


@pytest.mark.parametrize("mismatch", [
    "target_series", "target_transform", "predictor_series", "predictor_transform",
    "window_starts_before_sample", "window_ends_after_sample",
])
def test_a_report_for_another_metric_or_period_is_rejected_not_attached(mismatch):
    """The service answered 200 with a well-formed report, but not for what was asked."""
    req = ERERequest.model_validate(ere_request().model_dump(mode="json"))
    if mismatch == "window_starts_before_sample":
        req = ERERequest.model_validate(window("1999-12-01", "2020-01-01"))
    elif mismatch == "window_ends_after_sample":
        req = ERERequest.model_validate(window("2020-01-01", "2026-01-01"))

    def mutate(payload):
        report = payload["result"]
        if mismatch == "target_series":
            report["target"]["series_id"] = "PAYEMS"
        elif mismatch == "target_transform":
            report["target"]["transform"] = "yoy"
        elif mismatch == "predictor_series":
            report["predictor"]["series_id"] = "PCEPI"
        elif mismatch == "predictor_transform":
            report["predictor"]["transform"] = "yoy"

    result = EREClient("http://ere:8003", transport=reply_with(req, mutate)).analyze(req)
    assert (result.status, result.code, result.result) == ("error", "invalid_response", None)
    assert result.model_dump(mode="json")["message"] == "The statistical context response could not be validated."
