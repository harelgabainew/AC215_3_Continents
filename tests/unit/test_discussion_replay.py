# Paid replay needs an explicit live flag.
"""Offline checks for the opt-in paid component replay boundary."""
import json
import sys
from pathlib import Path

import httpx
import pytest


def replay_modules(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    import replay_discussion_generation as replay
    from discussion_validation_budget import BudgetedGenerator, ValidationBudget
    from evaluate_discussion_live import RecordingGenerator
    return replay, RecordingGenerator, ValidationBudget, BudgetedGenerator


def test_replay_captures_diagnostic_and_retains_original_ledger_reservation(tmp_path, monkeypatch):
    replay, RecordingGenerator, ValidationBudget, BudgetedGenerator = replay_modules(monkeypatch)
    from antagonist_api.discussion.generation import GenerationClient, GenerationError
    ledger = ValidationBudget(tmp_path / "budget.sqlite3")
    previous = ledger.reserve({"input_tokens": 100, "output_tokens": 100})
    control = replay.ReplayControl(5)
    transport = httpx.MockTransport(lambda _: httpx.Response(400, json={"error": {"status": "INVALID_ARGUMENT", "message": "Schema too complex"}}))
    client = GenerationClient(provider="vertex", model="gemini-3.8-flash", project="test-project", token_provider=lambda: "secret", transport=transport)
    recorder = RecordingGenerator(BudgetedGenerator(client, ledger), tmp_path)
    with pytest.raises(GenerationError, match="generation_http_400"):
        recorder.generate([{"role": "system", "content": "test"}, {"role": "user", "content": "test"}], {"type": "object"}, control)
    captures = list(tmp_path.glob("generation-*.json"))
    assert len(captures) == 1
    captured = json.loads(captures[0].read_text())
    assert captured["error_code"] == "generation_http_400"
    assert captured["provider_diagnostics"][0]["message"] == "Schema too complex"
    assert "secret" not in captures[0].read_text()
    report = ledger.report()
    assert len(report["calls"]) == 2 and report["calls"][0]["id"] == previous
    assert all(call["status"] == "reserved_or_uncertain" for call in report["calls"])
    assert len(control.calls) == 1
    with pytest.raises(ValueError, match="one Vertex"):
        control.begin_call("vertex", {"generation_calls": 1})


def test_replay_requires_explicit_live_flag_before_reading_files(monkeypatch):
    replay, *_ = replay_modules(monkeypatch)
    monkeypatch.setattr(sys, "argv", ["replay", "--job", "missing.json", "--role", "support", "--output", "missing-output", "--budget-ledger", "missing.sqlite3"])
    with pytest.raises(SystemExit) as caught:
        replay.main()
    assert caught.value.code == 2


def test_evaluation_continuation_cannot_create_a_fresh_store_or_dollar_ledger(tmp_path, monkeypatch):
    replay_modules(monkeypatch)
    import evaluate_discussion_live as evaluation
    monkeypatch.setenv("DISCUSSION_STORE", "sqlite")
    monkeypatch.setenv("DISCUSSION_SQLITE_PATH", str(tmp_path / "missing-jobs.sqlite3"))
    monkeypatch.setenv("DISCUSSION_DEVELOPMENT_UID", "evaluation")
    monkeypatch.delenv("K_SERVICE", raising=False)
    monkeypatch.setattr(sys, "argv", ["evaluation", "--worker", "--allow-live", "--output", str(tmp_path / "output"),
        "--budget-ledger", str(tmp_path / "missing-dollars.sqlite3"), "--continuation-policy", str(tmp_path / "policy.json")])
    with pytest.raises(SystemExit) as caught:
        evaluation.main()
    assert caught.value.code == 2
    assert not (tmp_path / "missing-jobs.sqlite3").exists()
    assert not (tmp_path / "missing-dollars.sqlite3").exists()
    assert not (tmp_path / "output").exists()
