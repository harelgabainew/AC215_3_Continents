"""Offline step tests: no GCP, W&B, network or model downloads."""

import json
import os
import sys
import types

import pytest

from reranker_pipeline_steps import common, compare, train
from reranker_pipeline_steps.runs import PAIRS, RUNS

ROOT = "gs://bucket/runs"
JOB = "reranker-vertex-ai-20261111"
SECRET = "projects/p/secrets/wandb/versions/latest"
KEY = "wandb-key-0123456789"


@pytest.fixture
def fuse(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "FUSE_ROOT", str(tmp_path))
    return tmp_path / "bucket" / "runs" / JOB


def log_lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def test_pairs_name_known_runs_with_matching_settings():
    assert len(RUNS) == 6
    for question, base, other in PAIRS:
        assert base in RUNS and other in RUNS
        same = {key for key in ("device", "epochs") if RUNS[base][key] == RUNS[other][key]}
        assert same == {"noise": {"device", "epochs"}, "epochs": {"device"}, "device": {"epochs"}}[question]


@pytest.mark.parametrize("uri", ["bucket/runs", "gs://bucket/runs/", "gs://Bucket/runs", "gs://bucket/../x", "gs://googbucket/x"])
def test_invalid_runs_root_is_rejected(uri):
    with pytest.raises(common.StepError):
        common.fuse_path(uri)


def test_job_dir_maps_to_fuse_and_rejects_bad_job_names(fuse):
    assert common.job_dir(ROOT, JOB) == (str(fuse), f"{ROOT}/{JOB}")
    with pytest.raises(common.StepError):
        common.job_dir(ROOT, "../escape")


def fake_secret(name):
    common.redact_value(KEY)
    return KEY


def run_train(monkeypatch, run_name, run_kind="smoke", main=None):
    calls = []
    monkeypatch.setattr(common, "read_secret", fake_secret)
    fake = types.ModuleType("train_reranker")
    fake.main = main or (lambda argv: calls.append(argv))
    monkeypatch.setitem(sys.modules, "train_reranker", fake)
    monkeypatch.delenv("WANDB_API_KEY", raising=False)
    code = train.main(["--runs-root", ROOT, "--job-name", JOB, "--run-name", run_name,
                       "--run-kind", run_kind, "--image", "registry/image@sha256:abc", "--wandb-secret", SECRET])
    return code, calls


def test_train_passes_run_settings_and_never_logs_the_key(fuse, monkeypatch, capsys):
    code, calls = run_train(monkeypatch, "gpu-6ep")
    assert code == 0
    assert calls == [["--output", f"{fuse}/gpu-6ep", "--device", "cuda", "--epochs", "6",
                      "--image", "registry/image@sha256:abc", "--local-files-only", "--smoke"]]
    assert os.environ["WANDB_API_KEY"] == KEY and os.environ["WANDB_RUN_GROUP"] == JOB
    output = capsys.readouterr().out
    assert KEY not in output
    events = [json.loads(line)["message"] for line in output.splitlines()]
    assert events == ["step_started", "wandb_key_loaded", "training_started", "training_completed", "step_completed"]


def test_full_run_omits_smoke_flag(fuse, monkeypatch):
    _, calls = run_train(monkeypatch, "cpu-3ep", run_kind="full")
    assert "--smoke" not in calls[0] and calls[0][3:6] == ["cpu", "--epochs", "3"]


def test_training_rejection_becomes_step_failure(fuse, monkeypatch, capsys):
    def reject(argv):
        raise SystemExit(2)

    code, _ = run_train(monkeypatch, "cpu-3ep", main=reject)
    assert code == 2
    failed = log_lines(capsys)[-1]
    assert failed["message"] == "step_failed" and failed["error_code"] == "training_rejected"


def write_run(job, name, *, top1, weights, status="complete", run_kind="smoke"):
    run = job / name
    (run / "crossencoder").mkdir(parents=True)
    settings = RUNS[name]
    metrics = {"n": 2, "top1_accuracy": top1, "mrr_at_5": top1, "hit_at_5": 1.0, "recall_at_5": 1.0}
    (run / "manifest.json").write_text(json.dumps({
        "status": status, "run_kind": run_kind, "device": settings["device"].upper(), "accelerator": None,
        "signature": {"epochs": settings["epochs"]}, "training_seconds": 1.5,
        "trained_weights_sha256": {"crossencoder": weights}, "wandb": {"url": None},
    }))
    (run / "evaluation.json").write_text(json.dumps({"before": metrics, "after": metrics}))
    (run / "crossencoder/training.json").write_text(json.dumps({"metrics": {"train_loss": 0.25}}))
    second = "UNRATE" if top1 == 1.0 else "PAYEMS"
    (run / "evaluation.predictions.jsonl").write_text("\n".join(json.dumps(row) for row in [
        {"id": "q1", "target": ["CPIAUCSL"], "after": [{"series_id": "CPIAUCSL"}]},
        {"id": "q2", "target": ["UNRATE"], "after": [{"series_id": second}]},
    ]))


def test_compare_writes_pairs_from_six_runs(fuse, capsys):
    for name in RUNS:
        better = name == "cpu-6ep"
        write_run(fuse, name, top1=1.0 if better else 0.5, weights="b" if name.startswith("gpu") else name[:7])
    assert compare.main(["--runs-root", ROOT, "--job-name", JOB]) == 0
    result = json.loads((fuse / "comparison/comparison.json").read_text())
    pairs = {(p["baseline"], p["compared"]): p for p in result["pairs"]}
    noise = pairs[("cpu-3ep", "cpu-3ep-repeat")]
    assert noise["weights_identical"] and noise["top1_changed"] == 0
    epochs = pairs[("cpu-3ep", "cpu-6ep")]
    assert epochs["after_delta"]["top1_accuracy"] == 0.5
    assert (epochs["top1_changed"], epochs["top1_fixed"], epochs["top1_broken"]) == (1, 1, 0)
    assert pairs[("gpu-3ep", "gpu-3ep-repeat")]["weights_identical"]
    assert "| noise | cpu-3ep → cpu-3ep-repeat | yes |" in (fuse / "comparison/comparison.md").read_text()
    assert log_lines(capsys)[-2]["message"] == "comparison_written"


def test_compare_refuses_incomplete_or_mixed_runs(fuse, capsys):
    for name in RUNS:
        write_run(fuse, name, top1=0.5, weights=name, run_kind="full" if name == "gpu-6ep" else "smoke")
    assert compare.main(["--runs-root", ROOT, "--job-name", JOB]) == 1
    assert log_lines(capsys)[-1]["error_code"] == "run_kind_mismatch"
    assert not (fuse / "comparison").exists()
