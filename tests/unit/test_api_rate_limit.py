"""Distributed admission, proxy spoofing and protected-route boundaries."""
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from antagonist_api.jobs.storage import SQLiteDocuments, StoreUnavailable
from antagonist_api.main import create_app
from antagonist_api.rate_limit import RateSettings, RequestLimiter, client_ip
from tests.unit.test_api_auth import authenticator, bearer, token


def test_atomic_across_instances_and_survives_restart(tmp_path):
    path = tmp_path / "rate.sqlite3"
    settings = RateSettings(enabled=True, account=4, ip=20)
    def submit(_):
        return RequestLimiter(SQLiteDocuments(path), settings, clock=lambda: 100).admit("user", "127.0.0.1")
    SQLiteDocuments(path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        outcomes = list(pool.map(submit, range(12)))
    assert outcomes.count(None) == 4
    assert set(v for v in outcomes if v is not None) == {20}
    assert RequestLimiter(SQLiteDocuments(path), settings, clock=lambda: 120).admit("user", "127.0.0.1") is None


def test_ip_caps_multiple_accounts_without_charging_rejected_account(tmp_path):
    limiter = RequestLimiter(SQLiteDocuments(tmp_path / "rate.sqlite3"), RateSettings(account=1, ip=2), clock=lambda: 100)
    assert limiter.admit("a", "shared") is None
    assert limiter.admit("b", "shared") is None
    assert limiter.admit("c", "shared") == 20
    assert limiter.admit("c", "different") is None


def test_proxy_chain_ignores_attacker_prefix_and_untrusted_peers():
    settings = RateSettings.from_env({"API_PROXY_HOPS": "2", "API_TRUSTED_PROXY_CIDRS": "35.191.0.0/16"})
    def request(peer, header):
        return Request({"type": "http", "client": (peer, 1), "headers": [(b"x-forwarded-for", header.encode())]})
    chain = "198.51.100.99, 198.51.100.7, 203.0.113.8"
    assert client_ip(request("35.191.1.1", chain), settings) == "198.51.100.7"
    assert client_ip(request("198.51.100.2", chain), settings) == "198.51.100.2"
    assert client_ip(request("35.191.1.1", "spoof"), settings) == "35.191.1.1"
    assert client_ip(request("35.191.1.1", "invalid, 203.0.113.8"), settings) == "35.191.1.1"
    assert client_ip(request("2001:db8::1", ""), settings) == "2001:db8::/64"
    with pytest.raises(ValueError, match="requires"):
        RateSettings.from_env({"API_PROXY_HOPS": "2"})


def test_auth_cors_retry_after_and_polling_remain_enforced(tmp_path):
    settings = RateSettings(enabled=True, account=1, ip=20)
    limiter = RequestLimiter(SQLiteDocuments(tmp_path / "rate.sqlite3"), settings, clock=lambda: 100)
    pipeline = Mock()
    app = create_app(pipeline, authenticator=authenticator(), rate_limiter=limiter,
        allowed_origins=["https://app.example.com"])
    client = TestClient(app)
    path = "/api/v1/analyze"
    assert client.post(path, json={}).status_code == 401
    headers = {**bearer(token()), "Origin": "https://app.example.com"}
    # Even malformed paid-route submissions cannot bypass admission.
    assert client.post(path, json={}, headers=headers).status_code == 422
    response = client.post(path, json={}, headers=headers)
    assert response.status_code == 429 and response.headers["retry-after"] == "20"
    assert response.headers["access-control-allow-origin"] == "https://app.example.com"
    assert "access-control-allow-credentials" not in response.headers
    assert client.get("/api/v1/examples", headers=headers).status_code == 200
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/examples").status_code == 401
    preflight = client.options(path, headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert preflight.status_code == 400 and "access-control-allow-origin" not in preflight.headers
    pipeline.analyze.assert_not_called()


def test_store_outage_fails_closed_and_hosted_auth_cannot_be_disabled(monkeypatch):
    documents = Mock()
    documents.transact.side_effect = StoreUnavailable("private upstream error")
    app = create_app(Mock(), authenticator=authenticator(),
        rate_limiter=RequestLimiter(documents, RateSettings(enabled=True)))
    response = TestClient(app).post("/api/v1/analyze", json={}, headers=bearer(token()))
    assert response.status_code == 503 and "private" not in response.text
    monkeypatch.setenv("K_SERVICE", "antagonist-gke-api")
    monkeypatch.delenv("AUTH_MODE", raising=False)
    with pytest.raises(ValueError, match="Hosted API"):
        create_app(Mock())


def test_rate_limits_default_on_only_for_authenticated_runtime():
    assert RateSettings.from_env({"AUTH_MODE": "firebase"}).enabled
    assert RateSettings.from_env({"AUTH_MODE": " FIREBASE "}).enabled
    assert not RateSettings.from_env({}).enabled
    assert not RateSettings.from_env({"AUTH_MODE": "firebase", "API_RATE_LIMIT_ENABLED": "false"}).enabled
