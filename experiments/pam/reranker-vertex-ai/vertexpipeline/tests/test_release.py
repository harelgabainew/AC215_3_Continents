"""Offline gate and publish tests: no GCP, network or model downloads."""

import hashlib
import io
import json
import sys
import types
import urllib.error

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


RAG = "https://antagonist-rag-abc123-uc.a.run.app"


def run_publish(*extra):
    return publish.main(["--runs-root", ROOT, "--job-name", JOB, "--releases-root", RELEASES, *extra])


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
    published = [line for line in log_lines(capsys) if line["message"] == "release_published"]
    assert published[-1]["reused_export"] is True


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


SERVICE = "projects/p/locations/us-central1/services/antagonist-rag"


class FakeCloudRun:
    """Stands in for the Cloud Run Admin API v2: a PATCH starts a revision that becomes ready (or fails)."""

    def __init__(self, fail=False):
        self.fail, self.patches, self.revision = fail, [], 1
        self.state = self.settled()

    def settled(self, failed=False):
        name = f"{SERVICE}/revisions/antagonist-rag-{self.revision:05d}"
        return {"name": SERVICE, "etag": f"etag-{self.revision}", "reconciling": False,
                "template": {"labels": {"team": "rag"}, "containers": [{"image": "rag@sha256:1"}]},
                "latestCreatedRevision": name,
                "latestReadyRevision": f"{SERVICE}/revisions/antagonist-rag-00001" if failed else name,
                "terminalCondition": {"state": "CONDITION_FAILED" if failed else "CONDITION_SUCCEEDED",
                                      "message": "Container failed to start." if failed else ""}}

    def __call__(self, method, name, body=None):
        assert name == SERVICE
        if method == "PATCH":
            self.patches.append(body)
            self.revision += 1
            self.state = {**self.settled(), "reconciling": True}  # first poll: still rolling out
            return {"name": "operations/1", "done": False}
        state = self.state
        if state["reconciling"]:
            self.state = self.settled(failed=self.fail)
        return json.loads(json.dumps(state))


def ready_body(sha, error_type=None):
    return {"ready": True, "reranker": {"release": {"manifest_sha256": sha, "model_version": "cross-encoder-x",
                                                    "error_type": error_type}}}


