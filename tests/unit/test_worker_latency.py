# Workers do not wait needlessly between jobs.
"""No artificial waits between eligible work; leases and user pauses still apply."""

import logging
from threading import Event
from types import SimpleNamespace

import pytest

from antagonist_api.logger import correlation_id_ctx
from antagonist_api.preparation.runtime import run_local
from tests.unit.test_claim_evidence_recovery import setup


class StopOnWait(Event):
    def __init__(self):
        super().__init__()
        self.waits = []

    def wait(self, seconds=None):
        self.waits.append(seconds)
        self.set()
        return True


def test_claim_recovery_drains_ready_execution_then_idles_without_replaying_evidence(tmp_path):
    repo, _, sid, worker, _, calls = setup(tmp_path)
    baseline = repo.get(sid, "harel")["analysis"]["claim_results"][0]
    repo.start_recovery(sid, "harel", 0, "Keep the original dates.", "latency-recovery")
    stop = StopOnWait()
    run_local(repo, worker, stop)
    value = repo.get(sid, "harel")
    assert value["status"] == "completed" and value["lease"] is None
    assert value["analysis"]["claim_results"][0] == baseline
    assert calls == ["initial", "recover", "fred:C2"]
    assert stop.waits == [2]  # Only after every eligible transition completed.


@pytest.mark.parametrize("status", ["running", "partial_ready", "partial_evidence", "failed", "cancelled"])
def test_claim_polling_waits_when_no_work_can_be_claimed(status):
    calls = []
    repo = SimpleNamespace(pending=lambda: {"a": dict(owner="a", status=status)})
    worker = SimpleNamespace(run=lambda *args: calls.append(args) or False)
    stop = StopOnWait()
    run_local(repo, worker, stop)
    assert stop.waits == [2]
    assert calls == ([("a", "a")] if status == "running" else [])


def test_claim_worker_services_every_source_before_starting_next_pass():
    queued = {"a": dict(owner="a", status="queued"), "b": dict(owner="b", status="queued")}
    calls = []

    def run(sid, owner):
        calls.append(sid)
        if len(calls) >= 4:
            queued.clear()
        return True

    stop = StopOnWait()
    run_local(SimpleNamespace(pending=lambda: dict(queued)), SimpleNamespace(run=run), stop)
    assert calls == ["a", "b", "a", "b"] and stop.waits == [2]


@pytest.mark.parametrize("failed", [False, True])
def test_claim_timing_logs_cover_success_and_failure_without_source_text(tmp_path, caplog, failed):
    token = correlation_id_ctx.set("outer-request")
    try:
        with caplog.at_level(logging.INFO, logger="antagonist_api.preparation.runtime"):
            repo, _, sid, _, _, _ = setup(tmp_path, complete=True, failed=failed)
        logs = [r for r in caplog.records if r.name == "antagonist_api.preparation.runtime"]
        assert [r.message for r in logs] == ["claim_stage_started", "claim_stage_finished"]
        assert logs[-1].session_id == sid and logs[-1].duration_ms >= 0
        assert logs[-1].status == ("failed" if failed else "completed")
        assert logs[-1].usage == repo.get(sid, "harel")["usage"]
        assert repo.get(sid, "harel")["request"]["source"]["text"] not in str([r.__dict__ for r in logs])
        assert correlation_id_ctx.get() == "outer-request"
    finally:
        correlation_id_ctx.reset(token)
