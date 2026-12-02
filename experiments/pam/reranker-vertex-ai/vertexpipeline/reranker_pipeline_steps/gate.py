"""Release gate after compare: every run must improve MRR@5, then pick one run to publish.

Reads <runs_root>/<job_name>/comparison/comparison.json and writes
<runs_root>/<job_name>/gate/gate.json. A run whose MRR@5 after training does not
beat its MRR@5 before training by more than --min-mrr-gain fails the step with
error code ``mrr_not_improved``, logged at ERROR severity, so the pipeline stops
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

from . import common
from .runs import RUNS

METRIC = "mrr_at_5"


def run_result(run, min_gain):
    before, after = run["before"].get(METRIC), run["after"].get(METRIC)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (before, after)):
        raise common.StepError(f"Run {run['run']} has no finite {METRIC} before and after training.",
                               code="metric_missing")
    # Rounded so float artifacts (0.89 - 0.88 = 0.010000000000000009) cannot pass a threshold they equal.
    gain = round(after - before, 9)
    return {"run": run["run"], "before": before, "after": after, "gain": gain, "passed": gain > min_gain,
            "evaluation_queries": run["after"].get("n"), "weights_sha256": run["weights_sha256"]}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.gate", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--min-mrr-gain", required=True, type=float,
                        help="Each run's MRR@5 gain must be strictly greater than this (0 = any improvement)")
    parser.add_argument("--decision-path", required=True, help="KFP output parameter file: publish or skip_smoke")
    args = parser.parse_args(argv)
    log = common.setup_logging("gate", args.job_name)

    def body():
        if not math.isfinite(args.min_mrr_gain) or args.min_mrr_gain < 0:
            raise common.StepError("min_mrr_gain must be a finite number of at least 0.", code="invalid_min_mrr_gain")
        job_path, job_uri = common.job_dir(args.runs_root, args.job_name)
        comparison = json.loads(Path(job_path, "comparison/comparison.json").read_text(encoding="utf-8"))
        runs = {run["run"]: run for run in comparison["runs"]}
        if set(runs) != set(RUNS):
            raise common.StepError("comparison.json does not list exactly the runs in runs.RUNS.", code="runs_mismatch")
        results = [run_result(runs[name], args.min_mrr_gain) for name in RUNS]
        failed = [r["run"] for r in results if not r["passed"]]
        run_kind = comparison["run_kind"]
        full = run_kind == "full"
        candidate = None if failed or not full else max(results, key=lambda r: r["after"])["run"]  # max keeps the first tie
        decision = "skip_smoke" if not full else ("blocked" if failed else "publish")
        record = {
            "pipeline_job": args.job_name, "run_kind": run_kind, "metric": METRIC,
            "min_mrr_gain": args.min_mrr_gain, "passed": not failed, "failed_runs": failed,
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
                f"MRR@5 did not improve by more than {args.min_mrr_gain} for: {', '.join(failed)}. Nothing was published.",
                code="mrr_not_improved",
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
