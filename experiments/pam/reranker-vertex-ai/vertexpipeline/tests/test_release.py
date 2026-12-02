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


class FakeRag:
    """Stands in for the metadata identity endpoint and the RAG refresh endpoint."""

    def __init__(self, answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, request, timeout):
        url = request.full_url
        if url.startswith(publish.IDENTITY_URL):
            assert request.headers["Metadata-flavor"] == "Google" and "audience=https%3A%2F%2Fantagonist-rag" in url
            return io.BytesIO(b"id-token-0123456789")
        self.requests.append((url, request.get_method(), request.headers["Authorization"], timeout))
        answer = self.answers.pop(0)
        if callable(answer):  # computed once the publish step has written current.json
            answer = answer()
        if isinstance(answer, Exception):
            raise answer
        return io.BytesIO(json.dumps(answer).encode())


def http_error(code):
    return urllib.error.HTTPError(RAG + publish.REFRESH_PATH, code, "error", {}, io.BytesIO(b"{}"))


def published_sha(fuse):
    return json.loads((fuse.parents[2] / "releases/reranker/current.json").read_text())["manifest_sha256"]


def refresh_setup(fuse, monkeypatch, answers, previous=None):
    write_gated_run(fuse)
    fake_exporter(monkeypatch)
    current = fuse.parents[2] / "releases/reranker/current.json"
    if previous is not None:
        current.parent.mkdir(parents=True, exist_ok=True)
        current.write_text(previous)
    rag = FakeRag(answers)
    monkeypatch.setattr(publish.urllib.request, "urlopen", rag)
    sleeps = []
    monkeypatch.setattr(publish.time, "sleep", sleeps.append)
    return rag, sleeps, current


def served(sha, error_type=None, changed=True):
    return {"changed": changed, "release": {"manifest_sha256": sha, "model_version": "cross-encoder-x",
                                            "error_type": error_type}}


def test_publish_pushes_a_refresh_and_confirms_the_served_release(fuse, monkeypatch, capsys):
    rag, _, _ = refresh_setup(fuse, monkeypatch, [lambda: served(published_sha(fuse))])
    assert run_publish("--rag-url", RAG) == 0
    assert rag.requests == [(RAG + "/internal/reranker/refresh", "POST", "Bearer id-token-0123456789",
                             publish.REFRESH_TIMEOUT_SECONDS)]
    lines = log_lines(capsys)
    assert "rag_refresh_confirmed" in [line["message"] for line in lines]
    assert "id-token-0123456789" not in json.dumps(lines)


def test_publish_retries_cold_start_responses(fuse, monkeypatch, capsys):
    _, sleeps, _ = refresh_setup(fuse, monkeypatch, [http_error(503), TimeoutError(), lambda: served(published_sha(fuse))])
    assert run_publish("--rag-url", RAG) == 0
    assert sleeps == list(publish.REFRESH_BACKOFF_SECONDS[:2])
    assert [line["reason"] for line in log_lines(capsys) if line["message"] == "rag_refresh_retry"] == ["HTTP 503", "TimeoutError"]


def test_rejected_refresh_restores_the_previous_pointer_and_fails(fuse, monkeypatch, capsys):
    previous = json.dumps({"schema": 1, "model_version": "cross-encoder-0000000000000000"})
    _, _, current = refresh_setup(fuse, monkeypatch, [served("0" * 64, error_type="artifact_rejected", changed=False)],
                                  previous=previous)
    assert run_publish("--rag-url", RAG) == 1
    assert current.read_text() == previous
    lines = log_lines(capsys)
    assert [(l["message"], l["severity"]) for l in lines[-2:]] == [("rag_refresh_rejected", "ERROR"), ("step_failed", "ERROR")]
    assert lines[-1]["error_code"] == "rag_refresh_rejected" and lines[-2]["rag_error_type"] == "artifact_rejected"


def test_stale_answer_is_asked_again_not_rolled_back(fuse, monkeypatch, capsys):
    rag, _, current = refresh_setup(fuse, monkeypatch, [served("1" * 64), lambda: served(published_sha(fuse))])
    assert run_publish("--rag-url", RAG) == 0 and len(rag.requests) == 2 and current.exists()
    messages = [line["message"] for line in log_lines(capsys)]
    assert "rag_refresh_stale" in messages and "rag_refresh_confirmed" in messages


def test_persistently_stale_answer_fails_but_keeps_the_pointer(fuse, monkeypatch, capsys):
    rag, _, current = refresh_setup(fuse, monkeypatch, [served("1" * 64)] * (publish.STALE_REFRESHES + 1))
    assert run_publish("--rag-url", RAG) == 1 and current.exists()
    assert len(rag.requests) == publish.STALE_REFRESHES + 1
    assert log_lines(capsys)[-1]["error_code"] == "rag_refresh_failed"


def test_rejected_first_release_removes_the_pointer(fuse, monkeypatch):
    _, _, current = refresh_setup(fuse, monkeypatch, [{"changed": False, "release": {"manifest_sha256": None, "error_type": "pointer_mismatch"}}])
    assert run_publish("--rag-url", RAG) == 1 and not current.exists()


def test_unreachable_rag_fails_but_keeps_the_pointer(fuse, monkeypatch, capsys):
    attempts = len(publish.REFRESH_BACKOFF_SECONDS) + 1
    _, sleeps, current = refresh_setup(fuse, monkeypatch, [urllib.error.URLError("down")] * attempts)
    assert run_publish("--rag-url", RAG) == 1
    assert current.exists() and len(sleeps) == attempts - 1
    assert log_lines(capsys)[-1]["error_code"] == "rag_refresh_failed"


def test_forbidden_refresh_is_not_retried(fuse, monkeypatch, capsys):
    rag, sleeps, current = refresh_setup(fuse, monkeypatch, [http_error(403)])
    assert run_publish("--rag-url", RAG) == 1
    assert len(rag.requests) == 1 and sleeps == [] and current.exists()
    assert "HTTP 403" in log_lines(capsys)[-1]["error_message"]


@pytest.mark.parametrize("url", ["http://rag.run.app", "https://rag.run.app/", "https://rag.run.app/path", "rag.run.app"])
def test_publish_rejects_bad_rag_urls_before_writing(fuse, monkeypatch, url):
    write_gated_run(fuse)
    calls = fake_exporter(monkeypatch)
    assert run_publish("--rag-url", url) == 1 and calls == []


def test_publish_without_rag_url_warns_and_succeeds(fuse, monkeypatch, capsys):
    write_gated_run(fuse)
    fake_exporter(monkeypatch)
    assert run_publish() == 0
    assert "rag_refresh_skipped" in [line["message"] for line in log_lines(capsys)]
