# Claim session lifecycle: answers, duplicates, expiry, cancel.
"""Controlled durable lifecycle tests; no model or provider calls."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs.repository import DAILY_BUDGETS
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.preparation.repository import (
    PreparationError,
    PreparationRepository,
)
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_contracts.preparation import PreparationRequest, PreparationResult
from tests.unit.test_preparation import prepare, proposal, request

POLICY = {
    k: k + "-v1" for k in ("catalog", "compiler", "verifier", "vintage", "acquisition")
}


def setup(tmp_path):
    now = [datetime(2026, 11, 30, 12, tzinfo=UTC)]
    repo = PreparationRepository(
        SQLiteDocuments(str(tmp_path / "sessions.sqlite")), clock=lambda: now[0]
    )
    session = repo.create("harel", request(), "initial-request")
    return repo, session["id"], now


def test_local_claim_owner_has_no_daily_or_personal_history_cap(tmp_path):
    repo = PreparationRepository(SQLiteDocuments(str(tmp_path / "unlimited.sqlite")), unlimited_daily_owner="harel")
    before = {"active": {}, "day": repo.clock().date().isoformat(), "daily_jobs": 25,
              "usage": {"generation_calls": 49, "output_tokens": 336505}}
    repo.documents.transact(["admission"], lambda _: ({"admission": before}, None))
    for n in range(22):
        session = repo.create("harel", request(), f"local-unlimited-{n}")
        repo.cancel(session["id"], "harel", 0)
    assert repo.documents.read("admission")["daily_jobs"] == 47
    assert repo.documents.read("admission")["usage"] == before["usage"]
    with pytest.raises(PreparationError, match="DAILY_CAPACITY"):
        repo.create("someone-else", request(), "ordinary-claim-limit")
    session = repo.create("harel", request(), "local-provider-check")
    lease = repo.claim(session["id"], "harel", 0)
    repo.account(session["id"], "harel", 0, lease["token"], {"generation_calls": 1, "output_tokens": 4096}, provider="vertex")
    assert repo.documents.read("admission")["usage"]["generation_calls"] == 50
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(session["id"], "harel", 0, lease["token"], {"generation_calls": 8}, provider="vertex")
    with pytest.raises(PreparationError, match="CAPACITY"):
        repo.create("harel", request(), "local-concurrency-check")


def test_claim_daily_allowance_keeps_usage_and_per_session_limits(tmp_path):
    repo, sid, _ = setup(tmp_path)
    lease = repo.claim(sid, "harel", 0)
    token = lease["token"]
    ledger = repo.documents.read("admission")
    ledger["usage"] = {"input_tokens": DAILY_BUDGETS["input_tokens"]}
    repo.documents.transact(["admission"], lambda _: ({"admission": ledger}, None))
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(sid, "harel", 0, token, {"input_tokens": 1}, provider="jev")
    expanded = PreparationRepository(repo.documents, clock=repo.clock, daily_budget_multiplier=2)
    expanded.account(sid, "harel", 0, token, {"input_tokens": 100}, provider="jev")
    assert repo.documents.read("admission")["usage"]["input_tokens"] == DAILY_BUDGETS["input_tokens"] + 100
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        expanded.account(sid, "harel", 0, token, {"input_tokens": 250000}, provider="jev")
    ledger = repo.documents.read("admission")
    ledger["usage"]["input_tokens"] = 2 * DAILY_BUDGETS["input_tokens"]
    repo.documents.transact(["admission"], lambda _: ({"admission": ledger}, None))
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        expanded.account(sid, "harel", 0, token, {"input_tokens": 1}, provider="jev")


@pytest.mark.parametrize("multiplier", [0, 11, 1.5, True])
def test_claim_rejects_invalid_daily_allowance(tmp_path, multiplier):
    with pytest.raises(ValueError, match="DISCUSSION_DAILY_BUDGET_MULTIPLIER"):
        PreparationRepository(SQLiteDocuments(str(tmp_path / "invalid.sqlite")), daily_budget_multiplier=multiplier)


def publish(repo, sid, *, missing=True, changed=False, policy=POLICY):
    session = repo.get(sid, "harel")
    raw = proposal()
    if missing:
        raw["predicates"][0]["interpretation"].update(periods=[], missing=["periods"])
    if changed:
        raw["predicates"][1]["interpretation"]["periods"] = ["2024-03"]
    result = prepare(
        raw,
        source=PreparationRequest.model_validate(session["request"]),
    )
    result = PreparationResult.model_validate(
        {**result.model_dump(), "id": sid, "revision": session["revision"]}
    )
    lease = repo.claim(sid, "harel", session["revision"])
    repo.publish(sid, "harel", session["revision"], lease["token"], result, policy)
    return result, lease


def persist_available(repo, sid, result):
    repo.queue_execution(sid, "harel", result.revision, allow_partial=True)
    lease = repo.claim(sid, "harel", result.revision)
    p = result.predicates[1]
    # A genuine executor result on deliberately absent test observations.
    receipt = QuantitativeVerifier().verify(p.claim, [])
    identity = repo.save_receipt(
        sid, "harel", result.revision, lease["token"], p.id, receipt
    )
    repo.finish_execution(
        sid, "harel", result.revision, lease["token"], error="later_test_failure"
    )
    return identity, receipt, lease


def answer(result):
    return dict(
        preparation_id=result.id,
        expected_revision=result.revision,
        question_id=result.questions[0].id,
        text="January to February 2024",
        unknown=False,
    )


@pytest.mark.parametrize("changed", [False, True])
def test_answer_preserves_unchanged_receipt_and_invalidates_changed_check(
    tmp_path, changed
):
    repo, sid, _ = setup(tmp_path)
    result, _ = publish(repo, sid)
    identity, _, _ = persist_available(repo, sid, result)
    ack = repo.answer(sid, "harel", answer(result), "answer-one")
    assert ack["revision"] == 1
    pending = repo.get(sid, "harel")
    assert pending["usable_receipts"] == {} and pending["assessments"] is None
    assert pending["request"]["source"] == pending["original_request"]["source"]
    assert pending["request"]["context"][0]["origin"] == "user_answer"
    # A fresh repository object simulates process restart.
    restarted = PreparationRepository(repo.documents, clock=repo.clock)
    publish(restarted, sid, missing=False, changed=changed)
    current = restarted.get(sid, "harel")
    assert bool(current["usable_receipts"]) is not changed
    if not changed:
        assert current["receipts"][current["usable_receipts"]["C2"]]["id"] == identity
    assert len(current["receipts"]) == 1  # Old evidence remains historical.


def test_repeated_answer_and_create_do_not_queue_duplicate_work(tmp_path):
    repo, sid, _ = setup(tmp_path)
    assert repo.create("harel", request(), "initial-request")["id"] == sid
    result, _ = publish(repo, sid)
    first = repo.answer(sid, "harel", answer(result), "answer-one")
    assert repo.answer(sid, "harel", answer(result), "answer-one") == first
    with pytest.raises(PreparationError, match="CONFLICT"):
        repo.answer(
            sid, "harel", {**answer(result), "text": "another answer"}, "answer-one"
        )
    assert repo.get(sid, "harel")["revision"] == 1


def test_owner_revision_expiry_cancellation_and_late_result_guards(tmp_path):
    repo, sid, now = setup(tmp_path)
    with pytest.raises(PreparationError, match="NOT_FOUND"):
        repo.get(sid, "other")
    result, old = publish(repo, sid)
    repo.answer(sid, "harel", answer(result), "answer-one")
    with pytest.raises(PreparationError, match="STALE_REVISION"):
        repo.publish(sid, "harel", 0, old["token"], result, POLICY)
    repo.cancel(sid, "harel", 1)
    with pytest.raises(PreparationError):
        repo.claim(sid, "harel", 1)
    now[0] += timedelta(days=2)
    with pytest.raises(PreparationError, match="EXPIRED"):
        repo.get(sid, "harel")


def test_only_one_worker_can_claim_and_expired_lease_cannot_publish(tmp_path):
    repo, sid, now = setup(tmp_path)

    def claim():
        try:
            return repo.claim(sid, "harel", 0)
        except PreparationError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        leases = list(pool.map(lambda _: claim(), range(2)))
    assert sum(x is not None for x in leases) == 1
    result = prepare().model_dump()
    result.update(id=sid)
    now[0] += timedelta(seconds=301)
    with pytest.raises(PreparationError, match="STALE_LEASE"):
        repo.publish(
            sid, "harel", 0, next(x for x in leases if x)["token"], result, POLICY
        )


def test_evidence_policy_change_prevents_reuse(tmp_path):
    repo, sid, _ = setup(tmp_path)
    result, _ = publish(repo, sid)
    persist_available(repo, sid, result)
    repo.answer(sid, "harel", answer(result), "answer-one")
    publish(repo, sid, missing=False, policy={**POLICY, "vintage": "different-vintage"})
    assert repo.get(sid, "harel")["usable_receipts"] == {}


def counting_transactions(repo):
    calls = []
    original = repo.documents.transact

    def transact(keys, change):
        calls.append(list(keys))
        return original(keys, change)

    repo.documents.transact = transact
    return calls


def test_recover_reads_a_healthy_session_without_a_transaction(tmp_path):
    # Status polls call recover every few seconds; they must not lock the
    # session and shared index documents that the worker writes.
    repo, sid, _ = setup(tmp_path)
    lease = repo.claim(sid, "harel", 0)
    calls = counting_transactions(repo)
    value = repo.recover(sid, "harel")
    assert calls == []
    assert value == repo.get(sid, "harel")
    assert value["status"] == "running" and value["lease"]["token"] == lease["token"]


def test_recover_still_repairs_an_expired_worker_lease(tmp_path):
    repo, sid, now = setup(tmp_path)
    repo.claim(sid, "harel", 0)
    now[0] += timedelta(seconds=301)
    calls = counting_transactions(repo)
    value = repo.recover(sid, "harel")
    assert len(calls) == 1
    assert value["status"] == "failed" and value["error"] == "WORKER_INTERRUPTED"
    assert value["lease"] is None
    assert repo.pending()[sid]["status"] == "failed"
