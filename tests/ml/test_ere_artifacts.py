# ERE frozen report loads; tampering is rejected.
"""Report-serving bundles are verified without a scientific runtime."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from antagonist_ml.ere.artifacts import BundleError, load_bundle

ROOT = Path(__file__).resolve().parents[2]


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def write_bundle(directory, profile, report, manifest=None):
    directory.mkdir(exist_ok=True)
    payloads = {"profile.json": encoded(profile), "report.json": encoded(report)}
    if manifest is None:
        manifest = {
            "schema_version": "ere-run-1", "created_at": "2026-11-06T00:00:00+00:00",
            "profile_id": profile["profile_id"], "snapshot_id": "a" * 64,
            "snapshot_manifest_sha256": "b" * 64, "dependency_lock_sha256": "c" * 64,
            "python_version": "3.13.5",
            "dependencies": {"numpy": "2.5.4", "pandas": "3.1.1", "scipy": "1.18.1",
                             "statsmodels": "0.15.0", "httpx": "0.28.1"},
            "source_sha256": {name: "d" * 64 for name in ("runner.py", "features.py", "selection.py", "history.py")},
        }
    manifest["files"] = {name: {"sha256": sha(raw), "bytes": len(raw)} for name, raw in payloads.items()}
    manifest.pop("run_id", None)
    manifest["run_id"] = sha(encoded({k: v for k, v in manifest.items() if k != "created_at"}))
    for name, raw in payloads.items():
        (directory / name).write_bytes(raw)
    (directory / "manifest.json").write_bytes(encoded(manifest))
    return manifest


@pytest.fixture
def synthetic_bundle(tmp_path):
    profile = yaml.safe_load((ROOT / "configs/ere_pilot.yaml").read_text())
    names = list(profile["series"])
    removed = names[1:]
    report = {
        "schema_version": "ere-selection-1.0", "method_version": "monthly-adf-bic-1",
        "status": "completed", "operation": "predictor_selection", "evaluation_mode": "in_sample",
        "causal_status": "not_established", "direction_status": "not_assessed",
        "uncertainty_status": "not_evaluated", "target": "unemployment", "claim_predictor": "cpi",
        "claim_predictor_retained": False, "variables": names, "retained_predictors": [],
        "removed_predictors": removed, "selected_lags": 1,
        "adf": [{"variable": name, "p_level": 0.8 if name == "cpi" else 0.01,
                 "percentage_change": name == "cpi", "p_final": 0.01, "flagged": False,
                 "transformation": "monthly_percentage_change" if name == "cpi" else "level"}
                for name in names],
        "lag_scores": [{"lags": lag, "bic": float(100 + 10 * (lag - 1)), "nobs": 302}
                       for lag in range(1, 7)],
        "selection_history": [{"removed": name, "bic": float(100 - 10 * i), "nobs": 302}
                              for i, name in enumerate(["start", *removed])],
        "sample": {"raw_start": "2000-01-01", "raw_end": "2025-09-01", "raw_count": 309,
                   "transformed_start": "2000-02-01", "transformation_warmup_rows": 1,
                   "lag_warmup_rows": 6, "start": "2000-08-01", "end": "2025-09-01", "nobs": 302},
        "coefficients": {"const": 0.1, "unemployment_lag1": 0.8},
        "feature_order": ["const", "unemployment_lag1"], "bic": 40.0, "residual_df": 300,
        "diagnostics": {"residual_variance": 0.2, "condition_number": 10.0, "adf_alpha": 0.05,
                        "adf_regression": "c", "adf_autolag": "AIC", "max_lags": 6,
                        "lag_tie_rule": "lowest_lag", "removal_tie_rule": "declared_variable_order",
                        "min_observations": 60, "min_residual_df": 10},
        "profile_id": profile["profile_id"], "snapshot_id": "a" * 64,
        "data_vintage": "2026-11-05", "limitations": ["Synthetic test-only in-sample report; no causal conclusion."],
    }
    directory = tmp_path / "bundle"
    manifest = write_bundle(directory, profile, report)
    return directory, profile, report, manifest


def test_valid_bundle_loads_without_training_and_preserves_identities(synthetic_bundle):
    directory, _, report, manifest = synthetic_bundle
    result = load_bundle(directory)
    assert result.report == report
    assert result.manifest["run_id"] == manifest["run_id"]
    assert result.report_sha256 == sha((directory / "report.json").read_bytes())
    assert result.report["causal_status"] == "not_established"


def test_loader_has_no_scientific_import_requirement(synthetic_bundle):
    directory = synthetic_bundle[0]
    script = """
