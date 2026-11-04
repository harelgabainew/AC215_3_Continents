"""Compare real HTTP metadata retrieval before and after enabling shadow ranking."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from urllib.request import Request, urlopen

SEARCHES = [
    {"query": "UNRATE increased from January 2024 to February 2024."},
    {"query": "U.S. unemployment rate increased from January 2024 to February 2024."},
    {"query": "number of payroll jobs without seasonal adjustment", "top_k": 5},
    {"query": "real economic output", "top_k": 20},
    {"query": "consumer prices", "top_k": 1},
    {"query": "consumer prices", "top_k": 5, "semantic_only": True},
]


def request(base, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request(base.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)


def collect(rag):
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "ready": request(rag, "/ready"),
        "searches": [request(rag, "/search", body) for body in SEARCHES],
    }


def verify(baseline, rag):
    current = collect(rag)
    status = current["ready"]["reranker"]
    assert status["mode"] == "shadow" and status["available"], status
    assert current["searches"] == baseline["searches"], "Search responses changed"

    def search(index):
        started = perf_counter()
        assert request(rag, "/search", SEARCHES[2]) == baseline["searches"][2]
        return (perf_counter() - started) * 1000

    with ThreadPoolExecutor(max_workers=4) as pool:
        timings = list(pool.map(search, range(12)))
    after = request(rag, "/ready")["reranker"]
    assert after["counts"].get("compared", 0) > status["counts"].get("compared", 0)
    assert after["counts"].get("failed", 0) == status["counts"].get("failed", 0)
    return {
        "checked_at": current["captured_at"], "model_version": status["model_version"],
        "search_responses_unchanged": len(SEARCHES),
        "concurrent_requests": len(timings), "concurrency": 4,
        "search_http_latency_ms": {"median": round(median(timings), 2), "max": round(max(timings), 2)},
        "reranker_after": after,
        "note": "Actual RAG/Chroma/checkpoint checks only. HTTP timings include embeddings; shadow skips busy calls. Run smoke_test.py separately for Jev/FRED argument verification.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["capture", "verify"])
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()
    destination = args.baseline if args.stage == "capture" else args.output
    if destination and destination.exists():
        parser.error("Preserve prior evidence; choose a new output file")
    if args.stage == "capture":
        assert not args.baseline.exists(), "Keep the original baseline; choose a new path"
        assert request(args.rag_url, "/ready").get("reranker", {}).get("mode", "off") == "off"
        result = collect(args.rag_url)
        output = args.baseline
    else:
        result = verify(json.loads(args.baseline.read_text(encoding="utf-8")), args.rag_url)
        output = args.output
        print(json.dumps(result, indent=2))
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(result, indent=2) + "\n")
        print(f"Saved {output}")
