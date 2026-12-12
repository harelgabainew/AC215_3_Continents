# API sign-in: Firebase token checks, 401/403 responses, health stays open.
"""AUTH_MODE=firebase request authentication, offline.

Tokens are signed with locally generated RSA keys and verified through an injected
key lookup, so no request reaches Google's key server.
"""

import logging
import time
from unittest.mock import Mock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from antagonist_api.auth import (
    MAX_TOKEN_BYTES,
    Authenticator,
    AuthError,
    AuthSettings,
    FirebaseVerifier,
)
from antagonist_api.main import create_app
from tests.reference.analysis_pipeline import AnalysisPipeline
from tests.reference.grounding import EXAMPLE

PROJECT = "test-project"
ISSUER = f"https://securetoken.google.com/{PROJECT}"
EMAIL = "Allowed@Example.com"
ALLOWED = frozenset({"allowed@example.com"})
ORIGIN = "https://app.example.com"
ANALYZE_BODY = {"text": EXAMPLE, "input_type": "single_claim"}
PROTECTED = [
    ("get", "/api/v1/examples"),
    ("get", "/api/v1/ready"),
    ("post", "/api/v1/analyze"),
]


def _key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


PRIVATE_KEY = _key()
OTHER_KEY = _key()
PUBLIC_KEYS = {"k1": PRIVATE_KEY.public_key()}


def key_for(token):
    kid = jwt.get_unverified_header(token).get("kid")
    try:
        return PUBLIC_KEYS[kid]
    except KeyError:
        raise jwt.PyJWKClientError(f"Unable to find a signing key that matches: {kid}") from None


def claims(**overrides):
    now = int(time.time())
    values = {
        "iss": ISSUER,
        "aud": PROJECT,
        "sub": "uid-1",
        "iat": now,
        "auth_time": now,
        "exp": now + 3600,
        "email": EMAIL,
        "email_verified": True,
        "firebase": {"sign_in_provider": "google.com"},
    }
    values.update(overrides)
    return {key: value for key, value in values.items() if value is not ...}


def token(key=PRIVATE_KEY, kid="k1", **overrides):
    headers = {"kid": kid} if kid is not None else {}
    return jwt.encode(claims(**overrides), key, algorithm="RS256", headers=headers)


def bearer(value):
    return {"Authorization": f"Bearer {value}"}


def authenticator(allowed=ALLOWED, lookup=key_for):
    settings = AuthSettings("firebase", PROJECT, frozenset(allowed))
    return Authenticator(settings, FirebaseVerifier(PROJECT, key_for=lookup))


@pytest.fixture
def pipeline(candidate, observations):
    retriever = Mock()
    retriever.retrieve.return_value = [candidate]
    client = Mock()
    client.observations.return_value = observations
    return AnalysisPipeline(retriever, client)


@pytest.fixture
def api(pipeline):
    return TestClient(create_app(pipeline, authenticator=authenticator(), allowed_origins=[]))


@pytest.fixture
def spy_api():
    """An enabled app whose pipeline records any call."""
    spy = Mock()
    client = TestClient(create_app(spy, authenticator=authenticator(), allowed_origins=[]))
    return client, spy


def call(client, method, path, headers=None):
    if method == "post":
        return client.post(path, json=ANALYZE_BODY, headers=headers or {})
    return client.get(path, headers=headers or {})


def assert_unauthenticated(response):
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Bearer")
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


def assert_forbidden(response):
    assert response.status_code == 403
    assert "WWW-Authenticate" not in response.headers
    assert response.json()["error"]["code"] == "FORBIDDEN"


def rejections(caplog):
    return [record for record in caplog.records if record.getMessage() == "auth_rejected"]


# 1. Disabled mode


def test_auth_mode_unset_admits_requests_without_a_header(pipeline, monkeypatch):
    monkeypatch.delenv("AUTH_MODE", raising=False)
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
    client = TestClient(create_app(pipeline))
    assert not client.app.state.authenticator.enabled
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/examples").status_code == 200
    assert client.post("/api/v1/analyze", json=ANALYZE_BODY).status_code == 200


