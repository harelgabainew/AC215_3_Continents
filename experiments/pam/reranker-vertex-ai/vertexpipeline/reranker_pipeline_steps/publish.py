"""Publish the gate's candidate as a RAG-service reranker release.

Runs only after gate.py writes decision ``publish``. Steps:
1. Read <runs_root>/<job_name>/gate/gate.json and check the candidate's weights
   against the SHA-256 in its manifest and in the gate record.
2. Export the run with antagonist_ml.training.export_reranker.export, the same
   exporter that produced the approved series-reranker-v1. It refuses runs whose
   catalog, document version or embedding revision do not match the current
   retrieval policy, and writes the manifest that services/rag_api validates.
   The export lands in <releases_root>/<model_version>/.
3. Write <releases_root>/published/<job_name>.json, then <releases_root>/current.json
   last. The RAG service polls current.json and loads the release it names.

Release layout (the contract services/rag_api/reranker_release.py reads):

    <releases_root>/<model_version>/{8 files below}
    <releases_root>/current.json = {"schema": 1, "model_version", "manifest_sha256",
        "prefix": <model_version>, "files": [...], "pipeline_job", "candidate",
        "mrr_at_5_before", "mrr_at_5_after", "published_at"}

Releases are immutable: an existing <model_version>/ is reused only when its
manifest matches the candidate's weights.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

from . import common

POINTER_SCHEMA = 1
# export_reranker.MODEL_FILES plus the manifest; the RAG service accepts exactly these.
RELEASE_FILES = (
    "config.json", "config_sentence_transformers.json", "model.safetensors",
    "modules.json", "sentence_bert_config.json", "tokenizer.json",
    "tokenizer_config.json", "manifest.json",
)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def existing_release(path, version, weights):
    """Manifest of an earlier export of the same weights, or a StepError if it is not one."""
    manifest_path = path / "manifest.json"
    if not manifest_path.is_file():
        raise common.StepError(f"{version}/ exists without a manifest (an interrupted export); remove it and rerun.",
                               code="release_incomplete")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.get("files", {})
    if manifest.get("model_version") != version or files.get("model.safetensors") != weights:
        raise common.StepError(f"{version}/ holds a different model.", code="release_conflict")
    if any(sha256(path / name) != expected for name, expected in files.items()):
        raise common.StepError(f"{version}/ files do not match their manifest.", code="release_corrupt")
    return manifest


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.publish", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--releases-root", required=True, help="gs://BUCKET[/path] the RAG service reads; no trailing slash")
    args = parser.parse_args(argv)
    log = common.setup_logging("publish", args.job_name)

    def body():
        job_path, _ = common.job_dir(args.runs_root, args.job_name)
        releases = Path(common.fuse_path(args.releases_root))
        gate = json.loads(Path(job_path, "gate/gate.json").read_text(encoding="utf-8"))
        candidate = gate.get("candidate")
        if not gate.get("passed") or gate.get("decision") != "publish" or not candidate:
            raise common.StepError("The gate did not approve a release.", code="gate_not_passed")
        run = Path(job_path, candidate)
        manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        gated = {r["run"]: r for r in gate["runs"]}[candidate]
        weights = sha256(run / "crossencoder/model/model.safetensors")
        if not manifest["trained_weights_sha256"]["crossencoder"] == gated["weights_sha256"] == weights:
            raise common.StepError(f"Weights of {candidate} do not match the manifest and gate record.",
                                   code="weights_mismatch")
        version = f"cross-encoder-{weights[:16]}"
        output = releases / version

        if output.exists():
            release = existing_release(output, version, weights)
            reused = True
        else:
            from antagonist_ml.training import export_reranker

            try:
                release = export_reranker.export(run, output)
            except ValueError as exc:
                # e.g. "Experiment is incompatible with the current retrieval policy"
                raise common.StepError(f"Export refused {candidate}: {exc}", code="export_refused") from None
            reused = False
        if sorted(list(release["files"]) + ["manifest.json"]) != sorted(RELEASE_FILES):
            raise common.StepError("The export's file set is not the RAG service's allowlist.", code="release_files")

        pointer = {
            "schema": POINTER_SCHEMA,
            "model_version": version,
            "manifest_sha256": sha256(output / "manifest.json"),
            "prefix": version,
            "files": list(RELEASE_FILES),
            "pipeline_job": args.job_name,
            "candidate": candidate,
            "mrr_at_5_before": gated["before"],
            "mrr_at_5_after": gated["after"],
            "published_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        }
        write_json(releases / "published" / f"{args.job_name}.json", pointer)
        # Last: the RAG service reads only this object to decide what to load.
        write_json(releases / "current.json", pointer)
        log.info("release_published", extra={
            "release_uri": f"{args.releases_root}/{version}", "model_version": version, "candidate": candidate,
            "manifest_sha256": pointer["manifest_sha256"], "reused_export": reused,
            "mrr_at_5_before": gated["before"], "mrr_at_5_after": gated["after"],
        })
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512], "releases_root": args.releases_root[:512]}, body)


if __name__ == "__main__":
    sys.exit(main())
