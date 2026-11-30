"""Request-body bounds of the ERE serving app that tests/ere/test_service.py leaves open.

Lane: ere (needs antagonist_ere and FastAPI from services/ere's lock). Offline:
hand-driven ASGI, no network.
"""

import asyncio
import json
import logging

import pytest

pytest.importorskip("antagonist_ere")

import httpx  # noqa: E402

from antagonist_ere import main as service  # noqa: E402

# --- request body bounds ----------------------------------------------------------

class Recorder:
    """Inner ASGI app: records whether it ran and what body it received."""

    def __init__(self):
        self.called, self.body, self.after = False, None, None

    async def __call__(self, scope, receive, send):
        self.called = True
        first = await receive()
        self.body = first["body"]
        self.more_body = first["more_body"]
        self.after = await receive()
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})


def body_messages(*chunks):
    return [{"type": "http.request", "body": chunk, "more_body": index < len(chunks) - 1}
            for index, chunk in enumerate(chunks)]


def drive(app, receive, scope=None):
    sent = []

    async def send(message):
        sent.append(message)

    async def run():
        await app(scope or {"type": "http", "method": "POST", "path": "/x", "headers": []}, receive, send)

    asyncio.run(run())
    return sent


def scripted(messages, then=None):
    queue = list(messages)

    async def receive():
        if queue:
            return queue.pop(0)
        if then is not None:
            return await then()
        return {"type": "http.disconnect"}

    return receive, queue


def status_and_body(sent):
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], json.loads(body)


def test_chunks_that_together_exceed_the_limit_are_refused_without_reading_further():
    inner = Recorder()
    half = service.MAX_BODY_BYTES // 2
    receive, remaining = scripted(body_messages(b"a" * half, b"b" * half, b"c", b"d" * 1000))
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (413, "request_too_large")
    assert not inner.called
    assert len(remaining) == 1  # the final chunk was never pulled
    assert "aaaa" not in json.dumps(body)


@pytest.mark.parametrize("chunk_sizes", [(service.MAX_BODY_BYTES,), (20_000, 12_768), (1,) * 5])
def test_a_body_at_the_limit_is_replayed_once_as_a_single_message(chunk_sizes):
    inner = Recorder()
    chunks = [bytes([65 + i]) * n for i, n in enumerate(chunk_sizes)]
    receive, _ = scripted(body_messages(*chunks))
    drive(service.BoundedBody(inner), receive)
    assert inner.called and inner.body == b"".join(chunks) and inner.more_body is False
    assert inner.after == {"type": "http.disconnect"}  # later reads fall through to the real channel


def test_one_byte_over_the_limit_is_refused():
    inner = Recorder()
    receive, _ = scripted(body_messages(b"x" * (service.MAX_BODY_BYTES + 1)))
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (413, "request_too_large") and not inner.called


def test_client_disconnect_during_the_body_read_sends_nothing_and_runs_no_handler():
    inner = Recorder()
    partial = [{"type": "http.request", "body": chunk, "more_body": True} for chunk in (b"{", b'"a":')]
    receive, _ = scripted(partial + [{"type": "http.disconnect"}])
    sent = drive(service.BoundedBody(inner), receive)
    assert sent == [] and not inner.called


@pytest.mark.parametrize("peer", ["silent", "trickle"])
def test_a_slow_body_gets_408_within_the_total_read_budget(monkeypatch, peer):
    monkeypatch.setattr(service, "BODY_READ_SECONDS", 0.05)
    inner = Recorder()

    async def forever():
        await asyncio.Event().wait()

    async def trickle():
        await asyncio.sleep(0.01)
        return {"type": "http.request", "body": b" ", "more_body": True}

    receive, _ = scripted([{"type": "http.request", "body": b"{", "more_body": True}],
                          then=forever if peer == "silent" else trickle)
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (408, "request_timeout") and not inner.called


@pytest.mark.parametrize("scope", [
    {"type": "http", "method": "GET", "path": "/api/v1/health", "headers": []},
    {"type": "lifespan"},
])
def test_requests_that_cannot_carry_a_json_body_bypass_the_bound(scope):
    seen = []

    async def inner(scope_, receive_, send_):
        seen.append(receive_)

    async def receive():
        pytest.fail("The middleware must not consume anything for this scope")

    asyncio.run(service.BoundedBody(inner)(scope, receive, None))
    assert seen == [receive]


# --- the same bounds through the whole app ---------------------------------------

def post_through_app(app, content, headers=None):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://ere") as client:
            return await client.post("/api/v2/relationships/analyze", content=content,
                                     headers={"Content-Type": "application/json", **(headers or {})})

    return asyncio.run(run())


def test_a_chunked_oversize_upload_is_413_with_service_headers_and_no_analysis(caplog):
    async def chunks():
        for _ in range(8):
            yield b"private-input-marker" + b"x" * (service.MAX_BODY_BYTES // 4)

    with caplog.at_level(logging.INFO):
        response = post_through_app(service.create_app(fred_api_key=""), chunks(), {"X-Request-ID": "api-req-9"})
    assert response.status_code == 413 and response.json()["error"]["code"] == "request_too_large"
    assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"] == "api-req-9"
    assert "private-input-marker" not in response.text + caplog.text
    assert not [r for r in caplog.records if r.message == "ere_live_analysis_completed"]


def test_a_stalled_upload_is_408_with_service_headers_and_no_analysis(monkeypatch, caplog):
    monkeypatch.setattr(service, "BODY_READ_SECONDS", 0.05)

    async def stalls():
        yield b'{"target": '
        await asyncio.Event().wait()

    with caplog.at_level(logging.INFO):
        response = post_through_app(service.create_app(fred_api_key=""), stalls())
    assert response.status_code == 408 and response.json()["error"]["code"] == "request_timeout"
    assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"]
    assert not [r for r in caplog.records if r.message == "ere_live_analysis_completed"]