def test_disabled_authenticator_returns_none():
    assert Authenticator(AuthSettings()).check(None) is None


@pytest.fixture
def public_api(pipeline):
    settings = AuthSettings.from_env({
        "AUTH_MODE": "firebase", "FIREBASE_PROJECT_ID": PROJECT,
        "AUTH_ACCESS_POLICY": "public",
    })
    auth = Authenticator(settings, FirebaseVerifier(PROJECT, key_for=key_for))
    return TestClient(create_app(pipeline, authenticator=auth, allowed_origins=[]))


def test_public_access_admits_verified_google_accounts_without_allowlist(public_api):
    for email in ["new-user@example.com", "another@gmail.com"]:
        headers = bearer(token(email=email))
        assert public_api.get("/api/v1/examples", headers=headers).status_code == 200
        assert public_api.post("/api/v1/analyze", json=ANALYZE_BODY, headers=headers).status_code == 200


def test_public_access_preserves_verified_owner_identity():
    auth = Authenticator(AuthSettings("firebase", PROJECT, access_policy="public"),
                         FirebaseVerifier(PROJECT, key_for=key_for))
    for uid in ["owner-one", "owner-two"]:
        assert auth.check(f"Bearer {token(sub=uid, email='new@example.com')}")["sub"] == uid


@pytest.mark.parametrize("policy", ["all", "*", "disabled", "pubic", " "])
def test_unknown_access_policy_fails_configuration(policy):
    with pytest.raises(ValueError, match="AUTH_ACCESS_POLICY"):
        AuthSettings.from_env({"AUTH_ACCESS_POLICY": policy})


def test_public_policy_does_not_warn_about_an_unused_allowlist(caplog):
    settings = AuthSettings.from_env({"AUTH_MODE": "firebase", "FIREBASE_PROJECT_ID": PROJECT,
                                      "AUTH_ACCESS_POLICY": " Public "})
    assert settings.access_policy == "public"
    assert "auth_allowlist_empty" not in caplog.text


# 2. Enabled mode without a token


def test_health_is_open_without_a_token(api):
    response = api.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_protected_routes_require_a_token(spy_api, method, path):
    client, spy = spy_api
    assert_unauthenticated(call(client, method, path))
    spy.analyze.assert_not_called()


# 3. Valid token


@pytest.mark.parametrize("email", [EMAIL, "allowed@example.com", "  ALLOWED@EXAMPLE.COM "])
def test_allowlisted_token_reaches_examples_and_analyze(api, email):
    headers = bearer(token(email=email))
    assert api.get("/api/v1/examples", headers=headers).status_code == 200
    response = api.post("/api/v1/analyze", json=ANALYZE_BODY, headers=headers)
    assert response.status_code == 200
    assert response.json()["claim_results"]


def test_lowercase_bearer_scheme_is_accepted(api):
    response = api.get("/api/v1/examples", headers={"Authorization": f"bearer {token()}"})
    assert response.status_code == 200


def test_verifier_returns_claims_for_a_valid_token():
    verified = FirebaseVerifier(PROJECT, key_for=key_for).verify(token())
    assert verified["sub"] == "uid-1"
    assert verified["email"] == EMAIL


# 4. 401 cases


def _hs256():
    return jwt.encode(claims(), "shared-secret-" * 4, algorithm="HS256", headers={"kid": "k1"})


def _alg_none():
    return jwt.encode(claims(), None, algorithm="none", headers={"kid": "k1"})


def _oversized():
    padded = token(padding="x" * MAX_TOKEN_BYTES)
    assert len(padded) > MAX_TOKEN_BYTES
    return padded


