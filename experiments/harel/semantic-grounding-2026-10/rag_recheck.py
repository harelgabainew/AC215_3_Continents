"""Fresh HTTP retrieval versus the frozen production reranker; no application edits.

Evaluate ranking only. Labels never enter a query or model input. Raw responses
are kept in a new ignored run directory; compact results can be reviewed separately.
"""

import argparse
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter
from urllib.request import Request, urlopen

EXPERIMENT = Path(__file__).resolve().parent
ROOT = EXPERIMENT.parents[2]
sys.path.insert(0, str(ROOT))

from services.rag_api.reranker import SeriesReranker
from services.rag_api.ranking_policy import POLICY_VERSION


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def request(base, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request(base.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)


def inputs():
    rows, sources = [], []
    for name in ["challenge.jsonl", "golden.jsonl", "official_releases.jsonl"]:
        path = EXPERIMENT / "data" / name
        sources.append(path)
        for row in read_rows(path):
            if row["status"] != "answerable" or len(row["relevant_series_ids"]) != 1:
                continue
            case = {"id": row["id"], "query": row["text"], "target": row["relevant_series_ids"][0], "group": row["source"]["kind"]}
            rows.append(case)
            if name == "official_releases.jsonl":
                rows.append({**case, "id": case["id"] + "-with-context", "query": case["query"] + "\nContext: " + row["source"]["context"], "group": "official_release_with_context"})
    path = EXPERIMENT / "data/rag_recheck_queries_2026_10_18.json"
    sources.append(path)
    new = json.loads(path.read_text(encoding="utf-8"))
    rows.extend({**row, "group": "new_agent_authored_diagnostics"} for row in new["rows"])
    rows.extend({**row, "group": "exact_id_and_alias_controls"} for row in new["controls"])
    assert len({row["id"] for row in rows}) == len(rows)
    assert len(rows) == 279
    return rows, sources


def metrics(rows):
    def reciprocal(order, target):
        return 1 / (order.index(target) + 1) if target in order else 0

    n = len(rows)
    result = {"n": n}
    for key in ["baseline", "reranked"]:
        result[key] = {
            "top1_correct": sum(row[key][0] == row["target"] for row in rows),
            "recall5_count": sum(row["target"] in row[key] for row in rows),
            "mrr5": sum(reciprocal(row[key], row["target"]) for row in rows) / n,
        }
        result[key]["top1_accuracy"] = result[key]["top1_correct"] / n
        result[key]["recall5"] = result[key]["recall5_count"] / n
    result["fixed_top1"] = sum(row["baseline"][0] != row["target"] and row["reranked"][0] == row["target"] for row in rows)
    result["broke_top1"] = sum(row["baseline"][0] == row["target"] and row["reranked"][0] != row["target"] for row in rows)
    result["changed_top1"] = sum(row["baseline"][0] != row["reranked"][0] for row in rows)
    timings = [row["reranking_ms"] for row in rows if len(row["baseline"]) > 1]
    result["median_cpu_scoring_ms"] = median(timings) if timings else None
    return result


def run(args):
    import platform
    from importlib.metadata import version
    import torch

    torch.set_num_threads(4)
    rows, sources = inputs()
    assert not args.output.exists(), "Choose a new directory; preserve previous evidence"
    ready = request(args.rag_url, "/ready")
    assert ready["ready"] and ready["count"] == 1000 and ready["chunk_count"] == 1288
    assert ready["reranker"]["mode"] in {"off", "shadow"}, "Capture the original candidates with RAG off/shadow, not already reranked results"
    ranker = SeriesReranker.load(args.model, ready["embedding_revision"])
    assert ranker.version == "cross-encoder-16cd8f0835fdc919"
    args.output.mkdir(parents=True)
    manifest = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Fresh HTTP RAG candidates versus the same candidates reranked; no series-selection or verdict-policy changes",
        "model_version": ranker.version, "model_manifest_sha256": digest(args.model / "manifest.json"),
        "runtime_ranking_policy": POLICY_VERSION,
        "inputs_sha256": {str(p.relative_to(ROOT)): digest(p) for p in sources},
        "code_sha256": {str(p.relative_to(ROOT)): digest(p) for p in [Path(__file__), ROOT / "services/rag_api/reranker.py"]},
        "runtime": {"python": platform.python_version(), "device": "cpu", "torch_threads": 4, **{p: version(p) for p in ["torch", "sentence-transformers", "transformers"]}},
        "rag_ready_before": ready,
        "limitations": [
            "Existing challenge/golden/official inputs are reused evaluations, not a new independent holdout.",
            "New diagnostics are agent-authored after prior results were known and before these predictions; not a representative or human-reviewed benchmark.",
            "Official text-only and context rows reuse the same releases and must not be pooled as independent observations.",
            "Reranker scores measure relevance, not claim truth. No FRED numerical observation or verdict quality is evaluated by this script.",
            "HTTP timings include the deployed service's existing shadow scoring; reported reranking timings are separate CPU scoring only.",
        ],
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    # Warm the CPU checkpoint before recording timings, without using labels.
    warm = request(args.rag_url, "/search", {"query": "monthly economic activity", "top_k": 5})
    for _ in range(3):
        ranker.rank("monthly economic activity", warm)
    old = {row["id"]: row for row in read_rows(EXPERIMENT / "runs/retrieval/current_rag.predictions.jsonl")}
    results, raw, differences = [], [], []
    for index, row in enumerate(rows, 1):
        started = perf_counter()
        records = request(args.rag_url, "/search", {"query": row["query"], "top_k": 5})
        http_ms = (perf_counter() - started) * 1000
        assert records and len(records) <= 5
        assert all(record["catalog_fingerprint"] == ready["catalog_fingerprint"] and record["document_version"] == ready["document_version"] and record["embedding_revision"] == ready["embedding_revision"] for record in records)
        original = deepcopy(records)
        started = perf_counter()
        ranked = ranker.rank(row["query"], records)
        scoring_ms = (perf_counter() - started) * 1000
        assert records == original
        assert set(ranked["original_order"]) == set(ranked["proposed_order"])
        protected = [record["id"] for record in records if record["match_type"] in {"exact_id", "reviewed_alias"}]
        assert ranked["proposed_order"][:len(protected)] == protected
        result = {**row, "baseline": ranked["original_order"], "reranked": ranked["proposed_order"], "scores": ranked["scores"], "protected": protected, "reranking_ms": scoring_ms, "http_ms": http_ms}
        results.append(result)
        raw.append({"id": row["id"], "records": records})
        if row["id"] in old:
            previous = [record["series_id"] for record in old[row["id"]]["ranking"][:5]]
            if previous != result["baseline"]:
                differences.append({"id": row["id"], "previous": previous, "current": result["baseline"]})
        if index % 40 == 0 or index == len(rows):
            print(f"Compared {index}/{len(rows)} fresh searches", flush=True)
    grouped = defaultdict(list)
    for row in results:
        grouped[row["group"]].append(row)
    summary = {
        **manifest, "finished_at": datetime.now(timezone.utc).isoformat(),
        "groups": {group: metrics(group_rows) for group, group_rows in grouped.items()},
        "baseline_order_changes_since_original_experiment": differences,
        "rag_ready_after": request(args.rag_url, "/ready"),
        "checks": {"candidate_sets_preserved": len(results), "record_contents_preserved": len(results), "protected_orders_preserved": sum(bool(row["protected"]) for row in results)},
    }
    for filename, value in [("summary.json", summary), ("predictions.json", results), ("raw_candidates.json", raw)]:
        (args.output / filename).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary["groups"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--model", type=Path, default=ROOT / "artifacts/series-reranker-v1")
    parser.add_argument("--output", type=Path, default=EXPERIMENT / "runs/rag-recheck-2026-10-18")
    run(parser.parse_args())
