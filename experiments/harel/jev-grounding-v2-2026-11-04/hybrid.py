"""H4 offline replay: preserve valid baseline grounding, then use Jev fallback.

The selection function receives only text, baseline status/raw_claim, Jev result
and the identical retrieval context. It never reads IDs, expected references,
exact flags, truth labels or observed values. Valid native baseline claims are
returned unchanged, preserving all quantity precision and interpretation policy.

Known unit incompatibility or substitution of explicit source identifiers is a
deterministic guard abstention, never attributed to model success. Schema and
provider failures remain errors. The CLI makes no API call; it combines frozen
outputs and records the source of every decision. Production is untouched.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter

from explicit_ids import explicit_series_ids
from score_results import CATALOG, digest, validate_claim

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERSION = "baseline-first-explicit-and-unit-guards-v1"


def _explicit_id_problem(text, claim):
    explicit = explicit_series_ids(text, CATALOG["series"])
    if not explicit:
        return None
    check = claim.get("verification_check")
    metrics = [check["left"]["series"]] if check else [[claim["series_id"]]]
    if check and check.get("right"):
        metrics.append(check["right"]["series"])
    selected = {sid for metric in metrics for sid in metric}
    if not set(explicit) <= selected:
        return "Explicit source identifiers were substituted or omitted: " + ", ".join(sid for sid in explicit if sid not in selected)
    if len(explicit) == 1 and any(explicit[0] in metric and metric != explicit for metric in metrics):
        return "A single explicit identifier cannot be expanded into alternative series"
    return None


def _validate_selection(text, raw_claim, candidate_context, source):
    """Return unchanged native prediction, reasoned guard, or explicit error."""
    try:
        validated = validate_claim(raw_claim, text, [r["series_id"] for r in candidate_context])
    except Exception as error:
        reason = str(error)
        if isinstance(error, ValueError) and reason.startswith("UNIT_MISMATCH:"):
            return {"status": "abstained", "prediction": None, "source": "deterministic_guard",
                    "guarded_source": source, "reason": reason}
        return {"status": "invalid_response", "prediction": None, "source": source,
                "reason": "Native claim validation failed: " + type(error).__name__ + ": " + reason}
    problem = _explicit_id_problem(text, validated)
    if problem:
        return {"status": "abstained", "prediction": None, "source": "deterministic_guard",
                "guarded_source": source, "reason": problem}
    return {"status": "grounded", "prediction": deepcopy(raw_claim), "source": source,
            "reason": "Preserved valid baseline native claim unchanged" if source == "baseline" else "Validated Jev fallback after explicit baseline abstention"}


def select_prediction(text, baseline_status, baseline_raw_claim, jev_result, candidate_context):
    """Outcome-blind selection; no case identifier or reference argument exists.

