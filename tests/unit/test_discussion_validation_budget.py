# Paid validation keeps a spending cap across runs.
"""Paid validation must preserve reservations and a cumulative cap across runs."""
import pytest

from scripts.discussion_validation_budget import ValidationBudget


def test_uncertain_calls_stay_reserved_across_processes(tmp_path):
    path = tmp_path / "budget.sqlite3"
    budget = ValidationBudget(path, cap_usd="0.01")
    budget.reserve({"input_tokens": 10000, "output_tokens": 500})
    restored = ValidationBudget(path, cap_usd="0.01")
    with pytest.raises(ValueError, match="cap reached"):
        restored.reserve({"input_tokens": 10000, "output_tokens": 1})
    assert restored.report()["accounted_usd"] == 0.009375


def test_measured_usage_releases_only_unused_reservation(tmp_path):
    budget = ValidationBudget(tmp_path / "budget.sqlite3")
    call = budget.reserve({"input_tokens": 10000, "output_tokens": 1000})
    budget.finish(call, {"input_tokens": 1000, "output_tokens": 100})
    assert budget.report()["accounted_usd"] == 0.001125
    with pytest.raises(ValueError, match="completed"):
        budget.finish(call, {"input_tokens": 1, "output_tokens": 1})


def test_rate_or_cap_cannot_change_silently(tmp_path):
    path = tmp_path / "budget.sqlite3"
    ValidationBudget(path)
    with pytest.raises(ValueError, match="silently"):
        ValidationBudget(path, cap_usd="10")


def test_exceeded_reservation_stops_all_future_calls(tmp_path):
    budget = ValidationBudget(tmp_path / "budget.sqlite3")
    call = budget.reserve({"input_tokens": 10, "output_tokens": 10})
    with pytest.raises(ValueError, match="exceeded conservative"):
        budget.finish(call, {"input_tokens": 100, "output_tokens": 100})
    with pytest.raises(ValueError, match="cap reached"):
        budget.reserve({"input_tokens": 1, "output_tokens": 1})


def test_continuation_refuses_missing_empty_or_reset_usd_ledger(tmp_path):
    path = tmp_path / "existing.sqlite3"
    with pytest.raises(ValueError, match="existing USD ledger"):
        ValidationBudget(path, require_existing=True)
    assert not path.exists()
    path.touch()
    with pytest.raises(ValueError, match="original populated"):
        ValidationBudget(path, require_existing=True)
    initial = ValidationBudget(path)
    with pytest.raises(ValueError, match="new or empty"):
        ValidationBudget(path, require_existing=True)
    initial.reserve({"input_tokens": 100, "output_tokens": 100})
    before = initial.report()
    assert ValidationBudget(path, require_existing=True).report() == before
