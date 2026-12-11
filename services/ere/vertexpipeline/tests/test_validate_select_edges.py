# ERE Vertex pipeline: step edge cases.
"""Edge-case tests for the validate, select and snapshot step entry points (offline).

Complements test_steps.py: bundle error codes surfaced by validate, the
informational reviewed-run comparison, malformed reports, a runner that cannot be
imported, runner failures without an error code, and bounded log fields. The
ERE runner and urlopen are stubbed; /gcs is mapped to a temporary directory.
"""

import base64
import io
import json
import logging
import sys
import types
import urllib.request
from pathlib import Path

import pytest
import yaml
from ere_pipeline_steps import common, select, snapshot, validate

REPO = Path(__file__).resolve().parents[4]
EVIDENCE = REPO / "docs/milestones/ms3/evidence/ere-stage1-2026-11-06"
BUNDLE_ROOT = "gs://ere-bucket/ere/runs"
JOB = "ere-bundle-20261108120000"
SECRET = "projects/my-proj/secrets/fred-api-key/versions/latest"
KEY = "abcdef0123456789abcdef0123456789"
TOKEN = "ya29.FAKE-TOKEN"
VALIDATE_ARGS = ["--bundle-root", BUNDLE_ROOT, "--job-name", JOB]
SELECT_ARGS = VALIDATE_ARGS
SNAPSHOT_ARGS = [*VALIDATE_ARGS, "--vintage", "2026-11-05", "--fred-secret", SECRET]


@pytest.fixture(autouse=True)
def drop_json_log_handlers():
    """Steps install a stdout JSON handler on the root logger; remove it after each test."""
    root = logging.getLogger()
    level = root.level
    yield
    root.handlers[:] = [h for h in root.handlers if not isinstance(h.formatter, common.JsonFormatter)]
    root.setLevel(level)
    logging.captureWarnings(False)


@pytest.fixture
def gcs(tmp_path, monkeypatch):
    root = tmp_path / "gcs"
    root.mkdir()
    monkeypatch.setattr(common, "FUSE_ROOT", str(root))
    monkeypatch.setattr(common, "_REDACT_VALUES", set())
    return root


@pytest.fixture
def runner(monkeypatch):
    """A stub runner; tests set exit_code, stdout and stderr."""
    module = types.ModuleType("antagonist_ml.ere.runner")
    module.calls, module.exit_code, module.stdout, module.stderr = [], 0, "", ""

    def main(argv):
        module.calls.append(argv)
        sys.stdout.write(module.stdout)
        sys.stderr.write(module.stderr)
        return module.exit_code

    module.main = main
    monkeypatch.setitem(sys.modules, "antagonist_ml.ere.runner", module)
    monkeypatch.setenv("FRED_API_KEY", "unset")
    monkeypatch.delenv("FRED_API_KEY")  # leaves monkeypatch to restore the original state
    return module


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


@pytest.fixture
def secret_manager(monkeypatch):
    def urlopen(request, timeout=None):
        if request.full_url == common.TOKEN_URL:
            return _Response(json.dumps({"access_token": TOKEN}).encode())
        data = base64.b64encode(KEY.encode()).decode()
        return _Response(json.dumps({"payload": {"data": data}}).encode())

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


def _run_dir(gcs):
    return gcs / "ere-bucket/ere/runs" / JOB


def _logs(capsys):
    out, err = capsys.readouterr()
    assert err == ""
    assert KEY not in out and TOKEN not in out
    return [json.loads(line) for line in out.splitlines()]


def _event(records, message):
    matches = [r for r in records if r["message"] == message]
    assert len(matches) == 1, [r["message"] for r in records]
    return matches[0]


def _write_stage1_bundle(directory):
    directory.mkdir(parents=True)
    profile = yaml.safe_load((REPO / "configs/ere_pilot.yaml").read_text(encoding="utf-8"))
    (directory / "profile.json").write_text(json.dumps(profile, indent=2, allow_nan=False) + "\n")
    (directory / "report.json").write_bytes((EVIDENCE / "selection-report.json").read_bytes())
    (directory / "manifest.json").write_bytes((EVIDENCE / "run-manifest.json").read_bytes())


def _fake_bundle(**report_overrides):
    report = {
        "snapshot_id": "snap-1", "data_vintage": "2026-11-05", "selected_lags": 3, "bic": 1.5,
        "retained_predictors": ["a"], "removed_predictors": ["b"], "claim_predictor_retained": True,
    }
    report.update(report_overrides)
    return types.SimpleNamespace(manifest={"run_id": "r" * 64}, report=report, report_sha256="s" * 64)


def _patch_load_bundle(monkeypatch, result):
    """Replace the ERE service bundle loader that validate imports lazily."""
    from antagonist_ml.ere import artifacts

    seen = []

    def load_bundle(directory):
        seen.append(directory)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(artifacts, "load_bundle", load_bundle)
    return seen


# --- validate: bundle errors ---------------------------------------------------


