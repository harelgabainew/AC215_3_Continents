"""Train one named run into <runs_root>/<job_name>/<run_name> and log it to W&B."""

import argparse
import os
import sys
import time

from . import common
from .runs import RUNS


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.train", description=__doc__)
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory, W&B group)")
    parser.add_argument("--run-name", required=True, choices=sorted(RUNS), help="Run from runs.RUNS")
    parser.add_argument("--run-kind", required=True, choices=["smoke", "full"])
    parser.add_argument("--image", required=True, help="This step's image digest; recorded in the manifest")
    parser.add_argument("--wandb-secret", required=True, help="projects/P/secrets/S/versions/latest")
    args = parser.parse_args(argv)
    log = common.setup_logging("train", args.job_name)

    def body():
        job_path, job_uri = common.job_dir(args.runs_root, args.job_name)
        run = RUNS[args.run_name]
        # wandb reads the key from the environment; it is never logged.
        os.environ["WANDB_API_KEY"] = common.read_secret(args.wandb_secret)
        os.environ["WANDB_RUN_GROUP"] = args.job_name
        log.info("wandb_key_loaded", extra={"wandb_secret": args.wandb_secret})

        import train_reranker

        fields = {"output_uri": f"{job_uri}/{args.run_name}", "run_kind": args.run_kind, **run}
        argv = [
            "--output", f"{job_path}/{args.run_name}", "--device", run["device"], "--epochs", str(run["epochs"]),
            "--image", args.image, "--local-files-only", *(["--smoke"] if args.run_kind == "smoke" else []),
        ]
        log.info("training_started", extra=fields)
        started = time.perf_counter()
        try:
            train_reranker.main(argv)
        except SystemExit as exc:
            # argparse errors: an existing run directory or unavailable CUDA.
            raise common.StepError("The training script rejected the run.", code="training_rejected",
                                   exit_code=exc.code if isinstance(exc.code, int) and exc.code else 1) from None
        log.info("training_completed", extra={**fields, "duration_ms": common.elapsed_ms(started)})
        return 0

    return common.run_step(log, {
        "runs_root": args.runs_root[:512], "run_name": args.run_name, "run_kind": args.run_kind,
        "image": args.image[:512], "wandb_secret": common.secret_name_field(args.wandb_secret),
    }, body)


if __name__ == "__main__":
    sys.exit(main())
