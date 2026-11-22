"""Export a frozen cross-encoder checkpoint; runtime ordering policy is versioned separately."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil

from antagonist_ml.catalog import CATALOG, ROOT, SNAPSHOT
from configs.fred_catalog_schema import reranker_catalog_fingerprint

MODEL_FILES = (
    "config.json", "config_sentence_transformers.json", "model.safetensors",
    "modules.json", "sentence_bert_config.json", "tokenizer.json",
    "tokenizer_config.json",
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export(run: Path, output: Path):
    source = run / "crossencoder/model"
    training = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    signature = training["signature"]
    compatibility = training.get("retrieval_compatibility", training.get("current_rag_service", {}))
    reranker_fingerprint = reranker_catalog_fingerprint(SNAPSHOT)
    if (
        signature["catalog_sha256"] not in (CATALOG["fingerprint"], reranker_fingerprint)
        or signature["document_version"] != CATALOG["document_version"]
        or compatibility.get("embedding_revision") != CATALOG["embedding_revision"]
        or signature["max_length"] != 256
    ):
        raise ValueError("Experiment is incompatible with the current retrieval policy")
    if training.get("status", "complete") != "complete":
        raise ValueError("Training run is not complete")
    hashes = {name: sha(source / name) for name in MODEL_FILES}
    weight_hash = hashes["model.safetensors"]
    if weight_hash != training["trained_weights_sha256"]["crossencoder"]:
        raise ValueError("Checkpoint differs from the recorded trained weights")
    manifest = {
        "artifact_schema": 1,
        "task": "series_reranker",
        "model_version": f"cross-encoder-{weight_hash[:16]}",
        "files": hashes,
        "catalog_fingerprint": reranker_fingerprint,
        "embedding_revision": CATALOG["embedding_revision"],
        "document_version": CATALOG["document_version"],
        "max_length": 256,
        "max_candidates": 5,
        "score_type": "uncalibrated cross-encoder logit (higher ranks first)",
        "ranking_policy": "preserve-rule-matches-v1",
        "training": {
            "manifest_sha256": sha(run / "manifest.json"),
            "input_sha256": signature["input_sha256"],
            "model_revisions": training["model_revisions"],
            "seed": signature["seed"],
            "epochs": signature["epochs"],
            "queries": training["training_queries"],
            "run_kind": training.get("run_kind", "historical_full"),
        },
    }
    if output.exists():
        raise FileExistsError("Choose a new artifact directory; exports are immutable")
    output.mkdir(parents=True, exist_ok=False)
    for name, expected in hashes.items():
        shutil.copyfile(source / name, output / name)
        if sha(output / name) != expected:
            raise ValueError("Source changed during export")
    # Publish the manifest last. An interrupted export cannot load as an artifact.
    # Avoid directory renames, which can fail in Windows cloud-synced workspaces.
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/series-reranker-v1")
    args = parser.parse_args()
    manifest = export(args.run.resolve(), args.output.resolve())
    print(json.dumps({"output": str(args.output), "model_version": manifest["model_version"]}))