UNAUTHENTICATED_CASES = {
    "wrong_scheme": ({"Authorization": "Basic x"}, "missing_token"),
    "empty_bearer": ({"Authorization": "Bearer "}, "missing_token"),
    "bare_scheme": ({"Authorization": "Bearer"}, "missing_token"),
    "garbage": (bearer("not-a-jwt"), "invalid_token"),
    "wrong_audience": (lambda: bearer(token(aud="other-project")), "invalid_token"),
    "wrong_issuer": (
        lambda: bearer(token(iss="https://securetoken.google.com/other-project")),
        "invalid_token",
    ),
    "expired": (
        lambda: bearer(token(iat=int(time.time()) - 7200, exp=int(time.time()) - 120)),
        "expired",
    ),
    "other_key": (lambda: bearer(token(key=OTHER_KEY)), "invalid_token"),
    "unknown_kid": (lambda: bearer(token(kid="k2")), "unknown_key"),
    "hs256": (lambda: bearer(_hs256()), "unexpected_header"),
    "alg_none": (lambda: bearer(_alg_none()), "unexpected_header"),
    "missing_kid": (lambda: bearer(token(kid=None)), "unexpected_header"),
    "missing_auth_time": (lambda: bearer(token(auth_time=...)), "invalid_token"),
    "missing_sub": (lambda: bearer(token(sub=...)), "invalid_token"),
    "empty_sub": (lambda: bearer(token(sub="")), "invalid_subject"),
    "long_sub": (lambda: bearer(token(sub="u" * 129)), "invalid_subject"),
    "future_auth_time": (
        lambda: bearer(token(auth_time=int(time.time()) + 600)),
        "invalid_auth_time",
    ),
    "oversized": (lambda: bearer(_oversized()), "token_too_large"),
}


@pytest.mark.parametrize("case", list(UNAUTHENTICATED_CASES))
def test_public_access_still_rejects_invalid_tokens(public_api, case):
    headers, _ = UNAUTHENTICATED_CASES[case]
    headers = headers() if callable(headers) else headers
    assert_unauthenticated(public_api.get("/api/v1/examples", headers=headers))


@pytest.mark.parametrize("overrides", [
    {"email_verified": False}, {"email_verified": "true"}, {"email": ...}, {"email": " "},
    {"firebase": {"sign_in_provider": "password"}}, {"firebase": {"sign_in_provider": "anonymous"}},
])
def test_public_access_still_requires_verified_google_email(public_api, overrides):
    assert_forbidden(public_api.get("/api/v1/examples", headers=bearer(token(**overrides))))


@pytest.mark.parametrize("case", list(UNAUTHENTICATED_CASES))
def test_invalid_credentials_are_unauthenticated(spy_api, caplog, case):
    client, spy = spy_api
    headers, reason = UNAUTHENTICATED_CASES[case]
    headers = headers() if callable(headers) else headers
    caplog.set_level(logging.DEBUG)
    for method, path in PROTECTED:
        assert_unauthenticated(call(client, method, path, headers))
    spy.analyze.assert_not_called()
    assert {record.reason for record in rejections(caplog)} == {reason}
    assert {record.status_code for record in rejections(caplog)} == {401}


def test_expiry_within_leeway_is_accepted(api):
    now = int(time.time())
    headers = bearer(token(iat=now - 3600, exp=now - 5))
    assert api.get("/api/v1/examples", headers=headers).status_code == 200


def test_auth_time_uses_the_injected_clock():
    now = time.time()
    verifier = FirebaseVerifier(PROJECT, key_for=key_for, clock=lambda: now - 600)
    with pytest.raises(AuthError) as raised:
        verifier.verify(token())
    assert (raised.value.status, raised.value.reason) == (401, "invalid_auth_time")


# 5. 403 cases


FORBIDDEN_CASES = {
    "not_allowlisted": ({"email": "someone@example.com"}, "not_allowed"),
    "email_unverified": ({"email_verified": False}, "email_unverified"),
    "email_verified_missing": ({"email_verified": ...}, "email_unverified"),
    "email_verified_string": ({"email_verified": "true"}, "email_unverified"),
    "email_missing": ({"email": ...}, "email_unverified"),
    "password_provider": ({"firebase": {"sign_in_provider": "password"}}, "wrong_provider"),
    "firebase_missing": ({"firebase": ...}, "wrong_provider"),
}


