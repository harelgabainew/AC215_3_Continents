# Integration: a validation extension keeps the quotas.
"""An explicit finite validation extension preserves real quota semantics."""
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs.repository import (
    BUDGETS,
    DAILY_BUDGETS,
    JobError,
    JobRepository,
)
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.jobs.validation_budget import ValidationBudgetPolicy
from antagonist_contracts import DiscussionRequest

POLICY = {
    "schema_version": "discussion-validation-budget-1", "id": "release-followup-five-jobs",
    "day": "2026-11-21", "reason": "Explicit user authorization for five release acceptance jobs within the existing USD ledger.",
    "additional_jobs": 5, "before": {"daily_jobs": 12, "usage": {
        "jev_calls": 439, "fred_requests": 18, "generation_calls": 30,
        "input_tokens": 1197691, "output_tokens": 184955}},
    "max_daily_jobs": 17, "daily_limits": {"jev_calls": 2000, "fred_requests": 5000,
        "generation_calls": 45, "input_tokens": 2447691, "output_tokens": 348795},
}


@pytest.fixture
def continuation(tmp_path):
    time = [datetime(2026, 11, 21, 12, tzinfo=UTC)]
    settings = DiscussionSettings(enabled=True, development_uid="evaluation", max_daily_jobs=17,
                                  sqlite_path=str(tmp_path / "existing.sqlite3"))
    store = SQLiteDocuments(settings.sqlite_path)
    before = {"day": "2026-11-21", "daily_jobs": 12, "usage": deepcopy(POLICY["before"]["usage"]), "active": {}}
    store.transact(["admission"], lambda _: ({"admission": deepcopy(before)}, None))
    policy = ValidationBudgetPolicy(POLICY)
    api = JobRepository(store, settings, clock=lambda: time[0])
    worker = JobRepository(store, settings, clock=lambda: time[0], budget_policy=policy)
    return api, worker, policy, time, before


def submit(api, number):
    return api.create("evaluation", DiscussionRequest(main_post={"id": "post", "author": "A", "text": "A policy preference."}), f"release-case-{number}")


def test_audited_extension_preserves_counters_defaults_and_restart(continuation):
    api, worker, policy, _, before = continuation
    audit = policy.install(worker)
    ledger = api.documents.read("admission")
    assert {k: ledger[k] for k in before} == before
    assert audit["definition"] == POLICY and audit["sha256"] == policy.sha256
    assert audit["applied_at"] == "2026-11-21T12:00:00Z"
    assert policy.install(worker) == audit
    assert DAILY_BUDGETS == {"jev_calls": 2000, "fred_requests": 5000, "generation_calls": 30, "input_tokens": 1500000, "output_tokens": 200000}
    assert api.configuration_revision == worker.configuration_revision


@pytest.mark.parametrize("defect", ["jobs", "usage", "active", "day"])
def test_extension_rejects_stale_start_without_mutating_ledger(continuation, defect):
    api, worker, policy, time, _ = continuation
    def mutate(values):
        ledger = values["admission"]
        if defect == "jobs":
            ledger["daily_jobs"] += 1
        elif defect == "usage":
            ledger["usage"]["generation_calls"] += 1
        elif defect == "active":
            ledger["active"]["job"] = {"owner": "someone"}
        else:
            time[0] += timedelta(days=1)
        return {"admission": ledger}, None
    api.documents.transact(["admission"], mutate)
    before = api.documents.read("admission")
    with pytest.raises(JobError, match="VALIDATION_BUDGET_(COUNTER|DAY)_MISMATCH"):
        policy.install(worker)
    assert api.documents.read("admission") == before


