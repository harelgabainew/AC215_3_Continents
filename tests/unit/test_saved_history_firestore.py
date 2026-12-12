"""Reopen a saved nullable result through authenticated HTTP after store recreation.

The actual Firestore REST adapter runs against a controlled transport, not GCP.
"""
import json
from pathlib import Path
from urllib.parse import unquote

import httpx
from fastapi.testclient import TestClient

from antagonist_api.jobs.storage import FirestoreDocuments
from antagonist_api.main import create_app
from antagonist_api.preparation.repository import PreparationRepository
from antagonist_contracts import AnalysisResponse
from tests.unit.test_api_auth import authenticator, bearer, token


def test_firestore_history_restores_null_context_and_enforces_owner():
    documents = {}
    def serve(request):
        path = unquote(request.url.path)
        if path.endswith(":beginTransaction"):
            return httpx.Response(200, json={"transaction": "transaction"})
        if path.endswith(":commit"):
            for write in json.loads(request.content)["writes"]:
                value = write["update"]
                documents[value["name"].split("/")[-1]] = value
            return httpx.Response(200, json={})
        key = path.split("/")[-1]
        return httpx.Response(200, json=documents[key]) if key in documents else httpx.Response(404, json={})
    def repository():
        store = FirestoreDocuments("test-project", "saved-jobs", "jobs",
            token=lambda: "controlled-access-token", transport=httpx.MockTransport(serve))
        return PreparationRepository(store)

    repo = repository()
    analysis = json.loads(Path("tests/fixtures/ere-model-analysis.json").read_text(encoding="utf-8"))
    analysis.update(model_version=None, snapshot_id=None)
    for result in analysis["claim_results"]:
        for candidate in result.get("candidates", []):
            candidate["reranking"] = None
    analysis = AnalysisResponse.model_validate(analysis)
    created = repo.create("uid-1", {"source": {"id": "claim", "text": analysis.submitted_text},
        "reference_date": "2026-12-12", "evidence_first": True}, "saved-history-test")
    sid = created["id"]
    lease = repo.claim(sid, "uid-1", 0)
    repo.publish_initial(sid, "uid-1", 0, lease["token"], analysis)
    # A fresh repository/app must restore Firestore data, not an in-memory cache.
    app = create_app(authenticator=authenticator(), preparation_enabled=True,
        preparation_repository=repository())
    client = TestClient(app)
    path = f"/api/v1/preparations/{sid}"
    assert client.get(path).status_code == 401
    assert client.get(path, headers=bearer(token(sub="uid-2"))).status_code == 404
    response = client.get(path, headers=bearer(token()))
    assert response.status_code == 200
    restored = response.json()["analysis"]
    assert restored == analysis.model_dump(mode="json")
    assert restored["snapshot_id"] is None and restored["model_version"] is None
    assert "owner" not in response.json()
