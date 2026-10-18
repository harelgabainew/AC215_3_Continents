"""Compare real RAG candidate pools and lexical fusion. Gold targets score AFTER search."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

from evidence import ROOT
from grounding import Grounder, Unresolved

HERE = Path(__file__).resolve().parent


def request(path, payload=None):
    req = Request("http://127.0.0.1:8001" + path,
                  data=json.dumps(payload).encode() if payload else None,
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=60) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="results/retrieval-probe.json")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    output = HERE / args.output
    if output.exists():
        raise SystemExit("Refusing to overwrite existing probe")
    catalog = {s["id"]: s for s in json.loads((ROOT / "configs/fred_catalog.json").read_text())["series"]}
    cases = list(map(json.loads, (ROOT / "golden_dataset/golden_claims.jsonl").read_text().splitlines()))
    checks = {r["id"]: r for r in map(json.loads, (ROOT / "golden_dataset/checks.jsonl").read_text().splitlines())}
    grounder = Grounder(catalog)
    before = request("/ready")
    rows = []
    for case in cases:
        targets = {r[k][0] for r in checks[case["id"]].get("readings", []) for k in ("a", "b", "at") if k in r}
        if len(targets) != 1:
            continue
        # Expected IDs are NOT used to form the query or candidate sets.
        raw5 = request("/search", {"query": case["claim"], "top_k": 5})
        raw20 = request("/search", {"query": case["claim"], "top_k": 20})
        try:
            aliases = [sid for m in grounder.metrics(case["claim"]) for sid in m.series]
        except Unresolved:
            aliases = []
        raw_ids5 = [r["id"] for r in raw5]
        raw_ids20 = [r["id"] for r in raw20]
        fusion = list(dict.fromkeys(aliases + raw_ids20))
        expected = next(iter(targets))
        variants = {"live_rag_5": raw_ids5, "live_rag_20": raw_ids20, "lexicon_plus_rag20": fusion}
        rows.append({"id": case["id"], "text": case["claim"], "expected_series_for_scoring_only": expected,
                     "candidate_ids": variants,
                     "reranking": [r.get("reranking") for r in raw5],
                     "metrics": {name: {"top1": ids[0] == expected if ids else False,
                                        "recall5": expected in ids[:5], "recall_pool": expected in ids}
                                 for name, ids in variants.items()}})
        print(f"{len(rows)} {case['id']}: RAG top5={expected in raw_ids5}; fusion top5={expected in fusion[:5]}", flush=True)
        if args.limit and len(rows) >= args.limit:
            break
    after = request("/ready")
    metrics = {name: {key: sum(r["metrics"][name][key] for r in rows) / len(rows)
                      for key in ("top1", "recall5", "recall_pool")}
               for name in rows[0]["metrics"]}
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "total": len(rows),
              "note": "Fresh local retrieval-only diagnostic. Lexicon is golden-informed development; top20 does NOT rerank all 20 because model scores at most five. No claims verified here.",
              "before": before, "after": after, "metrics": metrics, "results": rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(metrics))


if __name__ == "__main__":
    main()
