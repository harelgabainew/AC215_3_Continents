# Google ID tokens on API-to-RAG calls.
import base64
import json
import logging
from time import time

import httpx
import pytest

from antagonist_api.catalog import CATALOG
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.id_tokens import (
    TOKEN_FALLBACK_LIFETIME,
    CredentialsUnavailable,
    IdentityTokens,
    cache_seconds,
)
from antagonist_api.logger import REQUEST_ID_HEADER, correlation_id_ctx
from antagonist_api.retrieval import SeriesRetriever

RAG_URL = "https://rag-abc123-uc.a.run.app"
METADATA_PATH = "/computeMetadata/v1/instance/service-accounts/default/identity"
CREDENTIALS_MESSAGE = "The retrieval service credentials could not be obtained."


def id_token(exp, audience=RAG_URL):
    def segment(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()
    return f"{segment({'alg': 'RS256'})}.{segment({'aud': audience, 'exp': exp})}.signature"


def record(candidate):
    return {
        "id": candidate.series_id,
        "chunk_id": f"{candidate.series_id}#2",
        "document_version": CATALOG["document_version"],
        "document": "test document",
        "distance": 0.2,
        "metadata": {
            k: getattr(candidate, k)
            for k in ("title", "units", "frequency", "seasonal_adjustment")
        },
        "embedding_revision": candidate.embedding_revision,
        "catalog_fingerprint": CATALOG["fingerprint"],
    }


def metadata_server(responses):
    """Metadata transport answering with `responses` in order (text or a callable)."""
    calls = []
    def serve(r):
        assert r.url.host == "metadata.google.internal"
        calls.append(r)
        answer = responses[len(calls) - 1]
        return answer(r) if callable(answer) else httpx.Response(200, text=answer)
    return httpx.MockTransport(serve), calls


@pytest.fixture
def rag(monkeypatch, candidate):
    """Replace the RAG POST; `rag.status` sets the reply status for later calls."""
    class Rag:
        status = 200
        calls = []
    def post(url, **kwargs):
        Rag.calls.append((url, kwargs))
        request = httpx.Request("POST", url)
        if Rag.status != 200:
            return httpx.Response(Rag.status, text="denied", request=request)
        return httpx.Response(200, json=[record(candidate)], request=request)
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.delenv("RAG_AUTH", raising=False)
    return Rag


def authenticated(tokens, url=RAG_URL):
    return SeriesRetriever(url, auth="google-id-token", tokens=tokens)


def record_text(record):
    return " ".join(str(value) for value in vars(record).values()) + record.getMessage()


@pytest.mark.parametrize("auth", [None, ""])
def test_auth_off_sends_no_token_and_never_contacts_metadata(rag, auth):
    transport, calls = metadata_server([])
    retriever = SeriesRetriever(RAG_URL, auth=auth, tokens=IdentityTokens(transport=transport))
    assert retriever.auth is None
    assert retriever.retrieve("claim")[0].series_id == "UNRATE"
    request_id = correlation_id_ctx.set("req-rag-1")
    try:
        retriever.retrieve("claim")
    finally:
        correlation_id_ctx.reset(request_id)
    assert calls == []
    assert rag.calls[0][1]["headers"] is None
    assert rag.calls[1][1]["headers"] == {REQUEST_ID_HEADER: "req-rag-1"}


def test_auth_off_allows_plain_http_compose_origin(rag):
    assert SeriesRetriever("http://rag:8001", auth="").retrieve("claim")[0].series_id == "UNRATE"
    assert rag.calls[0][0] == "http://rag:8001/search"


def test_token_is_fetched_once_for_the_rag_origin_and_shared(rag):
    token = id_token(time() + 3600)
    transport, calls = metadata_server([token])
    tokens = IdentityTokens(transport=transport)
    first = authenticated(tokens, RAG_URL + "/")
    assert first.base_url == RAG_URL
    first.retrieve("claim")
    first.retrieve("claim")
    authenticated(tokens).retrieve("claim")
    assert len(calls) == 1 and len(rag.calls) == 3
    metadata = calls[0]
    assert metadata.url.path == METADATA_PATH
    assert metadata.url.params["audience"] == RAG_URL
    assert metadata.headers["Metadata-Flavor"] == "Google"
    assert "authorization" not in metadata.headers
    assert all(url == f"{RAG_URL}/search" for url, _ in rag.calls)
    assert all(kwargs["headers"] == {"Authorization": f"Bearer {token}"} for _, kwargs in rag.calls)


def test_metadata_timeout_is_capped_by_the_token_budget(rag):
    seen = []
    token = id_token(time() + 3600)
    def serve(r):
        seen.append(r.extensions["timeout"])
        return httpx.Response(200, text=token)
    transport, _ = metadata_server([serve])
    authenticated(IdentityTokens(transport=transport)).retrieve("claim")
    assert set(seen[0].values()) == {5}


def test_token_is_refreshed_near_expiry(rag):
    now = [1000.0]
    first, second = id_token(time() + 3600), id_token(time() + 7200)
    transport, calls = metadata_server([first, second])
    retriever = authenticated(IdentityTokens(transport=transport, clock=lambda: now[0]))
    retriever.retrieve("claim")
    now[0] += 3600 - 310
    retriever.retrieve("claim")
    assert len(calls) == 1
    now[0] += 20
    retriever.retrieve("claim")
    assert len(calls) == 2
    assert [kwargs["headers"]["Authorization"] for _, kwargs in rag.calls] == [
        f"Bearer {first}", f"Bearer {first}", f"Bearer {second}",
    ]


@pytest.mark.parametrize("status", [401, 403])
def test_rejected_token_clears_the_cache_and_is_unavailable(rag, status):
    first, second = id_token(time() + 3600), id_token(time() + 3600, audience="rotated")
    transport, calls = metadata_server([first, second])
    retriever = authenticated(IdentityTokens(transport=transport))
    rag.status = status
    for _ in range(2):
        with pytest.raises(DependencyUnavailable) as error:
            retriever.retrieve("claim")
        assert "credentials" not in str(error.value)
    assert len(calls) == 2
    assert [kwargs["headers"]["Authorization"] for _, kwargs in rag.calls] == [
        f"Bearer {first}", f"Bearer {second}",
    ]


def test_server_errors_keep_the_cached_token(rag):
    transport, calls = metadata_server([id_token(time() + 3600)])
    retriever = authenticated(IdentityTokens(transport=transport))
    rag.status = 503
    for _ in range(2):
        with pytest.raises(DependencyUnavailable):
            retriever.retrieve("claim")
    assert len(calls) == 1


def failure(kind):
    def answer(r):
        if kind == "network":
            raise httpx.ConnectError("metadata unreachable secret", request=r)
        return {
            "status": httpx.Response(404, text="secret-body"),
            "server_error": httpx.Response(500, text=id_token(time() + 3600)),
            "oversized": httpx.Response(200, text="a" * 16_385 + ".secret.sig"),
            "empty": httpx.Response(200, text=""),
            "garbage": httpx.Response(200, text="not a token secret"),
        }[kind]
    return answer


@pytest.mark.parametrize("kind", ["status", "server_error", "oversized", "empty", "garbage", "network"])
def test_credential_failures_are_typed_and_never_reach_rag(rag, caplog, kind):
    transport, calls = metadata_server([failure(kind)])
    with caplog.at_level(logging.DEBUG, logger="antagonist_api"):
        with pytest.raises(DependencyUnavailable) as error:
            authenticated(IdentityTokens(transport=transport)).retrieve("claim")
    assert str(error.value) == CREDENTIALS_MESSAGE
    assert error.value.__cause__ is None
    assert len(calls) == 1 and rag.calls == []
    records = [r for r in caplog.records if r.name == "antagonist_api.retrieval"]
    assert [r.getMessage() for r in records] == ["rag_credentials_unavailable"]
    assert records[0].levelno == logging.ERROR and isinstance(records[0].duration_ms, (int, float))
    assert "secret" not in caplog.text
    assert not any("secret" in record_text(r) for r in caplog.records)


def test_failed_credentials_are_not_cached(rag):
    token = id_token(time() + 3600)
    transport, calls = metadata_server([failure("status"), token])
    retriever = authenticated(IdentityTokens(transport=transport))
    with pytest.raises(DependencyUnavailable):
        retriever.retrieve("claim")
    assert retriever.retrieve("claim")[0].series_id == "UNRATE"
    assert len(calls) == 2
    assert rag.calls[0][1]["headers"]["Authorization"] == f"Bearer {token}"


def test_metadata_timeout_is_a_dependency_failure_without_rag(rag):
    def stall(r):
        raise httpx.ReadTimeout("metadata stalled", request=r)
    transport, _ = metadata_server([stall])
    with pytest.raises(DependencyUnavailable):
        authenticated(IdentityTokens(transport=transport)).retrieve("claim")
    assert rag.calls == []


def test_token_never_appears_in_logs_on_success_or_failure(rag, caplog):
    token = id_token(time() + 3600)
    transport, _ = metadata_server([token])
    retriever = authenticated(IdentityTokens(transport=transport))
    with caplog.at_level(logging.DEBUG):
        retriever.retrieve("claim")
        rag.status = 500
        with pytest.raises(DependencyUnavailable):
            retriever.retrieve("claim")
        rag.status = 401
        with pytest.raises(DependencyUnavailable):
            retriever.retrieve("claim")
    messages = [r.getMessage() for r in caplog.records if r.name == "antagonist_api.retrieval"]
    assert messages == ["rag_search_completed", "rag_search_failed", "rag_search_failed"]
    signature = token.split(".")[1]
    assert token not in caplog.text and signature not in caplog.text
    assert not any(signature in record_text(r) for r in caplog.records)


def test_request_id_reaches_rag_but_never_the_metadata_server(rag):
    token = id_token(time() + 3600)
    transport, calls = metadata_server([token])
    request_id = correlation_id_ctx.set("req-rag-8")
    try:
        authenticated(IdentityTokens(transport=transport)).retrieve("claim")
    finally:
        correlation_id_ctx.reset(request_id)
    assert "x-request-id" not in calls[0].headers
    assert rag.calls[0][1]["headers"] == {
        REQUEST_ID_HEADER: "req-rag-8",
        "Authorization": f"Bearer {token}",
    }


@pytest.mark.parametrize(
    "auth,url",
    [
        ("bearer", RAG_URL),
        ("google", RAG_URL),
        ("google-id-token", "http://rag:8001"),
        ("google-id-token", RAG_URL + "/api"),
        ("google-id-token", RAG_URL + "/?key=1"),
        ("google-id-token", RAG_URL + "#frag"),
        ("google-id-token", "https://user:pass@rag-abc123-uc.a.run.app"),
        ("google-id-token", "https://"),
    ],
)
def test_invalid_auth_configuration_is_rejected(monkeypatch, auth, url):
    monkeypatch.delenv("RAG_AUTH", raising=False)
    with pytest.raises(ValueError):
        SeriesRetriever(url, auth=auth)


def test_rag_auth_environment_is_used_when_auth_is_not_given(rag, monkeypatch):
    monkeypatch.setenv("RAG_AUTH", "google-id-token")
    with pytest.raises(ValueError):
        SeriesRetriever("http://rag:8001")
    token = id_token(time() + 3600)
    transport, calls = metadata_server([token])
    retriever = SeriesRetriever(RAG_URL, tokens=IdentityTokens(transport=transport))
    assert retriever.auth == "google-id-token"
    retriever.retrieve("claim")
    assert len(calls) == 1
    assert rag.calls[0][1]["headers"] == {"Authorization": f"Bearer {token}"}
    # An explicit blank argument overrides the environment.
    assert SeriesRetriever("http://rag:8001", auth="").auth is None
    monkeypatch.setenv("RAG_AUTH", "bearer")
    with pytest.raises(ValueError):
        SeriesRetriever(RAG_URL)


def test_identity_tokens_cache_each_audience_separately():
    other = "https://ere-abc123-uc.a.run.app"
    rag_token, ere_token = id_token(time() + 3600), id_token(time() + 3600, audience=other)
    transport, calls = metadata_server([rag_token, ere_token])
    tokens = IdentityTokens(transport=transport)
    assert tokens.get(RAG_URL, timeout=1) == rag_token
    assert tokens.get(other, timeout=1) == ere_token
    assert tokens.get(RAG_URL, timeout=1) == rag_token
    assert tokens.get(other, timeout=1) == ere_token
    assert [r.url.params["audience"] for r in calls] == [RAG_URL, other]
    tokens.invalidate(other)
    tokens.invalidate("https://never-cached.example")
    assert tokens.get(RAG_URL, timeout=1) == rag_token and len(calls) == 2


def test_identity_tokens_raise_credentials_unavailable_and_fallback_lifetime():
    transport, _ = metadata_server([failure("garbage")])
    with pytest.raises(CredentialsUnavailable):
        IdentityTokens(transport=transport).get(RAG_URL, timeout=1)
    assert cache_seconds("abc.def.sig") == TOKEN_FALLBACK_LIFETIME
    assert cache_seconds(id_token(time() - 10)) == 0
    assert 3290 < cache_seconds(id_token(time() + 3600)) <= 3300