A baseline error does not trigger fallback. A valid baseline remains authoritative
when an unused Jev request failed. If fallback is needed, its provider/schema
failure stays an error rather than receiving abstention credit. Guarded baseline
proposals abstain immediately rather than using a model to reinterpret a known
source contradiction or incompatible unit.
"""
    if baseline_status == "grounded":
        return _validate_selection(text, baseline_raw_claim, candidate_context, "baseline")
    if baseline_status != "abstained":
        status = baseline_status if baseline_status in {"error", "invalid_response", "not_attempted", "code_rejected", "unrepresentable", "retrieval_error"} else "invalid_response"
        return {"status": status, "prediction": None, "source": "baseline", "reason": "Baseline did not return a valid grounded claim or explicit abstention"}
    status = jev_result.get("status")
    if status == "grounded":
        return _validate_selection(text, jev_result.get("prediction"), candidate_context, "jev_fallback")
    if status == "abstained":
        if jev_result.get("prediction") is not None:
            return {"status": "invalid_response", "prediction": None, "source": "jev_fallback",
                    "reason": "Model abstention unexpectedly contains a prediction"}
        return {"status": "abstained", "prediction": None, "source": "jev_fallback",
                "reason": jev_result.get("reason") or "Jev explicitly abstained after baseline abstention"}
    status = status if status in {"error", "invalid_response", "not_attempted", "code_rejected", "unrepresentable", "retrieval_error"} else "invalid_response"
    return {"status": status, "prediction": None, "source": "jev_fallback",
            "reason": jev_result.get("reason") or "Jev fallback failed without an interpretation"}


def replay(model_report, baseline_report, contexts):
    """Validate exact query/candidate parity, then isolate selection inputs."""
    cases = model_report["cases"]
    ids = [case["id"] for case in cases]
    baselines = {r["id"]: r for r in baseline_report["results"]}
    if len(set(ids)) != len(ids) or len(baselines) != len(baseline_report["results"]) or set(ids) != set(baselines) or set(ids) != set(contexts):
        raise ValueError("Model, baseline and context IDs/lengths differ")
    if model_report["protocol"]["candidate_context_sha256"] != digest(contexts):
        raise ValueError("Model context digest differs from the frozen protocol")
    outcomes = []
    for case in cases:
        baseline = baselines[case["id"]]
        if baseline["text"] != case["text"] or case["result"]["id"] != case["id"]:
            raise ValueError("Input sentence/result ID differs between replay sources")
        context = contexts[case["id"]]
        if baseline["candidate_context_sha256"] != digest(context):
            raise ValueError("Baseline and Jev saw different candidate contexts")
        begin = perf_counter()
        # Deliberately pass only allowlisted evidence. Case IDs and evaluation
        # outcomes above are used for pairing, never for choosing a prediction.
        selected = select_prediction(case["text"], baseline.get("status"), baseline.get("raw_claim"),
            {key: case["result"].get(key) for key in ("status", "prediction", "reason")}, context)
        selected.update(id=case["id"], latency_ms=(perf_counter()-begin)*1000,
                        latency_scope="Offline replay selection only; original retrieval/provider timings remain in source runs")
        outcomes.append({**{k: deepcopy(v) for k, v in case.items() if k != "result"}, "result": selected})
    return outcomes


def _write_new(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(value, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-results", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args()
    if args.directory.exists():
        parser.error("Refusing to overwrite an immutable replay directory")
    model = json.loads(args.model_results.read_bytes())
    baseline = json.loads(args.baseline.read_bytes())
    contexts_path = args.model_results.parent / "contexts.json"
    contexts = json.loads(contexts_path.read_bytes())
    outcomes = replay(model, baseline, contexts)
    files = [args.model_results, args.baseline, contexts_path, Path(__file__), HERE / "explicit_ids.py", HERE / "score_results.py", HERE / "dataset.py"]
    protocol = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "adapter": "hybrid", "adapter_version": VERSION, "mode": "offline_replay",
        "new_provider_calls": 0, "model": model["protocol"].get("model"),
        "model_attribution": "Model names describe the reused fallback run, not the deterministic baseline or guard",
        "source_model_results": str(args.model_results), "source_baseline": str(args.baseline),
        "source_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "candidate_context_sha256": digest(contexts),
        "selection_inputs": ["claim text", "baseline status and native raw_claim", "Jev status/native prediction/reason", "shared candidate context"],
        "selection_rule": "Valid baseline first; known unit/explicit-ID contradictions abstain; explicit baseline abstention permits validated Jev fallback; errors remain errors",
    }
    report = {"protocol": protocol, "finished_at_utc": datetime.now(timezone.utc).isoformat(), "cases": outcomes,
              "origins": dict(sorted(Counter(c["result"]["source"] for c in outcomes).items())),
              "statuses": dict(sorted(Counter(c["result"]["status"] for c in outcomes).items()))}
    args.directory.mkdir(parents=True, exist_ok=False)
    _write_new(args.directory / "protocol.json", protocol)
    _write_new(args.directory / "contexts.json", contexts)
    _write_new(args.directory / "results.json", report)
    print(json.dumps({"saved": str(args.directory / "results.json"), "cases": len(outcomes), "origins": report["origins"], "statuses": report["statuses"]}))


if __name__ == "__main__":
    main()
