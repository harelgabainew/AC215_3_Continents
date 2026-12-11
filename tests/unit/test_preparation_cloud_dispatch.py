# Claim tasks go to Cloud Tasks with a signed identity and no text.
"""Private task dispatch with real signed identities and offline HTTP transports."""

import base64
import json
from types import SimpleNamespace

import httpx
from fastapi.testclient import TestClient

from antagonist_api.discussion_worker import create_worker_app
from antagonist_api.jobs.dispatch import CloudTasksDispatcher
from antagonist_api.preparation.dispatch import reconcile_preparations
from antagonist_api.preparation.runtime import PreparationWorker
from tests.unit.test_discussion_worker_routes import hosted, identity, token
from tests.unit.test_preparation import prepare, request
from tests.unit.test_preparation_repository import setup


def test_authenticated_cloud_claim_task_duplicate_stale_and_unknown_owner(tmp_path):
    repo, sid, _ = setup(tmp_path)
    worker = PreparationWorker(repo, engine_factory=lambda c: SimpleNamespace(prepare=lambda r: prepare(source=request())))
    api = TestClient(create_worker_app(settings=hosted(), identity=identity(),
        preparation_repository=repo, preparation_worker=worker, preparation_enabled=True))
    value = repo.get(sid, "harel")
    payload = dict(session_id=sid, revision=value["revision"], work=value["work"], configuration=value["configuration"])
    endpoint = "/internal/preparations/run"
    assert api.post(endpoint, json=payload).status_code == 401
    assert api.post(endpoint, json=payload, headers={"Authorization": "Bearer " + token(email="other@example.com")}).status_code == 401
    headers = {"Authorization": "Bearer " + token()}
    assert api.post(endpoint, json={**payload, "revision": 99}, headers=headers).json() == {"accepted": False}
    assert api.post(endpoint, json={**payload, "owner": "attacker"}, headers=headers).status_code == 422
    assert api.post(endpoint, json=payload, headers=headers).json() == {"accepted": True}
    assert api.post(endpoint, json=payload, headers=headers).json() == {"accepted": False}
    assert repo.get(sid, "harel")["status"] == "ready"


def test_outbox_uses_oidc_deterministic_name_and_no_source_text(tmp_path):
    repo, sid, _ = setup(tmp_path)
    sent = []
    def transport(req):
        sent.append(json.loads(req.content)["task"])
        return httpx.Response(200, json={})
    settings = hosted(queue_project="p", queue_location="us-central1", queue_name="q")
    dispatcher = CloudTasksDispatcher(settings, token=lambda: "test", transport=httpx.MockTransport(transport))
    assert reconcile_preparations(repo, dispatcher) == 1
    assert reconcile_preparations(repo, dispatcher) == 0
    task = sent[0]
    body = json.loads(base64.b64decode(task["httpRequest"]["body"]))
    assert set(body) == {"session_id", "revision", "work", "configuration"}
    assert body["session_id"] == sid
    assert task["httpRequest"]["url"].endswith("/internal/preparations/run")
    assert task["httpRequest"]["oidcToken"]["audience"] == settings.worker_url
    assert not repo.get(sid, "harel")["outbox"]["pending"]
