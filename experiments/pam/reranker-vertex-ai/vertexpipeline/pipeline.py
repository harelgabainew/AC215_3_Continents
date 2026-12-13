"""Vertex AI Pipelines (KFP v2) definition for reranker training, gating and release.

``python pipeline.py`` compiles ``reranker_pipeline.yaml`` next to this file.
``python pipeline.py --check`` compiles to a temporary file and exits non-zero
when the committed specification differs.

Mirrors services/ere/vertexpipeline/pipeline.py. ``guard`` runs first and stops
the job if an older job of this pipeline is still active, so two jobs never
train or publish at once. After input validation, eligible jobs run six
trainers in parallel. The gate compares the winner with the confirmed model.
Publication registers approved exports and rolls RAG only for changed models.
Each component uses a literal image placeholder
that the Pulumi program in ../pulumi replaces with the pushed CPU or CUDA image
digest.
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
def guard(job_resource: str):
    """Fail if an older job of this pipeline has not finished (only the oldest active job runs)."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.guard"],
        args=["--job-resource", job_resource],
    )


@dsl.container_component
def check_data(runs_root: str, job_name: str, run_kind: str, releases_root: str,
               min_mrr_gain: float, decision: dsl.OutputPath(str)):
    """Validate the frozen data and decide whether training is necessary."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.check_data"],
        args=["--runs-root", runs_root, "--job-name", job_name, "--run-kind", run_kind,
              "--releases-root", releases_root, "--min-mrr-gain", min_mrr_gain, "--decision-path", decision],
    )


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


@dsl.container_component
def gate(runs_root: str, job_name: str, releases_root: str, min_mrr_gain: float, decision: dsl.OutputPath(str)):
    """Fail a full run unless every run improves MRR@5; write <run>/gate/gate.json and publish/skip_smoke."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.gate"],
        args=[
            "--runs-root", runs_root, "--job-name", job_name, "--min-mrr-gain", min_mrr_gain,
            "--releases-root", releases_root, "--decision-path", decision,
        ],
    )


@dsl.container_component
def publish(runs_root: str, job_name: str, job_resource: str, releases_root: str, rag_service: str, rag_url: str):
    """Export the gate's candidate, point current.json at it and start a RAG revision that loads it."""
    return dsl.ContainerSpec(
        image=CPU_IMAGE,
        command=["python", "-m", "reranker_pipeline_steps.publish"],
        args=["--runs-root", runs_root, "--job-name", job_name, "--releases-root", releases_root,
              "--rag-service", rag_service, "--rag-url", rag_url, "--job-resource", job_resource],
    )


def check_device(run_name, device):
    if RUNS[run_name]["device"] != device:
        raise ValueError(f"{run_name} is a {RUNS[run_name]['device']} run in runs.RUNS, not {device}")


def cpu_run(run_name, guarded, **params):
    check_device(run_name, "cpu")
    # train_reranker pins torch to four threads; eight vCPUs keep them on physical cores.
    return (train_cpu(run_name=run_name, **params).after(guarded)
            .set_display_name(run_name).set_cpu_limit("8").set_memory_limit("16G")
            .set_caching_options(False))


def gpu_run(run_name, guarded, **params):
    check_device(run_name, "cuda")
    return (train_gpu(run_name=run_name, **params).after(guarded)
            .set_display_name(run_name).set_cpu_limit("4").set_memory_limit("15G")
            .set_accelerator_type("NVIDIA_TESLA_T4").set_accelerator_limit(1)
            .set_caching_options(False))


@dsl.pipeline(
    name=PIPELINE_NAME,
    description="Check input quality and novelty, compare CPU and T4 runs, replay against production "
                "and register approved reranker releases for RAG.",
)
def reranker_comparison(
    runs_root: str, wandb_secret: str, releases_root: str, run_kind: str = "smoke", min_mrr_gain: float = 0.02,
    rag_service: str = "", rag_url: str = "",
):
    # Always validate the latest inputs, including on monthly runs.
    guarded = guard(job_resource=dsl.PIPELINE_JOB_RESOURCE_NAME_PLACEHOLDER)
    guarded.set_display_name("guard").set_cpu_limit("1").set_memory_limit("2G").set_caching_options(False)
    job = dsl.PIPELINE_JOB_NAME_PLACEHOLDER
    checked = check_data(runs_root=runs_root, job_name=job, run_kind=run_kind, releases_root=releases_root,
                         min_mrr_gain=min_mrr_gain).after(guarded)
    checked.set_display_name("check-data").set_cpu_limit("1").set_memory_limit("4G").set_caching_options(False)
    with dsl.If(checked.outputs["decision"] == "train", name="train-if-needed"):
        params = dict(runs_root=runs_root, job_name=job,
                      run_kind=run_kind, wandb_secret=wandb_secret, guarded=checked)
        trained = [
            cpu_run("cpu-3ep", **params),
            cpu_run("cpu-6ep", **params),
            cpu_run("cpu-3ep-repeat", **params),
            gpu_run("gpu-3ep", **params),
            gpu_run("gpu-6ep", **params),
            gpu_run("gpu-3ep-repeat", **params),
        ]
        compared = compare(runs_root=runs_root, job_name=job).after(*trained)
        compared.set_display_name("compare").set_cpu_limit("1").set_memory_limit("2G").set_caching_options(False)
        gated = gate(runs_root=runs_root, job_name=job, releases_root=releases_root, min_mrr_gain=min_mrr_gain).after(compared)
        gated.set_display_name("gate").set_cpu_limit("4").set_memory_limit("12G").set_caching_options(False)
        # Smoke runs pass through the gate (decision skip_smoke) but never publish.
        with dsl.If(gated.outputs["decision"] == "publish", name="publish-if-full-run"):
            published = publish(runs_root=runs_root, job_name=job, job_resource=dsl.PIPELINE_JOB_RESOURCE_NAME_PLACEHOLDER,
                                releases_root=releases_root, rag_service=rag_service, rag_url=rag_url)
            published.set_display_name("publish").set_cpu_limit("1").set_memory_limit("2G").set_caching_options(False)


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
