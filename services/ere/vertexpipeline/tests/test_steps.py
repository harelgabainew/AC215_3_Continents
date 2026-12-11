# ERE Vertex pipeline: snapshot, select and validate steps.
"""Offline tests for the ERE Vertex pipeline steps.

No network, GCP or scientific dependencies: urlopen and the ERE runner are
stubbed, /gcs is mapped to a temporary directory, and the validate step runs the
real bundle loader on a bundle rebuilt from the committed stage 1 evidence.
Steps log one JSON object per stdout line and write nothing to stderr.
"""

import base64
import io
import json
import logging
import os
import subprocess
import sys
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest
import yaml
from ere_pipeline_steps import common, select, snapshot, validate

REPO = Path(__file__).resolve().parents[4]
STEPS_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = REPO / "docs/milestones/ms3/evidence/ere-stage1-2026-11-06"
BUNDLE_ROOT = "gs://ere-bucket/ere/runs"
JOB = "ere-bundle-20261108120000"
SECRET = "projects/my-proj/secrets/fred-api-key/versions/latest"
KEY = "abcdef0123456789abcdef0123456789"
TOKEN = "ya29.FAKE-TOKEN"


@pytest.fixture
def gcs(tmp_path, monkeypatch):
    root = tmp_path / "gcs"
    root.mkdir()
    monkeypatch.setattr(common, "FUSE_ROOT", str(root))
    return root


@pytest.fixture
def runner(monkeypatch):
    calls = []
    module = types.ModuleType("antagonist_ml.ere.runner")
    module.exit_code = 0
    module.raises = None

    def main(argv):
        calls.append((argv, os.environ.get("FRED_API_KEY")))
        # What httpx would log for a FRED request (the URL carries the key).
        logging.getLogger("httpx").info(
            "HTTP Request: GET https://api.stlouisfed.org/fred/series/observations?api_key=%s \"HTTP/1.1 200 OK\"",
            os.environ.get("FRED_API_KEY"),
        )
        if module.raises:
            raise module.raises
        if module.exit_code:
            print(json.dumps({"status": "error", "code": "provider_failure", "message": "FRED failed."}),
                  file=sys.stderr)
        else:
            print(json.dumps({"snapshot_id": "snap-1", "series": 4}))
        return module.exit_code

    module.main = main
    module.calls = calls
    monkeypatch.setitem(sys.modules, "antagonist_ml.ere.runner", module)
    monkeypatch.setenv("FRED_API_KEY", "unset")
    monkeypatch.delenv("FRED_API_KEY")
    return module


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@pytest.fixture
def secret_manager(monkeypatch):
    state = {"status": None, "payload": KEY + "\n", "requests": []}

    def urlopen(request, timeout=None):
        state["requests"].append(request.full_url)
        if request.full_url == common.TOKEN_URL:
            assert request.get_header("Metadata-flavor") == "Google"
            return _Response(json.dumps({"access_token": TOKEN, "expires_in": 3599}).encode())
        assert request.full_url == f"https://secretmanager.googleapis.com/v1/{SECRET}:access"
        assert request.get_header("Authorization") == "Bearer " + TOKEN
        if state["status"]:
            raise urllib.error.HTTPError(request.full_url, state["status"], "denied", {}, None)
        data = base64.b64encode(state["payload"].encode()).decode()
        return _Response(json.dumps({"name": SECRET, "payload": {"data": data}}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return state


def _run_dir(gcs, job=JOB):
    return gcs / "ere-bucket/ere/runs" / job


def _assert_no_credentials(capsys):
    out, err = capsys.readouterr()
    assert KEY not in out + err and TOKEN not in out + err
    return out, err


def _logs(capsys, step, job=JOB):
    """Every stdout line is a JSON log in the services' shape; stderr is empty."""
    out, err = _assert_no_credentials(capsys)
    assert err == ""
    records = [json.loads(line) for line in out.splitlines()]
    assert records
    for record in records:
        assert record["service"] == "ere-pipeline" and record["step"] == step
        assert record["pipeline_job"] == job and record["correlation_id"] == job
        assert record["severity"] == record["levelname"]
        assert {"timestamp", "asctime", "name", "message"} <= record.keys()
        assert "/gcs/" not in json.dumps(record)
    return records


def _event(records, message):
    matches = [r for r in records if r["message"] == message]
    assert len(matches) == 1, [r["message"] for r in records]
    return matches[0]


SNAPSHOT_ARGS = ["--bundle-root", BUNDLE_ROOT, "--job-name", JOB, "--vintage", "2026-11-05", "--fred-secret", SECRET]


def test_snapshot_passes_key_via_environment_only(gcs, runner, secret_manager, capsys):
    code = snapshot.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB,
                          "--vintage", "2026-11-05", "--fred-secret", SECRET])
    assert code == 0
    argv, key = runner.calls[-1]
    assert argv == ["snapshot", "--config", "/app/configs/ere_pilot.yaml", "--vintage", "2026-11-05",
                    "--output", str(_run_dir(gcs) / "history")]
    assert key == KEY  # stripped of the trailing newline
    records = _logs(capsys, "snapshot")
    assert [r["message"] for r in records] == [
        "step_started", "fred_key_loaded", "runner_started", "runner_completed", "step_completed"]
    started = _event(records, "step_started")
    assert (started["bundle_root"], started["vintage"], started["fred_secret"]) == (BUNDLE_ROOT, "2026-11-05", SECRET)
    assert _event(records, "fred_key_loaded")["severity"] == "INFO"
    completed = _event(records, "runner_completed")
    assert completed["output_uri"] == f"{BUNDLE_ROOT}/{JOB}/history" and completed["exit_code"] == 0
    assert completed["runner_output"] == [{"snapshot_id": "snap-1", "series": 4}]
    assert completed["runner_errors"] == [] and completed["duration_ms"] >= 0
    done = _event(records, "step_completed")
    assert done["exit_code"] == 0 and done["duration_ms"] >= 0