@pytest.mark.parametrize("case", list(FORBIDDEN_CASES))
def test_unacceptable_accounts_are_forbidden(spy_api, caplog, case):
    client, spy = spy_api
    overrides, reason = FORBIDDEN_CASES[case]
    caplog.set_level(logging.DEBUG)
    headers = bearer(token(**overrides))
    for method, path in PROTECTED:
        assert_forbidden(call(client, method, path, headers))
    spy.analyze.assert_not_called()
    assert {record.reason for record in rejections(caplog)} == {reason}
    assert {record.status_code for record in rejections(caplog)} == {403}


# 6. Key-server outage


def test_key_server_outage_is_dependency_unavailable(pipeline, caplog):
    def unavailable(_token):
        raise jwt.PyJWKClientConnectionError("Fail to fetch data from the url")

    client = TestClient(
        create_app(pipeline, authenticator=authenticator(lookup=unavailable), allowed_origins=[])
    )
    caplog.set_level(logging.DEBUG)
    response = client.get("/api/v1/examples", headers=bearer(token()))
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
    assert "WWW-Authenticate" not in response.headers
    [record] = rejections(caplog)
    assert (record.status_code, record.reason) == (503, "keys_unavailable")


# 7. Logging never carries the token or email


def _logged_text(caplog):
    parts = [caplog.text]
    for record in caplog.records:
        parts.append(record.getMessage())
        parts.extend(repr(value) for value in vars(record).values())
    return "\n".join(parts)


@pytest.mark.parametrize(
    ("overrides", "status"),
    [
        ({"aud": "other-project"}, 401),
        ({"email": "Blocked@Example.com"}, 403),
        ({}, 200),
    ],
)
def test_logs_omit_token_and_email(api, caplog, overrides, status):
    caplog.set_level(logging.DEBUG)
    value = token(**overrides)
    email = overrides.get("email", EMAIL)
    response = api.post("/api/v1/analyze", json=ANALYZE_BODY, headers=bearer(value))
    assert response.status_code == status
    if status != 200:
        [record] = rejections(caplog)
        assert record.status_code == status
        assert value not in response.text
    text = _logged_text(caplog)
    assert caplog.records
    assert value not in text
    for part in value.split("."):
        assert part not in text
    assert email not in text and email.lower() not in text


# 8. Settings


def test_unknown_auth_mode_is_rejected():
    with pytest.raises(ValueError, match="AUTH_MODE"):
        AuthSettings.from_env({"AUTH_MODE": "cognito", "FIREBASE_PROJECT_ID": PROJECT})


def test_firebase_mode_requires_project_id():
    with pytest.raises(ValueError, match="FIREBASE_PROJECT_ID"):
        AuthSettings.from_env({"AUTH_MODE": "firebase", "FIREBASE_PROJECT_ID": "  "})


def test_blank_mode_is_disabled():
    settings = AuthSettings.from_env({"AUTH_MODE": "  "})
    assert settings.mode is None
    assert not Authenticator(settings).enabled


def test_settings_parse_mode_project_and_allowlist():
    settings = AuthSettings.from_env(
        {
            "AUTH_MODE": " Firebase ",
            "FIREBASE_PROJECT_ID": f" {PROJECT} ",
            "AUTH_ALLOWED_EMAILS": " Allowed@Example.com ,, ,SECOND@example.COM,",
        }
    )
    assert settings.mode == "firebase"
    assert settings.project_id == PROJECT
    assert settings.allowed_emails == {"allowed@example.com", "second@example.com"}


def test_settings_read_os_environ_by_default(monkeypatch):
    monkeypatch.setenv("AUTH_MODE", "firebase")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", PROJECT)
    monkeypatch.setenv("AUTH_ALLOWED_EMAILS", EMAIL)
    settings = AuthSettings.from_env()
    assert (settings.mode, settings.allowed_emails) == ("firebase", ALLOWED)


