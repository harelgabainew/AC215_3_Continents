# Integration: Discussion routes: create, poll, cancel, limits.
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from antagonist_api.auth import Authenticator, AuthError, AuthSettings
from antagonist_api.discussion_worker import create_worker_app
from antagonist_api.jobs.repository import JobRepository
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.main import create_app


def app(tmp_path, **overrides):
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "jobs.sqlite"), **overrides)
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    return create_app(pipeline=object(), authenticator=Authenticator(AuthSettings()), discussion_settings=settings, discussion_repository=repo)


def payload():
    return {"main_post": {"id": "post", "author": "A", "text": "Invest in education."}, "comments": [], "time_zone": "UTC"}


@pytest.mark.parametrize("version", ["discussion-1.0", "discussion-2.0"])
def test_daily_limit_is_not_busy_and_rejection_preserves_usage(tmp_path, version):
    application = app(tmp_path, preparation_enabled=True)
    repo = application.state.discussion_repository
    now = datetime(2026, 11, 30, 23, 58, 59, 500000, tzinfo=UTC)
    repo.clock = lambda: now
    before = {"active": {}, "day": "2026-11-30", "daily_jobs": 25,
              "usage": {"generation_calls": 49, "output_tokens": 336505}}
    repo.documents.transact(["admission"], lambda _: ({"admission": before}, None))
    client = TestClient(application)
    request = {**payload(), "schema_version": version}
    if version == "discussion-2.0":
        request["facts_only"] = True
    headers = {"Idempotency-Key": "daily-capacity-test"}
    response = client.post("/api/v1/discussions", json=request, headers=headers)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "DISCUSSION_DAILY_LIMIT"
    assert "00:00 UTC" in response.json()["error"]["message"]
    assert response.headers["Retry-After"] == "61"
    assert repo.documents.read("admission") == before
    assert not repo.candidates()
    # A short wait cannot restore daily admission; the normal UTC day boundary can.
    now += timedelta(seconds=30)
    assert client.post("/api/v1/discussions", json=request, headers=headers).status_code == 429
    assert repo.documents.read("admission") == before
    now += timedelta(seconds=31)
    assert client.post("/api/v1/discussions", json=request, headers=headers).status_code == 202


def test_open_job_and_global_busy_have_distinct_codes(tmp_path):
    application = app(tmp_path, max_active_jobs=1)
    repo = application.state.discussion_repository
    client = TestClient(application)
    response = client.post("/api/v1/discussions", json=payload(), headers={"Idempotency-Key": "first-capacity-test"})
    assert response.status_code == 202
    response = client.post("/api/v1/discussions", json=payload(), headers={"Idempotency-Key": "second-capacity-test"})
    assert response.json()["error"]["code"] == "USER_JOB_LIMIT"
    assert response.headers["Retry-After"] == "30"
    saved = repo.documents.read("admission")
    for entry in saved["active"].values():
        entry["owner"] = "different-user"
    repo.documents.transact(["admission"], lambda _: ({"admission": saved}, None))
    response = client.post("/api/v1/discussions", json=payload(), headers={"Idempotency-Key": "third-capacity-test"})
    assert response.json()["error"]["code"] == "DISCUSSION_CAPACITY"
    assert repo.documents.read("admission") == saved


def test_create_poll_cancel_and_conflict(tmp_path):
    client = TestClient(app(tmp_path))
    headers = {"Idempotency-Key": "request-0001"}
    response = client.post("/api/v1/discussions", json=payload(), headers=headers)
    assert response.status_code == 202
    body = response.json()
    assert "owner" not in body and "calls" not in body
    assert body["request"]["main_post"]["text"] == payload()["main_post"]["text"]
    assert client.get(body["status_url"]).json()["job_id"] == body["job_id"]
    changed = payload()
    changed["main_post"]["text"] = "A different position."
    assert client.post("/api/v1/discussions", json=changed, headers=headers).status_code == 409
    assert client.post(body["status_url"] + "/cancel").json()["status"] == "cancelled"


def test_duplicate_keys_rejected_without_logging_input(tmp_path):
    client = TestClient(app(tmp_path))
    response = client.post("/api/v1/discussions", content='{"main_post":{},"main_post":{}}', headers={"Content-Type": "application/json", "Idempotency-Key": "request-0001"})
    assert response.status_code == 422


