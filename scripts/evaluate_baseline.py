"""Development evaluation of the current rule grounder; no trained model or held-out score.

uv run --project services/api --locked python scripts/evaluate_baseline.py --live-retrieval
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api/src"))
from antagonist_contracts import SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.grounding import ClaimGrounder
from antagonist_api.retrieval import SeriesRetriever


def evaluate(cases, retrieve):
    grounder = ClaimGrounder()
    rows = []
    for case in cases:
        candidates = retrieve(case["text"])
        claim = grounder.ground(case["text"], candidates)
        predicted = (
            None
            if claim.unresolved_fields
            else {
                key: getattr(claim, key)
                for key in (
                    "series_id",
                    "period_a",
                    "period_b",
                    "operator",
                    "claimed_quantity",
                    "claimed_quantity_unit",
                )
            }
        )
        expected = case["expected"]
        correct = predicted is None if expected is None else predicted == expected
        rank = next(
            (
                i + 1
                for i, c in enumerate(candidates)
                if expected and c.series_id == expected["series_id"]
            ),
            None,
        )
        rows.append(
            {
                "id": case["id"],
                "text": case["text"],
                "expected": expected,
                "predicted": predicted,
                "correct": correct,
                "retrieval_rank": rank,
            }
        )
    positives = [row for row in rows if row["expected"] is not None]
    negatives = [row for row in rows if row["expected"] is None]
    return {
        "evaluation_kind": "development_regression_not_held_out",
        "cases": len(rows),
        "exact_grounding_accuracy": sum(row["correct"] for row in rows) / len(rows),
        "accepted_case_coverage": sum(row["predicted"] is not None for row in positives)
        / len(positives),
        "unsupported_abstention_accuracy": sum(
            row["predicted"] is None for row in negatives
        )
        / len(negatives),
        "retrieval_recall_at_5": sum(
            row["retrieval_rank"] is not None for row in positives
        )
        / len(positives),
        "retrieval_mrr": sum(
            1 / row["retrieval_rank"] if row["retrieval_rank"] else 0
            for row in positives
        )
        / len(positives),
        "results": rows,
    }


def oracle_candidates(_text):
    return [
        SeriesCandidate(
            series_id=key,
            chunk_id=key,
            score=0,
            score_type="oracle candidate for parser regression",
            embedding_revision=CATALOG["embedding_revision"],
            **{
                field: CATALOG["series"][key][field]
                for field in (
                    "title",
                    "units",
                    "frequency",
                    "seasonal_adjustment",
                    "provider",
                )
            },
        )
        for key in ("UNRATE", "PAYEMS", "CPIAUCSL")
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live-retrieval", action="store_true")
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = json.loads(
        (ROOT / "ml/data/evaluation/grounding_development.json").read_text(
            encoding="utf-8"
        )
    )
    report = evaluate(
        cases,
        SeriesRetriever(args.rag_url).retrieve
        if args.live_retrieval
        else oracle_candidates,
    )
    report["candidate_mode"] = (
        "live_retrieval" if args.live_retrieval else "oracle_candidates"
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {key: value for key, value in report.items() if key != "results"}, indent=2
        )
    )
    if not all(row["correct"] for row in report["results"]):
        print(
            json.dumps(
                [row for row in report["results"] if not row["correct"]], indent=2
            )
        )
        raise SystemExit(1)
