# Integration: real reranker weights on CPU; skipped without the model files.
"""Opt-in actual CPU checkpoint tests; no network/model download or live Chroma."""

import json
import os
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
import pytest

from services.rag_api.chroma_store import REVISION
from services.rag_api.ranking_policy import POLICY_VERSION
from services.rag_api.reranker import SeriesReranker


@pytest.fixture(scope="module")
def ranker():
    path = os.getenv("RERANKER_TEST_MODEL_PATH")
    if not path:
        pytest.skip("Mount a real exported checkpoint and set RERANKER_TEST_MODEL_PATH")
    return SeriesReranker.load(Path(path), REVISION)


def test_exported_checkpoint_matches_frozen_experiment_on_cpu(ranker):
    fixture = json.loads((Path(__file__).parents[1] / "fixtures/reranker_parity.json").read_text(encoding="utf-8"))
    assert ranker.manifest["files"]["model.safetensors"] == fixture["weights_sha256"]
    for case in fixture["cases"]:
        original = deepcopy(case["records"])
        result = ranker.rank(case["query"], case["records"])
        assert result["proposed_order"] == case["guarded_order"]
        assert case["records"] == original
        expected = case["scores"]
        np.testing.assert_allclose(
            [row["score"] for row in result["scores"]],
            [expected[row["id"]] for row in case["records"]], atol=2e-4, rtol=1e-5,
        )


def test_rule_preserving_policy_on_frozen_external_examples(ranker):
    path = os.getenv("RERANKER_EVALUATION_INPUT")
    if not path:
        pytest.skip("Supply frozen candidate documents for the opt-in evaluation")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    groups = defaultdict(list)
    for row in data:
        started = perf_counter()
        result = ranker.rank(row["query"], row["records"])
        assert set(result["proposed_order"]) == set(result["original_order"])
        groups[row["dataset"]].append({
            "id": row["id"], "baseline_correct": result["original_order"][0] == row["target"],
            "guarded_correct": result["proposed_order"][0] == row["target"],
            "experiment_correct": row["unrestricted_order"][0] == row["target"],
            "found_in_five": row["target"] in result["proposed_order"][:5],
            "policy_changed_order": result["proposed_order"] != row["unrestricted_order"],
            "latency_ms": (perf_counter() - started) * 1000,
        })
    report = {"model_version": ranker.version, "policy": POLICY_VERSION,
              "artifact_evaluation_policy": ranker.manifest["ranking_policy"], "datasets": {}}
    for name, rows in groups.items():
        report["datasets"][name] = {
            "n": len(rows), "baseline_top1": sum(row["baseline_correct"] for row in rows) / len(rows),
            "guarded_top1": sum(row["guarded_correct"] for row in rows) / len(rows),
            "unrestricted_experiment_top1": sum(row["experiment_correct"] for row in rows) / len(rows),
            "recall5": sum(row["found_in_five"] for row in rows) / len(rows),
            "changed_order_count": sum(row["policy_changed_order"] for row in rows),
            "median_cpu_scoring_ms": median(row["latency_ms"] for row in rows),
        }
    report["note"] = "Reused frozen external examples, not a fresh independent benchmark; official excerpts omit source context. CPU scoring excludes retrieval."
    print(json.dumps(report, indent=2))
    output = os.getenv("RERANKER_EVALUATION_OUTPUT")
    if output:
        Path(output).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
