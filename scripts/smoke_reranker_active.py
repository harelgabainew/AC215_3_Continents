"""Check active HTTP ranking against saved, real checkpoint predictions and live FRED.

The evaluation directory comes from the experiment's rag_recheck.py run while
RAG was off/shadow. It must contain raw_candidates.json and predictions.json.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from smoke_reranker import collect, request, stable, SEARCHES


def factual(response):
    result = stable(response)["claim_results"][0]
    result.pop("verdict_model", None)
    result.pop("grounding", None)
    result["claim"].pop("parser_version", None)
    if result["selected_series"]:
        result["selected_series"].pop("reranking", None)
    return result


def run(args):
    current = collect(args.rag_url, args.web_url)
    status = current["ready"]["reranker"]
    assert status["mode"] == "active" and status["available"], status
    assert status["policy_version"] == "preserve-rules-dollar-basis-v2"
    assert all(row["schema_version"] == "0.8.0" for row in current["analyses"])
    assert all("verdict_model" not in row["claim_results"][0] for row in current["analyses"])
    if args.baseline:
        before = json.loads(args.baseline.read_text(encoding="utf-8"))
        for i, (old, new) in enumerate(zip(before["analyses"], current["analyses"], strict=True)):
            assert factual(old) == factual(new), f"Interpretation/evidence/verdict changed in case {i}"
        for old, new in zip(before["searches"], current["searches"], strict=True):
            strip = lambda rows: {r["id"]: {k: v for k, v in r.items() if k != "reranking"} for r in rows}
            assert strip(old) == strip(new), "Candidate contents changed"

    # Former learned-only wording must stay unresolved even if UNRATE ranks first.
    unresolved = request(args.web_url, "/api/v1/analyze", {
        "text": "U.S. overall civilian jobless rate increased from May 2024 to June 2024."
    })["claim_results"][0]
    assert unresolved["claim"]["unresolved_fields"] == ["series_id"]
    assert unresolved["verdict"] is None and not unresolved["observations"]

    raw = {r["id"]: r["records"] for r in json.loads((args.evaluation / "raw_candidates.json").read_text(encoding="utf-8"))}
    predictions = json.loads((args.evaluation / "predictions.json").read_text(encoding="utf-8"))
    timings = []
    for case in predictions:
        started = perf_counter()
        rows = request(args.rag_url, "/search", {"query": case["query"], "top_k": 5})
        timings.append((perf_counter() - started) * 1000)
        assert [r["id"] for r in rows] == case["reranked"], case["id"]
        original = {r["id"]: r for r in raw[case["id"]]}
        for rank, row in enumerate(rows, 1):
            info = row["reranking"]
            assert {k: v for k, v in row.items() if k != "reranking"} == original[row["id"]]
            assert info["rank"] == rank and info["original_rank"] == case["baseline"].index(row["id"]) + 1
            assert info["status"] == ("applied" if len(rows) > 1 else "skipped")
        if len(timings) % 50 == 0:
            print(f"Verified {len(timings)}/{len(predictions)} real HTTP rankings", flush=True)

    expected = current["searches"][2]
    def concurrent(_):
        rows = request(args.rag_url, "/search", SEARCHES[2])
        statuses = {r["reranking"]["status"] for r in rows}
        if statuses == {"applied"}:
            assert rows == expected
        else:
            assert statuses == {"busy"}
            assert all(r["reranking"]["rank"] == r["reranking"]["original_rank"] for r in rows)
            assert {r["id"] for r in rows} == {r["id"] for r in expected}
        return sorted(statuses)
    with ThreadPoolExecutor(max_workers=4) as pool:
        concurrency = list(pool.map(concurrent, range(12)))
    final = request(args.rag_url, "/ready")["reranker"]
    assert final["counts"].get("failed", 0) == status["counts"].get("failed", 0)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(), "reranker": final,
        "http_rankings_match_checkpoint_policy": len(predictions),
        "candidate_contents_preserved": len(predictions),
        "live_analysis_cases": len(current["analyses"]),
        "factual_results_match_pre_retirement_baseline": len(current["analyses"]) if args.baseline else None,
        "unreviewed_wording_abstains": True, "concurrent_requests": concurrency,
        "median_search_http_ms": round(median(timings), 2),
        "note": "Real Chroma/checkpoint/FRED and web proxy; reused diagnostic queries, not independent model accuracy. Timings include retrieval and inference.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--web-url", default="http://127.0.0.1:5175")
    args = parser.parse_args()
    assert not args.output.exists(), "Preserve prior evidence; choose a new output file"
    result = run(args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
