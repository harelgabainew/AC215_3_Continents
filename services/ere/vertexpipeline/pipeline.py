"""Vertex AI Pipelines (KFP v2) definition for a new ERE report bundle.

``python pipeline.py`` compiles ``ere_pipeline.yaml`` next to this file.
``python pipeline.py --check`` compiles to a temporary file and exits non-zero
when the committed specification differs.

This file only wires the steps together. The step code lives in
``ere_pipeline_steps/`` and runs as ``python -m ere_pipeline_steps.<step>`` in the
``ml/Dockerfile`` target ``ere-pipeline`` (the ``ere`` image plus that package).
The image placeholder is replaced with the pushed digest by ``services/ere/pulumi``.
"""

import argparse
from pathlib import Path
import sys
import tempfile

from kfp import compiler, dsl


PIPELINE_NAME = "ere-bundle"
IMAGE = "__ERE_PIPELINE_IMAGE__"
SPEC_PATH = Path(__file__).resolve().with_name("ere_pipeline.yaml")


@dsl.container_component
def snapshot(bundle_root: str, job_name: str, vintage: str, fred_secret: str):
    """Fetch FRED histories at a pinned vintage into <run>/history."""
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "ere_pipeline_steps.snapshot"],
        args=[
            "--bundle-root", bundle_root, "--job-name", job_name,
            "--vintage", vintage, "--fred-secret", fred_secret,
        ],
    )


@dsl.container_component
def select(bundle_root: str, job_name: str):
    """Run predictor selection on the frozen snapshot into <run>/selection."""
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "ere_pipeline_steps.select"],
        args=["--bundle-root", bundle_root, "--job-name", job_name],
    )


@dsl.container_component
def validate(bundle_root: str, job_name: str):
    """Load the written bundle with the service validator and log a summary."""
    return dsl.ContainerSpec(
        image=IMAGE,
        command=["python", "-m", "ere_pipeline_steps.validate"],
        args=["--bundle-root", bundle_root, "--job-name", job_name],
    )


@dsl.pipeline(
    name=PIPELINE_NAME,
    description="New ERE report bundle from a pinned FRED vintage; never promoted automatically.",
)
def ere_bundle(bundle_root: str, fred_secret: str, vintage: str = "2026-11-05"):
    job_name = dsl.PIPELINE_JOB_NAME_PLACEHOLDER
    fetched = snapshot(
        bundle_root=bundle_root, job_name=job_name, vintage=vintage, fred_secret=fred_secret
    )
    fetched.set_display_name("snapshot").set_cpu_limit("1").set_memory_limit("2G")
    selected = select(bundle_root=bundle_root, job_name=job_name).after(fetched)
    selected.set_display_name("select").set_cpu_limit("2").set_memory_limit("4G")
    checked = validate(bundle_root=bundle_root, job_name=job_name).after(selected)
    checked.set_display_name("validate").set_cpu_limit("1").set_memory_limit("2G")
    for task in (fetched, selected, checked):
        # FRED data and run directories must never be reused from a cache.
        task.set_caching_options(False)


def compile_to(path):
    compiler.Compiler().compile(pipeline_func=ere_bundle, package_path=str(path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="Fail if ere_pipeline.yaml is stale.")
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
