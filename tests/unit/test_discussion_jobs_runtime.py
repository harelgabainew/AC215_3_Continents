# Stage runner: cancel, lost lease, stale revision.
"""Offline edge cases for the stage runner, stage control and repository selection.

The happy-path runner, reservation and recovery behavior is covered by
tests/integration/test_discussion_jobs.py; these tests pin the failure branches.
"""
import logging
import time
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs import runtime
from antagonist_api.jobs.repository import JobError, JobRepository
from antagonist_api.jobs.runtime import (
    StageControl,
    StageRunner,
    repository_from_settings,
)
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments, StoreUnavailable
from antagonist_api.logger import correlation_id_ctx
from antagonist_contracts import DiscussionRequest

RUNTIME_LOGGER = "antagonist_api.jobs.runtime"


class FixedClock:
    """Time only moves when a test says so, so lease arithmetic never races real time."""

    def __init__(self):
        self.now = datetime(2026, 11, 21, 12, 0, 0, 1, tzinfo=UTC)  # non-zero microseconds keep iso() strings comparable

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


def make_repo(tmp_path, repo_class=JobRepository, clock=None, **settings):
    values = {"enabled": True, "development_uid": "dev", "sqlite_path": str(tmp_path / "jobs.sqlite"), **settings}
    config = DiscussionSettings(**values)
    if clock is None:
        return repo_class(SQLiteDocuments(config.sqlite_path), config)
    return repo_class(SQLiteDocuments(config.sqlite_path), config, clock=clock)


def create(repo):
    return repo.create("u1", DiscussionRequest(main_post={"id": "post", "author": "A", "text": "Invest in education."}), "request-0001")


def stored(repo, job_id):
    return repo.documents.read(repo.key(job_id))


class Engine:
    """Offline boundary. Optionally raises or blocks; never calls a provider."""

    def __init__(self, error=None, body=None):
        self.error, self.body, self.calls = error, body, []

    def run_stage(self, job, stage, control):
        self.calls.append(stage)
        if self.body is not None:
            return self.body(job, stage, control)
        if self.error is not None:
            raise self.error
        return {"classification": {"status": "complete", "stance": "neutral", "relevance": "relevant", "content_types": ["opinion"]}, "mentions": []}


class CompleteFails(JobRepository):
    """Repository whose durable completion write fails in a configurable way."""

    failure = None
    complete_calls = 0

    def complete(self, job_id, attempt, output=None, error_code=None):
        self.complete_calls += 1
        if self.failure is not None:
            raise self.failure
        return super().complete(job_id, attempt, output=output, error_code=error_code)


# --- StageControl -------------------------------------------------------------------