@pytest.mark.parametrize("local_exemption", [False, True])
def test_exact_five_job_envelope_and_all_usage_accumulate(continuation, local_exemption):
    api, worker, policy, _, _ = continuation
    api.settings = replace(api.settings, unlimited_local_daily_usage=local_exemption)
    worker.settings = replace(worker.settings, unlimited_local_daily_usage=local_exemption)
    policy.install(worker)
    for number in range(5):
        job = submit(api, number)
        claimed = worker.claim(job.job_id)
        attempt = claimed["lease"]["attempt_id"]
        assert claimed["validation_budget_policy_sha256"] == policy.sha256
        for _ in range(3):
            worker.account(job.job_id, attempt, {"generation_calls": 1}, provider="vertex")
        worker.account(job.job_id, attempt, {"input_tokens": 250000, "output_tokens": 32768})
        with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
            worker.account(job.job_id, attempt, {"generation_calls": 1}, provider="vertex")
        api.cancel(job.job_id, "evaluation")
        worker.complete(job.job_id, attempt)
    ledger = api.documents.read("admission")
    assert ledger["daily_jobs"] == 17
    assert ledger["usage"] == {"jev_calls": 439, "fred_requests": 18, "generation_calls": 45,
                               "input_tokens": 2447691, "output_tokens": 348795}
    with pytest.raises(JobError, match="DISCUSSION_DAILY_LIMIT"):
        submit(api, 6)
    # Even a mismatched API with a looser setting cannot admit a sixth grant job.
    loose_api = JobRepository(api.documents, replace(api.settings, max_daily_jobs=20), clock=api.clock)
    with pytest.raises(JobError, match="DISCUSSION_DAILY_LIMIT"):
        submit(loose_api, 7)
    assert policy.install(worker)["sha256"] == policy.sha256
    assert api.documents.read("admission")["usage"] == ledger["usage"]


def test_default_worker_cannot_silently_use_the_validation_allowance(continuation):
    api, worker, policy, _, _ = continuation
    policy.install(worker)
    job = submit(api, 1)
    claimed = worker.claim(job.job_id)
    before = api.documents.read("admission")
    with pytest.raises(JobError, match="VALIDATION_BUDGET_POLICY_REQUIRED"):
        api.account(job.job_id, claimed["lease"]["attempt_id"], {"jev_calls": 1}, provider="jev")
    assert api.documents.read("admission") == before


def test_extension_day_change_fails_without_counter_rollover(continuation):
    api, worker, policy, time, _ = continuation
    policy.install(worker)
    job = submit(api, 1)
    claimed = worker.claim(job.job_id)
    before = api.documents.read("admission")
    time[0] += timedelta(days=1)
    with pytest.raises(JobError, match="VALIDATION_BUDGET_DAY_MISMATCH"):
        worker.account(job.job_id, claimed["lease"]["attempt_id"], {"generation_calls": 1}, provider="vertex")
    assert api.documents.read("admission") == before


def test_policy_cannot_be_replaced_or_expanded(continuation):
    _, worker, policy, _, _ = continuation
    policy.install(worker)
    changed = deepcopy(POLICY)
    changed["id"] = "different-new-allowance"
    with pytest.raises(JobError, match="VALIDATION_BUDGET_POLICY_CONFLICT"):
        ValidationBudgetPolicy(changed).install(worker)
    changed = deepcopy(POLICY)
    changed["daily_limits"]["generation_calls"] += 1
    with pytest.raises(ValueError, match="finite"):
        ValidationBudgetPolicy(changed)


def test_continuation_cannot_run_hosted_or_with_wrong_admission_setting(continuation, monkeypatch):
    api, _, policy, _, _ = continuation
    with pytest.raises(ValueError, match="MAX_DAILY_JOBS"):
        policy.validate_settings(replace(api.settings, max_daily_jobs=20))
    with pytest.raises(ValueError, match="local SQLite"):
        policy.validate_settings(replace(api.settings, store="firestore"))
    monkeypatch.setenv("K_SERVICE", "hosted-worker")
    with pytest.raises(ValueError, match="local SQLite"):
        policy.validate_settings(api.settings)