@pytest.mark.parametrize("code", ["invalid_artifact", "profile_mismatch", "report_inconsistent", "x"])
def test_validate_surfaces_the_bundle_error_code(gcs, monkeypatch, capsys, code):
    from antagonist_ml.ere.artifacts import BundleError

    secret_detail = "detail with /gcs/ere-bucket/private/path and api_key=hunter2hunter2"
    seen = _patch_load_bundle(monkeypatch, BundleError(code, secret_detail))
    assert validate.main(VALIDATE_ARGS) == 1
    # The loader reads the FUSE copy of <run>/selection.
    assert seen == [str(_run_dir(gcs) / "selection")]
    records = _logs(capsys)
    assert [r["message"] for r in records] == ["step_started", "bundle_invalid", "step_failed"]
    invalid = _event(records, "bundle_invalid")
    assert invalid["error_code"] == code and invalid["severity"] == "ERROR"
    assert invalid["bundle_gcs_uri"] == f"{BUNDLE_ROOT}/{JOB}/selection"
    failed = _event(records, "step_failed")
    assert (failed["error_code"], failed["exit_code"]) == (code, 1)
    assert failed["error_message"] == f"The report bundle is invalid ({code})."
    # The loader's free-text message is never logged.
    assert "hunter2" not in json.dumps(records) and "private/path" not in json.dumps(records)


@pytest.mark.parametrize("missing", ["snapshot_id", "data_vintage", "selected_lags", "bic",
                                     "retained_predictors", "removed_predictors", "claim_predictor_retained"])
def test_validate_report_missing_a_field_is_an_unexpected_error(gcs, monkeypatch, capsys, missing):
    bundle = _fake_bundle()
    del bundle.report[missing]
    _patch_load_bundle(monkeypatch, bundle)
    assert validate.main(VALIDATE_ARGS) == 1
    records = _logs(capsys)
    assert "bundle_validated" not in [r["message"] for r in records]
    failed = _event(records, "step_failed")
    assert failed["error_code"] == "unexpected_error" and failed["exit_code"] == 1
    assert failed["error_type"] == "KeyError" and failed["error_message"] == "Unexpected step failure."


def test_validate_unexpected_loader_failure_returns_one_without_leaking_text(gcs, monkeypatch, capsys):
    _patch_load_bundle(monkeypatch, RuntimeError("disk exploded at /gcs/ere-bucket/secret-dir"))
    assert validate.main(VALIDATE_ARGS) == 1
    failed = _event(_logs(capsys), "step_failed")
    assert failed["error_code"] == "unexpected_error" and failed["exit_code"] == 1
    assert failed["error_message"] == "Unexpected step failure." and failed["error_type"] == "RuntimeError"


def test_validate_logs_the_report_summary_it_was_given(gcs, monkeypatch, capsys):
    _patch_load_bundle(monkeypatch, _fake_bundle(bic=123.5, selected_lags=2, removed_predictors=["x", "y"]))
    assert validate.main(VALIDATE_ARGS) == 0
    summary = _event(_logs(capsys), "bundle_validated")
    assert summary["run_id"] == "r" * 64 and summary["report_sha256"] == "s" * 64
    assert (summary["snapshot_id"], summary["data_vintage"]) == ("snap-1", "2026-11-05")
    assert (summary["bic"], summary["selected_lags"]) == (123.5, 2)
    assert summary["retained_predictors"] == ["a"] and summary["removed_predictors"] == ["x", "y"]
    assert summary["claim_predictor_retained"] is True


# --- validate: informational comparison with the reviewed run ------------------


@pytest.mark.parametrize("override, flags", [
    ({"REVIEWED_LAGS": 4}, (True, True, False)),
    ({"REVIEWED_REMOVED": ["cpi", "retail_sales"]}, (True, False, True)),
    ({"REVIEWED_REMOVED": ["cpi", "retail_sales", "oil_price", "extra"]}, (True, False, True)),
    ({"REVIEWED_REMOVED": []}, (True, False, True)),
    ({"REVIEWED_BIC": 470.45021472689757 + 1e-9}, (False, True, True)),
    ({"REVIEWED_BIC": 1.0, "REVIEWED_LAGS": 1, "REVIEWED_REMOVED": ["oil_price"]}, (False, False, False)),
])
def test_validate_reviewed_comparison_flags_are_independent(gcs, monkeypatch, capsys, override, flags):
    _write_stage1_bundle(_run_dir(gcs) / "selection")
    for name, value in override.items():
        monkeypatch.setattr(validate, name, value)
    assert validate.main(VALIDATE_ARGS) == 0  # a difference never fails the step
    records = _logs(capsys)
    assert [r["message"] for r in records] == ["step_started", "bundle_validated", "step_completed"]
    comparison = _event(records, "bundle_validated")["reviewed_comparison"]
    assert comparison["informational_only"] is True
    assert comparison["reviewed_bic"] == validate.REVIEWED_BIC
    assert (comparison["bic_matches"], comparison["removed_predictors_match"],
            comparison["selected_lags_match"]) == flags


