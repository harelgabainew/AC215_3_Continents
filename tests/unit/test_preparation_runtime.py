# Claim HTTP, storage and worker together, with fake providers.
"""Real HTTP/storage/worker integration with controlled providers, never live calls."""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.main import create_app
from antagonist_api.preparation.repository import (
    LIMITS,
    PreparationError,
    PreparationRepository,
)
from antagonist_api.preparation.runtime import PreparationWorker
from tests.unit.test_preparation import prepare, proposal, request
from tests.unit.test_preparation_repository import answer, publish, setup


def test_claim_runtime_uses_shared_daily_allowance(monkeypatch, tmp_path):
    from antagonist_api.preparation.runtime import configuration, repository_from_env

    monkeypatch.setenv("DISCUSSION_STORE", "sqlite")
    monkeypatch.setenv("DISCUSSION_SQLITE_PATH", str(tmp_path / "allowance.sqlite"))
    monkeypatch.setenv("DISCUSSION_DAILY_BUDGET_MULTIPLIER", "1")
    original = configuration()
    monkeypatch.setenv("DISCUSSION_DAILY_BUDGET_MULTIPLIER", "2")
    repo = repository_from_env()
    assert repo.daily_budget_multiplier == 2
    assert repo.configuration != original


def client(repo):
    return TestClient(
        create_app(
            preparation_enabled=True,
            preparation_repository=repo,
            discussion_settings=DiscussionSettings(development_uid="harel"),
        )
    )


def test_http_answer_execution_refresh_and_unknown_references(tmp_path):
    repo, sid, _ = setup(tmp_path)
    initial, _ = publish(repo, sid)
    api = client(repo)
    assert api.get(f"/api/v1/preparations/{sid}").json()["status"] == "partial_ready"
    endpoint = f"/api/v1/preparations/{sid}/answers"
    invalid = api.post(
        endpoint,
        json={**answer(initial), "question_id": "foreign"},
        headers={"Idempotency-Key": "answer-invalid"},
    )
    assert invalid.status_code == 409
    accepted = api.post(
        endpoint, json=answer(initial), headers={"Idempotency-Key": "answer-valid"}
    )
    assert accepted.status_code == 202 and accepted.json()["revision"] == 1
    assert (
        api.post(
            endpoint, json=answer(initial), headers={"Idempotency-Key": "answer-valid"}
        ).json()["revision"]
        == 1
    )
    engine = SimpleNamespace(
        prepare=lambda req: prepare(proposal(), request(context=req["context"]))
    )
    worker = PreparationWorker(
        repo,
        engine_factory=lambda _: engine,
        observations_factory=lambda *_: SimpleNamespace(observations=lambda _: []),
    )
    assert worker.run(sid, "harel")
    assert (
        api.post(
            f"/api/v1/preparations/{sid}/execute", json={"expected_revision": 1}
        ).status_code
        == 202
    )
    assert worker.run(sid, "harel")
    refreshed = (
        client(PreparationRepository(repo.documents, clock=repo.clock))
        .get(f"/api/v1/preparations/{sid}")
        .json()
    )
    assert refreshed["status"] == "completed" and len(refreshed["evidence"]) == 2
    assert all(
        e["result"]["verdict"] == "INSUFFICIENT_EVIDENCE" for e in refreshed["evidence"]
    )
    assert not worker.run(sid, "harel")


def test_cumulative_budget_survives_answer_and_rejects_fresh_overrun(tmp_path):
    repo, sid, _ = setup(tmp_path)
    lease = repo.claim(sid, "harel", 0)
    call = repo.account(
        sid,
        "harel",
        0,
        lease["token"],
        {"jev_calls": 1, "output_tokens": 100},
        provider="jev",
    )
    repo.account(sid, "harel", 0, lease["token"], {"output_tokens": 50}, call_id=call)
    repo.fail(sid, "harel", 0, lease["token"], "controlled")
    assert repo.get(sid, "harel")["usage"] == {"jev_calls": 1, "output_tokens": 50}
    other = repo.create("harel", request(), "second-request")
    result, _ = publish(repo, other["id"])
    repo.answer(other["id"], "harel", answer(result), "answer-one")
    lease = repo.claim(other["id"], "harel", 1)
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(
            other["id"],
            "harel",
            1,
            lease["token"],
            {"jev_calls": LIMITS["jev_calls"] + 1},
            provider="jev",
        )
    assert repo.documents.read("admission")["usage"]["output_tokens"] == 50