def superseding_policy(continuation):
    api, worker, original, _, _ = continuation
    old_audit = original.install(worker)
    # Two terminal validation attempts retain their cumulative counters.
    def finish_two(values):
        ledger = values["admission"]
        ledger["daily_jobs"] = 14
        ledger["usage"] = {"jev_calls": 523, "fred_requests": 26, "generation_calls": 36,
                           "input_tokens": 1445690, "output_tokens": 224069}
        return {"admission": ledger}, None
    api.documents.transact(["admission"], finish_two)
    value = deepcopy(POLICY)
    value.update(schema_version="discussion-validation-budget-2", id="release-revision-five-jobs",
                 supersedes_sha256=original.sha256, max_daily_jobs=19)
    ledger = api.documents.read("admission")
    value["before"] = {"daily_jobs": ledger["daily_jobs"], "usage": deepcopy(ledger["usage"])}
    value["daily_limits"] = {key: max(DAILY_BUDGETS[key], ledger["usage"][key] + 5 * amount)
                             for key, amount in BUDGETS.items()}
    policy = ValidationBudgetPolicy(value)
    settings = replace(api.settings, max_daily_jobs=19)
    return (JobRepository(api.documents, settings, clock=api.clock),
            JobRepository(api.documents, settings, clock=api.clock, budget_policy=policy), policy, old_audit)


def test_explicit_supersession_keeps_history_counters_and_finite_new_envelope(continuation):
    api, worker, policy, previous = superseding_policy(continuation)
    before = api.documents.read("admission")
    audit = policy.install(worker)
    ledger = api.documents.read("admission")
    assert ledger["daily_jobs"] == before["daily_jobs"] == 14
    assert ledger["usage"] == before["usage"]
    assert ledger["validation_budget_policy_history"] == [{"policy": previous,
        "superseded_at": audit["applied_at"], "superseded_by_sha256": policy.sha256}]
    assert policy.install(worker) == audit
    assert len(api.documents.read("admission")["validation_budget_policy_history"]) == 1
    # A stale injected worker cannot use its superseded allowance or restore it.
    with pytest.raises(JobError, match="VALIDATION_BUDGET_POLICY_MISMATCH"):
        continuation[2].check_ledger(ledger, api.clock())
    with pytest.raises(JobError, match="VALIDATION_BUDGET_POLICY_CONFLICT"):
        continuation[2].install(continuation[1])
    for number in range(5):
        job = submit(api, number)
        claimed = worker.claim(job.job_id)
        assert claimed["validation_budget_policy_sha256"] == policy.sha256
        worker.account(job.job_id, claimed["lease"]["attempt_id"], BUDGETS, provider="vertex")
        api.cancel(job.job_id, "evaluation")
        worker.complete(job.job_id, claimed["lease"]["attempt_id"])
    final = api.documents.read("admission")
    assert final["daily_jobs"] == 19
    assert final["usage"] == {key: before["usage"][key] + 5 * amount for key, amount in BUDGETS.items()}
    with pytest.raises(JobError, match="DISCUSSION_DAILY_LIMIT"):
        submit(api, 6)


@pytest.mark.parametrize("defect", ["hash", "usage", "jobs", "active", "missing", "history"])
def test_supersession_rejects_mismatch_without_mutation(continuation, defect):
    api, worker, policy, _ = superseding_policy(continuation)
    def mutate(values):
        ledger = values["admission"]
        if defect == "hash":
            ledger["validation_budget_policy"]["sha256"] = "0" * 64
        elif defect == "usage":
            ledger["usage"]["generation_calls"] += 1
        elif defect == "jobs":
            ledger["daily_jobs"] += 1
        elif defect == "active":
            ledger["active"]["running"] = {"owner": "evaluation"}
        elif defect == "history":
            ledger["validation_budget_policy_history"] = "invalid"
        else:
            ledger.pop("validation_budget_policy")
        return {"admission": ledger}, None
    api.documents.transact(["admission"], mutate)
    before = api.documents.read("admission")
    with pytest.raises(JobError):
        policy.install(worker)
    assert api.documents.read("admission") == before


def test_supersession_rejects_day_change_and_unbounded_allowance(continuation):
    api, worker, policy, _ = superseding_policy(continuation)
    continuation[3][0] += timedelta(days=1)
    before = api.documents.read("admission")
    with pytest.raises(JobError, match="VALIDATION_BUDGET_DAY_MISMATCH"):
        policy.install(worker)
    assert api.documents.read("admission") == before
    changed = deepcopy(policy.value)
    changed["additional_jobs"] = 6
    with pytest.raises(ValueError, match="five"):
        ValidationBudgetPolicy(changed)
