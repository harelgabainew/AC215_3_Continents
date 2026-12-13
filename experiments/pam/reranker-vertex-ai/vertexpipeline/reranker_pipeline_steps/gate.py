"""Require minimum MRR improvement, top-1 accuracy and a matched production comparison.

Reads <runs_root>/<job_name>/comparison/comparison.json and writes
<runs_root>/<job_name>/gate/gate.json. A run whose MRR@5 after training does not
beat its MRR@5 before training by at least --min-mrr-gain fails the step with
error code ``quality_threshold_failed``, logged at ERROR severity, so the pipeline stops
before publish.

When every run passes, the candidate is the run with the highest MRR@5 after
training; ties go to the first run in runs.RUNS. The decision written to
--decision-path is ``publish`` for full runs.

Smoke runs train and evaluate on four queries and only check the plumbing; a run
whose four queries are already ranked first cannot gain. They are never
published, so the gate records their gains and writes ``skip_smoke`` without
failing, whatever the gains are (runs below the threshold are logged at WARNING).

The scores come from reused development rows and frozen MiniLM candidates (see
the README's Limitations). The gate stops training runs that clearly failed; it
is not held-out evidence that a model is better than production.
"""

import argparse
import json
import math
from pathlib import Path
import sys

from . import common, publish
from .runs import RUNS

METRIC = "mrr_at_5"
MIN_TOP1 = 0.90
MIN_GAIN = 0.02


