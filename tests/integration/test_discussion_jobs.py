# Integration: Discussion job store: idempotency, capacity, retention.
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs.dispatch import reconcile
from antagonist_api.jobs.repository import JobError, JobRepository, public
from antagonist_api.jobs.runtime import StageControl, StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_contracts import (
    DiscussionClassification,
    DiscussionRequest,
    DiscussionSourceRecord,
)


class Clock:
    def __init__(self):
        self.now = datetime(2026, 11, 21, 12, tzinfo=UTC)
    def __call__(self):
        return self.now
    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def repo(tmp_path):
    clock = Clock()
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "jobs.sqlite"))
    return JobRepository(SQLiteDocuments(settings.sqlite_path), settings, clock=clock)


def create(repo, owner="u1", key="request-0001", text="Invest in education."):
    return repo.create(owner, DiscussionRequest(main_post={"id": "post", "author": "A", "text": text}), key)


def test_atomic_idempotency_and_owner_capacity_across_connections(repo):
    other = JobRepository(SQLiteDocuments(repo.settings.sqlite_path), repo.settings, clock=repo.clock)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = list(pool.map(lambda r: create(r), [repo, other]))
    assert jobs[0].job_id == jobs[1].job_id
    assert repo.documents.read("admission")["daily_jobs"] == 1
    with pytest.raises(JobError, match="IDEMPOTENCY_CONFLICT"):
        create(repo, text="A changed argument.")
    with pytest.raises(JobError, match="USER_JOB_LIMIT"):
        create(repo, key="request-0002")
    with pytest.raises(JobError, match="NOT_FOUND"):
        repo.get(jobs[0].job_id, "other-owner")


def test_global_admission_cancellation_and_retention(repo):
    first = create(repo)
    create(repo, owner="u2")
    with pytest.raises(JobError, match="DISCUSSION_CAPACITY"):
        create(repo, owner="u3")
    assert repo.cancel(first.job_id, "u1").status == "cancelled"
    create(repo, owner="u3")
    repo.clock.advance(repo.settings.retention + 1)
    with pytest.raises(JobError, match="NOT_FOUND"):
        repo.get(first.job_id, "u1")


def test_local_owner_can_submit_beyond_daily_limits_without_erasing_usage(repo):
    repo.settings = replace(repo.settings, unlimited_local_daily_usage=True)
    before = {"day": repo.clock().date().isoformat(), "active": {}, "daily_jobs": 25,
              "usage": {"generation_calls": 49, "output_tokens": 336505}}
    repo.documents.transact(["admission"], lambda _: ({"admission": before}, None))
    for n in range(22):
        job = create(repo, owner="dev", key=f"unlimited-local-{n}")
        repo.cancel(job.job_id, "dev")
    assert repo.documents.read("admission")["daily_jobs"] == 47
    assert repo.documents.read("admission")["usage"] == before["usage"]
    with pytest.raises(JobError, match="DISCUSSION_DAILY_LIMIT"):
        create(repo, owner="ordinary-user", key="ordinary-limited")
    job = create(repo, owner="dev", key="local-provider-check")
    claimed = repo.claim(job.job_id)
    control = StageControl(repo, claimed)
    control.begin_call("vertex", {"generation_calls": 1, "output_tokens": 4096})
    assert repo.documents.read("admission")["usage"]["generation_calls"] == 50
    assert repo.documents.read("admission")["usage"]["output_tokens"] == 340601
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        control.begin_call("vertex", {"generation_calls": 3})
    with pytest.raises(JobError, match="USER_JOB_LIMIT"):
        create(repo, owner="dev", key="local-concurrency-check")


@pytest.mark.parametrize("extra", [{"K_SERVICE": "hosted"}, {"FUNCTION_TARGET": "hosted"},
                                  {"DISCUSSION_STORE": "firestore"}, {"DISCUSSION_DEVELOPMENT_UID": ""}])
def test_unlimited_daily_usage_cannot_be_enabled_without_local_identity(extra):
    with pytest.raises(ValueError, match="local SQLite"):
        DiscussionSettings.from_env({"LOCAL_UNLIMITED_DAILY_USAGE": "true", "DISCUSSION_DEVELOPMENT_UID": "dev", **extra})


def test_daily_limits_default_on_and_local_flag_parses():
    assert not DiscussionSettings.from_env({}).unlimited_local_daily_usage
    settings = DiscussionSettings.from_env({"LOCAL_UNLIMITED_DAILY_USAGE": "true", "DISCUSSION_DEVELOPMENT_UID": "dev"})
    assert settings.daily_usage_exempt("dev")
    assert not settings.daily_usage_exempt("someone-else")


