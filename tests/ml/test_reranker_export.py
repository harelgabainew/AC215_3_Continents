# Exporting reranker weights with a manifest.
"""Artifact export never mutates experiments or overwrites existing versions."""

import hashlib
import json

import pytest

from antagonist_ml.catalog import CATALOG, SNAPSHOT
from antagonist_ml.training.export_reranker import MODEL_FILES, export
from configs.fred_catalog_schema import reranker_catalog_fingerprint


@pytest.fixture
def experiment(tmp_path):
    run = tmp_path / "run"
    source = run / "crossencoder/model"
    source.mkdir(parents=True)
    for name in MODEL_FILES:
        (source / name).write_bytes(name.encode())
    training = {
        "signature": {"catalog_sha256": CATALOG["fingerprint"],
                      "document_version": CATALOG["document_version"], "max_length": 256,
                      "input_sha256": {"training.jsonl": "fixture"}, "seed": 42, "epochs": 3},
        "current_rag_service": {"embedding_revision": CATALOG["embedding_revision"]},
        "trained_weights_sha256": {"crossencoder": hashlib.sha256((source / "model.safetensors").read_bytes()).hexdigest()},
        "model_revisions": {"model": "pinned"}, "training_queries": 10,
    }
    (run / "manifest.json").write_text(json.dumps(training))
    return run


def test_export_copies_complete_checkpoint_and_publishes_manifest(experiment, tmp_path):
    output = tmp_path / "export"
    manifest = export(experiment, output)
    assert set(manifest["files"]) == set(MODEL_FILES)
    assert manifest["training"]["seed"] == 42
    for name in MODEL_FILES:
        assert (output / name).read_bytes() == (experiment / "crossencoder/model" / name).read_bytes()
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == manifest["files"][name]
    assert json.loads((output / "manifest.json").read_text()) == manifest
    with pytest.raises(FileExistsError):
        export(experiment, output)


def test_export_rejects_changed_weights_before_creating_output(experiment, tmp_path):
    (experiment / "crossencoder/model/model.safetensors").write_bytes(b"changed")
    with pytest.raises(ValueError, match="weights"):
        export(experiment, tmp_path / "export")
    assert not (tmp_path / "export").exists()


def test_export_rejects_incompatible_training_catalog(experiment, tmp_path):
    file = experiment / "manifest.json"
    manifest = json.loads(file.read_text())
    manifest["signature"]["catalog_sha256"] = "old"
    file.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="incompatible"):
        export(experiment, tmp_path / "export")


def test_export_accepts_training_on_provider_snapshot_without_stock_flow(experiment, tmp_path):
    file = experiment / "manifest.json"
    training = json.loads(file.read_text())
    provider_digest = reranker_catalog_fingerprint(SNAPSHOT)
    training["signature"]["catalog_sha256"] = provider_digest
    file.write_text(json.dumps(training))
    exported = export(experiment, tmp_path / "export")
    assert exported["catalog_fingerprint"] == provider_digest
    assert exported["training"]["manifest_sha256"] == hashlib.sha256(file.read_bytes()).hexdigest()


@pytest.mark.parametrize("issue", [None, "embedding", "incomplete"])
def test_export_accepts_standalone_training_only_when_compatible_and_complete(experiment, tmp_path, issue):
    file = experiment / "manifest.json"
    manifest = json.loads(file.read_text())
    manifest["retrieval_compatibility"] = manifest.pop("current_rag_service")
    manifest["status"] = "complete"
    if issue == "embedding":
        manifest["retrieval_compatibility"]["embedding_revision"] = "different"
    elif issue == "incomplete":
        manifest["status"] = "started"
    file.write_text(json.dumps(manifest))
    output = tmp_path / "export"
    if issue:
        with pytest.raises(ValueError):
            export(experiment, output)
        assert not output.exists()
    else:
        assert export(experiment, output)["training"]["queries"] == 10
