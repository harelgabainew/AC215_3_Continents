"""Exercise the real frozen inputs and the Vertex pre-training decision offline."""

from copy import deepcopy
import json
import math

import pytest

from reranker_pipeline_steps import check_data, common
from train_reranker import SOURCE, Corpus, prepare_rows, read_rows, validate_loss


@pytest.fixture(scope="module")
def data():
    path = SOURCE / "data/development.jsonl"
    train, evaluate, _ = prepare_rows(path, Corpus())
    return read_rows([path]), train, evaluate


def test_current_mix(data):
    report = check_data.inspect_rows(*data)
    assert (report["total"], report["training"], report["evaluation"]) == tuple(map(len, data))
    assert report["duplicate_texts"] == 0


@pytest.mark.parametrize("problem", ["duplicate", "noise", "family", "series", "empty", "new_family"])
def test_bad_inputs_stop_training(data, problem):
    rows, train, evaluate = deepcopy(data)
    if problem == "duplicate":
        train[0]["text"] = "   " + train[1]["text"].upper()
    elif problem == "noise":
        rows.extend([{}] * len(rows))
    elif problem == "family":
        for r in train:
            if r["family"] == "trade":
                r["family"] = "prices"
    elif problem == "series":
        for r in train[:len(train) // 10]:
            r["relevant_series_ids"] = ["UNRATE"]
    elif problem == "empty":
        evaluate.clear()
    else:
        train[0]["family"] = "unreviewed"
    with pytest.raises(common.StepError):
        check_data.inspect_rows(rows, train, evaluate)


def test_novelty_accumulates_and_small_corrections_always_train():
    rows = {str(i): "old" for i in range(100)}
    old = {"training_rows": rows, "recipe": "abc", "evaluation": "xyz", "data_sha256": "frozen"}
    assert check_data.decide(None, old) == "train"
    assert check_data.decide(old, old) == "unchanged"
    for key in ("recipe", "evaluation"):
        assert check_data.decide(old, {**old, key: "changed"}) == "train"
    for new, expected in [(101, "defer_additions"), (104, "defer_additions"), (105, "train"), (99, "train")]:
        current = {str(i): "old" for i in range(new)}
        assert check_data.decide(old, {**old, "training_rows": current}) == expected
    assert check_data.decide(old, {**old, "training_rows": {**rows, "1": "correction"}}) == "train"


def test_real_preflight_and_confirmed_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "FUSE_ROOT", str(tmp_path))
    releases = tmp_path / "releases"
    decision = tmp_path / "result"

    def run(job, kind="full"):
        return check_data.main(["--runs-root", "gs://bucket/runs", "--job-name", job,
                                "--releases-root", "gs://releases", "--run-kind", kind,
                                "--min-mrr-gain", "0.02", "--decision-path", str(decision)])

    assert run("initial") == 0 and decision.read_text() == "train"
    record = json.loads((tmp_path / "bucket/runs/initial/check-data/inputs.json").read_text())
    assert record["production"] is None
    release = {"pipeline_job": "previous", "prefix": "cross-encoder-" + "a" * 16,
               "model_version": "cross-encoder-" + "a" * 16, "manifest_sha256": "e" * 64}
    (releases / "published").mkdir(parents=True)
    (releases / "current.json").write_text(json.dumps(release))
    receipt = releases / "published/previous.json"
    receipt.write_text(json.dumps({**release, "status": "pending"}))
    assert run("pending") == 1
    receipt.write_text(json.dumps({**release, "status": "confirmed"}))
    assert run("legacy") == 0 and decision.read_text() == "train"
    (releases / "validated").mkdir()
    (releases / "validated" / ("e" * 64 + ".json")).write_text(json.dumps(record["inputs"]))
    assert run("repeat") == 0 and decision.read_text() == "unchanged"
    assert run("smoke", "smoke") == 0 and decision.read_text() == "train"


def loss_history(losses):
    return {"metrics": {"train_loss": 0.2}, "history": [{"loss": item} for item in losses]}


@pytest.mark.parametrize("losses", [[], [0.4], [0.4, 0.4], [0.2, 0.4], [0.5, math.nan, 0.2],
                                    [math.inf, 0.1], [0.5, -0.1], [None, 0.3]])
def test_full_run_rejects_bad_loss(losses):
    with pytest.raises(ValueError):
        validate_loss(loss_history(losses), smoke=False)


def test_loss_allows_local_fluctuation_and_short_smoke():
    validate_loss(loss_history([0.6, 0.8, 0.3]), smoke=False)
    validate_loss(loss_history([]), smoke=True)
    bad = loss_history([0.5, 0.2])
    bad["metrics"]["train_loss"] = math.nan
    with pytest.raises(ValueError):
        validate_loss(bad, smoke=True)
