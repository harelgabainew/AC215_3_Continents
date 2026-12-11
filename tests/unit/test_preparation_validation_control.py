# Paid validation spending is tracked across restarts.
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs.repository import JobError
from antagonist_api.jobs.storage import SQLiteDocuments
from scripts.preparation_validation_control import CASES, KEY, LIMITS, ValidationControl


def control(tmp_path):
    docs = SQLiteDocuments(str(tmp_path / "jobs.sqlite"))
    docs.transact(
        ["admission"],
        lambda _: (
            {
                "admission": {
                    "day": "2026-11-30",
                    "active": {},
                    "daily_jobs": 9,
                    "usage": {"output_tokens": 191882, "generation_calls": 19},
                }
            },
            None,
        ),
    )
    value = ValidationControl(
        docs, clock=lambda: datetime(2026, 11, 30, 12, tzinfo=UTC)
    )
    value.authorize(
        input_hash="fixed",
        approval="Harel approved the bounded Phase 3 live batch",
        max_daily_jobs=20,
    )
    return value


def test_original_usage_survives_authorization_restart_and_failed_attempt(tmp_path):
    c = control(tmp_path)
    c.start(CASES[0], "old")
    c.begin_call("jev", {"jev_calls": 1, "output_tokens": 8192})
    c.finish_run("provider_failed", halt=True)
    c.authorize(
        input_hash="fixed",
        approval="Harel approved the bounded Phase 3 live batch",
        max_daily_jobs=20,
    )
    assert c.documents.read("admission")["usage"]["output_tokens"] == 191882 + 8192
    assert c.documents.read("admission")["daily_jobs"] == 14
    with pytest.raises(JobError):
        c.start(CASES[1], "new")


def test_batch_cap_and_measured_release_preserve_cumulative_spending(tmp_path):
    c = control(tmp_path)
    c.start(CASES[0], "new")
    call = c.begin_call("jev", {"jev_calls": 1, "output_tokens": 8192})
    c.finish_call(call, {"output_tokens": 100})
    assert c.documents.read("admission")["usage"]["output_tokens"] == 191982
    with pytest.raises(ValueError):
        c.finish_call(call, {"output_tokens": 0})
    with pytest.raises(JobError, match="BUDGET"):
        c.begin_call("jev", {"output_tokens": LIMITS["output_tokens"]})
    assert c.documents.read(KEY)["usage"]["jev_calls"] == 1


def test_only_unbilled_preflight_can_be_resolved_with_audit(tmp_path):
    c = control(tmp_path)
    c.start(CASES[0], "new")
    c.finish_run("provider_or_budget_stopped", halt=True)
    c.resolve_unbilled_preflight(CASES[0], "new", "Use the existing mounted worker ADC")
    c.start(CASES[0], "new")
    assert len(c.documents.read(KEY)["runs"][c.run]["preflight_history"]) == 1
    c.begin_call("jev", {"jev_calls": 1, "output_tokens": 8192})
    c.finish_run("failed", halt=True)
    with pytest.raises(JobError):
        c.resolve_unbilled_preflight(CASES[0], "new", "Cannot retry paid work")
    c.resume_remaining("Provider schema fixed; continue only unstarted cases")
    with pytest.raises(JobError):
        c.start(CASES[0], "new")
    c.start(CASES[1], "old")
    assert c.documents.read(KEY)["usage"]["output_tokens"] == 8192


def test_cases_cannot_repeat_and_expired_or_changed_day_cannot_call(tmp_path):
    c = control(tmp_path)
    c.start(CASES[0], "old")
    c.finish_run("done")
    with pytest.raises(JobError):
        c.start(CASES[0], "old")
    with pytest.raises(ValueError):
        c.start("unapproved", "new")
    c.start(CASES[0], "new")
    c.clock = lambda: datetime(2026, 11, 30, 12, tzinfo=UTC) + timedelta(minutes=6)
    with pytest.raises(JobError):
        c.begin_call("jev", {"jev_calls": 1})
    c.clock = lambda: datetime(2026, 12, 1, tzinfo=UTC)
    with pytest.raises(JobError):
        c.begin_call("jev", {"jev_calls": 1})
