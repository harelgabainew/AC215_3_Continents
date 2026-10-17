"""Compare real HTTP analysis/retrieval before and after enabling shadow ranking."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from urllib.request import Request, urlopen

CLAIMS = [
    {"text": "UNRATE increased from January 2024 to February 2024."},
    {"text": "The U.S. unemployment rate increased from May 2024 to June 2024."},
    {"text": "The U.S. total nonfarm payroll employment decreased from May 2024 to June 2024."},
    {"text": "The U.S. consumer price index was unchanged from May 2024 to June 2024."},
    {"text": "The 30-year Treasury yield was lower on October 19, 2023 than on October 19, 2022."},
    {"text": "The U.S. seasonally adjusted unemployment rate rose from January 2024 to last month.", "reference_date": "2024-03-15"},
    {"text": "The U.S. 30-year Treasury yield was lower today than yesterday.", "reference_date": "2024-01-11"},
    {"text": "Wages increased from January 2024 to February 2024."},
    {"text": "Inflation fell because interest rates increased."},
    {"text": "DGS10 increased from January 1, 2024 to January 2, 2024."},
]
SEARCHES = [
    {"query": "UNRATE increased from January 2024 to February 2024."},
    {"query": "U.S. unemployment rate increased from January 2024 to February 2024."},
    {"query": "number of payroll jobs without seasonal adjustment", "top_k": 5},
    {"query": "real economic output", "top_k": 20},
    {"query": "consumer prices", "top_k": 1},
    {"query": "consumer prices", "top_k": 5, "semantic_only": True},
]
VOLATILE = {"analysis_id", "analyzed_at", "acquired_at"}


def request(base, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = Request(base.rstrip("/") + path, data=data, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        return json.load(response)


def stable(value):
    if isinstance(value, dict):
        return {key: stable(item) for key, item in value.items() if key not in VOLATILE}
    if isinstance(value, list):
        return [stable(item) for item in value]
    return value


def collect(rag, web):
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "ready": request(rag, "/ready"),
        "searches": [request(rag, "/search", body) for body in SEARCHES],
        "analyses": [request(web, "/api/v1/analyze", {"reference_date": "2026-10-17", "time_zone": "UTC", **body}) for body in CLAIMS],
    }


def verify(baseline, rag, web):
    current = collect(rag, web)
    status = current["ready"]["reranker"]
    assert status["mode"] == "shadow" and status["available"], status
    assert current["searches"] == baseline["searches"], "Search responses changed"
    assert stable(current["analyses"]) == stable(baseline["analyses"]), "Analysis interpretation/evidence/verdict changed"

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
        "analysis_responses_unchanged_except_request_timestamps": len(CLAIMS),
        "verdicts": [row["claim_results"][0]["verdict"] for row in current["analyses"]],
        "concurrent_requests": len(timings), "concurrency": 4,
        "search_http_latency_ms": {"median": round(median(timings), 2), "max": round(max(timings), 2)},
        "reranker_after": after,
        "note": "Actual live proxy/API, Chroma and FRED. HTTP load timings include embeddings; shadow skips busy calls. No experimental interpretation is installed.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["capture", "verify"])
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--web-url", default="http://127.0.0.1:5175")
    args = parser.parse_args()
    if args.stage == "capture":
        assert not args.baseline.exists(), "Keep the original baseline; choose a new path"
        assert request(args.rag_url, "/ready").get("reranker", {}).get("mode", "off") == "off"
        result = collect(args.rag_url, args.web_url)
        output = args.baseline
    else:
        result = verify(json.loads(args.baseline.read_text(encoding="utf-8")), args.rag_url, args.web_url)
        output = args.output
        print(json.dumps(result, indent=2))
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"Saved {output}")
