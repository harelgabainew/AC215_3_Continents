import asyncio
import logging
from threading import Event
from time import monotonic

import httpx
import pytest

from antagonist_contracts import ERERequest
from antagonist_api.ere_client import EREClient


def request():
    return ERERequest(
        analysis_id="test-analysis", link_id="L1", premise_statement_id="C1",
        conclusion_statement_id="C2", profile_id="martin-monthly-cpi-unrate-diagnostic-v1",
        predictor={"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"},
        target={"series_id": "UNRATE", "transform": "level"},
        claim_window={"start": "2020-01-01", "end": "2021-01-01"},
    )


def refusal(req=None):
    req = req or request()
    return {**{k: getattr(req, k) for k in ("analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id")},
            "status": "unsupported", "code": "metric_mismatch", "message": "The metric profile does not match."}


def test_disabled_or_cancelled_client_never_calls_service():
    def fail(_):
        pytest.fail("Request must not be sent")
    assert EREClient(transport=httpx.MockTransport(fail)).analyze(request()).code == "not_configured"
    cancel = Event()
    cancel.set()
    assert EREClient("http://ere:8003", transport=httpx.MockTransport(fail)).analyze(request(), cancel_event=cancel).code == "cancelled"
    assert EREClient("http://ere:8003", transport=httpx.MockTransport(fail), clock=lambda: 10).analyze(request(), deadline=9).code == "timeout"


def test_valid_typed_refusal_is_preserved():
    seen = []
    def serve(r):
        seen.append(r)
        return httpx.Response(200, json=refusal())
    response = EREClient("http://ere:8003", transport=httpx.MockTransport(serve)).analyze(request())
    assert response.status == "unsupported" and response.code == "metric_mismatch"
    assert str(seen[0].url) == "http://ere:8003/api/v1/relationships/analyze"
    assert "cookie" not in seen[0].headers


@pytest.mark.parametrize("bad", ["not-json", {**refusal(), "link_id": "L2"}, {**refusal(), "status": "completed"}])
def test_invalid_or_wrong_identity_responses_are_rejected(bad):
    transport = httpx.MockTransport(lambda _: httpx.Response(200, content=bad) if isinstance(bad, str) else httpx.Response(200, json=bad))
    result = EREClient("http://ere:8003", transport=transport).analyze(request())
    assert result.code == "invalid_response" and result.result is None


def test_error_details_never_escape_and_redirect_is_not_followed():
    def failed(r):
        raise httpx.ConnectError("private-provider-url?api_key=secret", request=r)
    result = EREClient("http://ere:8003", transport=httpx.MockTransport(failed)).analyze(request())
    assert result.code == "service_unavailable" and "secret" not in result.model_dump_json()
    seen = []
    def redirect(r):
        seen.append(r)
        return httpx.Response(302, headers={"location": "https://unrelated.invalid"})
    assert EREClient("http://ere:8003", transport=httpx.MockTransport(redirect)).analyze(request()).code == "service_failure"
    assert len(seen) == 1


def test_response_size_bound():
    transport = httpx.MockTransport(lambda _: httpx.Response(200, content=b"x" * 262_145))
    assert EREClient("http://ere:8003", transport=transport).analyze(request()).code == "invalid_response"


class StalledStream(httpx.AsyncByteStream):
    def __init__(self, entered, cancelled):
        self.entered, self.cancelled = entered, cancelled

    async def __aiter__(self):
        yield b"{"
        self.entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            self.cancelled.set()


def test_total_deadline_interrupts_a_stalled_response_read():
    async def scenario():
        entered, cancelled = asyncio.Event(), asyncio.Event()

        async def serve(_):
            return httpx.Response(200, stream=StalledStream(entered, cancelled))

        client = EREClient("http://ere", transport=httpx.MockTransport(serve), timeout=0.05)
        started = monotonic()
        result = await client.analyze_async(request())
        elapsed = monotonic() - started
        assert entered.is_set() and cancelled.is_set()
        assert result.code == "timeout"
        assert elapsed < 0.5

    asyncio.run(scenario())


def test_event_cancellation_interrupts_active_read_and_cleans_upstream():
    async def scenario():
        entered, cancelled = asyncio.Event(), asyncio.Event()
        cancel = Event()

        async def serve(_):
            return httpx.Response(200, stream=StalledStream(entered, cancelled))

        client = EREClient("http://ere", transport=httpx.MockTransport(serve), timeout=1)
        task = asyncio.create_task(client.analyze_async(request(), cancel_event=cancel))
        await asyncio.wait_for(entered.wait(), 0.5)
        started = monotonic()
        cancel.set()
        result = await asyncio.wait_for(task, 0.5)
        assert result.code == "cancelled"
        assert cancelled.is_set()
        assert monotonic() - started < 0.5

    asyncio.run(scenario())


def test_async_callers_cannot_accidentally_block_their_event_loop():
    async def scenario():
        client = EREClient()
        with pytest.raises(RuntimeError, match="analyze_async"):
            client.analyze(request())
        assert (await client.analyze_async(request())).code == "not_configured"

    asyncio.run(scenario())


def test_early_outcomes_each_log_once_without_provider_details(caplog):
    with caplog.at_level(logging.INFO, logger="antagonist_api.ere_client"):
        EREClient().analyze(request())
        EREClient("http://ere", clock=lambda: 10).analyze(request(), deadline=9)
        transport = httpx.MockTransport(lambda _: httpx.Response(302, headers={"location": "https://private.invalid/?key=secret"}))
        EREClient("http://ere", transport=transport).analyze(request())
        transport = httpx.MockTransport(lambda _: httpx.Response(200, content=b"x" * 262_145))
        EREClient("http://ere", transport=transport).analyze(request())
    records = [r for r in caplog.records if r.name == "antagonist_api.ere_client"]
    assert [r.reason_code for r in records] == ["not_configured", "timeout", "service_failure", "invalid_response"]
    assert all(r.message == "ere_request_completed" for r in records)
    assert "secret" not in caplog.text and "private.invalid" not in caplog.text