def test_snapshot_passes_runner_exit_code_through(gcs, runner, secret_manager, capsys):
    runner.exit_code = 2
    assert snapshot.main(SNAPSHOT_ARGS) == 2
    records = _logs(capsys, "snapshot")
    assert _event(records, "runner_completed")["severity"] == "ERROR"
    failed = _event(records, "step_failed")
    assert failed["severity"] == "ERROR" and failed["exit_code"] == 2
    assert failed["error_code"] == "provider_failure"


def test_httpx_request_logs_are_suppressed_at_info(gcs, runner, secret_manager, capsys, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    for name in ("httpx", "httpcore"):  # undo earlier tests' setup
        logging.getLogger(name).setLevel(logging.NOTSET)
    assert snapshot.main(SNAPSHOT_ARGS) == 0
    records = _logs(capsys, "snapshot")  # also asserts the key never appears
    assert not any(r["name"].startswith(("httpx", "httpcore")) for r in records)
    assert logging.getLogger("httpx").level == logging.WARNING
    assert logging.getLogger("httpcore").level == logging.WARNING


def test_logs_redact_keys_tokens_and_tracebacks(gcs, runner, secret_manager, capsys):
    # A key-bearing message that does reach a handler (WARNING), and an
    # unexpected exception whose traceback holds the key and token.
    runner.raises = RuntimeError(f"GET https://x/?api_key={KEY}&file_type=json Bearer {TOKEN}")
    assert snapshot.main(SNAPSHOT_ARGS) == 1
    logging.getLogger("httpx").warning("GET https://x/?api_key=other-secret-value\"")
    records = _logs(capsys, "snapshot")
    failed = _event(records, "step_failed")
    assert failed["exit_code"] == 1 and failed["error_code"] == "unexpected_error"
    assert failed["error_type"] == "RuntimeError" and "Traceback" in failed["traceback"]
    assert "api_key=[REDACTED]" in failed["traceback"] and "Bearer [REDACTED]" in failed["traceback"]
    assert _event(records, "runner_completed")["exit_code"] is None
    assert records[-1]["message"] == 'GET https://x/?api_key=[REDACTED]"'


@pytest.mark.parametrize("status, payload", [(403, KEY), (None, "  \n")])
def test_snapshot_secret_failures_stop_before_runner(gcs, runner, secret_manager, capsys, status, payload):
    secret_manager["status"], secret_manager["payload"] = status, payload
    code = snapshot.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB,
                          "--vintage", "2026-11-05", "--fred-secret", SECRET])
    assert code == 1 and runner.calls == []
    records = _logs(capsys, "snapshot")
    assert [r["message"] for r in records] == ["step_started", "step_failed"]
    failed = records[-1]
    assert failed["severity"] == "ERROR" and failed["exit_code"] == 1
    assert failed["error_code"] == ("secret_lookup_failed" if status else "secret_empty")
    assert failed["error_message"] in ("Secret lookup failed with HTTP 403.", "The secret is empty.")