import builtins,sys
sys.path.insert(0,sys.argv[1])
original=builtins.__import__
def guarded(name,*args,**kwargs):
    assert name.split('.')[0] not in {'numpy','pandas','scipy','statsmodels'}, name
    return original(name,*args,**kwargs)
builtins.__import__=guarded
from antagonist_ml.ere.artifacts import load_bundle
assert load_bundle(sys.argv[2]).report['evaluation_mode']=='in_sample'
"""
    result = subprocess.run([sys.executable, "-I", "-c", script, str(ROOT / "ml/src"), str(directory)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("member", ["manifest.json", "profile.json", "report.json"])
def test_missing_bundle_member_is_sanitized(synthetic_bundle, member):
    directory = synthetic_bundle[0]
    (directory / member).unlink()
    with pytest.raises(BundleError) as error:
        load_bundle(directory)
    assert error.value.code == "invalid_artifact"
    assert str(directory) not in str(error.value)


def test_raw_report_tampering_and_changed_manifest_identity_are_rejected(synthetic_bundle):
    directory, _, report, manifest = synthetic_bundle
    original = (directory / "report.json").read_bytes()
    report["bic"] = 999.0
    (directory / "report.json").write_bytes(encoded(report))
    with pytest.raises(BundleError):
        load_bundle(directory)
    (directory / "report.json").write_bytes(original)
    manifest["snapshot_id"] = "f" * 64
    (directory / "manifest.json").write_bytes(encoded(manifest))
    with pytest.raises(BundleError, match="identity"):
        load_bundle(directory)


@pytest.mark.parametrize("mutation", ["snapshot", "transforms", "lags", "sample", "retained", "causal", "feature_order", "bic_order"])
def test_rehashed_but_inconsistent_reports_are_rejected(synthetic_bundle, mutation):
    directory, profile, report, _ = synthetic_bundle
    if mutation == "snapshot":
        report["snapshot_id"] = "f" * 64
    elif mutation == "transforms":
        report["adf"][1].update(percentage_change=False, p_level=0.01, transformation="level")
    elif mutation == "lags":
        report["selected_lags"] = 2
    elif mutation == "sample":
        report["sample"]["nobs"] = 301
    elif mutation == "retained":
        report["claim_predictor_retained"] = True
    elif mutation == "causal":
        report["causal_status"] = "established"
    elif mutation == "feature_order":
        report["feature_order"] = ["unemployment_lag1", "const"]
    else:
        report["selection_history"][1]["bic"] = 101.0
    write_bundle(directory, profile, report)
    with pytest.raises(BundleError):
        load_bundle(directory)


def test_nonfinite_json_and_duplicate_keys_are_rejected(synthetic_bundle):
    directory, _, report, manifest = synthetic_bundle
    raw = (directory / "report.json").read_bytes().replace(b'"bic": 40.0', b'"bic": NaN')
    (directory / "report.json").write_bytes(raw)
    with pytest.raises(BundleError):
        load_bundle(directory)
    raw = encoded(manifest).replace(b'"schema_version": "ere-run-1",', b'"schema_version": "ere-run-1", "schema_version": "ere-run-1",')
    (directory / "manifest.json").write_bytes(raw)
    with pytest.raises(BundleError, match="Duplicate"):
        load_bundle(directory)


def test_paths_and_oversize_members_are_rejected(synthetic_bundle):
    directory, profile, report, manifest = synthetic_bundle
    manifest["files"]["../escape.json"] = {"sha256": "a" * 64, "bytes": 1}
    manifest.pop("run_id")
    manifest["run_id"] = sha(encoded({k: v for k, v in manifest.items() if k != "created_at"}))
    (directory / "manifest.json").write_bytes(encoded(manifest))
    with pytest.raises(BundleError, match="members"):
        load_bundle(directory)
    write_bundle(directory, profile, report)
    (directory / "report.json").write_bytes(b" " * 1_048_577)
    with pytest.raises(BundleError, match="size bound"):
        load_bundle(directory)
