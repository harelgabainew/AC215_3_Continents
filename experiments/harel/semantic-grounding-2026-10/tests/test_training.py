"""Guard the training boundary without downloading models or accessing services."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from train_reranker import Corpus, prepare_rows  # noqa: E402


@pytest.fixture(scope="module")
def corpus():
    return Corpus()


def test_frozen_dataset_and_smoke_are_disjoint(corpus):
    train, evaluate, excluded = prepare_rows(HERE / "data/development.jsonl", corpus)
    data = HERE / "data/development.jsonl"
    manifest = json.loads(data.with_name("manifest.json").read_text(encoding="utf-8"))
    raw = [json.loads(line) for line in data.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    source = [row for row in raw if row["split"] == "train"]
    assert len(source) == manifest["counts"]["train"]
    expected = {r["id"] for r in source if r["status"] == "answerable" and len(r["relevant_series_ids"]) == 1}
    assert {row["id"] for row in train} == expected
    if manifest["development_sha256"] == "047cda8240d82e834ae6fb8ad12dd52391eec3dfe24ff7d28a4a9f2bfbb3e7b7":
        assert len(train) == 1430
    assert not ({r["text"].casefold() for r in train} & {r["text"].casefold() for r in evaluate})
    assert all(r["split"] == "train" for r in train)
    assert all(r["split"] != "train" for r in evaluate)
    assert not {r["relevant_series_ids"][0] for r in train} & excluded
    small_train, small_evaluate, small_excluded = prepare_rows(HERE / "data/development.jsonl", corpus, smoke=True)
    assert small_train == train[:4] and small_evaluate == evaluate[:4]
    assert small_excluded == excluded


@pytest.mark.parametrize("issue", ["duplicate", "unknown_series", "heldout_positive", "missing_evaluation", "changed_bytes"])
def test_invalid_training_inputs_are_rejected(tmp_path, corpus, issue):
    rows = [
        {"id": "train", "text": "Training query", "split": "train", "relevant_series_ids": ["UNRATE"]},
        {"id": "test", "text": "Evaluation query", "split": "test", "relevant_series_ids": ["UNRATE"]},
    ]
    if issue == "duplicate":
        rows[1]["text"] = "  TRAINING query  "
    elif issue == "unknown_series":
        rows[0]["relevant_series_ids"] = ["NOT_A_SERIES"]
    elif issue == "heldout_positive":
        rows[1]["tags"] = ["unseen_family"]
    elif issue == "missing_evaluation":
        rows = rows[:1]
    elif issue == "changed_bytes":
        (tmp_path / "manifest.json").write_text(json.dumps({"development_sha256": "different"}))
    path = tmp_path / "development.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows))
    with pytest.raises(ValueError):
        prepare_rows(path, corpus)


def test_existing_run_is_preserved_before_model_loading(tmp_path):
    (tmp_path / "keep.txt").write_text("original")
    result = subprocess.run([sys.executable, str(HERE / "train_reranker.py"), "--output", str(tmp_path)], capture_output=True, text=True)
    assert result.returncode == 2
    assert "immutable" in result.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["keep.txt"]
    assert (tmp_path / "keep.txt").read_text() == "original"
