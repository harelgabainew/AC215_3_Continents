"""Evaluate unchanged golden sentences through the live API; never relabel the dataset.

python -m scripts.evaluate_golden --output <new-report.json>
"""

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError

from scripts.smoke_test import request

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("SUPPORTED", "REFUTED", "NO_CONCLUSION", "OUT_OF_SCOPE")
PREDICTIONS = (*LABELS, "ABSTAIN", "ERROR")


def load_cases(path: Path) -> list[dict[str, str]]:
    cases = []
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        if (
            not isinstance(case, dict)
            or any(not isinstance(case.get(key), str) for key in ("id", "claim", "label"))
            or not case["id"].strip()
            or not case["claim"].strip()
            or case["label"] not in LABELS
        ):
            raise ValueError("Golden records require nonempty id/claim and a known label")
        if case["id"] in seen:
            raise ValueError(f"Repeated golden ID: {case['id']}")
        seen.add(case["id"])
        cases.append({key: case[key] for key in ("id", "claim", "label")})
    if not cases:
        raise ValueError("The golden dataset is empty")
    return cases


def prediction(response: dict, text: str) -> tuple[str, dict]:
    if (
        response.get("execution_mode") != "live"
        or response.get("snapshot_id") is not None
        or response.get("submitted_text") != text
    ):
        raise ValueError("Expected one live result for the unchanged submitted sentence")
    graph = response.get("argument")
    if graph is not None:
        # A sentence-level label cannot grade multiple extracted statements or
        # an unassessed relationship. Keep these cases in the denominator.
        from antagonist_contracts import AnalysisResponse

        AnalysisResponse.model_validate(response)
        if any(e["status"] == "provider_error" for e in response["executions"]):
            raise ValueError("A dependency failed during statement verification")
        if (
            graph["coverage"].get("model_assessment") != "complete"
            or graph["uncertainties"]
            or len(graph["statements"]) != 1
            or graph["links"]
            or not response["claim_results"]
        ):
            return "ABSTAIN", {"eligibility": "ambiguous", "verdict": None, "reasons": []}
    if len(response.get("claim_results", [])) != 1:
        raise ValueError("Expected one result for a sentence-level label")
    result = response["claim_results"][0]
    eligibility, verdict = result["eligibility"], result["verdict"]
    if graph is None and result["claim"]["claim_text"] != text:
        raise ValueError("The returned claim text differs from the golden sentence")
    if eligibility == "in_scope":
        if verdict in ("SUPPORTED", "REFUTED"):
            return verdict, result
        if verdict == "INSUFFICIENT_EVIDENCE":
            return "NO_CONCLUSION", result
    if eligibility == "out_of_scope" and verdict is None:
        return "OUT_OF_SCOPE", result
    if eligibility in ("ambiguous", "not_verifiable") and verdict is None:
        return "ABSTAIN", result
    raise ValueError("Unexpected eligibility/verdict combination")


