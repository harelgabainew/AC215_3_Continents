# ERE pipeline runs record their provenance and never overwrite.
"""Run provenance and wrong-snapshot rejection, without provider requests."""

import json
from pathlib import Path

import numpy as np
import pytest

from antagonist_ml.ere import runner
from antagonist_ml.ere.errors import EREDataError

PROFILE = Path(__file__).resolve().parents[2] / "configs/ere_pilot.yaml"


def test_profile_rejects_silent_metric_changes(tmp_path):
    changed = tmp_path / "changed.yaml"
    changed.write_text(PROFILE.read_text().replace("in_sample", "held_out"))
    with pytest.raises(EREDataError, match="reviewed monthly pilot"):
        runner.read_profile(changed)


def test_profile_reordering_cannot_change_selection_tie_order(tmp_path):
    profile = runner.read_profile(PROFILE)
    expected_order = list(profile["series"])
    profile["series"] = dict(reversed(list(profile["series"].items())))
    changed = tmp_path / "reordered.yaml"
    changed.write_text(runner.yaml.safe_dump(profile))
    assert list(runner.read_profile(changed)["series"]) == expected_order


def test_wrong_snapshot_cannot_be_used_as_the_pilot():
    profile = runner.read_profile(PROFILE)
    manifest = {"start": profile["start"], "end": profile["end"], "series": {
        name: {"series_id": sid} for name, sid in profile["series"].items()
    }}
    manifest["series"]["cpi"]["series_id"] = "CPIAUCNS"
    with pytest.raises(EREDataError, match="do not match"):
        runner.snapshot_frame(manifest, {}, profile)


def test_replay_bundle_binds_inputs_and_never_overwrites(tmp_path, monkeypatch):
    profile = runner.read_profile(PROFILE)
    dates = runner.pd.date_range(profile["start"], profile["end"], freq="MS")
    rng = np.random.default_rng(107)
    observations = {
        name: [{"date": day.date().isoformat(), "value": str(value)}
               for day, value in zip(dates, 100 + rng.normal(size=len(dates)))]
        for name in profile["series"]
    }
    manifest = {"start": profile["start"], "end": profile["end"], "snapshot_id": "synthetic-id",
                "vintage": "2026-11-06", "series": {
                    name: {"series_id": sid} for name, sid in profile["series"].items()
                }}
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    (snapshot / "manifest.json").write_text(json.dumps(manifest))
    # Hash validation of provider bytes has its own real MockTransport tests.
    # This fixture isolates deterministic offline reporting and bundle identity.
    monkeypatch.setattr(runner, "load_snapshot", lambda _: (manifest, observations))
    first, report = runner.run_selection(snapshot, tmp_path / "run1", PROFILE)
    second, repeated = runner.run_selection(snapshot, tmp_path / "run2", PROFILE)
    assert first["run_id"] == second["run_id"]
    assert report == repeated
    assert report["snapshot_id"] == "synthetic-id"
    assert report["evaluation_mode"] == "in_sample"
    assert report["causal_status"] == "not_established"
    assert first["source_sha256"]["selection.py"]
    assert first["dependencies"]["statsmodels"] == "0.15.0"
    for name, entry in first["files"].items():
        raw = (tmp_path / "run1" / name).read_bytes()
        assert runner._sha(raw) == entry["sha256"]
        assert len(raw) == entry["bytes"]
    with pytest.raises(EREDataError, match="immutable"):
        runner.run_selection(snapshot, tmp_path / "run1", PROFILE)


def test_snapshot_frame_does_not_drop_an_interior_month():
    profile = runner.read_profile(PROFILE)
    manifest = {"start": profile["start"], "end": profile["end"], "series": {
        name: {"series_id": sid} for name, sid in profile["series"].items()
    }}
    dates = runner.pd.date_range(profile["start"], profile["end"], freq="MS").delete(30)
    observations = {name: [{"date": day.date().isoformat(), "value": "1"} for day in dates]
                    for name in profile["series"]}
    with pytest.raises(EREDataError, match="every required month"):
        runner.snapshot_frame(manifest, observations, profile)
