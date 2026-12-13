"""Guard the training boundary without downloading models or accessing services.

The first three tests are experiments/harel/semantic-grounding-2026-10/tests/test_training.py
run against this copy; the rest cover the new arguments.
"""

import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from train_reranker import SOURCE, Corpus, prepare_rows  # noqa: E402

DATA = SOURCE / "data/development.jsonl"


@pytest.fixture(scope="module")
def corpus():
    return Corpus()


def run_script(*args):
    return subprocess.run([sys.executable, str(HERE / "train_reranker.py"), *args], capture_output=True, text=True)


def test_frozen_dataset_and_smoke_are_disjoint(corpus):
    train, evaluate, excluded = prepare_rows(DATA, corpus)
    data = DATA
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
    small_train, small_evaluate, small_excluded = prepare_rows(DATA, corpus, smoke=True)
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
    result = run_script("--output", str(tmp_path))
    assert result.returncode == 2
    assert "immutable" in result.stderr
    assert [p.name for p in tmp_path.iterdir()] == ["keep.txt"]
    assert (tmp_path / "keep.txt").read_text() == "original"


def test_data_defaults_to_harels_frozen_file():
    assert DATA.is_file()
    assert SOURCE.name == "semantic-grounding-2026-10"


@pytest.mark.parametrize("args", [["--epochs", "0"], ["--epochs", "three"], ["--device", "tpu"]])
def test_invalid_arguments_are_rejected_before_writes(tmp_path, args):
    output = tmp_path / "run"
    result = run_script("--output", str(output), *args)
    assert result.returncode == 2
    assert not output.exists()


def test_missing_cuda_is_refused_before_writes(tmp_path):
    import torch

    if torch.cuda.is_available():
        pytest.skip("CUDA is available in this environment")
    output = tmp_path / "run"
    result = run_script("--output", str(output), "--device", "cuda")
    assert result.returncode == 2
    assert "CUDA is not available" in result.stderr
    assert not output.exists()