def evaluate(cases: list[dict[str, str]], analyze, expected_model: str) -> list[dict]:
    results = []
    for index, case in enumerate(cases, 1):
        started = time.perf_counter()
        row = {
            "id": case["id"],
            "claim": case["claim"],
            "gold_label": case["label"],
        }
        try:
            response = analyze(case["claim"])
            predicted, result = prediction(response, case["claim"])
            if response.get("model_version") not in (None, expected_model):
                raise ValueError("Response used a different reranker model")
            row.update(
                predicted_label=predicted,
                correct=predicted == case["label"],
                eligibility=result["eligibility"],
                verdict=result["verdict"],
                reason_codes=[reason["code"] for reason in result["reasons"]],
                reranker_applied=response.get("model_version") == expected_model,
                response=response,
            )
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError) as error:
            row.update(
                predicted_label="ERROR",
                correct=False,
                error={
                    "type": type(error).__name__,
                    "http_status": error.code if isinstance(error, HTTPError) else None,
                },
            )
            print(
                f"ERROR {case['id']}: {type(error).__name__}",
                file=sys.stderr,
                flush=True,
            )
        row["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
        results.append(row)
        print(
            f"{index}/{len(cases)} {case['id']}: "
            f"{case['label']} -> {row['predicted_label']}",
            flush=True,
        )
    return results


def summarize(results: list[dict]) -> dict:
    if not results:
        raise ValueError("Cannot summarize an empty evaluation")
    total = len(results)
    correct = sum(row["correct"] for row in results)
    decided = [
        row for row in results if row["predicted_label"] in ("SUPPORTED", "REFUTED")
    ]
    gold_decidable = [
        row for row in results if row["gold_label"] in ("SUPPORTED", "REFUTED")
    ]
    confusion = {
        gold: {
            predicted: sum(
                row["gold_label"] == gold and row["predicted_label"] == predicted
                for row in results
            )
            for predicted in PREDICTIONS
        }
        for gold in LABELS
    }
    return {
        "total": total,
        "correct": correct,
        "exact_accuracy_fraction": f"{correct}/{total}",
        "exact_accuracy": correct / total,
        "exact_accuracy_percent": 100 * correct / total,
        "gold_label_counts": dict(Counter(row["gold_label"] for row in results)),
        "prediction_counts": dict(Counter(row["predicted_label"] for row in results)),
        "confusion_matrix": confusion,
        "per_gold_label": {
            gold: {
                "total": sum(confusion[gold].values()),
                "correct": confusion[gold][gold],
            }
            for gold in LABELS
        },
        "decided_count": len(decided),
        "decided_coverage": len(decided) / total,
        "decided_accuracy": (
            sum(row["correct"] for row in decided) / len(decided) if decided else None
        ),
        "wrong_decided_count": sum(not row["correct"] for row in decided),
        "gold_decidable_count": len(gold_decidable),
        "gold_decidable_covered_count": sum(
            row["predicted_label"] in ("SUPPORTED", "REFUTED")
            for row in gold_decidable
        ),
        "reranker_applied_count": sum(
            row.get("reranker_applied", False) for row in results
        ),
        "reason_code_counts": dict(
            Counter(code for row in results for code in row.get("reason_codes", []))
        ),
    }


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def runtime_identity(ready: dict) -> dict:
    return {
        key: ready[key]
        for key in (
            "count",
            "chunk_count",
            "document_version",
            "embedding_revision",
            "catalog_fingerprint",
        )
    } | {
        "reranker": {
            key: ready["reranker"][key]
            for key in ("mode", "available", "model_version", "policy_version")
        }
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "golden_dataset/golden_claims.jsonl")
    parser.add_argument("--base-url", default="http://127.0.0.1:5175")
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--reference-date", type=date.fromisoformat, default=date.today())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Refusing to overwrite an existing evaluation report")
    cases = load_cases(args.dataset)
    input_hash = fingerprint(args.dataset)
    ready_before = request(args.rag_url, "/ready")
    reranker = ready_before["reranker"]
    if (
        not ready_before["ready"]
        or not reranker["available"]
        or reranker["mode"] != "active"
        or not reranker["model_version"]
    ):
        raise ValueError("The active trained RAG model must be ready")
    api_ready = request(args.base_url, "/api/v1/ready")
    if not api_ready["ready"] or api_ready["mode"] != "live":
        raise ValueError("Full live analysis readiness failed")
    started_at = datetime.now(timezone.utc).isoformat()
    results = evaluate(
        cases,
        lambda text: request(
            args.base_url,
            "/api/v1/analyze",
            {
                "text": text,
                "reference_date": args.reference_date.isoformat(),
                "time_zone": "UTC",
            },
        ),
        reranker["model_version"],
    )
    ready_after = request(args.rag_url, "/ready")
    input_unchanged = fingerprint(args.dataset) == input_hash
    runtime_stable = runtime_identity(ready_before) == runtime_identity(ready_after)
    metrics = summarize(results)
    report = {
        "evaluation_kind": "reused_team_golden_raw_text_end_to_end_not_held_out",
        "started_at": started_at,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "checkout_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "python_version": platform.python_version(),
        "host_system": platform.system(),
        "dataset": args.dataset.relative_to(ROOT).as_posix(),
        "dataset_sha256": input_hash,
        "checks_sha256": fingerprint(ROOT / "golden_dataset/checks.jsonl"),
        "evaluator_sha256": fingerprint(Path(__file__)),
        "base_url": args.base_url,
        "rag_url": args.rag_url,
        "reference_date": args.reference_date.isoformat(),
        "time_zone": "UTC",
        "label_mapping": {
            "in_scope/SUPPORTED": "SUPPORTED",
            "in_scope/REFUTED": "REFUTED",
            "in_scope/INSUFFICIENT_EVIDENCE": "NO_CONCLUSION",
            "out_of_scope/null": "OUT_OF_SCOPE",
            "ambiguous or not_verifiable/null": "ABSTAIN (not a golden label)",
            "request or response-validation failure": "ERROR (always incorrect)",
        },
        "input_unchanged": input_unchanged,
        "runtime_identity_stable": runtime_stable,
        "rag_readiness_before": ready_before,
        "rag_readiness_after": ready_after,
        "api_readiness": api_ready,
        "metrics": metrics,
        "first_20_metrics": summarize(results[:20]),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write("\n")
    print(json.dumps(metrics, indent=2))
    if not input_unchanged or not runtime_stable or metrics["prediction_counts"].get("ERROR"):
        print("Evaluation integrity or request errors; inspect the saved report.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