@pytest.mark.parametrize("vintage, secret", [
    ("2026-11-5", SECRET),
    ("2026-02-30", SECRET),
    ("2026-11-05", "projects/p/secrets/s"),
    ("2026-11-05", SECRET + "/../x"),
    ("2026-11-05", "projects/p/secrets/s/versions/0"),
])
def test_snapshot_rejects_invalid_arguments_without_network(gcs, runner, secret_manager, vintage, secret, capsys):
    code = snapshot.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB,
                          "--vintage", vintage, "--fred-secret", secret])
    assert code == 1 and runner.calls == [] and secret_manager["requests"] == []
    records = _logs(capsys, "snapshot")
    assert _event(records, "step_started")["fred_secret"] in (SECRET, "<invalid>")
    assert _event(records, "step_failed")["error_code"] in ("invalid_vintage", "invalid_secret_name")


@pytest.mark.parametrize("bundle_root, job", [
    (BUNDLE_ROOT + "/", JOB),
    ("s3://ere-bucket/x", JOB),
    ("gs://Ere-bucket/x", JOB),
    ("gs://goog-bucket/x", JOB),
    ("gs://ere-bucket/../x", JOB),
    ("gs://ere-bucket/./x", JOB),
    ("gs://ere-bucket//x", JOB),
    ("gs://", JOB),
    (BUNDLE_ROOT, "../evil"),
    (BUNDLE_ROOT, "Ere-Bundle"),
    (BUNDLE_ROOT, ""),
])
@pytest.mark.parametrize("step", [select, validate])
def test_steps_reject_invalid_locations(gcs, runner, step, bundle_root, job, capsys):
    assert step.main(["--bundle-root", bundle_root, "--job-name", job]) == 1
    assert runner.calls == []
    records = _logs(capsys, step.__name__.rsplit(".", 1)[-1], job)
    failed = _event(records, "step_failed")
    assert failed["exit_code"] == 1 and failed["error_code"] in ("invalid_bundle_root", "invalid_job_name")


def test_select_reads_history_and_writes_selection(gcs, runner, capsys):
    assert select.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]) == 0
    run = _run_dir(gcs)
    assert runner.calls[-1][0] == ["select", "--config", "/app/configs/ere_pilot.yaml",
                                   "--snapshot", str(run / "history"), "--output", str(run / "selection")]
    records = _logs(capsys, "select")
    assert [r["message"] for r in records] == ["step_started", "runner_started", "runner_completed", "step_completed"]
    for message in ("runner_started", "runner_completed"):
        event = _event(records, message)
        assert event["snapshot_uri"] == f"{BUNDLE_ROOT}/{JOB}/history"
        assert event["output_uri"] == f"{BUNDLE_ROOT}/{JOB}/selection"
    runner.exit_code = 2
    assert select.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]) == 2
    assert _event(_logs(capsys, "select"), "step_failed")["exit_code"] == 2


