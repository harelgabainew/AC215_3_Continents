"""Offline gate and publish tests: no GCP, network or model downloads."""

import hashlib
import json
import sys
import types

import pytest

from reranker_pipeline_steps import common, gate, publish
from reranker_pipeline_steps.runs import RUNS

ROOT = "gs://bucket/runs"
JOB = "reranker-vertex-ai-20261201"
RELEASES = "gs://releases/reranker"


@pytest.fixture
def fuse(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "FUSE_ROOT", str(tmp_path))
    return tmp_path / "bucket" / "runs" / JOB


def log_lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def write_comparison(job, after, before=0.88, run_kind="full"):
    """after: {run: MRR@5 after training}; every run starts from `before`."""
    (job / "comparison").mkdir(parents=True)
    runs = [{"run": name, "before": {"n": 762, "mrr_at_5": before}, "after": {"n": 762, "mrr_at_5": after[name]},
             "weights_sha256": f"sha-{name}"} for name in RUNS]
    (job / "comparison/comparison.json").write_text(json.dumps({"run_kind": run_kind, "runs": runs}))


def run_gate(tmp_path, min_gain="0"):
    decision = tmp_path / "outputs" / "decision"
    code = gate.main(["--runs-root", ROOT, "--job-name", JOB, "--min-mrr-gain", min_gain,
                      "--decision-path", str(decision)])
    return code, decision


def test_gate_picks_best_run_and_first_on_ties(fuse, tmp_path, capsys):
    write_comparison(fuse, {name: 0.916 if name.endswith("6ep") else 0.914 for name in RUNS})
    code, decision = run_gate(tmp_path)
    assert code == 0 and decision.read_text() == "publish"
    record = json.loads((fuse / "gate/gate.json").read_text())
    assert record["passed"] and record["candidate"] == "cpu-6ep" and record["failed_runs"] == []
    assert [line["message"] for line in log_lines(capsys)][-2] == "gate_passed"


def test_gate_fails_with_error_when_any_run_does_not_improve(fuse, tmp_path, capsys):
    write_comparison(fuse, {name: 0.88 if name == "gpu-3ep" else 0.91 for name in RUNS})
    code, decision = run_gate(tmp_path)
    assert code == 1 and not decision.exists()
    record = json.loads((fuse / "gate/gate.json").read_text())
    assert record["failed_runs"] == ["gpu-3ep"] and record["decision"] == "blocked" and record["candidate"] is None
    lines = log_lines(capsys)
    assert [(l["message"], l["severity"]) for l in lines[-2:]] == [("gate_failed", "ERROR"), ("step_failed", "ERROR")]
    assert lines[-1]["error_code"] == "mrr_not_improved"


def test_gate_min_gain_is_strict(fuse, tmp_path):
    write_comparison(fuse, {name: 0.89 for name in RUNS}, before=0.88)
    assert run_gate(tmp_path, min_gain="0.01")[0] == 1


def test_gate_lets_smoke_runs_pass_without_deploying(fuse, tmp_path):
    write_comparison(fuse, {name: 0.9 for name in RUNS}, run_kind="smoke")
    code, decision = run_gate(tmp_path)
    assert code == 0 and decision.read_text() == "skip_smoke"


def test_gate_rejects_negative_threshold(fuse, tmp_path, capsys):
    write_comparison(fuse, {name: 0.9 for name in RUNS})
    assert run_gate(tmp_path, min_gain="-1")[0] == 1
    assert log_lines(capsys)[-1]["error_code"] == "invalid_min_mrr_gain"


def write_gated_run(job, candidate="gpu-6ep", weights=b"weights", manifest_sha=None, decision="publish"):
    sha = hashlib.sha256(weights).hexdigest()
    model = job / candidate / "crossencoder/model"
    model.mkdir(parents=True)
    (model / "model.safetensors").write_bytes(weights)
    (job / candidate / "manifest.json").write_text(json.dumps({"trained_weights_sha256": {"crossencoder": manifest_sha or sha}}))
    (job / "gate").mkdir()
    (job / "gate/gate.json").write_text(json.dumps({
        "passed": True, "decision": decision, "candidate": candidate,
        "runs": [{"run": candidate, "before": 0.88, "after": 0.916, "weights_sha256": manifest_sha or sha}],
    }))
    return sha