def probability(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1


def run_result(run, min_gain):
    before, after = run["before"].get(METRIC), run["after"].get(METRIC)
    top1 = run["after"].get("top1_accuracy")
    if not all(probability(v) for v in (before, after, top1)):
        raise common.StepError(f"Run {run['run']} has missing or invalid evaluation metrics.",
                               code="metric_missing")
    # Compare at the same precision used in the gate receipt.
    gain = round(after - before, 9)
    return {"run": run["run"], "before": before, "after": after, "gain": gain, "top1_accuracy": top1,
            "passed": gain >= min_gain and top1 >= MIN_TOP1,
            "evaluation_queries": run["after"].get("n"), "weights_sha256": run["weights_sha256"]}


def matched_scores(current, challenger, expected_n):
    """Replay both models on the same rows and CPU-retrieved candidates, even after a data update."""
    import torch
    from sentence_transformers import CrossEncoder, SentenceTransformer
    from train_reranker import (BI_MODEL, REVISIONS, SOURCE, Corpus, encode_predictions,
                                metric_rows, prepare_rows, rerank)

    torch.set_num_threads(4)
    corpus = Corpus()
    _, rows, _ = prepare_rows(SOURCE / "data/development.jsonl", corpus)
    if len(rows) != expected_n:
        raise common.StepError("Evaluation row count changed", code="unmatched_evaluation")
    encoder = SentenceTransformer(BI_MODEL, revision=REVISIONS[BI_MODEL], device="cpu", local_files_only=True)
    encoder.max_seq_length = 256
    candidates, _, _ = encode_predictions(encoder, corpus, rows, "cpu")
    results = {}
    for label, path in (("production", current), ("candidate", challenger)):
        model = CrossEncoder(str(path), device="cpu", max_length=256, local_files_only=True)
        predictions, _ = rerank(model, corpus, rows, candidates, "cpu", 5)
        scores = metric_rows(rows, predictions)
        if scores["n"] != expected_n or not all(probability(scores.get(k)) for k in (METRIC, "top1_accuracy")):
            raise common.StepError("Incomplete production comparison", code="unmatched_evaluation")
        results[label] = scores
    return results


def compare_production(job, releases, active, candidate, expected_n):
    version = active["model_version"]
    current = releases / version
    if publish.sha256(current / "manifest.json") != active["manifest_sha256"]:
        raise common.StepError("Production manifest changed", code="invalid_production")
    weights = publish.sha256(current / "model.safetensors")
    publish.existing_release(current, version, weights)
    challenger = job / candidate["run"] / "crossencoder/model"
    if publish.sha256(challenger / "model.safetensors") != candidate["weights_sha256"]:
        raise common.StepError("Candidate changed", code="weights_mismatch")
    scores = matched_scores(current, challenger, expected_n)
    scores["passed"] = all(scores["candidate"][k] >= scores["production"][k] for k in (METRIC, "top1_accuracy"))
    return scores


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.gate", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--releases-root", required=True)
    parser.add_argument("--min-mrr-gain", required=True, type=float,
                        help="Minimum absolute MRR@5 improvement for every full run")
    parser.add_argument("--decision-path", required=True, help="KFP output parameter file: publish or skip_smoke")
    args = parser.parse_args(argv)
    log = common.setup_logging("gate", args.job_name)

    def body():
        if not probability(args.min_mrr_gain) or args.min_mrr_gain < MIN_GAIN:
            raise common.StepError("min_mrr_gain must be in [0.02, 1].", code="invalid_min_mrr_gain")
        job_path, job_uri = common.job_dir(args.runs_root, args.job_name)
        comparison = json.loads(Path(job_path, "comparison/comparison.json").read_text(encoding="utf-8"))
        runs = {run["run"]: run for run in comparison["runs"]}
        if set(runs) != set(RUNS) or len(comparison["runs"]) != len(RUNS):
            raise common.StepError("comparison.json does not list exactly the runs in runs.RUNS.", code="runs_mismatch")
        results = [run_result(runs[name], args.min_mrr_gain) for name in RUNS]
        failed = [r["run"] for r in results if not r["passed"]]
        run_kind = comparison["run_kind"]
        full = run_kind == "full"
        baseline = None
        if full:
            preflight = json.loads(Path(job_path, "check-data/inputs.json").read_text(encoding="utf-8"))
            expected_n = preflight["inputs"]["stats"]["evaluation"]
            if preflight["decision"] != "train" or expected_n <= 0 or any(
                r[stage].get("n") != expected_n for r in runs.values() for stage in ("before", "after")
            ):
                raise common.StepError("Missing or mismatched evaluation queries", code="unmatched_evaluation")
            if not failed and preflight["production"]:
                winner = max(results, key=lambda r: r["after"])
                releases = Path(common.fuse_path(args.releases_root, "releases_root"))
                baseline = compare_production(Path(job_path), releases, preflight["production"], winner, expected_n)
                if not baseline["passed"]:
                    failed.append(winner["run"])
        candidate = None if failed or not full else max(results, key=lambda r: r["after"])["run"]  # max keeps the first tie
        decision = "skip_smoke" if not full else ("blocked" if failed else "publish")
        record = {
            "pipeline_job": args.job_name, "run_kind": run_kind, "metric": METRIC,
            "min_mrr_gain": args.min_mrr_gain, "passed": not failed, "failed_runs": failed,
            "min_top1": MIN_TOP1, "matched_comparison": baseline,
            "candidate": candidate, "decision": decision, "runs": results,
        }
        output = Path(job_path, "gate")
        output.mkdir(exist_ok=False)
        (output / "gate.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        fields = {"gate_uri": f"{job_uri}/gate/gate.json", "run_kind": run_kind, "decision": decision,
                  "candidate": candidate, "failed_runs": failed, "min_mrr_gain": args.min_mrr_gain,
                  "gains": {r["run"]: round(r["gain"], 6) for r in results}}
        if failed and full:
            log.error("gate_failed", extra=fields)
            raise common.StepError(
                f"Promotion requirements failed for: {', '.join(failed)}. Nothing was published.",
                code="production_regression" if baseline else "quality_threshold_failed",
            )
        Path(args.decision_path).parent.mkdir(parents=True, exist_ok=True)
        Path(args.decision_path).write_text(decision, encoding="utf-8")
        if failed:
            log.warning("gate_smoke_below_threshold", extra=fields)
        else:
            log.info("gate_passed", extra=fields)
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512], "min_mrr_gain": args.min_mrr_gain}, body)


if __name__ == "__main__":
    sys.exit(main())
