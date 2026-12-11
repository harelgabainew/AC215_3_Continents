# Firestore retry, Cloud Tasks payload, worker token check.
import base64
import json
from urllib.parse import unquote

import httpx
import pytest

from antagonist_api.discussion_worker import TaskIdentity
from antagonist_api.jobs.dispatch import CloudTasksDispatcher
from antagonist_api.jobs.repository import JobError
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import (
    FirestoreDocuments,
    MetadataAccessToken,
    StoreUnavailable,
)


def test_firestore_transaction_read_write_conflict_retry_and_ttl():
    records, commits, rollbacks = {}, [], []
    first = True
    def serve(request):
        nonlocal first
        assert request.headers["Authorization"] == "Bearer private-access-token"
        path = unquote(request.url.path)
        if path.endswith(":beginTransaction"):
            return httpx.Response(200, json={"transaction": "transaction-id"})
        if path.endswith(":rollback"):
            rollbacks.append(True)
            return httpx.Response(200, json={})
        if path.endswith(":commit"):
            body = json.loads(request.content)
            commits.append(body)
            if first:
                first = False
                return httpx.Response(409, json={"error": {"status": "ABORTED"}})
            for write in body["writes"]:
                document = write["update"]
                records[document["name"].split("/")[-1]] = document
            return httpx.Response(200, json={"commitTime": "2026-11-21T00:00:00Z"})
        key = path.split("/")[-1]
        return httpx.Response(200, json=records[key]) if key in records else httpx.Response(404, json={})
    store = FirestoreDocuments("test-project", "(default)", "discussion_jobs", token=lambda: "private-access-token", transport=httpx.MockTransport(serve))
    expiry = "2026-11-28T00:00:00Z"
    value = {"text": "private discussion", "expires_at": expiry}
    assert store.transact(["job_abc"], lambda rows: ({"job_abc": value}, "created")) == "created"
    assert store.read("job_abc") == value
    assert len(commits) == 2 and len(rollbacks) == 1
    stored = records["job_abc"]
    assert stored["fields"]["expires_at"]["timestampValue"] == expiry
    assert "/databases/(default)/" in stored["name"]
    assert "private discussion" in stored["fields"]["payload"]["stringValue"]


def test_workload_token_is_cached_and_failure_sanitized():
    calls = []
    def serve(request):
        calls.append(request)
        assert request.headers["Metadata-Flavor"] == "Google"
        return httpx.Response(200, json={"access_token": "secret", "expires_in": 3600})
    token = MetadataAccessToken(httpx.MockTransport(serve))
    assert token() == token() == "secret" and len(calls) == 1
    failed = MetadataAccessToken(httpx.MockTransport(lambda _: httpx.Response(500, text="sensitive upstream content")))
    with pytest.raises(StoreUnavailable) as error:
        failed()
    assert "sensitive" not in str(error.value)


def test_cloud_task_identity_and_payload_never_contain_discussion_or_user_token():
    captured = []
    settings = DiscussionSettings(store="firestore", queue_project="project", queue_location="region", queue_name="queue", worker_url="https://worker.example.run.app", task_service_account="tasks@project.iam.gserviceaccount.com")
    def serve(request):
        captured.append(json.loads(request.content))
        return httpx.Response(409, json={"error": {"status": "ALREADY_EXISTS"}})
    dispatcher = CloudTasksDispatcher(settings, token=lambda: "secret", transport=httpx.MockTransport(serve))
    job = {"job_id": "a" * 32, "input_revision": "b" * 64, "dispatch_token": "c" * 32, "stages": [{"id": "classify:post", "status": "pending"}], "outbox": {"generation": 1}, "request": {"text": "private discussion"}}
    dispatcher.send(job)
    dispatcher.send(job)
    assert captured[0] == captured[1]
    http = captured[0]["task"]["httpRequest"]
    assert http["oidcToken"] == {"serviceAccountEmail": settings.task_service_account, "audience": settings.worker_url}
    body = json.loads(base64.b64decode(http["body"]))
    assert set(body) == {"job_id", "stage_id", "input_revision", "generation", "dispatch_token"}
    assert "private discussion" not in json.dumps(captured)


def test_task_oidc_requires_correct_service_account_audience_and_issuer(monkeypatch):
    settings = DiscussionSettings(store="firestore", worker_url="https://worker.example.run.app", task_service_account="task@example", reconciler_service_account="scheduler@example")
    claims = {"iss": "https://accounts.google.com", "email": "task@example", "email_verified": True}
    def decode(token, key, **kwargs):
        assert kwargs["audience"] == settings.worker_url
        assert kwargs["algorithms"] == ["RS256"]
        return claims
    monkeypatch.setattr("antagonist_api.discussion_worker.jwt.decode", decode)
    identity = TaskIdentity(settings, key_for=lambda _: "key")
    identity.check("Bearer token")
    with pytest.raises(JobError, match="INVALID_TASK_IDENTITY"):
        identity.check("Bearer token", reconciler=True)
    claims.update(email="scheduler@example")
    identity.check("Bearer token", reconciler=True)
    claims.update(iss="https://attacker.invalid")
    with pytest.raises(JobError, match="INVALID_TASK_IDENTITY"):
        identity.check("Bearer token", reconciler=True)
