"""Explicit offline pilot commands; never called by the analysis API."""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

import pandas as pd
import yaml

from .errors import EREDataError
from .history import SnapshotError, load_snapshot, prepare_snapshot
from .selection import select_predictors


def _json(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_profile(path):
    """Only the reviewed notebook reproduction profile is executable in stage 1."""
    profile = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    from .history import MARTIN_SERIES

    expected = {
        "schema_version": "ere-pilot-1",
        "profile_id": "martin-monthly-cpi-unrate-diagnostic-v1",
        "status": "experimental_not_released",
        "operation": "predictor_selection",
        "evaluation_mode": "in_sample",
        "causal_status": "not_established",
        "method": "adf_backward_block_bic_v1",
        "target": "unemployment",
        "claim_predictor": "cpi",
        "frequency": "MS",
        "start": "2000-01-01",
        "end": "2025-09-30",
        "series": MARTIN_SERIES,
        "selection": {
            "max_lags": 6,
            "adf_alpha": 0.05,
            "min_observations": 60,
            "min_residual_df": 10,
        },
    }
    if profile != expected:
        raise EREDataError("unsupported_profile", "This command only reproduces the reviewed monthly pilot profile.")
    # Tie resolution follows feature order: YAML key reordering must not alter it.
    return expected


def snapshot_frame(manifest, observations, profile):
    actual_series = {name: entry["series_id"] for name, entry in manifest["series"].items()}
    if (
        actual_series != profile["series"]
        or manifest["start"] != profile["start"]
        or manifest["end"] != profile["end"]
    ):
        raise EREDataError("snapshot_mismatch", "Snapshot series or dates do not match the pilot profile.")
    frame = pd.DataFrame(index=pd.date_range(profile["start"], profile["end"], freq="MS"))
    for name in profile["series"]:
        rows = observations[name]
        dates = pd.DatetimeIndex([row["date"] for row in rows])
        if not dates.equals(frame.index):
            raise EREDataError("missing_month", "Snapshot must contain every required month in order.")
        frame[name] = pd.to_numeric(pd.Series([row["value"] for row in rows], index=dates), errors="raise")
    return frame


def run_selection(snapshot, output, profile_path):
    """Write a new immutable report bundle from a hash-verified local snapshot."""
    output = Path(output)
    if output.exists():
        raise EREDataError("output_exists", "Choose a new report directory; completed runs are immutable.")
    profile = read_profile(profile_path)
    snapshot_manifest_bytes = Path(snapshot, "manifest.json").read_bytes()
    manifest, observations = load_snapshot(snapshot)
    if Path(snapshot, "manifest.json").read_bytes() != snapshot_manifest_bytes:
        raise EREDataError("snapshot_changed", "Snapshot metadata changed during verification.")
    frame = snapshot_frame(manifest, observations, profile)
    report = select_predictors(
        frame,
        target=profile["target"],
        claim_predictor=profile["claim_predictor"],
        **profile["selection"],
    )
    report["profile_id"] = profile["profile_id"]
    report["snapshot_id"] = manifest["snapshot_id"]
    report["data_vintage"] = manifest["vintage"]
    report["limitations"] = [
        "In-sample predictor selection; no held-out forecast performance or calibrated intervals.",
        "Causation and the claimed effect direction are not established.",
        "CPI's selected transformation is explicit below; this is not the app's year-over-year inflation profile.",
        "Revised-data retrospective analysis; lags do not reconstruct historical release availability.",
        "Experimental seven-series profile, not a released application capability.",
    ]
    files = {"profile.json": _json(profile), "report.json": _json(report)}
    run = {
        "schema_version": "ere-run-1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "profile_id": profile["profile_id"],
        "snapshot_id": manifest["snapshot_id"],
        "snapshot_manifest_sha256": _sha(snapshot_manifest_bytes),
        "dependency_lock_sha256": _sha(Path(__file__).resolve().parents[3].joinpath("uv.lock").read_bytes()),
        "python_version": sys.version.split()[0],
        "dependencies": {name: version(name) for name in ("numpy", "pandas", "scipy", "statsmodels", "httpx")},
        "source_sha256": {p.name: _sha(p.read_bytes()) for p in sorted(Path(__file__).parent.glob("*.py"))},
        "files": {name: {"sha256": _sha(raw), "bytes": len(raw)} for name, raw in files.items()},
    }
    # Content identity excludes the wall clock; identical inputs and software can
    # be compared across independent offline replays without rewriting a run.
    run["run_id"] = _sha(_json({k: v for k, v in run.items() if k != "created_at"}))
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        (output / name).write_bytes(raw)
    (output / "manifest.json").write_bytes(_json(run))
    return run, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("snapshot", "select"):
        child = sub.add_parser(command)
        child.add_argument("--config", default="configs/ere_pilot.yaml")
        child.add_argument("--output", required=True)
        if command == "snapshot":
            child.add_argument("--vintage", help="Explicit FRED realtime date; default is current UTC date")
        else:
            child.add_argument("--snapshot", required=True)
    args = parser.parse_args(argv)
    try:
        profile = read_profile(args.config)
        if args.command == "snapshot":
            manifest = prepare_snapshot(
                args.output, api_key=os.environ.get("FRED_API_KEY", ""),
                series=profile["series"], start=profile["start"], end=profile["end"],
                vintage=args.vintage,
            )
            print(json.dumps({"snapshot_id": manifest["snapshot_id"], "series": len(manifest["series"])}))
        else:
            run, report = run_selection(args.snapshot, args.output, args.config)
            print(json.dumps({"run_id": run["run_id"], "selected_lags": report["selected_lags"],
                              "retained_predictors": report["retained_predictors"],
                              "evaluation_mode": report["evaluation_mode"]}))
    except (SnapshotError, EREDataError) as exc:
        print(json.dumps({"status": "error", "code": exc.code, "message": str(exc)}), file=sys.stderr)
        return 2
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError):
        print(json.dumps({"status": "error", "code": "invalid_local_input", "message": "Check the profile, snapshot and output directory."}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
