"""Prepare frozen experimental candidate documents for CPU-container evaluation."""

import argparse
import json
from pathlib import Path

SOURCES = {"agent_authored_independent_challenge", "team_authored_golden", "official_release_excerpt"}


def read(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def prepare(run):
    baseline = read(run / "current_rag.predictions.jsonl")
    tuned = {row["id"]: row for row in read(run / "finetuned_cross_current_rag_top5.predictions.jsonl")}
    rows = []
    for row in baseline:
        if row["source"]["kind"] not in SOURCES or row["status"] != "answerable" or len(row["relevant_series_ids"]) != 1:
            continue
        records = [{"id": hit["series_id"], "document": hit["document"], "match_type": hit["match_type"]} for hit in row["ranking"][:5]]
        unrestricted = [hit["series_id"] for hit in tuned[row["id"]]["ranking"][:5]]
        if set(unrestricted) != {hit["id"] for hit in records}:
            raise ValueError("Experiment candidate sets do not match")
        rows.append({
            "id": row["id"], "query": row["text"], "dataset": row["source"]["kind"],
            "target": row["relevant_series_ids"][0], "records": records,
            "unrestricted_order": unrestricted,
        })
    if not rows or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Missing or duplicate evaluation rows")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = prepare(args.run)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(f"Prepared {len(rows)} frozen examples: {args.output}")