def test_bucket_only_root_maps_to_bucket(gcs):
    dirs = common.run_dirs("gs://ere-bucket", JOB)
    assert dirs.selection == str(gcs / "ere-bucket" / JOB / "selection")
    assert dirs.selection_uri == f"gs://ere-bucket/{JOB}/selection"


def _write_stage1_bundle(directory):
    """Rebuild the reviewed bundle from committed evidence; hashes must match."""
    directory.mkdir(parents=True)
    profile = yaml.safe_load((REPO / "configs/ere_pilot.yaml").read_text(encoding="utf-8"))
    (directory / "profile.json").write_text(json.dumps(profile, indent=2, allow_nan=False) + "\n")
    (directory / "report.json").write_bytes((EVIDENCE / "selection-report.json").read_bytes())
    (directory / "manifest.json").write_bytes((EVIDENCE / "run-manifest.json").read_bytes())


def test_validate_accepts_stage1_bundle(gcs, capsys):
    _write_stage1_bundle(_run_dir(gcs) / "selection")
    assert validate.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]) == 0
    records = _logs(capsys, "validate")
    assert [r["message"] for r in records] == ["step_started", "bundle_validated", "step_completed"]
    summary = _event(records, "bundle_validated")
    assert summary["bundle_gcs_uri"] == f"{BUNDLE_ROOT}/{JOB}/selection"
    assert summary["run_id"] == "337269060e00f6b9d79b3cd062d17d891c9c10a59d1d851e931ee99bbd5ae22e"
    assert summary["report_sha256"] == "5757538a943fbee1b554a6aaa731d3f5ab4bbe0503bdcc1f8dd249d1cb1fc676"
    assert summary["bic"] == 470.45021472689757 and summary["selected_lags"] == 3
    assert summary["removed_predictors"] == ["cpi", "retail_sales", "oil_price"]
    assert summary["reviewed_comparison"] == {
        "informational_only": True, "reviewed_bic": 470.45021472689757,
        "bic_matches": True, "removed_predictors_match": True, "selected_lags_match": True,
    }


def test_validate_bic_difference_is_informational(gcs, monkeypatch, capsys):
    _write_stage1_bundle(_run_dir(gcs) / "selection")
    monkeypatch.setattr(validate, "REVIEWED_BIC", 471.0)
    assert validate.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]) == 0
    assert _event(_logs(capsys, "validate"), "bundle_validated")["reviewed_comparison"]["bic_matches"] is False


def test_validate_rejects_tampered_and_missing_bundles(gcs, capsys):
    bundle = _run_dir(gcs) / "selection"
    _write_stage1_bundle(bundle)
    report = json.loads((bundle / "report.json").read_text())
    report["bic"] = 1.0
    (bundle / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    assert validate.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]) == 1
    records = _logs(capsys, "validate")
    invalid = _event(records, "bundle_invalid")
    assert invalid["error_code"] == "invalid_artifact" and invalid["severity"] == "ERROR"
    assert invalid["bundle_gcs_uri"] == f"{BUNDLE_ROOT}/{JOB}/selection"
    failed = _event(records, "step_failed")
    assert failed["error_code"] == "invalid_artifact" and failed["exit_code"] == 1
    assert validate.main(["--bundle-root", BUNDLE_ROOT, "--job-name", JOB + "-missing"]) == 1
    assert _event(_logs(capsys, "validate", JOB + "-missing"), "step_failed")["error_code"] == "invalid_artifact"


def test_modules_import_without_runner_and_help_works():
    names = ["ere_pipeline_steps.snapshot", "ere_pipeline_steps.select", "ere_pipeline_steps.validate"]
    probe = subprocess.run(
        [sys.executable, "-c", "import sys, " + ", ".join(names) +
         "; print(any(m.startswith('antagonist_ml') for m in sys.modules))"],
        cwd=STEPS_ROOT, capture_output=True, text=True, check=True,
    )
    assert probe.stdout.strip() == "False"
    for name in names:
        result = subprocess.run([sys.executable, "-m", name, "--help"], cwd=STEPS_ROOT,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
        assert "--bundle-root" in result.stdout and "--job-name" in result.stdout
