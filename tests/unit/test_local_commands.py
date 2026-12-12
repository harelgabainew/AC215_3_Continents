"""Provider opt-in and volume preservation at the local command boundary."""
import sys
from types import SimpleNamespace

import pytest

from scripts import start_app


def invoke(monkeypatch, tmp_path, *args):
    calls = []
    monkeypatch.setattr(start_app, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["start_app.py", *args])
    monkeypatch.setattr(start_app.subprocess, "run", lambda argv, **kw: calls.append(argv))
    start_app.main()
    return calls


def test_explicit_offline_overrides_live_environment_and_file(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTAGONIST_MODE", "live")
    (tmp_path / ".env").write_text("ANTAGONIST_MODE=live\n")
    calls = invoke(monkeypatch, tmp_path, "--mode", "offline")
    assert len(calls) == 2
    assert all("compose.offline.yaml" in command for command in calls)
    assert not any("compose.live.yaml" in command for command in calls)
    assert calls[-1][-2:] == ["-m", "offline.smoke"]


def test_explicit_live_selects_full_stack_and_polling_worker(monkeypatch, tmp_path):
    monkeypatch.setenv("ANTAGONIST_MODE", "offline")
    calls = invoke(monkeypatch, tmp_path, "--mode", "live")
    assert all("compose.live.yaml" in command for command in calls)
    assert "claim_preparation_worker" in calls[-1]
    assert not any("offline.smoke" in command for command in calls)


@pytest.mark.parametrize("mode", ["offline", "live"])
def test_teardown_preserves_volumes(monkeypatch, tmp_path, mode):
    calls = invoke(monkeypatch, tmp_path, "--mode", mode, "--action", "down")
    assert len(calls) == 1 and calls[0][-1] == "down"
    assert not {"-v", "--volumes", "--rmi"}.intersection(calls[0])


def test_e2e_cleans_only_its_project_after_failure(monkeypatch):
    from scripts import test_e2e

    calls = []
    monkeypatch.setattr(test_e2e.os, "getpid", lambda: 123456)

    def run(command, **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            raise test_e2e.subprocess.CalledProcessError(1, command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(test_e2e.subprocess, "run", run)
    with pytest.raises(test_e2e.subprocess.CalledProcessError):
        test_e2e.main()
    assert calls[-1][-1] == "down"
    assert calls[-1][calls[-1].index("-p") + 1] == "antagonist-e2e-123456"
    assert "--volumes" not in calls[-1]


def test_offline_tests_do_not_forward_provider_keys(monkeypatch):
    from scripts import offline_compose

    calls = []
    monkeypatch.setenv("FRED_API_KEY", "private-provider-key")
    monkeypatch.setenv("JEV_API_KEY", "another-private-key")
    monkeypatch.setattr(sys, "argv", ["offline_compose.py", "run", "--rm", "rag-tests"])
    monkeypatch.setattr(offline_compose.subprocess, "run", lambda argv, **kw: calls.append((argv, kw)))
    offline_compose.main()
    argv, kwargs = calls[0]
    assert argv[argv.index("--env-file") + 1] == ".env.example"
    assert argv[argv.index("-p") + 1] == "antagonist-tests"
    assert argv[-3:] == ["run", "--rm", "rag-tests"]
    assert kwargs["env"]["FRED_API_KEY"] == "offline-unused"
    assert kwargs["env"]["JEV_API_KEY"] == "offline-unused"