def test_validate_does_not_need_the_runner(gcs, monkeypatch, capsys):
    _write_stage1_bundle(_run_dir(gcs) / "selection")
    monkeypatch.setitem(sys.modules, "antagonist_ml.ere.runner", None)  # importing it would fail
    assert validate.main(VALIDATE_ARGS) == 0
    assert _event(_logs(capsys), "step_completed")["exit_code"] == 0


# --- select and snapshot: runner problems --------------------------------------


@pytest.mark.parametrize("exit_code", [1, 2, 3, 137])
def test_select_runner_failure_propagates_exit_code_and_error_code(gcs, runner, capsys, exit_code):
    runner.exit_code = exit_code
    runner.stderr = '{"status": "error", "code": "insufficient_history"}\n'
    assert select.main(SELECT_ARGS) == exit_code
    records = _logs(capsys)
    assert [r["message"] for r in records] == ["step_started", "runner_started", "runner_completed", "step_failed"]
    completed = _event(records, "runner_completed")
    assert completed["severity"] == "ERROR" and completed["exit_code"] == exit_code
    assert completed["runner_errors"] == [{"status": "error", "code": "insufficient_history"}]
    failed = _event(records, "step_failed")
    assert (failed["error_code"], failed["exit_code"]) == ("insufficient_history", exit_code)
    assert failed["error_message"] == f"The ERE runner exited with code {exit_code}."


@pytest.mark.parametrize("step, args, logged_before_failure", [
    (select, SELECT_ARGS, ["step_started"]),
    # snapshot reads the secret first; the key must stay out of the logs (checked by _logs).
    (snapshot, SNAPSHOT_ARGS, ["step_started", "fred_key_loaded"]),
])
def test_runner_not_importable_is_an_unexpected_step_failure(
        gcs, secret_manager, monkeypatch, capsys, step, args, logged_before_failure):
    monkeypatch.setitem(sys.modules, "antagonist_ml.ere.runner", None)
    monkeypatch.setenv("FRED_API_KEY", "unset")
    monkeypatch.delenv("FRED_API_KEY")  # leaves monkeypatch to restore the original state
    assert step.main(args) == 1
    records = _logs(capsys)
    assert [r["message"] for r in records] == [*logged_before_failure, "step_failed"]
    failed = records[-1]
    assert failed["error_code"] == "unexpected_error" and failed["exit_code"] == 1
    assert failed["error_type"] in ("ImportError", "ModuleNotFoundError")
    assert failed["error_message"] == "Unexpected step failure."


# --- shared argument handling --------------------------------------------------


@pytest.mark.parametrize("step, extra_args, extra_logged", [
    (select, [], {}),
    (validate, [], {}),
    (snapshot, ["--vintage", "v" * 500, "--fred-secret", SECRET], {"vintage": "v" * 64}),
])
def test_started_log_bounds_attacker_sized_arguments(
        gcs, runner, secret_manager, capsys, step, extra_args, extra_logged):
    long_root = "s3://" + "x" * 2000  # invalid on purpose; it must still be logged safely
    assert step.main(["--bundle-root", long_root, "--job-name", JOB, *extra_args]) == 1
    records = _logs(capsys)
    started = _event(records, "step_started")
    assert started["bundle_root"] == long_root[:512]
    assert {name: started[name] for name in extra_logged} == extra_logged
    assert _event(records, "step_failed")["error_code"] == "invalid_bundle_root"
    assert runner.calls == []


@pytest.mark.parametrize("bad_secret", [
    KEY + "/not-a-secret-name",
    "projects/my-proj/secrets/fred-api-key",
    SECRET + "\n",
])
def test_snapshot_logs_an_invalid_secret_name_as_a_placeholder(gcs, runner, monkeypatch, capsys, bad_secret):
    network = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: network.append(a))
    assert snapshot.main([*VALIDATE_ARGS, "--vintage", "2026-11-05", "--fred-secret", bad_secret]) == 1
    assert network == [] and runner.calls == []
    records = _logs(capsys)
    assert _event(records, "step_started")["fred_secret"] == "<invalid>"
    assert _event(records, "step_failed")["error_code"] == "invalid_secret_name"
    assert bad_secret.strip() not in json.dumps(records)


def _without(args, flag):
    index = args.index(flag)
    return args[:index] + args[index + 2:]


@pytest.mark.parametrize("step, args, missing", [
    (select, _without(SELECT_ARGS, "--bundle-root"), "--bundle-root"),
    (select, _without(SELECT_ARGS, "--job-name"), "--job-name"),
    (validate, _without(VALIDATE_ARGS, "--bundle-root"), "--bundle-root"),
    (validate, _without(VALIDATE_ARGS, "--job-name"), "--job-name"),
    (snapshot, _without(SNAPSHOT_ARGS, "--vintage"), "--vintage"),
    (snapshot, _without(SNAPSHOT_ARGS, "--fred-secret"), "--fred-secret"),
])
def test_required_arguments_are_enforced_by_argparse(step, args, missing, capsys):
    with pytest.raises(SystemExit) as raised:
        step.main(args)
    assert raised.value.code == 2
    out, err = capsys.readouterr()
    assert out == "" and missing in err
