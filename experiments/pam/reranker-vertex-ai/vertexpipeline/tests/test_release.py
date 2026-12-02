"""Offline gate, deploy and serve tests: no GCP, network or model downloads."""

import hashlib
import io
import json
from pathlib import Path

import pytest

from reranker_pipeline_steps import common, deploy, gate, serve
from reranker_pipeline_steps.runs import RUNS

ROOT = "gs://bucket/runs"
JOB = "reranker-vertex-ai-20261201"
ENDPOINT = "projects/p/locations/us-central1/endpoints/202612011"
SERVING = "reranker-serving@project-1.iam.gserviceaccount.com"
API = "https://us-central1-aiplatform.googleapis.com/v1"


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
    assert code == 0 and decision.read_text() == "deploy"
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


def write_gated_run(job, candidate="gpu-6ep", weights=b"weights", manifest_sha=None, decision="deploy"):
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


class FakeVertex:
    """Records api_request calls and answers like the Vertex AI REST API."""

    def __init__(self, deployed=("old-1",), fail_undeploy=False):
        self.calls, self.deployed, self.fail_undeploy = [], list(deployed), fail_undeploy

    def __call__(self, method, url, body=None, *, code="api_request_failed"):
        self.calls.append((method, url, body))
        if url.endswith("/models:upload"):
            return {"name": "op/upload", "done": False}
        if url.endswith("op/upload"):
            return {"name": "op/upload", "done": True, "response": {"model": "projects/p/locations/us-central1/models/9"}}
        if url.endswith(":deployModel"):
            self.deployed.append("new-1")
            return {"name": "op/deploy", "done": True, "response": {"deployedModel": {"id": "new-1"}}}
        if url.endswith(":undeployModel"):
            if self.fail_undeploy:
                raise common.StepError("POST failed with HTTP 500.", code=code)
            self.deployed.remove(body["deployedModelId"])
            return {"name": "op/undeploy", "done": True}
        if method == "GET" and url.endswith(ENDPOINT):
            return {"deployedModels": [{"id": i} for i in self.deployed]}
        raise AssertionError(f"unexpected call {method} {url}")


def run_deploy(monkeypatch, vertex, **overrides):
    monkeypatch.setattr(common, "api_request", vertex)
    monkeypatch.setattr(deploy.time, "sleep", lambda seconds: None)
    args = {"--runs-root": ROOT, "--job-name": JOB, "--endpoint": ENDPOINT,
            "--serving-image": "registry/reranker-cpu@sha256:abc", "--serving-service-account": SERVING,
            "--machine-type": "n1-standard-2", "--min-replicas": "1", "--max-replicas": "2", **overrides}
    return deploy.main([item for pair in args.items() for item in pair])


def test_deploy_uploads_moves_traffic_and_undeploys_previous(fuse, monkeypatch, capsys):
    sha = write_gated_run(fuse)
    vertex = FakeVertex()
    assert run_deploy(monkeypatch, vertex) == 0
    upload = vertex.calls[0][2]["model"]
    assert upload["containerSpec"]["imageUri"] == "registry/reranker-cpu@sha256:abc"
    assert upload["containerSpec"]["command"] == deploy.SERVE_COMMAND
    env = {e["name"]: e["value"] for e in upload["containerSpec"]["env"]}
    assert env == {"MODEL_GCS_URI": f"{ROOT}/{JOB}/gpu-6ep/crossencoder/model", "MODEL_SHA256": sha,
                   "MODEL_VERSION": f"{JOB}/gpu-6ep"}
    deployed = next(body for _, url, body in vertex.calls if url.endswith(":deployModel"))
    assert deployed["trafficSplit"] == {"0": 100} and deployed["deployedModel"]["serviceAccount"] == SERVING
    assert vertex.deployed == ["new-1"]
    record = json.loads((fuse / "deploy/deployment.json").read_text())
    assert record["deployed_model_id"] == "new-1" and record["predict_url"] == f"{API}/{ENDPOINT}:predict"
    assert "previous_model_undeployed" in [line["message"] for line in log_lines(capsys)]


def test_deploy_refuses_weights_that_do_not_match_the_manifest(fuse, monkeypatch, capsys):
    write_gated_run(fuse, manifest_sha="0" * 64)
    vertex = FakeVertex()
    assert run_deploy(monkeypatch, vertex) == 1
    assert vertex.calls == [] and log_lines(capsys)[-1]["error_code"] == "weights_mismatch"


def test_deploy_refuses_without_gate_approval(fuse, monkeypatch, capsys):
    write_gated_run(fuse, decision="skip_smoke")
    vertex = FakeVertex()
    assert run_deploy(monkeypatch, vertex) == 1
    assert vertex.calls == [] and log_lines(capsys)[-1]["error_code"] == "gate_not_passed"