def rollout_setup(fuse, monkeypatch, ready, fail=False, previous=None):
    """`ready`: /ready answers in order; each a dict, a callable returning one, or an exception."""
    write_gated_run(fuse)
    fake_exporter(monkeypatch)
    current = fuse.parents[2] / "releases/reranker/current.json"
    if previous is not None:
        current.parent.mkdir(parents=True, exist_ok=True)
        current.write_text(previous)
    run = FakeCloudRun(fail=fail)
    monkeypatch.setattr(publish, "run_api", run)
    monkeypatch.setattr(publish, "identity_token", lambda audience: "id-token-0123456789")
    answers, requests, sleeps = list(ready), [], []

    def urlopen(request, timeout):
        requests.append((request.full_url, request.headers["Authorization"]))
        answer = answers.pop(0)
        answer = answer() if callable(answer) else answer
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(answer).encode())

    monkeypatch.setattr(publish.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(publish.time, "sleep", sleeps.append)
    return run, requests, sleeps, current


def http_error(code):
    return urllib.error.HTTPError(RAG + "/ready", code, "error", {}, io.BytesIO(b"{}"))


def published_sha(fuse):
    return json.loads((fuse.parents[2] / "releases/reranker/current.json").read_text())["manifest_sha256"]


def run_rollout():
    return run_publish("--rag-service", SERVICE, "--rag-url", RAG)


def test_publish_starts_a_revision_and_confirms_it_through_ready(fuse, monkeypatch, capsys):
    run, requests, _, _ = rollout_setup(fuse, monkeypatch, [lambda: ready_body(published_sha(fuse))])
    assert run_rollout() == 0
    (patch,) = run.patches
    assert patch["template"]["labels"] == {"team": "rag", publish.REVISION_LABEL: JOB}
    assert patch["etag"] == "etag-1" and patch["template"]["containers"] == [{"image": "rag@sha256:1"}]
    assert requests == [(RAG + "/ready", "Bearer id-token-0123456789")]
    lines = log_lines(capsys)
    confirmed = [line for line in lines if line["message"] == "rag_release_confirmed"]
    assert confirmed and confirmed[0]["revision"] == "antagonist-rag-00002"
    assert "id-token-0123456789" not in json.dumps(lines)


def test_ready_is_asked_again_while_traffic_moves(fuse, monkeypatch, capsys):
    _, requests, sleeps, _ = rollout_setup(
        fuse, monkeypatch, [ready_body("1" * 64), http_error(503), lambda: ready_body(published_sha(fuse))])
    assert run_rollout() == 0 and len(requests) == 3
    # One rollout poll while the revision reconciles, then two /ready retries.
    assert sleeps == [publish.ROLLOUT_POLL_SECONDS, publish.READY_RETRY_SECONDS, publish.READY_RETRY_SECONDS]
    assert [line["message"] for line in log_lines(capsys)].count("rag_verify_retry") == 2


def test_failed_revision_restores_the_pointer_and_fails(fuse, monkeypatch, capsys):
    previous = json.dumps({"schema": 1, "model_version": "cross-encoder-0000000000000000"})
    _, requests, _, current = rollout_setup(fuse, monkeypatch, [], fail=True, previous=previous)
    assert run_rollout() == 1 and current.read_text() == previous and requests == []
    failed = log_lines(capsys)[-1]
    assert failed["error_code"] == "rag_revision_failed" and "failed to start" in failed["error_message"]


def test_rejected_release_restores_pointer_and_rolls_back_to_it(fuse, monkeypatch, capsys):
    previous = json.dumps({"schema": 1, "model_version": "cross-encoder-0000000000000000"})
    run, _, _, current = rollout_setup(fuse, monkeypatch, [ready_body("0" * 64, error_type="artifact_rejected")],
                                       previous=previous)
    assert run_rollout() == 1 and current.read_text() == previous
    assert [p["template"]["labels"][publish.REVISION_LABEL] for p in run.patches] == [JOB, f"{JOB}-restore"]
    lines = log_lines(capsys)
    messages = [line["message"] for line in lines]
    assert "rag_release_rejected" in messages and "rag_previous_release_restored" in messages
    assert lines[-1]["error_code"] == "rag_release_rejected"


def test_rejected_first_release_removes_the_pointer_without_a_second_revision(fuse, monkeypatch):
    run, _, _, current = rollout_setup(fuse, monkeypatch, [ready_body(None, error_type="pointer_mismatch")])
    assert run_rollout() == 1 and not current.exists() and len(run.patches) == 1


def test_unconfirmed_release_fails_but_keeps_the_pointer(fuse, monkeypatch, capsys):
    _, requests, _, current = rollout_setup(fuse, monkeypatch, [ready_body("1" * 64)] * publish.READY_ATTEMPTS)
    assert run_rollout() == 1 and current.exists() and len(requests) == publish.READY_ATTEMPTS
    assert log_lines(capsys)[-1]["error_code"] == "rag_verify_failed"


def test_forbidden_ready_fails_without_retrying(fuse, monkeypatch, capsys):
    _, requests, _, current = rollout_setup(fuse, monkeypatch, [http_error(403)])
    assert run_rollout() == 1 and len(requests) == 1 and current.exists()
    assert "HTTP 403" in log_lines(capsys)[-1]["error_message"]


@pytest.mark.parametrize("extra", [
    ("--rag-service", SERVICE), ("--rag-url", RAG),
    ("--rag-service", "antagonist-rag", "--rag-url", RAG),
    ("--rag-service", SERVICE, "--rag-url", "http://rag.run.app"),
    ("--rag-service", SERVICE, "--rag-url", "https://rag.run.app/"),
])
def test_publish_rejects_incomplete_or_bad_rag_targets_before_writing(fuse, monkeypatch, extra):
    write_gated_run(fuse)
    calls = fake_exporter(monkeypatch)
    assert run_publish(*extra) == 1 and calls == []


def test_publish_without_a_rag_service_warns_and_succeeds(fuse, monkeypatch, capsys):
    write_gated_run(fuse)
    fake_exporter(monkeypatch)
    assert run_publish() == 0
    assert "rag_revision_skipped" in [line["message"] for line in log_lines(capsys)]