def test_empty_allowlist_warns_and_rejects_everyone(pipeline, caplog):
    caplog.set_level(logging.DEBUG)
    settings = AuthSettings.from_env({"AUTH_MODE": "firebase", "FIREBASE_PROJECT_ID": PROJECT})
    assert settings.allowed_emails == frozenset()
    assert "auth_allowlist_empty" in [record.getMessage() for record in caplog.records]
    client = TestClient(
        create_app(
            pipeline,
            authenticator=Authenticator(settings, FirebaseVerifier(PROJECT, key_for=key_for)),
            allowed_origins=[],
        )
    )
    assert_forbidden(client.get("/api/v1/examples", headers=bearer(token())))


def test_disabled_mode_does_not_warn_about_allowlist(caplog):
    caplog.set_level(logging.DEBUG)
    AuthSettings.from_env({})
    assert "auth_allowlist_empty" not in caplog.text


# 9. CORS


PREFLIGHT = {
    "Access-Control-Request-Method": "POST",
    "Access-Control-Request-Headers": "authorization,content-type",
}


def cors_client(pipeline, origins):
    return TestClient(create_app(pipeline, authenticator=authenticator(), allowed_origins=origins))


def test_preflight_from_allowed_origin_bypasses_auth(pipeline):
    client = cors_client(pipeline, [ORIGIN])
    response = client.options("/api/v1/analyze", headers={"Origin": ORIGIN, **PREFLIGHT})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ORIGIN
    allowed = response.headers["access-control-allow-headers"].lower()
    assert "authorization" in allowed and "content-type" in allowed
    assert "access-control-allow-credentials" not in response.headers


def test_rejected_request_from_allowed_origin_keeps_cors_headers(pipeline):
    client = cors_client(pipeline, [ORIGIN])
    response = client.get("/api/v1/examples", headers={"Origin": ORIGIN})
    assert_unauthenticated(response)
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_allowed_origin_with_token_succeeds(pipeline):
    client = cors_client(pipeline, [ORIGIN])
    response = client.post(
        "/api/v1/analyze", json=ANALYZE_BODY, headers={"Origin": ORIGIN, **bearer(token())}
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_disallowed_origin_gets_no_allow_origin(pipeline):
    client = cors_client(pipeline, [ORIGIN])
    evil = "https://evil.example.com"
    response = client.options("/api/v1/analyze", headers={"Origin": evil, **PREFLIGHT})
    assert "access-control-allow-origin" not in response.headers
    response = client.get("/api/v1/health", headers={"Origin": evil})
    assert "access-control-allow-origin" not in response.headers


def test_no_configured_origins_means_no_cors_headers(pipeline, monkeypatch):
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)
    for origins in ([], None):
        client = cors_client(pipeline, origins)
        response = client.options("/api/v1/analyze", headers={"Origin": ORIGIN, **PREFLIGHT})
        assert not any(name.startswith("access-control-") for name in response.headers)
        response = client.get("/api/v1/health", headers={"Origin": ORIGIN})
        assert not any(name.startswith("access-control-") for name in response.headers)


def test_wildcard_origin_allows_any_origin_without_credentials(pipeline):
    client = cors_client(pipeline, ["*"])
    for origin in (ORIGIN, "https://the-antagonist-513806.web.app"):
        response = client.options("/api/v1/analyze", headers={"Origin": origin, **PREFLIGHT})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "*"
        assert "authorization" in response.headers["access-control-allow-headers"].lower()
        assert "access-control-allow-credentials" not in response.headers
    # The wildcard opens CORS, not the API: requests still need a valid token.
    assert_unauthenticated(client.get("/api/v1/examples", headers={"Origin": ORIGIN}))
    response = client.post(
        "/api/v1/analyze", json=ANALYZE_BODY, headers={"Origin": ORIGIN, **bearer(token())}
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "*"
