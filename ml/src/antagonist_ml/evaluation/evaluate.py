"""Compare real retrieval and the exported selector on frozen synthetic evidence."""

import argparse
import json
import sys
from pathlib import Path
from antagonist_ml.catalog import ROOT
from antagonist_ml.data.dataset import read_dataset, content_hash, REJECT
from antagonist_ml.data.build_splits import audit_splits
from antagonist_ml.baseline.retrieval_baseline import retrieve
from antagonist_ml.features import EmbeddingClient
from antagonist_ml.inference.loader import load_selector
from antagonist_ml.inference.grounding import ClaimGrounder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "ml/data/training/series_selector_v1.jsonl",
    )
    parser.add_argument(
        "--model", type=Path, default=ROOT / "artifacts/series-selector-v1/model.json"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "artifacts/series-selector-v1/pipeline-evaluation.json",
    )
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "services/api/src"))
    from antagonist_api.retrieval import SeriesRetriever
    from antagonist_api.orchestration.analysis_pipeline import AnalysisPipeline

    dataset = read_dataset(args.dataset)
    audit_splits(dataset)
    selector = load_selector(args.model, EmbeddingClient(args.rag_url))
    if (
        content_hash([r.model_dump(mode="json") for r in dataset])
        != selector.artifact["dataset_sha256"]
    ):
        raise ValueError("Evaluation dataset differs from the artifact's frozen split")
    cases = [r for r in dataset if r.split == "test"]
    saved = {
        (
            r.expected_series,
            r.expected_claim.period_a,
            r.expected_claim.period_b,
        ): r.observations
        for r in cases
        if r.expected_claim is not None
    }

    class FrozenObservations:
        def observations(self, claim):
            return saved.get((claim.series_id, claim.period_a, claim.period_b), [])

    pipeline = AnalysisPipeline(
        SeriesRetriever(args.rag_url),
        FrozenObservations(),
        ClaimGrounder(selector=selector),
    )
    rows = []
    fields = (
        "series_id",
        "period_a",
        "period_b",
        "operator",
        "unit",
        "aggregation",
        "transformation",
        "comparison_basis",
        "claimed_quantity",
        "claimed_quantity_unit",
    )
    for index, case in enumerate(cases):
        ranking = retrieve(case.text, args.rag_url)
        result = pipeline.analyze(case.text).claim_results[0]
        rank = (
            ranking.index(case.expected_series) + 1
            if case.expected_series in ranking
            else None
        )
        grounded = (
            bool(result.claim.unresolved_fields)
            if case.expected_claim is None
            else not result.claim.unresolved_fields
            and all(
                getattr(result.claim, field) == getattr(case.expected_claim, field)
                for field in fields
            )
        )
        correct = grounded and result.verdict == case.expected_verdict
        rows.append(
            {
                "id": case.example_id,
                "text": case.text,
                "expected_series": case.expected_series,
                "raw_retrieval_top5": ranking,
                "retrieval_rank": rank,
                "predicted_series": result.claim.series_id,
                "grounding_correct": grounded,
                "verdict": result.verdict,
                "expected_verdict": case.expected_verdict,
                "correct": correct,
            }
        )
        if (index + 1) % 8 == 0:
            print(f"Evaluated {index + 1}/{len(cases)} held-out cases", flush=True)
    supported = [row for row in rows if row["expected_series"] != REJECT]
    decided = [row for row in rows if row["verdict"] in ("SUPPORTED", "REFUTED")]
    summary = {
        "count": len(rows),
        "unique_subjects": len({r.subject for r in cases}),
        "raw_retrieval_supported_count": len(supported),
        "raw_retrieval_top1": sum(r["retrieval_rank"] == 1 for r in supported)
        / len(supported),
        "raw_retrieval_recall_at_5": sum(
            r["retrieval_rank"] is not None for r in supported
        )
        / len(supported),
        "raw_retrieval_mrr": sum(
            1 / r["retrieval_rank"] if r["retrieval_rank"] else 0 for r in supported
        )
        / len(supported),
        "exact_grounding_accuracy": sum(r["grounding_correct"] for r in rows)
        / len(rows),
        "end_to_end_accuracy": sum(r["correct"] for r in rows) / len(rows),
        "decided_count": len(decided),
        "coverage": len(decided) / len(rows),
        "incorrect_decisions": sum(not r["correct"] for r in decided),
    }
    report = {
        "kind": "synthetic_grouped_holdout_with_frozen_FRED_evidence",
        "model_version": selector.version,
        "origin": "synthetic",
        "natural_claim_count": 0,
        "summary": summary,
        "results": rows,
        "limitations": [
            "Real retrieval and model inference, but saved FRED observations for repeatability; live provider smoke tests are separate.",
            "Retrieval ranks the 1,000-series catalog; the trained selector covers only three series plus reject. This does not establish model superiority across the catalog.",
            "Two held-out wording/date families, 16 subjects with three direction variants each; not 48 independent natural claims.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
