"""Compare the six runs of a pipeline job into <runs_root>/<job_name>/comparison.

Writes comparison.json and comparison.md. Noise pairs show how far two identical
runs differ; an epoch or device difference inside that range is not evidence.
"""

import argparse
import json
from pathlib import Path
import sys

from . import common
from .runs import PAIRS, RUNS

METRICS = ("top1_accuracy", "mrr_at_5", "hit_at_5", "recall_at_5")


def load_run(path):
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "complete":
        raise common.StepError(f"Run {path.name} is not complete.", code="run_incomplete")
    evaluation = json.loads((path / "evaluation.json").read_text(encoding="utf-8"))
    training = json.loads((path / "crossencoder/training.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (path / "evaluation.predictions.jsonl").read_text(encoding="utf-8").splitlines()]
    return {
        "manifest": manifest,
        "evaluation": evaluation,
        "train_loss": training["metrics"].get("train_loss"),
        "top1": {row["id"]: row["after"][0]["series_id"] if row["after"] else None for row in rows},
        "targets": {row["id"]: set(row["target"]) for row in rows},
    }


def run_summary(name, run):
    manifest = run["manifest"]
    return {
        "run": name,
        "device": manifest["device"],
        "accelerator": manifest["accelerator"],
        "epochs": manifest["signature"]["epochs"],
        "run_kind": manifest["run_kind"],
        "training_seconds": manifest["training_seconds"],
        "train_loss": run["train_loss"],
        "before": run["evaluation"]["before"],
        "after": run["evaluation"]["after"],
        "weights_sha256": manifest["trained_weights_sha256"]["crossencoder"],
        "wandb_url": manifest["wandb"]["url"],
    }


def pair_summary(question, base_name, other_name, runs):
    base, other = runs[base_name], runs[other_name]
    if base["top1"].keys() != other["top1"].keys():
        raise common.StepError(f"{base_name} and {other_name} evaluated different queries.", code="query_mismatch")
    right = lambda run, key: run["top1"][key] in run["targets"][key]
    keys = sorted(base["top1"])
    return {
        "question": question,
        "baseline": base_name,
        "compared": other_name,
        "weights_identical": base["manifest"]["trained_weights_sha256"] == other["manifest"]["trained_weights_sha256"],
        "after_delta": {m: other["evaluation"]["after"][m] - base["evaluation"]["after"][m] for m in METRICS},
        "queries": len(keys),
        "top1_changed": sum(base["top1"][k] != other["top1"][k] for k in keys),
        "top1_fixed": sum(not right(base, k) and right(other, k) for k in keys),
        "top1_broken": sum(right(base, k) and not right(other, k) for k in keys),
    }


def markdown(job_name, run_kind, runs, pairs):
    lines = [
        f"# Reranker comparison: `{job_name}` ({run_kind})", "",
        "| Run | Device | Epochs | Seconds | Train loss | Top-1 before | Top-1 after | MRR@5 after | Weights SHA-256 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {r['run']} | {r['accelerator'] or r['device']} | {r['epochs']} | {r['training_seconds']:.1f} | "
        f"{r['train_loss']:.4f} | {r['before']['top1_accuracy']:.4f} | {r['after']['top1_accuracy']:.4f} | "
        f"{r['after']['mrr_at_5']:.4f} | `{r['weights_sha256'][:12]}` |"
        for r in runs
    ]
    lines += [
        "", "| Question | Baseline → compared | Same weights | Δ top-1 | Δ MRR@5 | Top-1 changed | Fixed | Broken |",
        "|---|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {p['question']} | {p['baseline']} → {p['compared']} | {'yes' if p['weights_identical'] else 'no'} | "
        f"{p['after_delta']['top1_accuracy']:+.4f} | {p['after_delta']['mrr_at_5']:+.4f} | "
        f"{p['top1_changed']}/{p['queries']} | {p['top1_fixed']} | {p['top1_broken']} |"
        for p in pairs
    ]
    lines += ["", "Metrics are on reused development rows. Read epoch and device deltas against the noise rows."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.compare", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    args = parser.parse_args(argv)
    log = common.setup_logging("compare", args.job_name)

    def body():
        job_path, job_uri = common.job_dir(args.runs_root, args.job_name)
        runs = {name: load_run(Path(job_path, name)) for name in RUNS}
        run_kinds = {run["manifest"]["run_kind"] for run in runs.values()}
        if len(run_kinds) != 1:
            raise common.StepError("The runs mix smoke and full training.", code="run_kind_mismatch")
        run_kind = run_kinds.pop()
        summaries = [run_summary(name, runs[name]) for name in RUNS]
        pairs = [pair_summary(question, base, other, runs) for question, base, other in PAIRS]
        output = Path(job_path, "comparison")
        output.mkdir(exist_ok=False)
        (output / "comparison.json").write_text(json.dumps(
            {"pipeline_job": args.job_name, "run_kind": run_kind, "runs": summaries, "pairs": pairs}, indent=2,
        ) + "\n", encoding="utf-8")
        (output / "comparison.md").write_text(markdown(args.job_name, run_kind, summaries, pairs), encoding="utf-8")
        log.info("comparison_written", extra={"comparison_uri": f"{job_uri}/comparison", "run_kind": run_kind, "pairs": pairs})
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512]}, body)


if __name__ == "__main__":
    sys.exit(main())