def test_waiting_releases_capacity_and_changed_worker_stops_old_job(tmp_path):
    repo, sid, _ = setup(tmp_path)
    publish(repo, sid)
    another = repo.create("harel", request(), "second-request")
    changed = PreparationRepository(
        repo.documents, clock=repo.clock, configuration="changed"
    )
    value = changed.recover(another["id"], "harel")
    assert value["status"] == "failed" and value["error"] == "CONFIGURATION_CHANGED"


def test_disabled_routes_and_unowned_sessions(tmp_path):
    repo, sid, _ = setup(tmp_path)
    disabled = TestClient(create_app(preparation_enabled=False))
    assert disabled.get("/api/v1/preparations/capabilities").json()["enabled"] is False
    assert disabled.get(f"/api/v1/preparations/{sid}").status_code == 503
    alien = TestClient(
        create_app(
            preparation_enabled=True,
            preparation_repository=repo,
            discussion_settings=DiscussionSettings(development_uid="other"),
        )
    )
    assert alien.get(f"/api/v1/preparations/{sid}").status_code == 404


def test_unknown_keeps_unresolved_meaning_without_paid_retry(tmp_path):
    repo, sid, _ = setup(tmp_path)
    result, _ = publish(repo, sid)
    repo.answer(
        sid,
        "harel",
        {**answer(result), "unknown": True, "text": "I do not know"},
        "unknown-answer",
    )
    current = repo.get(sid, "harel")
    assert current["status"] == "partial_ready"
    assert not current["outbox"]["pending"]
    assert current["result"]["predicates"][0]["status"] == "blocked"
    assert current["usage"] == {} and current["result"]["questions"] == []


def test_measured_overrun_is_recorded_and_stops_further_calls(tmp_path):
    repo, sid, _ = setup(tmp_path)
    lease = repo.claim(sid, "harel", 0)
    call = repo.account(
        sid, "harel", 0, lease["token"], {"output_tokens": 1}, provider="jev"
    )
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(
            sid, "harel", 0, lease["token"], {"output_tokens": 70000}, call_id=call
        )
    assert repo.get(sid, "harel")["usage"]["output_tokens"] == 70000


def test_explicit_retry_keeps_allowance_and_invalidates_old_plan(tmp_path):
    repo, sid, _ = setup(tmp_path)
    result, _ = publish(repo, sid)
    first = repo.retry(sid, "harel", result.revision, "explicit-retry")
    again = repo.retry(sid, "harel", result.revision, "explicit-retry")
    assert first["revision"] == again["revision"] == 1
    assert first["result"] is None and first["assessments"] is None
    assert first["original_request"] == first["request"]
    assert repo.documents.read("admission")["daily_jobs"] == 1
    assert first["usage"] == again["usage"]


def test_worker_recomputes_optional_relationship_context_from_current_facts(tmp_path, monkeypatch):
    import antagonist_api.preparation.runtime as runtime
    from antagonist_contracts.preparation import PreparationResult

    repo, sid, _ = setup(tmp_path)
    raw = proposal()
    raw["links"] = [dict(premise_ids=["C1"], conclusion_id="C2", connective_quote="to")]
    prepared = prepare(raw)
    prepared = PreparationResult.model_validate({**prepared.model_dump(), "id": sid})
    lease = repo.claim(sid, "harel", 0)
    from tests.unit.test_preparation_repository import POLICY
    repo.publish(sid, "harel", 0, lease["token"], prepared, POLICY)
    seen = []

    def enrich(**kwargs):
        seen.append(kwargs)
        # A missing observation must keep the factual gate closed.
        assert all(a.gate == "unresolved" for a in kwargs["assessments"])
        return kwargs["assessments"]

    monkeypatch.setattr(runtime, "enrich_relationships", enrich)
    repo.queue_execution(sid, "harel", 0)
    worker = PreparationWorker(
        repo, observations_factory=lambda *_: SimpleNamespace(observations=lambda _: [])
    )
    worker.run(sid, "harel")
    current = repo.get(sid, "harel")
    assert len(seen) == 1 and len(seen[0]["results"]) == 2
    assert current["status"] == "completed"
    assert current["assessments"][0]["gate"] == "unresolved"


def test_three_explicit_retries_never_reset_provider_allowance(tmp_path):
    repo, sid, _ = setup(tmp_path)
    for n in range(3):
        result, _ = publish(repo, sid)
        repo.retry(sid, "harel", result.revision, f"operator-retry-{n}")
    result, _ = publish(repo, sid)
    with pytest.raises(PreparationError, match="RETRY_LIMIT"):
        repo.retry(sid, "harel", result.revision, "operator-retry-final")
    assert repo.documents.read("admission")["daily_jobs"] == 1