def test_bounded_daily_allowance_keeps_usage_and_per_job_limits(repo):
    from antagonist_api.jobs.repository import DAILY_BUDGETS
    job = create(repo)
    control = StageControl(repo, repo.claim(job.job_id))
    ledger = repo.documents.read("admission")
    ledger["usage"] = {"input_tokens": DAILY_BUDGETS["input_tokens"]}
    repo.documents.transact(["admission"], lambda _: ({"admission": ledger}, None))
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        control.begin_call("jev", {"jev_calls": 1, "input_tokens": 100})
    repo.settings = replace(repo.settings, daily_budget_multiplier=2)
    control.begin_call("jev", {"jev_calls": 1, "input_tokens": 100})
    assert repo.documents.read("admission")["usage"]["input_tokens"] == DAILY_BUDGETS["input_tokens"] + 100
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        control.begin_call("jev", {"input_tokens": 250000})
    ledger = repo.documents.read("admission")
    ledger["usage"]["input_tokens"] = 2 * DAILY_BUDGETS["input_tokens"]
    repo.documents.transact(["admission"], lambda _: ({"admission": ledger}, None))
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        control.begin_call("jev", {"input_tokens": 1})


@pytest.mark.parametrize("value", ["0", "11", "unlimited", "1.5"])
def test_daily_allowance_rejects_unbounded_or_invalid_settings(value):
    with pytest.raises(ValueError):
        DiscussionSettings.from_env({"DISCUSSION_DAILY_BUDGET_MULTIPLIER": value})


def test_provider_reservations_survive_crash_and_are_never_blindly_replayed(repo):
    job = create(repo)
    claimed = repo.claim(job.job_id)
    control = StageControl(repo, claimed)
    control.begin_call("jev", {"jev_calls": 1, "input_tokens": 100})
    repo.clock.advance(repo.settings.lease_seconds + 1)
    repo.recover(job.job_id)
    recovered = repo.get(job.job_id)
    assert recovered["stages"][0]["status"] == "uncertain"
    assert recovered["usage"]["jev_calls"] == 1
    next_job = repo.claim(job.job_id)
    assert next_job["lease"]["stage"] == "verify:post"
    with pytest.raises(JobError, match="STALE_LEASE"):
        repo.complete(job.job_id, control.attempt_id, output={})


def test_pre_provider_crash_retries_only_bounded_stage(repo):
    job = create(repo)
    first = repo.claim(job.job_id)
    repo.clock.advance(repo.settings.lease_seconds + 1)
    repo.recover(job.job_id)
    second = repo.claim(job.job_id)
    assert second["lease"]["stage"] == first["lease"]["stage"]
    assert second["stages"][0]["attempts"] == 2
    repo.clock.advance(repo.settings.lease_seconds + 1)
    repo.recover(job.job_id)
    assert repo.get(job.job_id)["stages"][0]["status"] == "failed"


def test_cumulative_provider_limits_and_token_reconciliation(repo):
    job = create(repo)
    control = StageControl(repo, repo.claim(job.job_id))
    call = control.begin_call("jev", {"jev_calls": 1, "input_tokens": 100})
    control.finish_call(call, {"input_tokens": 40, "output_tokens": 3, "jev_calls": 0})
    usage = repo.get(job.job_id)["usage"]
    assert usage == {"jev_calls": 1, "input_tokens": 40, "output_tokens": 3}
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        control.charge("jev_calls", 256)
    assert repo.get(job.job_id)["usage"] == usage


def test_cancellation_prevents_new_provider_work_and_late_output(repo):
    job = create(repo)
    claimed = repo.claim(job.job_id)
    control = StageControl(repo, claimed)
    assert repo.cancel(job.job_id, "u1").status == "cancel_requested"
    with pytest.raises(JobError, match="CANCELLED"):
        control.begin_call("jev", {"jev_calls": 1})
    repo.complete(job.job_id, control.attempt_id, output={"invented": "late result"})
    actual = repo.get(job.job_id)
    assert actual["status"] == "cancelled" and not actual["checkpoints"]


class FakeEngine:
    """Offline boundary: does not call Jev, FRED or a generation provider."""
    def __init__(self):
        self.calls = []
    def run_stage(self, job, stage, control):
        self.calls.append(stage)
        control.check()
        request = DiscussionRequest.model_validate(job["request"])
        if stage.startswith("classify:"):
            return {"classification": DiscussionClassification(status="complete", stance="neutral", relevance="relevant", content_types=["opinion"]).model_dump(), "mentions": []}
        if stage.startswith("verify:"):
            return DiscussionSourceRecord(source=request.main_post, classification=DiscussionClassification(status="complete"), status="completed").model_dump(mode="json")
        if stage == "assemble":
            return job["result"]
        raise AssertionError("Disabled synthesis must not call engine")


