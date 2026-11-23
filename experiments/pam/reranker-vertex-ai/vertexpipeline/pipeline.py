"""Vertex AI Pipelines (KFP v2) definition for the reranker epoch/device comparison.

``python pipeline.py`` compiles ``reranker_pipeline.yaml`` next to this file.
``python pipeline.py --check`` compiles to a temporary file and exits non-zero
when the committed specification differs.

Mirrors services/ere/vertexpipeline/pipeline.py. Six training runs (runs.RUNS)
run in parallel, then ``compare`` reads them. Each component uses a literal
image placeholder that the Pulumi program in ../pulumi replaces with the pushed
CPU or CUDA image digest.
"""

import argparse
from pathlib import Path
import sys
import tempfile

from kfp import compiler, dsl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reranker_pipeline_steps.runs import RUNS  # noqa: E402


PIPELINE_NAME = "reranker-vertex-ai"
CPU_IMAGE = "__RERANKER_CPU_IMAGE__"
GPU_IMAGE = "__RERANKER_GPU_IMAGE__"
SPEC_PATH = Path(__file__).resolve().with_name("reranker_pipeline.yaml")


@dsl.container_component
def train_cpu(runs_root: str, job_name: str, run_name: str, run_kind: str, wandb_secret: str):
    """Train one CPU run into <run>/<run_name>."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.train"],
        args=[
            "--runs-root", runs_root, "--job-name", job_name, "--run-name", run_name,
            "--run-kind", run_kind, "--image", CPU_IMAGE, "--wandb-secret", wandb_secret,
        ],
    )


@dsl.container_component
def train_gpu(runs_root: str, job_name: str, run_name: str, run_kind: str, wandb_secret: str):
    """Train one CUDA run into <run>/<run_name>."""
    return dsl.ContainerSpec(
        image=GPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.train"],
        args=[
            "--runs-root", runs_root, "--job-name", job_name, "--run-name", run_name,
            "--run-kind", run_kind, "--image", GPU_IMAGE, "--wandb-secret", wandb_secret,
        ],
    )


@dsl.container_component
def compare(runs_root: str, job_name: str):
    """Write <run>/comparison/{comparison.json,comparison.md} from the six runs."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.compare"],
        args=["--runs-root", runs_root, "--job-name", job_name],
    )


def check_device(run_name, device):
    if RUNS[run_name]["device"] != device:
        raise ValueError(f"{run_name} is a {RUNS[run_name]['device']} run in runs.RUNS, not {device}")


def cpu_run(run_name, **params):
    check_device(run_name, "cpu")
    # train_reranker pins torch to four threads; eight vCPUs keep them on physical cores.
    return (train_cpu(run_name=run_name, **params)
            .set_display_name(run_name).set_cpu_limit("8").set_memory_limit("16G")
            .set_caching_options(False))


def gpu_run(run_name, **params):
    check_device(run_name, "cuda")
    return (train_gpu(run_name=run_name, **params)
            .set_display_name(run_name).set_cpu_limit("4").set_memory_limit("15G")
            .set_accelerator_type("NVIDIA_TESLA_T4").set_accelerator_limit(1)
            .set_caching_options(False))


@dsl.pipeline(
    name=PIPELINE_NAME,
    description="Reranker training: 3 vs 6 epochs, CPU vs T4, each with a noise repeat; never promoted.",
)
def reranker_comparison(runs_root: str, wandb_secret: str, run_kind: str = "smoke"):
    # Caching is off: run directories are immutable and every run must train.
    params = dict(runs_root=runs_root, job_name=dsl.PIPELINE_JOB_NAME_PLACEHOLDER,
                  run_kind=run_kind, wandb_secret=wandb_secret)
    trained = [
        cpu_run("cpu-3ep", **params),
        cpu_run("cpu-6ep", **params),
        cpu_run("cpu-3ep-repeat", **params),
        gpu_run("gpu-3ep", **params),
        gpu_run("gpu-6ep", **params),
        gpu_run("gpu-3ep-repeat", **params),
    ]
    compared = compare(runs_root=runs_root, job_name=dsl.PIPELINE_JOB_NAME_PLACEHOLDER).after(*trained)
    compared.set_display_name("compare").set_cpu_limit("1").set_memory_limit("2G").set_caching_options(False)


def compile_to(path):
    compiler.Compiler().compile(pipeline_func=reranker_comparison, package_path=str(path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="Fail if reranker_pipeline.yaml is stale.")
    args = parser.parse_args(argv)
    if not args.check:
        compile_to(SPEC_PATH)
        print(f"Wrote {SPEC_PATH}")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp, SPEC_PATH.name)
        compile_to(fresh)
        if not SPEC_PATH.is_file() or fresh.read_bytes() != SPEC_PATH.read_bytes():
            print(f"{SPEC_PATH.name} is stale; run python pipeline.py and commit the result.", file=sys.stderr)
            return 1
    print(f"{SPEC_PATH.name} is up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
