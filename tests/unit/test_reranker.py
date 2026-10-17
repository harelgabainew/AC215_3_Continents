"""No model downloads: artifact validation, ranking policy and shadow isolation."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
from threading import Event
from unittest.mock import Mock, patch

import numpy as np
import pytest

from services.rag_api.catalog import FINGERPRINT
from services.rag_api.chunking import DOCUMENT_VERSION
from services.rag_api.reranker import SeriesReranker, ShadowReranker, validate_artifact


def records(count=5):
    return [{"id": f"S{i}", "document": f"Original chunk {i}", "chunk_id": f"S{i}#0",
             "match_type": "semantic", "distance": i / 10} for i in range(count)]


def scorer(scores):
    model = Mock()
    model.predict.return_value = np.array(scores)
    return SeriesReranker(model, {"model_version": "test", "max_candidates": 5})


@pytest.fixture
def artifact(tmp_path):
    names = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"]
    for name in names:
        (tmp_path / name).write_bytes(b"fixture")
    files = {name: hashlib.sha256((tmp_path / name).read_bytes()).hexdigest() for name in names}
    manifest = {
        "artifact_schema": 1, "task": "series_reranker", "files": files,
        "model_version": f"cross-encoder-{files['model.safetensors'][:16]}",
        "catalog_fingerprint": FINGERPRINT, "embedding_revision": "encoder",
        "document_version": DOCUMENT_VERSION, "max_length": 256, "max_candidates": 5,
        "ranking_policy": "preserve-rule-matches-v1",
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    return tmp_path, manifest


def test_complete_artifact_hashes_are_checked(artifact):
    path, manifest = artifact
    assert validate_artifact(path, "encoder") == manifest
    (path / "tokenizer.json").write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        validate_artifact(path, "encoder")


@pytest.mark.parametrize("field,value", [
    ("catalog_fingerprint", "old"), ("document_version", "old"),
    ("embedding_revision", "old"), ("max_length", 128), ("max_candidates", 20),
    ("model_version", "wrong"), ("ranking_policy", "unrestricted"),
])
def test_incompatible_manifest_is_rejected(artifact, field, value):
    path, manifest = artifact
    manifest[field] = value
    (path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        validate_artifact(path, "encoder")


def test_unrecorded_files_and_path_traversal_are_rejected(artifact):
    path, manifest = artifact
    (path / "extra.json").write_text("{}")
    with pytest.raises(ValueError, match="Unrecorded"):
        validate_artifact(path, "encoder")
    manifest["files"]["../outside.json"] = "untrusted"
    (path / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="filename"):
        validate_artifact(path, "encoder")


def test_scoring_preserves_records_rule_priority_ties_and_tail():
    rows = records(7)
    rows[0]["match_type"] = "reviewed_alias"
    original = deepcopy(rows)
    ranker = scorer([-100, 0, 5, 5, 1])
    result = ranker.rank("claim", rows)
    assert result["proposed_order"] == ["S0", "S2", "S3", "S4", "S1", "S5", "S6"]
    assert rows == original
    assert set(result["proposed_order"]) == set(result["original_order"])
    ranker.model.predict.assert_called_once_with(
        [["claim", row["document"]] for row in rows[:5]], batch_size=5, show_progress_bar=False
    )


@pytest.mark.parametrize("count", [0, 1])
def test_empty_and_single_candidates_skip_scoring(count):
    ranker = scorer([])
    assert ranker.rank("claim", records(count))["proposed_order"] == [f"S{i}" for i in range(count)]
    ranker.model.predict.assert_not_called()


@pytest.mark.parametrize("scores", [[1], [1, float("nan")], [1, float("inf")]])
def test_invalid_model_outputs_are_rejected(scores):
    with pytest.raises(ValueError, match="scores"):
        scorer(scores).rank("claim", records(2))


def test_duplicate_or_missing_documents_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        scorer([1, 2]).rank("claim", records(1) * 2)
    rows = records(2)
    rows[0]["document"] = ""
    with pytest.raises(ValueError, match="document"):
        scorer([1, 2]).rank("claim", rows)


def test_off_does_not_load_a_model():
    with patch.dict("os.environ", {"RERANKER_MODE": "off"}), patch.object(SeriesReranker, "load") as load:
        shadow = ShadowReranker.from_env("encoder")
    load.assert_not_called()
    assert shadow.status()["mode"] == "off"


def test_load_failure_is_visible_but_optional(caplog):
    with patch.dict("os.environ", {"RERANKER_MODE": "shadow", "RERANKER_MODEL_PATH": "/missing"}):
        shadow = ShadowReranker.from_env("encoder")
    assert shadow.status()["available"] is False
    assert shadow.status()["error_type"] == "FileNotFoundError"
    assert shadow.observe("claim", records()) is None
    assert "/missing" not in caplog.text


def test_active_mode_is_not_silently_enabled():
    with pytest.raises(ValueError, match="off or shadow"):
        ShadowReranker("active")


def test_shadow_failure_does_not_mutate_records_or_log_claim(caplog):
    ranker = scorer([1, 2])
    ranker.model.predict.side_effect = RuntimeError("private input")
    shadow = ShadowReranker("shadow", ranker)
    rows = records(2)
    with caplog.at_level("INFO", logger="uvicorn.error.reranker"):
        event = shadow.observe("private claim", rows)
    assert event["outcome"] == "failed"
    assert shadow.status()["counts"] == {"failed": 1}
    assert rows == records(2)
    assert "private" not in caplog.text


def test_shadow_skips_semantic_evaluation_and_singletons():
    ranker = scorer([])
    shadow = ShadowReranker("shadow", ranker)
    shadow.observe("claim", records(), semantic_only=True)
    shadow.observe("claim", records(1))
    assert shadow.status()["counts"] == {"skipped": 2}
    ranker.model.predict.assert_not_called()


def test_overlapping_requests_do_not_queue_shadow_inference():
    started, release = Event(), Event()
    ranker = scorer([1, 2])

    def slow_predict(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return np.array([1, 2])

    ranker.model.predict.side_effect = slow_predict
    shadow = ShadowReranker("shadow", ranker)
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(shadow.observe, "claim", records(2))
        try:
            assert started.wait(5)
            assert shadow.observe("another claim", records(2)) is None
        finally:
            release.set()
        assert running.result()["outcome"] == "compared"
    assert shadow.status()["counts"] == {"busy": 1, "compared": 1}