def test_chunked_body_without_content_length_is_bounded(tmp_path):
    client = TestClient(app(tmp_path))
    response = client.post("/api/v1/discussions", content=iter([b"x" * 60000, b"x" * 60000]), headers={"Content-Type": "application/json", "Idempotency-Key": "request-0001"})
    assert response.status_code == 413


def test_disabled_default_capability_is_cheap_and_old_discussion_stays_501(tmp_path):
    application = create_app(pipeline=object(), authenticator=Authenticator(AuthSettings()), discussion_settings=DiscussionSettings())
    client = TestClient(application)
    assert client.get("/api/v1/discussions/capabilities").json()["enabled"] is False
    assert application.state.discussion_repository is None
    assert client.post("/api/v1/discussions", json=payload()).status_code == 503
    assert client.post("/api/v1/analyze", json={"text": "An argument", "input_type": "discussion"}).status_code == 501


def test_enabled_without_an_identity_fails_closed(tmp_path):
    application = create_app(pipeline=object(), authenticator=Authenticator(AuthSettings()), discussion_settings=DiscussionSettings(enabled=True, sqlite_path=str(tmp_path / "none.sqlite")))
    client = TestClient(application)
    assert client.get("/api/v1/discussions/capabilities").json()["enabled"] is False
    assert client.post("/api/v1/discussions", json=payload()).status_code == 503


@pytest.mark.parametrize("environment", [{"K_SERVICE": "hosted"}, {"DISCUSSION_STORE": "firestore"}])
def test_development_identity_rejected_in_hosted_configuration(environment):
    with pytest.raises(ValueError, match="Development"):
        DiscussionSettings.from_env({**environment, "DISCUSSION_DEVELOPMENT_UID": "dev"})


def test_worker_health_is_cheap_and_tasks_require_identity():
    client = TestClient(create_worker_app(settings=DiscussionSettings()))
    assert client.get("/health").status_code == 200
    assert client.post("/internal/discussions/reconcile").status_code == 403


def test_every_owned_route_rechecks_authenticated_subject(tmp_path):
    class TestIdentity:
        enabled = True
        def check(self, authorization):
            if authorization not in {"Bearer owner", "Bearer another"}:
                raise AuthError(401, "UNAUTHENTICATED", "Sign in.", "test_missing_token")
            return {"sub": authorization.split()[1]}
    application = app(tmp_path)
    application.state.authenticator = TestIdentity()
    client = TestClient(application)
    headers = {"Authorization": "Bearer owner", "Idempotency-Key": "owned-request-1"}
    response = client.post("/api/v1/discussions", json=payload(), headers=headers)
    url = response.json()["status_url"]
    for path, method in [(url, "get"), (url + "/cancel", "post")]:
        assert getattr(client, method)(path).status_code == 401
        assert getattr(client, method)(path, headers={"Authorization": "Bearer another"}).status_code == 404
    assert client.get("/api/v1/discussions/capabilities").status_code == 401
    assert client.get(url, headers=headers).status_code == 200


def test_idempotency_header_is_permitted_for_explicit_cors_origin(tmp_path):
    application = create_app(pipeline=object(), authenticator=Authenticator(AuthSettings()), allowed_origins=["https://frontend.example"], discussion_settings=DiscussionSettings())
    response = TestClient(application).options("/api/v1/discussions", headers={"Origin": "https://frontend.example", "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type,idempotency-key"})
    assert response.status_code == 200
    assert "idempotency-key" in response.headers["access-control-allow-headers"].lower()


def test_offline_browser_fixture_completes_through_production_routes_and_runner():
    from time import monotonic, sleep

    from tests.frontend_integration.api import app as fixture_app
    with TestClient(fixture_app) as client:
        body = payload()
        body["main_post"]["text"] = "UNRATE rose from January 2019 to June 2019."
        response = client.post("/api/v1/discussions", json=body, headers={"Idempotency-Key": "browser-fixture-test"})
        assert response.status_code == 202
        status_url = response.json()["status_url"]
        until = monotonic() + 5
        while monotonic() < until:
            snapshot = client.get(status_url).json()
            if snapshot["status"] in {"completed", "partial", "failed"}:
                break
            sleep(0.05)
        assert snapshot["status"] == "completed", snapshot
        assert snapshot["result"]["sources"][0]["analysis"]["execution_mode"] == "live"
        assert snapshot["result"]["roles"]["arbiter"]["model"] == "offline-browser-fixture"
