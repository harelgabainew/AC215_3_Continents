"""Load an immutable diagnostic bundle without scientific or training imports.

Hashes establish byte identity, not scientific validity or approval. The first
service accepts only the reviewed monthly CPI-growth -> unemployment profile.
"""

from dataclasses import dataclass
from datetime import date, datetime
import hashlib
import json
import math
from pathlib import Path
import re


PROFILE_ID = "martin-monthly-cpi-unrate-diagnostic-v1"
MAX_FILE_BYTES = 1_048_576
SHA256 = re.compile(r"[a-f0-9]{64}")
SERIES = {
    "unemployment": "UNRATE", "cpi": "CPIAUCSL",
    "industrial_production": "INDPRO", "policy_rate": "FEDFUNDS",
    "retail_sales": "RSAFS", "business_loans": "BUSLOANS", "oil_price": "MCOILWTICO",
}


class BundleError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


@dataclass(frozen=True)
class ReportBundle:
    manifest: dict
    profile: dict
    report: dict
    report_sha256: str


def _require(condition, message="The diagnostic bundle is internally inconsistent."):
    if not condition:
        raise BundleError("invalid_artifact", message)


def _json(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _all_finite(value):
    if isinstance(value, float):
        _require(math.isfinite(value), "The diagnostic contains a non-finite number.")
    elif isinstance(value, dict):
        for child in value.values():
            _all_finite(child)
    elif isinstance(value, list):
        for child in value:
            _all_finite(child)


def _read(path):
    _require(not path.is_symlink() and path.is_file(), "The artifact requires regular local files.")
    _require(0 < path.stat().st_size <= MAX_FILE_BYTES, "The artifact file exceeds its size bound.")
    raw = path.read_bytes()
    _require(len(raw) <= MAX_FILE_BYTES, "The artifact file exceeds its size bound.")

    def unique(pairs):
        values = {}
        for key, value in pairs:
            _require(key not in values, "Duplicate JSON fields are not accepted.")
            values[key] = value
        return values

    value = json.loads(raw, object_pairs_hook=unique)
    _require(isinstance(value, dict), "Each artifact document must be an object.")
    _all_finite(value)
    return raw, value


def _day(value, *, month_start=False):
    _require(isinstance(value, str))
    day = date.fromisoformat(value)
    _require(day.isoformat() == value and (not month_start or day.day == 1))
    return day


def _month_number(value):
    day = _day(value, month_start=True)
    return 12 * day.year + day.month - 1


def _profile(profile):
    expected = {
        "schema_version": "ere-pilot-1", "profile_id": PROFILE_ID,
        "status": "experimental_not_released", "operation": "predictor_selection",
        "evaluation_mode": "in_sample", "causal_status": "not_established",
        "method": "adf_backward_block_bic_v1", "target": "unemployment",
        "claim_predictor": "cpi", "frequency": "MS", "start": "2000-01-01",
        "end": "2025-09-30", "series": SERIES,
        "selection": {"max_lags": 6, "adf_alpha": 0.05,
                      "min_observations": 60, "min_residual_df": 10},
    }
    _require(profile == expected, "The artifact profile is not supported by this service.")
    _require(list(profile["series"]) == list(SERIES), "The artifact feature order differs from its profile.")


def _report(report, manifest, profile):
    fixed = {
        "schema_version": "ere-selection-1.0", "method_version": "monthly-adf-bic-1",
        "status": "completed", "operation": "predictor_selection",
        "evaluation_mode": "in_sample", "causal_status": "not_established",
        "direction_status": "not_assessed", "uncertainty_status": "not_evaluated",
        "target": "unemployment", "claim_predictor": "cpi", "profile_id": PROFILE_ID,
        "snapshot_id": manifest["snapshot_id"],
    }
    _require(all(report.get(key) == value for key, value in fixed.items()))
    _require(report["variables"] == list(SERIES))
    target, predictor = profile["target"], profile["claim_predictor"]
    predictors = [name for name in SERIES if name != target]
    retained, removed = report["retained_predictors"], report["removed_predictors"]
    _require(isinstance(retained, list) and isinstance(removed, list))
    _require(len(set(retained)) == len(retained) and len(set(removed)) == len(removed))
    _require(set(retained).isdisjoint(removed) and set(retained + removed) == set(predictors))
    _require(retained == [name for name in predictors if name in retained])
    _require(removed == [name for name in predictors if name in removed])
    _require(type(report["claim_predictor_retained"]) is bool)
    _require(report["claim_predictor_retained"] == (predictor in retained))
    lag = report["selected_lags"]
    _require(type(lag) is int and 1 <= lag <= profile["selection"]["max_lags"])

    adf = report["adf"]
    _require(isinstance(adf, list) and [item["variable"] for item in adf] == list(SERIES))
    for item in adf:
        _require(_number(item["p_level"]) and 0 <= item["p_level"] <= 1)
        _require(_number(item["p_final"]) and 0 <= item["p_final"] < 0.05)
        _require(item["flagged"] is False and type(item["percentage_change"]) is bool)
        _require(item["percentage_change"] == (item["p_level"] >= 0.05))
        _require(item["transformation"] == (
            "monthly_percentage_change" if item["percentage_change"] else "level"))
        if not item["percentage_change"]:
            _require(item["p_level"] == item["p_final"])
    transforms = {item["variable"]: item["transformation"] for item in adf}
    _require(transforms[target] == "level" and transforms[predictor] == "monthly_percentage_change",
             "The fitted transforms do not match the served metric definitions.")

    sample = report["sample"]
    for key in ("raw_count", "transformation_warmup_rows", "lag_warmup_rows", "nobs"):
        _require(type(sample[key]) is int and sample[key] >= 0)
    raw_start, raw_end = _month_number(sample["raw_start"]), _month_number(sample["raw_end"])
    _require(sample["raw_start"] == profile["start"] and sample["raw_end"] == "2025-09-01")
    warmup = int(any(item["percentage_change"] for item in adf))
    _require(sample["raw_count"] == raw_end - raw_start + 1)
    _require(sample["transformation_warmup_rows"] == warmup and sample["lag_warmup_rows"] == 6)
    _require(_month_number(sample["transformed_start"]) == raw_start + warmup)
    _require(_month_number(sample["start"]) == raw_start + warmup + 6)
    _require(sample["end"] == sample["raw_end"])
    _require(sample["nobs"] == sample["raw_count"] - warmup - 6)
    _require(_day(report["data_vintage"]) >= _day(profile["end"]))

    scores = report["lag_scores"]
    _require(isinstance(scores, list) and [row["lags"] for row in scores] == list(range(1, 7)))
    _require(all(_number(row["bic"]) and row["nobs"] == sample["nobs"] for row in scores))
    _require(min(scores, key=lambda row: (row["bic"], row["lags"]))["lags"] == lag)
    history = report["selection_history"]
    _require(isinstance(history, list) and len(history) == len(removed) + 1)
    _require(history[0]["removed"] == "start" and history[0]["bic"] == scores[lag - 1]["bic"])
    _require({row["removed"] for row in history[1:]} == set(removed))
    _require(all(_number(row["bic"]) and row["nobs"] == sample["nobs"] for row in history))
    _require(all(after["bic"] < before["bic"] for before, after in zip(history, history[1:])))
    _require(_number(report["bic"]) and report["bic"] == history[-1]["bic"])
    expected_features = ["const"] + [
        f"{name}_lag{index}" for name in [target, *retained] for index in range(1, lag + 1)
    ]
    _require(report["feature_order"] == expected_features)
    _require(list(report["coefficients"]) == expected_features)
    _require(all(_number(value) for value in report["coefficients"].values()))
    _require(type(report["residual_df"]) is int and report["residual_df"] == sample["nobs"] - len(expected_features))
    _require(report["residual_df"] >= 10)
    diagnostics = report["diagnostics"]
    expected_diagnostics = {"adf_alpha": 0.05, "adf_regression": "c", "adf_autolag": "AIC",
                            "max_lags": 6, "lag_tie_rule": "lowest_lag",
                            "removal_tie_rule": "declared_variable_order",
                            "min_observations": 60, "min_residual_df": 10}
    _require(all(diagnostics.get(k) == v for k, v in expected_diagnostics.items()))
    _require(_number(diagnostics["residual_variance"]) and diagnostics["residual_variance"] >= 0)
    _require(_number(diagnostics["condition_number"]) and diagnostics["condition_number"] >= 1)
    _require(isinstance(report["limitations"], list) and bool(report["limitations"]))
    _require(all(isinstance(value, str) and 1 <= len(value) <= 1000 for value in report["limitations"]))


def load_bundle(directory) -> ReportBundle:
    """Read/hash/validate local JSON files once; never execute or refit a model."""
    try:
        root = Path(directory)
        _require(not root.is_symlink() and root.is_dir(), "The artifact directory is unavailable.")
        _, manifest = _read(root / "manifest.json")
        _require(manifest["schema_version"] == "ere-run-1" and manifest["profile_id"] == PROFILE_ID)
        for field in ("run_id", "snapshot_id", "snapshot_manifest_sha256", "dependency_lock_sha256"):
            _require(isinstance(manifest[field], str) and SHA256.fullmatch(manifest[field]) is not None)
        unsigned = {key: value for key, value in manifest.items() if key not in ("created_at", "run_id")}
        _require(_sha(_json(unsigned)) == manifest["run_id"], "The run manifest identity does not match its contents.")
        created = datetime.fromisoformat(manifest["created_at"])
        _require(created.tzinfo is not None)
        _require(isinstance(manifest["python_version"], str) and re.fullmatch(r"3\.13\.\d+", manifest["python_version"]))
        dependencies = manifest["dependencies"]
        _require(isinstance(dependencies, dict) and set(dependencies) == {"numpy", "pandas", "scipy", "statsmodels", "httpx"})
        _require(all(isinstance(value, str) and re.fullmatch(r"\d+(?:\.\d+){1,3}", value) for value in dependencies.values()))
        sources = manifest["source_sha256"]
        _require(isinstance(sources, dict) and {"runner.py", "selection.py", "features.py", "history.py"} <= set(sources))
        _require(all(re.fullmatch(r"[a-z_]+\.py", name) and isinstance(digest, str) and SHA256.fullmatch(digest)
                     for name, digest in sources.items()))
        _require(set(manifest["files"]) == {"profile.json", "report.json"}, "Unexpected artifact members.")
        values = {}
        for name, entry in manifest["files"].items():
            raw, values[name] = _read(root / name)
            _require(type(entry["bytes"]) is int and entry["bytes"] == len(raw))
            _require(_sha(raw) == entry["sha256"], "An artifact member does not match its recorded bytes.")
        profile, report = values["profile.json"], values["report.json"]
        _profile(profile)
        _report(report, manifest, profile)
        return ReportBundle(manifest, profile, report, manifest["files"]["report.json"]["sha256"])
    except BundleError:
        raise
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError, RecursionError):
        raise BundleError("invalid_artifact", "The diagnostic bundle is missing, malformed or inconsistent.") from None
