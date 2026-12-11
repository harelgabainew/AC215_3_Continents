# ERE client: handles refusals and bad responses without leaking errors.
import asyncio
import base64
import json
import logging
from threading import Event
from time import monotonic, time

import httpx
import pytest

from antagonist_api.ere_client import EREClient
from antagonist_contracts import ERERequest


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


ERE_URL = "https://ere-abc123-uc.a.run.app"
METADATA_PATH = "/computeMetadata/v1/instance/service-accounts/default/identity"


def id_token(exp):
    def segment(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()
    return f"{segment({'alg': 'RS256'})}.{segment({'aud': ERE_URL, 'exp': exp})}.signature"


def authenticated_service(tokens, ere_status=200):
    calls = {"metadata": [], "ere": []}
    def serve(r):
        if r.url.host == "metadata.google.internal":
            calls["metadata"].append(r)
            return httpx.Response(200, text=tokens[len(calls["metadata"]) - 1])
        calls["ere"].append(r)
        return httpx.Response(ere_status, json=refusal())
    return httpx.MockTransport(serve), calls


def test_google_id_token_is_fetched_for_the_ere_audience_and_cached():
    token = id_token(time() + 3600)
    transport, calls = authenticated_service([token])
    client = EREClient(ERE_URL + "/", transport=transport, auth="google-id-token")
    assert client.analyze(request()).code == "metric_mismatch"
    assert client.analyze(request()).code == "metric_mismatch"
    assert len(calls["metadata"]) == 1 and len(calls["ere"]) == 2
    metadata = calls["metadata"][0]
    assert metadata.url.path == METADATA_PATH
    assert metadata.url.params["audience"] == ERE_URL
    assert metadata.headers["Metadata-Flavor"] == "Google"
    assert "authorization" not in metadata.headers
    assert all(r.headers["Authorization"] == f"Bearer {token}" for r in calls["ere"])


def test_google_id_token_is_refreshed_near_expiry():
    now = [1000.0]
    first, second = id_token(time() + 3600), id_token(time() + 7200)
    transport, calls = authenticated_service([first, second])
    client = EREClient(ERE_URL, transport=transport, auth="google-id-token", clock=lambda: now[0])
    client.analyze(request())
    now[0] += 3600 - 290
    client.analyze(request())
    assert len(calls["metadata"]) == 2
    assert [r.headers["Authorization"] for r in calls["ere"]] == [f"Bearer {first}", f"Bearer {second}"]


@pytest.mark.parametrize("failure", ["status", "empty", "network", "garbage"])
def test_credential_failures_are_typed_and_never_reach_ere(failure, caplog):
    def serve(r):
        if r.url.host != "metadata.google.internal":
            pytest.fail("ERE must not be called without credentials")
        if failure == "network":
            raise httpx.ConnectError("metadata unreachable secret", request=r)
        return {"status": httpx.Response(404, text="secret-body"), "empty": httpx.Response(200, text=""),
                "garbage": httpx.Response(200, text="not a token secret")}[failure]
    with caplog.at_level(logging.INFO, logger="antagonist_api.ere_client"):
        result = EREClient(ERE_URL, transport=httpx.MockTransport(serve), auth="google-id-token").analyze(request())
    assert result.status == "error" and result.code == "service_failure" and result.result is None
    assert "credentials" in result.message and "secret" not in result.model_dump_json()
    assert "secret" not in caplog.text


def test_token_never_appears_in_logs_or_outcome(caplog):
    token = id_token(time() + 3600)
    transport, _ = authenticated_service([token])
    with caplog.at_level(logging.DEBUG, logger="antagonist_api.ere_client"):
        result = EREClient(ERE_URL, transport=transport, auth="google-id-token").analyze(request())
    assert token not in caplog.text and token not in result.model_dump_json()


@pytest.mark.parametrize("auth,url", [("bearer", ERE_URL), ("google", ERE_URL), ("google-id-token", "http://ere:8003")])
def test_invalid_auth_configuration_is_rejected(auth, url):
    with pytest.raises(ValueError):
        EREClient(url, auth=auth)


@pytest.mark.parametrize("auth", [None, ""])
def test_unauthenticated_mode_never_contacts_metadata(auth):
    seen = []
    def serve(r):
        assert r.url.host != "metadata.google.internal"
        seen.append(r)
        return httpx.Response(200, json=refusal())
    assert EREClient("http://ere:8003", transport=httpx.MockTransport(serve), auth=auth).analyze(request()).code == "metric_mismatch"
    assert len(seen) == 1 and "authorization" not in seen[0].headers


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_credentials_are_a_service_failure_and_clear_the_cache(status):
    transport, calls = authenticated_service([id_token(time() + 3600), id_token(time() + 3600)], ere_status=status)
    client = EREClient(ERE_URL, transport=transport, auth="google-id-token")
    for _ in range(2):
        result = client.analyze(request())
        assert result.status == "error" and result.code == "service_failure" and result.result is None
    assert len(calls["metadata"]) == 2


def test_stalled_metadata_server_counts_against_the_deadline():
    async def scenario():
        async def serve(r):
            if r.url.host == "metadata.google.internal":
                await asyncio.Event().wait()
            pytest.fail("ERE must not be called without credentials")
        client = EREClient(ERE_URL, transport=httpx.MockTransport(serve), timeout=0.05, auth="google-id-token")
        started = monotonic()
        result = await client.analyze_async(request())
        assert result.code == "timeout" and monotonic() - started < 0.5

    asyncio.run(scenario())


def test_request_id_is_forwarded_only_when_the_api_request_has_one(caplog):
    from antagonist_api.logger import correlation_id_ctx

    seen = []
    def serve(r):
        seen.append(r)
        return httpx.Response(200, json=refusal())
    client = EREClient("http://ere:8003", transport=httpx.MockTransport(serve))
    with caplog.at_level(logging.INFO, logger="antagonist_api.ere_client"):
        client.analyze(request())
        token = correlation_id_ctx.set("req-ere-7")
        try:
            client.analyze(request())
        finally:
            correlation_id_ctx.reset(token)
    assert "x-request-id" not in seen[0].headers
    assert seen[1].headers["X-Request-ID"] == "req-ere-7"
    records = [r for r in caplog.records if r.name == "antagonist_api.ere_client"]
    assert [(r.reason_code, r.http_status) for r in records] == [("metric_mismatch", 200)] * 2


def test_request_id_never_reaches_the_metadata_server():
    from antagonist_api.logger import correlation_id_ctx

    transport, calls = authenticated_service([id_token(time() + 3600)])
    token = correlation_id_ctx.set("req-ere-8")
    try:
        EREClient(ERE_URL, transport=transport, auth="google-id-token").analyze(request())
    finally:
        correlation_id_ctx.reset(token)
    assert "x-request-id" not in calls["metadata"][0].headers
    assert calls["ere"][0].headers["X-Request-ID"] == "req-ere-8"