def test_real_store_runner_recovers_and_preserves_partial_result(repo):
    job = create(repo)
    engine = FakeEngine()
    runner = StageRunner(repo, engine)
    assert reconcile(repo, runner=runner) == 1
    assert public(repo.get(job.job_id)).result.sources[0].classification.status == "complete"
    # Restart with an independent store connection and runner.
    restored = JobRepository(SQLiteDocuments(repo.settings.sqlite_path), repo.settings, clock=repo.clock)
    runner = StageRunner(restored, engine)
    for _ in range(8):
        reconcile(restored, runner=runner)
    actual = public(restored.get(job.job_id))
    assert actual.status == "partial"
    assert actual.result.sources[0].status == "completed"
    assert actual.result.roles.arbiter.error_code == "SYNTHESIS_DISABLED"
    assert engine.calls == ["classify:post", "verify:post", "assemble"]


def test_outbox_enqueue_ack_gap_uses_same_task_identity(repo):
    job = create(repo)
    deliveries = []
    class Dispatcher:
        def send(self, payload):
            deliveries.append((payload["job_id"], payload["outbox"]["generation"]))
    dispatch = Dispatcher()
    pending = repo.get(job.job_id)
    dispatch.send(pending)  # Crash after external acceptance but before durable acknowledgment.
    reconcile(repo, dispatch)
    assert deliveries == [(job.job_id, 1), (job.job_id, 1)]
    assert not repo.get(job.job_id)["outbox"]["pending"]


def test_source_token_limits_reject_before_admission(repo):
    with pytest.raises(JobError, match="SOURCE_TOKEN_LIMIT"):
        create(repo, text=" ".join(["word"] * 241))
    assert repo.documents.read("admission") is None


def test_configuration_change_blocks_old_job_before_any_provider_call(repo):
    job = create(repo)
    new_worker = JobRepository(SQLiteDocuments(repo.settings.sqlite_path), repo.settings, clock=repo.clock, configuration_revision="changed")
    assert new_worker.claim(job.job_id) is None
    saved = new_worker.get(job.job_id)
    assert saved["status"] == "failed" and saved["error_code"] == "INCOMPATIBLE_JOB_VERSION"
    assert saved["usage"] == {}


def test_oversize_stage_keeps_previous_document_and_explicit_failure(repo):
    job = create(repo)
    leased = repo.claim(job.job_id)
    repo.complete(job.job_id, leased["lease"]["attempt_id"], output={"classification": {"status": "partial", "uncertainties": ["x" * 400000]}, "mentions": []})
    saved = repo.get(job.job_id)
    assert saved["stages"][0]["error_code"] == "RESULT_SIZE_LIMIT"
    assert saved["result"]["sources"][0]["error_code"] == "RESULT_SIZE_LIMIT"
    assert len(repo.documents.read(repo.key(job.job_id))["checkpoints"]["classify:post"]) == 1


def test_expired_job_is_terminal_on_read_and_cannot_start_more_calls(repo):
    job = create(repo)
    repo.clock.advance(repo.settings.job_timeout + 1)
    assert repo.get(job.job_id)["status"] == "expired"
    assert repo.claim(job.job_id) is None


def test_old_task_cannot_operate_on_reused_idempotency_key_after_retention(repo):
    first = create(repo)
    previous_token = repo.get(first.job_id)["dispatch_token"]
    repo.clock.advance(repo.settings.retention + 1)
    second = create(repo)
    assert second.job_id == first.job_id
    engine = FakeEngine()
    assert StageRunner(repo, engine).run(second.job_id, "classify:post", second.input_revision, previous_token) is False
    assert engine.calls == []


def test_stage_logs_correlate_attempt_and_usage_without_source_text(repo, caplog):
    import logging
    secret_text = "Unlogged private discussion sentinel."
    job = create(repo, text=secret_text)
    with caplog.at_level(logging.INFO, logger="antagonist_api.jobs.runtime"):
        StageRunner(repo, FakeEngine()).run(job.job_id)
    records = [r for r in caplog.records if r.name == "antagonist_api.jobs.runtime"]
    assert {r.message for r in records} == {"discussion_stage_started", "discussion_stage_finished"}
    assert all(r.job_id == job.job_id and r.stage == "classify:post" and r.source_id == "post" for r in records)
    assert len({r.attempt_id for r in records}) == 1
    assert secret_text not in str([r.__dict__ for r in records])