@pytest.mark.parametrize("override", [
    {"--endpoint": "projects/p/endpoints/1"}, {"--serving-service-account": "nobody"},
    {"--min-replicas": "3"}, {"--serving-image": "__RERANKER_CPU_IMAGE__"},
])
def test_deploy_validates_arguments_before_any_call(fuse, monkeypatch, override):
    write_gated_run(fuse)
    vertex = FakeVertex()
    assert run_deploy(monkeypatch, vertex, **override) == 1 and vertex.calls == []


def test_failed_undeploy_says_the_new_model_is_live(fuse, monkeypatch, capsys):
    write_gated_run(fuse)
    assert run_deploy(monkeypatch, FakeVertex(fail_undeploy=True)) == 1
    failed = log_lines(capsys)[-1]
    assert failed["error_code"] == "undeploy_failed" and "new-1 is live" in failed["error_message"]


def test_parse_instances_accepts_pairs_and_rejects_bad_requests():
    body = json.dumps({"instances": [{"query": "unemployment rate", "document": "UNRATE"}]})
    assert serve.parse_instances(body) == [("unemployment rate", "UNRATE")]
    for bad in ["not json", "{}", '{"instances": []}', '{"instances": [{"query": "q"}]}',
                json.dumps({"instances": [{"query": "q", "document": "d"}] * (serve.MAX_INSTANCES + 1)})]:
        with pytest.raises(ValueError):
            serve.parse_instances(bad)


def test_download_model_lists_pages_and_keeps_relative_paths(tmp_path, monkeypatch):
    pages = {None: {"items": [{"name": "runs/j/r/crossencoder/model/config.json"}], "nextPageToken": "t"},
             "t": {"items": [{"name": "runs/j/r/crossencoder/model/sub/model.safetensors"}]}}
    monkeypatch.setattr(common, "api_request",
                        lambda method, url, body=None, code="": pages["t" if "pageToken=t" in url else None])
    monkeypatch.setattr(common, "access_token", lambda: "token-0123456789")
    fetched = []

    def urlopen(request, timeout):
        fetched.append(request.full_url)
        return io.BytesIO(b"bytes")

    monkeypatch.setattr(serve.urllib.request, "urlopen", urlopen)
    assert serve.download_model("gs://bucket/runs/j/r/crossencoder/model", tmp_path) == 2
    assert (tmp_path / "config.json").read_bytes() == b"bytes" and (tmp_path / "sub/model.safetensors").exists()
    assert fetched[1].endswith("runs%2Fj%2Fr%2Fcrossencoder%2Fmodel%2Fsub%2Fmodel.safetensors?alt=media")


def test_scorer_returns_one_score_per_pair_in_order():
    class Model:
        def predict(self, pairs, **kwargs):
            return [float(len(document)) for _, document in pairs]

    scorer = serve.Scorer(Model(), "job/run")
    assert scorer.score([("q", "ab"), ("q", "a")]) == [{"score": 2.0}, {"score": 1.0}]


def test_api_request_errors_never_include_the_token(monkeypatch):
    monkeypatch.setattr(common, "access_token", lambda: (common.redact_value("secret-token-123"), "secret-token-123")[1])

    def urlopen(request, timeout):
        raise common.urllib.error.HTTPError(request.full_url, 403, "Forbidden", {},
                                            io.BytesIO(b'{"error": {"message": "denied secret-token-123"}}'))

    monkeypatch.setattr(common.urllib.request, "urlopen", urlopen)
    with pytest.raises(common.StepError) as error:
        common.api_request("GET", f"{API}/{ENDPOINT}?x=1")
    assert "HTTP 403" in str(error.value) and "secret-token-123" not in str(error.value) and "x=1" not in str(error.value)


def test_http_routes_score_reject_and_report_health(capsys):
    import threading
    import urllib.error
    import urllib.request

    class Model:
        def predict(self, pairs, **kwargs):
            return [1.5 for _ in pairs]

    log = common.setup_logging("serve", "job/run")
    handler = serve.make_handler(serve.Scorer(Model(), "job/run"), log, "/health", "/predict")
    server = serve.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def post(payload):
        request = urllib.request.Request(f"{base}/predict", data=json.dumps(payload).encode(), method="POST",
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read())

    try:
        with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
            assert json.loads(response.read()) == {"status": "ok", "model_version": "job/run"}
        assert post({"instances": [{"query": "q", "document": "d"}] * 2}) == (200, {"predictions": [{"score": 1.5}] * 2})
        status, body = post({"instances": [{"query": "q"}]})
        assert status == 400 and "document" in body["error"]
    finally:
        server.shutdown()
        server.server_close()
    assert [line["message"] for line in log_lines(capsys)] == ["predict_completed", "predict_rejected"]