def test_begin_call_rejects_unknown_provider_before_any_accounting(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    control = StageControl(repo, repo.claim(job.job_id))
    with pytest.raises(ValueError, match="Unknown provider"):
        control.begin_call("some_other_vendor", {"jev_calls": 1})
    assert repo.get(job.job_id)["usage"] == {}
    assert repo.get(job.job_id)["calls"] == {}


def test_cancel_event_makes_check_and_cancelled_report_cancellation(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    control = StageControl(repo, repo.claim(job.job_id))
    assert control.cancelled() is False
    control.cancel_event.set()
    with pytest.raises(JobError) as error:
        control.check()
    assert error.value.code == "CANCELLED"
    assert control.cancelled() is True


def test_cancelled_is_true_once_the_lease_is_lost(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    control = StageControl(repo, repo.claim(job.job_id))
    repo.cancel(job.job_id, "u1")
    assert control.cancelled() is True


# --- StageRunner.run guards ---------------------------------------------------------


def test_stale_input_revision_is_refused_before_claiming_or_running_the_engine(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    engine = Engine()
    token = repo.get(job.job_id)["dispatch_token"]
    with pytest.raises(JobError) as error:
        StageRunner(repo, engine).run(job.job_id, "classify:post", "0" * 64, token)
    assert error.value.code == "INPUT_REVISION_MISMATCH"
    assert engine.calls == []
    saved = stored(repo, job.job_id)
    assert saved["lease"] is None and saved["stages"][0]["status"] == "pending"
    assert saved["stages"][0]["attempts"] == 0


def test_task_for_a_different_stage_than_the_next_pending_one_is_a_noop(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    engine = Engine()
    assert StageRunner(repo, engine).run(job.job_id, "verify:post") is False
    assert engine.calls == []
    assert stored(repo, job.job_id)["stages"][0]["status"] == "pending"


def test_second_delivery_while_a_lease_is_live_does_not_run_the_stage_twice(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    engine = Engine()
    repo.claim(job.job_id)
    assert StageRunner(repo, engine).run(job.job_id) is False
    assert engine.calls == []


# --- StageRunner.run exception branches ---------------------------------------------


def test_engine_crash_is_recorded_as_stage_failed_not_propagated(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    secret = "private provider detail"
    assert StageRunner(repo, Engine(error=RuntimeError(secret))).run(job.job_id) is True
    saved = stored(repo, job.job_id)
    assert saved["stages"][0]["status"] == "failed"
    assert saved["stages"][0]["error_code"] == "STAGE_FAILED"
    assert saved["lease"] is None
    assert secret not in repr(saved)


def test_engine_job_error_code_is_preserved_on_the_stage(tmp_path):
    repo = make_repo(tmp_path)
    job = create(repo)
    assert StageRunner(repo, Engine(error=JobError("BUDGET_EXHAUSTED"))).run(job.job_id) is True
    saved = stored(repo, job.job_id)
    assert saved["stages"][0]["status"] == "failed"
    assert saved["stages"][0]["error_code"] == "BUDGET_EXHAUSTED"


def test_storage_outage_at_checkpoint_is_reraised_and_leaves_the_lease_for_recovery(tmp_path, caplog):
    repo = make_repo(tmp_path, repo_class=CompleteFails)
    job = create(repo)
    repo.failure = StoreUnavailable("down")
    with caplog.at_level(logging.WARNING, logger=RUNTIME_LOGGER):
        with pytest.raises(StoreUnavailable):
            StageRunner(repo, Engine()).run(job.job_id)
    # No second, failure-recording completion is attempted against a store that is down.
    assert repo.complete_calls == 1
    saved = stored(repo, job.job_id)
    assert saved["lease"] is not None and saved["stages"][0]["status"] == "running"
    warning = next(r for r in caplog.records if r.message == "discussion_stage_checkpoint_unavailable")
    assert warning.reason_code == "STORAGE_UNAVAILABLE" and warning.job_id == job.job_id


def test_stale_lease_while_recording_a_failure_is_swallowed(tmp_path):
    repo = make_repo(tmp_path, repo_class=CompleteFails)
    job = create(repo)
    repo.failure = JobError("STALE_LEASE")
    assert StageRunner(repo, Engine(error=RuntimeError("boom"))).run(job.job_id) is True
    assert repo.complete_calls == 1  # the failure record was attempted exactly once
    assert stored(repo, job.job_id)["stages"][0]["status"] == "running"


def test_other_job_errors_while_recording_a_failure_are_not_swallowed(tmp_path):
    repo = make_repo(tmp_path, repo_class=CompleteFails)
    job = create(repo)
    repo.failure = JobError("SOMETHING_ELSE", 500)
    with pytest.raises(JobError) as error:
        StageRunner(repo, Engine(error=RuntimeError("boom"))).run(job.job_id)
    assert error.value.code == "SOMETHING_ELSE"


def test_stage_status_read_failure_after_completion_is_logged_and_run_still_succeeds(tmp_path, caplog):
    class GetFailsAfterComplete(JobRepository):
        done = False

        def complete(self, *args, **kwargs):
            super().complete(*args, **kwargs)
            self.done = True

        def get(self, *args, **kwargs):
            if self.done:
                raise StoreUnavailable("down")
            return super().get(*args, **kwargs)

    repo = make_repo(tmp_path, repo_class=GetFailsAfterComplete)
    job = create(repo)
    with caplog.at_level(logging.INFO, logger=RUNTIME_LOGGER):
        assert StageRunner(repo, Engine()).run(job.job_id) is True
    messages = [r.message for r in caplog.records if r.name == RUNTIME_LOGGER]
    assert "discussion_stage_status_unavailable" in messages
    assert "discussion_stage_finished" not in messages
    assert stored(repo, job.job_id)["stages"][0]["status"] == "completed"


@pytest.mark.parametrize("fail", [False, True], ids=["success", "storage-outage"])
def test_correlation_id_is_job_scoped_during_the_run_and_restored_afterwards(tmp_path, fail):
    repo = make_repo(tmp_path, repo_class=CompleteFails)
    job = create(repo)
    repo.failure = StoreUnavailable("down") if fail else None
    seen = []

    def body(*_):
        seen.append(correlation_id_ctx.get())
        return {"classification": {"status": "complete"}, "mentions": []}

    outer = correlation_id_ctx.set("sentinel-outer")
    try:
        runner = StageRunner(repo, Engine(body=body))
        if fail:
            with pytest.raises(StoreUnavailable):
                runner.run(job.job_id)
        else:
            assert runner.run(job.job_id) is True
        assert seen == [job.job_id]
        assert correlation_id_ctx.get() == "sentinel-outer"
    finally:
        correlation_id_ctx.reset(outer)


# --- Heartbeat thread ---------------------------------------------------------------


@pytest.mark.parametrize("failure", [JobError("STALE_LEASE"), StoreUnavailable("down")])
def test_heartbeat_failure_signals_the_running_stage_to_cancel(tmp_path, failure):
    class HeartbeatFails(JobRepository):
        def heartbeat(self, job_id, attempt):
            raise failure

    # Frozen clock: the lease cannot expire under a slow machine, only the heartbeat can fail.
    # lease_seconds / 3 is the heartbeat period (~0.1 s here).
    repo = make_repo(tmp_path, repo_class=HeartbeatFails, clock=FixedClock(), lease_seconds=0.3)
    job = create(repo)
    observed = {}

    def body(_job, _stage, control):
        observed["cancelled"] = control.cancel_event.wait(10)
        control.check()  # a cancelled stage must stop before any provider call
        raise AssertionError("check must raise after the heartbeat is lost")

    assert StageRunner(repo, Engine(body=body)).run(job.job_id) is True
    assert observed["cancelled"] is True
    saved = stored(repo, job.job_id)
    assert saved["stages"][0]["status"] == "failed"
    assert saved["stages"][0]["error_code"] == "CANCELLED"


def test_working_heartbeat_extends_the_lease_without_cancelling(tmp_path):
    clock = FixedClock()
    repo = make_repo(tmp_path, clock=clock, lease_seconds=0.3)
    job = create(repo)
    seen = {}

    def body(_job, _stage, control):
        first = stored(repo, job.job_id)["lease"]["expires_at"]
        clock.advance(0.1)  # still inside the lease; the next beat must renew from the new time
        deadline = time.monotonic() + 10
        while stored(repo, job.job_id)["lease"]["expires_at"] == first and time.monotonic() < deadline:
            time.sleep(0.02)
        seen["extended"] = stored(repo, job.job_id)["lease"]["expires_at"] > first
        seen["cancelled"] = control.cancel_event.is_set()
        control.check()
        return {"classification": {"status": "complete"}, "mentions": []}

    assert StageRunner(repo, Engine(body=body)).run(job.job_id) is True
    assert seen == {"extended": True, "cancelled": False}
    assert stored(repo, job.job_id)["stages"][0]["status"] == "completed"


def test_cancellation_between_claim_and_engine_stops_before_any_stage_work(tmp_path):
    class CancelAfterClaim(JobRepository):
        def claim(self, job_id, stage_id=None):
            claimed = super().claim(job_id, stage_id)
            self.cancel(job_id, "u1")  # the user cancels in the gap before the engine starts
            return claimed

    repo = make_repo(tmp_path, repo_class=CancelAfterClaim)
    job = create(repo)
    engine = Engine()
    assert StageRunner(repo, engine).run(job.job_id) is True
    assert engine.calls == []
    saved = stored(repo, job.job_id)
    assert saved["status"] == "cancelled"
    assert saved["stages"][0]["status"] == "skipped" and saved["stages"][0]["error_code"] == "CANCELLED"
    assert saved["lease"] is None and saved["usage"] == {}


# --- repository_from_settings -------------------------------------------------------


def test_sqlite_settings_build_a_sqlite_repository_at_the_configured_path(tmp_path):
    config = DiscussionSettings(store="sqlite", sqlite_path=str(tmp_path / "chosen.sqlite"))
    repo = repository_from_settings(config)
    assert isinstance(repo.documents, SQLiteDocuments)
    assert repo.settings is config
    assert (tmp_path / "chosen.sqlite").exists()


def test_firestore_settings_select_firestore_with_project_database_and_collection(monkeypatch):
    made = []

    class FakeFirestore:
        def __init__(self, project, database, collection):
            made.append((project, database, collection))

    monkeypatch.setattr(runtime, "FirestoreDocuments", FakeFirestore)
    monkeypatch.setattr(runtime, "SQLiteDocuments", lambda *_: pytest.fail("firestore store must not open SQLite"))
    config = DiscussionSettings(store="firestore", project_id="p", database="db", collection="jobs")
    repo = repository_from_settings(config)
    assert made == [("p", "db", "jobs")]
    assert isinstance(repo.documents, FakeFirestore)