def fake_exporter(monkeypatch, error=None):
    """Stands in for antagonist_ml.training.export_reranker: copies the files and writes a manifest last."""
    calls = []

    def export(run, output):
        calls.append((run, output))
        if error:
            raise ValueError(error)
        output.mkdir(parents=True)
        files = {}
        for name in publish.RELEASE_FILES[:-1]:
            source = run / "crossencoder/model" / name
            data = source.read_bytes() if source.exists() else name.encode()
            (output / name).write_bytes(data)
            files[name] = hashlib.sha256(data).hexdigest()
        manifest = {"model_version": f"cross-encoder-{files['model.safetensors'][:16]}", "files": files}
        (output / "manifest.json").write_text(json.dumps(manifest))
        return manifest

    package = types.ModuleType("antagonist_ml.training")
    package.export_reranker = types.SimpleNamespace(export=export)
    monkeypatch.setitem(sys.modules, "antagonist_ml", types.ModuleType("antagonist_ml"))
    monkeypatch.setitem(sys.modules, "antagonist_ml.training", package)
    return calls


def run_publish():
    return publish.main(["--runs-root", ROOT, "--job-name", JOB, "--releases-root", RELEASES])


def test_publish_exports_and_writes_the_pointer_last(fuse, monkeypatch, capsys):
    sha = write_gated_run(fuse)
    calls = fake_exporter(monkeypatch)
    assert run_publish() == 0
    releases = fuse.parents[2] / "releases" / "reranker"
    version = f"cross-encoder-{sha[:16]}"
    assert calls == [(fuse / "gpu-6ep", releases / version)]
    pointer = json.loads((releases / "current.json").read_text())
    assert pointer["schema"] == 1 and pointer["model_version"] == pointer["prefix"] == version
    assert pointer["manifest_sha256"] == hashlib.sha256((releases / version / "manifest.json").read_bytes()).hexdigest()
    assert pointer["files"] == list(publish.RELEASE_FILES) and pointer["candidate"] == "gpu-6ep"
    assert json.loads((releases / "published" / f"{JOB}.json").read_text()) == pointer
    assert "release_published" in [line["message"] for line in log_lines(capsys)]


def test_publish_reuses_an_identical_earlier_export(fuse, monkeypatch, capsys):
    write_gated_run(fuse)
    fake_exporter(monkeypatch)
    assert run_publish() == 0
    (fuse.parents[2] / "releases/reranker/current.json").unlink()
    calls = fake_exporter(monkeypatch)
    assert run_publish() == 0 and calls == []
    assert log_lines(capsys)[-2]["reused_export"] is True


def test_publish_refuses_a_conflicting_or_partial_release_dir(fuse, monkeypatch, capsys):
    sha = write_gated_run(fuse)
    fake_exporter(monkeypatch)
    partial = fuse.parents[2] / "releases/reranker" / f"cross-encoder-{sha[:16]}"
    partial.mkdir(parents=True)
    assert run_publish() == 1
    assert log_lines(capsys)[-1]["error_code"] == "release_incomplete"
    assert not (partial.parent / "current.json").exists()


def test_publish_reports_an_export_refusal(fuse, monkeypatch, capsys):
    write_gated_run(fuse)
    fake_exporter(monkeypatch, error="Experiment is incompatible with the current retrieval policy")
    assert run_publish() == 1
    failed = log_lines(capsys)[-1]
    assert failed["error_code"] == "export_refused" and "incompatible" in failed["error_message"]


def test_publish_refuses_mismatched_weights_or_no_gate_approval(fuse, monkeypatch, capsys):
    write_gated_run(fuse, manifest_sha="0" * 64)
    calls = fake_exporter(monkeypatch)
    assert run_publish() == 1 and calls == []
    assert log_lines(capsys)[-1]["error_code"] == "weights_mismatch"


def test_publish_requires_the_publish_decision(fuse, monkeypatch, capsys):
    write_gated_run(fuse, decision="skip_smoke")
    calls = fake_exporter(monkeypatch)
    assert run_publish() == 1 and calls == []
    assert log_lines(capsys)[-1]["error_code"] == "gate_not_passed"
