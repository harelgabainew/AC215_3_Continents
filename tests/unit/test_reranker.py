"""No model downloads: artifact validation, ranking policy, shadow isolation,
Cloud Storage release swaps and the refresh route (fake bucket, metadata server
and vector store; no network)."""

import base64
import hashlib
import io
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import numpy as np
import pytest
from fastapi.testclient import TestClient

from configs.fred_catalog_schema import reranker_catalog_fingerprint
from services.rag_api import reranker_release
from services.rag_api.api import app
from services.rag_api.catalog import RERANKER_CATALOG_FINGERPRINT, SNAPSHOT
from services.rag_api.chunking import DOCUMENT_VERSION
from services.rag_api.ranking_policy import (
    POLICY_VERSION,
    dollar_basis,
    dollar_mismatch_penalties,
)
from services.rag_api.reranker import (
    CandidateReranker,
    SeriesReranker,
    validate_artifact,
)
from services.rag_api.reranker_release import (
    RELEASE_FILES,
    GcsReader,
    ReleaseError,
    ReleaseLoader,
    parse_invokers,
    parse_pointer,
    parse_release_uri,
    verified_caller,
)


def records(count=5):
    return [
        {
            "id": f"S{i}",
            "document": f"Original chunk {i}",
            "chunk_id": f"S{i}#0",
            "match_type": "semantic",
            "distance": i / 10,
        }
        for i in range(count)
    ]


def scorer(scores):
    model = Mock()
    model.predict.return_value = np.array(scores)
    return SeriesReranker(model, {"model_version": "test", "max_candidates": 5})


@pytest.fixture
def artifact(tmp_path):
    names = [
        "config.json",
        "model.safetensors",
        "tokenizer.json",
        "tokenizer_config.json",
    ]
    for name in names:
        (tmp_path / name).write_bytes(b"fixture")
    files = {
        name: hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
        for name in names
    }
    manifest = {
        "artifact_schema": 1,
        "task": "series_reranker",
        "files": files,
        "model_version": f"cross-encoder-{files['model.safetensors'][:16]}",
        "catalog_fingerprint": RERANKER_CATALOG_FINGERPRINT,
        "embedding_revision": "encoder",
        "document_version": DOCUMENT_VERSION,
        "max_length": 256,
        "max_candidates": 5,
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


def test_stock_flow_edit_does_not_invalidate_reranker_but_title_edit_does(artifact):
    path, manifest = artifact
    snapshot = deepcopy(SNAPSHOT)
    row = snapshot["series"][0]
    row["stock_flow"] = "flow" if row["stock_flow"] == "stock" else "stock"
    with patch(
        "services.rag_api.reranker.RERANKER_CATALOG_FINGERPRINT",
        reranker_catalog_fingerprint(snapshot),
    ):
        assert validate_artifact(path, "encoder") == manifest
    row["title"] += " (revised)"
    with (
        patch(
            "services.rag_api.reranker.RERANKER_CATALOG_FINGERPRINT",
            reranker_catalog_fingerprint(snapshot),
        ),
        pytest.raises(ValueError, match="Incompatible"),
    ):
        validate_artifact(path, "encoder")


@pytest.mark.parametrize(
    "field,value",
    [
        ("catalog_fingerprint", "old"),
        ("document_version", "old"),
        ("embedding_revision", "old"),
        ("max_length", 128),
        ("max_candidates", 20),
        ("model_version", "wrong"),
        ("ranking_policy", "unrestricted"),
    ],
)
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
        [["claim", row["document"]] for row in rows[:5]],
        batch_size=5,
        show_progress_bar=False,
    )


@pytest.mark.parametrize("count", [0, 1])
def test_empty_and_single_candidates_skip_scoring(count):
    ranker = scorer([])
    assert ranker.rank("claim", records(count))["proposed_order"] == [
        f"S{i}" for i in range(count)
    ]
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
    with (
        patch.dict("os.environ", {"RERANKER_MODE": "off"}),
        patch.object(SeriesReranker, "load") as load,
    ):
        shadow = CandidateReranker.from_env("encoder")
    load.assert_not_called()
    assert shadow.status()["mode"] == "off"


def test_load_failure_is_visible_but_optional(caplog):
    with patch.dict(
        "os.environ", {"RERANKER_MODE": "shadow", "RERANKER_MODEL_PATH": "/missing"}
    ):
        shadow = CandidateReranker.from_env("encoder")
    assert shadow.status()["available"] is False
    assert shadow.status()["error_type"] == "FileNotFoundError"
    assert shadow.observe("claim", records())["outcome"] == "unavailable"
    assert "/missing" not in caplog.text


def test_invalid_mode_is_rejected():
    with pytest.raises(ValueError, match="off, shadow or active"):
        CandidateReranker("invalid")


def test_shadow_failure_does_not_mutate_records_or_log_claim(caplog):
    ranker = scorer([1, 2])
    ranker.model.predict.side_effect = RuntimeError("private input")
    shadow = CandidateReranker("shadow", ranker)
    rows = records(2)
    with caplog.at_level("INFO", logger="uvicorn.error.reranker"):
        event = shadow.observe("private claim", rows)
    assert event["outcome"] == "failed"
    assert shadow.status()["counts"] == {"failed": 1}
    assert rows == records(2)
    assert "private" not in caplog.text


def test_shadow_skips_semantic_evaluation_and_singletons():
    ranker = scorer([])
    shadow = CandidateReranker("shadow", ranker)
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
    shadow = CandidateReranker("shadow", ranker)
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(shadow.observe, "claim", records(2))
        try:
            assert started.wait(5)
            assert shadow.observe("another claim", records(2))["outcome"] == "busy"
        finally:
            release.set()
        assert running.result()["outcome"] == "compared"
    assert shadow.status()["counts"] == {"busy": 1, "compared": 1}


@pytest.mark.parametrize(
    "query,expected",
    [
        ("output in chained 2017 billions", "real"),
        ("retail sales in 1982-84 CPI-adjusted dollars", "real"),
        ("inflation-adjusted consumption", "real"),
        ("income at current prices", "nominal"),
        ("output not adjusted for inflation", "nominal"),
        ("real versus nominal GDP", None),
        ("nominal GDP instead of real GDP", None),
        ("not real GDP", None),
        ("quarterly GDP", None),
    ],
)
def test_explicit_dollar_basis_is_conservative(query, expected):
    assert dollar_basis(query) == expected


def test_units_guard_repairs_nominal_swap_without_overriding_rules():
    rows = records(3)
    rows[0]["metadata"] = {"units": "Billions of Chained 2017 Dollars"}
    rows[1]["metadata"] = {"units": "Billions of Dollars"}
    rows[2]["metadata"] = {"units": "Percent"}
    ranker = scorer([1, 10, 0])
    assert ranker.rank("real economic output", rows)["proposed_order"] == [
        "S0",
        "S2",
        "S1",
    ]
    assert ranker.rank("nominal economic output", rows)["proposed_order"] == [
        "S1",
        "S2",
        "S0",
    ]
    assert ranker.rank("economic output", rows)["proposed_order"] == ["S1", "S0", "S2"]
    rows[1]["match_type"] = "reviewed_alias"
    assert ranker.rank("real economic output", rows)["proposed_order"][0] == "S1"


def test_units_guard_does_not_guess_from_notes_or_percent_units():
    rows = records(2)
    rows[0]["metadata"] = {"units": "Percent"}
    rows[1]["document"] = "This discusses real and nominal dollars."
    assert dollar_mismatch_penalties("real Treasury yields", rows) == [0, 0]
    assert scorer([0, 1]).rank("real Treasury yields", rows)["proposed_order"] == [
        "S1",
        "S0",
    ]


def test_active_order_keeps_distances_documents_and_tail_and_records_provenance():
    rows = records(7)
    before = deepcopy(rows)
    ranker = CandidateReranker("active", scorer([1, 3, 2, 0, -1]))
    actual = ranker.apply("claim", rows)
    assert [row["id"] for row in actual] == ["S1", "S2", "S0", "S3", "S4", "S5", "S6"]
    assert rows == before
    for rank, row in enumerate(actual, 1):
        info = row["reranking"]
        original = before[info["original_rank"] - 1]
        assert {k: v for k, v in row.items() if k != "reranking"} == original
        assert info["rank"] == rank and info["policy_version"] == POLICY_VERSION
    assert actual[0]["reranking"]["score"] == 3
    assert actual[-1]["reranking"]["status"] == "skipped"


@pytest.mark.parametrize("outcome", ["failed", "busy", "unavailable"])
def test_active_fallback_preserves_candidates_and_discloses_reason(outcome):
    rows = records(2)
    ranker = CandidateReranker("active", scorer([0, 1]))
    if outcome == "failed":
        ranker.scorer.model.predict.side_effect = RuntimeError("private path")
    elif outcome == "busy":
        ranker._inference_lock = Mock()
        ranker._inference_lock.acquire.return_value = False
    else:
        ranker.scorer = None
    actual = ranker.apply("claim", rows)
    assert [
        {k: v for k, v in row.items() if k != "reranking"} for row in actual
    ] == rows
    assert all(row["reranking"]["status"] == outcome for row in actual)
    assert all(row["reranking"]["score"] is None for row in actual)


def test_active_singleton_and_raw_evaluation_never_score():
    model = scorer([])
    ranker = CandidateReranker("active", model)
    assert ranker.apply("UNRATE", records(1))[0]["reranking"]["status"] == "skipped"
    assert ranker.apply("claim", records(2), semantic_only=True) == records(2)
    model.model.predict.assert_not_called()


def test_active_overlap_waits_for_scoring_instead_of_skipping():
    started, release = Event(), Event()
    model = scorer([0, 1])

    def predict(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return np.array([0, 1])

    model.model.predict.side_effect = predict
    ranker = CandidateReranker("active", model)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(ranker.apply, "claim", records(2))
        assert started.wait(5)
        second = pool.submit(ranker.apply, "other claim", records(2))
        release.set()
        assert first.result()[0]["id"] == second.result()[0]["id"] == "S1"
    assert ranker.status()["counts"] == {"compared": 2}


def test_legacy_checkpoint_receives_original_representation_without_mutating_hits(
    artifact,
):
    from services.rag_api.catalog import RECORDS
    from services.rag_api.chunking import build_chunks
    from services.rag_api.reranker_documents import (
        DOCUMENTS,
        LEGACY_VERSION,
        scoring_document,
    )

    path, manifest = artifact
    manifest["document_version"] = LEGACY_VERSION
    (path / "manifest.json").write_text(json.dumps(manifest))
    assert validate_artifact(path, "encoder")["document_version"] == LEGACY_VERSION
    changed = next(row for row in RECORDS if build_chunks(row) != DOCUMENTS[row["id"]])
    row = {"id": changed["id"], "document": build_chunks(changed)[0]}
    original = deepcopy(row)
    assert scoring_document(row) in DOCUMENTS[row["id"]]
    assert row == original
    second = next(r for r in RECORDS if r["id"] != changed["id"])
    rows = [row, {"id": second["id"], "document": build_chunks(second)[0]}]
    model = Mock()
    model.predict.return_value = np.array([1, 2])
    ranker = SeriesReranker(model, manifest)
    ranker.rank("real spending", rows)
    actual = model.predict.call_args.args[0]
    assert all(
        document in DOCUMENTS[item["id"]]
        for (_, document), item in zip(actual, rows, strict=True)
    )
    assert ranker.document_policy == "legacy-v2-nearest-chunk-1"
    with pytest.raises(ValueError, match="pinned"):
        scoring_document({"id": "NOT_IN_CATALOG", "document": "private"})


def test_every_fallback_logs_hash_without_query(caplog):
    with caplog.at_level("INFO", logger="uvicorn.error.reranker"):
        CandidateReranker("off").observe("private query", records())
        CandidateReranker("active").observe("private query", records())
        CandidateReranker("shadow", scorer([])).observe("private query", records(1))
    events = [r for r in caplog.records if r.message == "reranker_outcome"]
    assert [r.outcome for r in events] == ["off", "unavailable", "skipped"]
    assert all(len(r.query_sha256) == 64 for r in events)
    assert "private query" not in caplog.text


# ---- Cloud Storage release swaps ---------------------------------------------

STATUS_KEYS = {
    "mode", "available", "model_version", "policy_version", "error_type", "counts",
    "document_policy", "retrieval_document_version", "model_document_version", "release",
}
RELEASE_KEYS = {
    "configured", "source", "model_version", "manifest_sha256", "pipeline_job",
    "loaded_at", "last_checked_at", "error_type",
}
URI = "gs://antagonist-reranker-releases/rag"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def publish(objects, tag, *, tamper=None, pointer_changes=None, root="rag"):
    """Write one export plus its pointer, the way the pipeline does (pointer last)."""
    files = {name: f"{name}:{tag}".encode() for name in RELEASE_FILES - {"manifest.json"}}
    hashes = {name: sha256(data) for name, data in files.items()}
    version = f"cross-encoder-{hashes['model.safetensors'][:16]}"
    manifest = json.dumps({
        "artifact_schema": 1, "task": "series_reranker", "model_version": version,
        "files": hashes, "catalog_fingerprint": RERANKER_CATALOG_FINGERPRINT,
        "embedding_revision": "encoder", "document_version": DOCUMENT_VERSION,
        "max_length": 256, "max_candidates": 5,
        "ranking_policy": "preserve-rule-matches-v1",
    }).encode()
    for name, data in {**files, "manifest.json": manifest, **(tamper or {})}.items():
        objects[f"{root}/{version}/{name}"] = data
    pointer = {
        "schema": 1, "model_version": version, "manifest_sha256": sha256(manifest),
        "prefix": version, "files": sorted(RELEASE_FILES),
        "pipeline_job": f"projects/1/locations/us-central1/pipelineJobs/reranker-{tag}",
        "candidate": "gs://private/candidate", "mrr_at_5_before": 0.88,
        "mrr_at_5_after": 0.91, "published_at": "2026-12-01T00:00:00Z",
        **(pointer_changes or {}),
    }
    objects[f"{root}/current.json"] = json.dumps(pointer).encode()
    return pointer


class FakeBucket:
    def __init__(self):
        self.objects, self.reads, self.downloads, self.failures = {}, [], [], {}

    def read(self, name, limit, deadline=None):
        self.reads.append(name)
        if name in self.failures:
            raise ReleaseError(self.failures[name])
        if name not in self.objects:
            raise ReleaseError("not_found")
        if len(self.objects[name]) > limit:
            raise ReleaseError("release_too_large")
        return self.objects[name]

    def download(self, name, destination, limit, deadline=None):
        self.downloads.append(name)
        destination.write_bytes(self.read(name, limit))


def gated_load(path, embedding_revision):
    """The real validate_artifact gate without loading a model."""
    model = Mock()
    model.predict.return_value = np.array([1, 2])
    return SeriesReranker(model, validate_artifact(path, embedding_revision))


@pytest.fixture
def bucket():
    return FakeBucket()


@pytest.fixture
def workdir(tmp_path):
    path = tmp_path / "releases"
    path.mkdir()
    return path


def loader_for(reranker, bucket, workdir, loader=gated_load):
    return ReleaseLoader(reranker, URI, "encoder", reader=bucket, loader=loader, workdir=workdir)


def test_release_uri_is_validated():
    assert parse_release_uri("gs://antagonist-reranker-releases") == ("antagonist-reranker-releases", "")
    assert parse_release_uri("gs://bucket.example/a/b") == ("bucket.example", "a/b")
    for uri in ["", "gs://bucket/", "gs://bucket/a//b", "gs://bucket/../x", "gs://bucket/a/..",
                "gs://Bucket", "gs://ab", "s3://bucket", "gs://bucket/a b", "gs://bucket\n"]:
        with pytest.raises(ValueError, match="RERANKER_RELEASE_URI"):
            parse_release_uri(uri)


@pytest.mark.parametrize("change", [
    {"schema": 2}, {"schema": True}, {"schema": "1"},
    {"model_version": "latest"}, {"model_version": "cross-encoder-ABCDEF0123456789"},
    {"manifest_sha256": "A" * 64}, {"manifest_sha256": "a" * 63},
    {"prefix": "../cross-encoder-0123456789abcdef"}, {"prefix": "cross-encoder-0123456789abcdef/x"},
    {"files": sorted(RELEASE_FILES - {"tokenizer.json"})},
    {"files": sorted(RELEASE_FILES - {"tokenizer.json"}) + ["../tokenizer.json"]},
    {"files": sorted(RELEASE_FILES - {"tokenizer.json"}) + ["sub/tokenizer.json"]},
    {"files": sorted(RELEASE_FILES) + ["config.json"]},
    {"files": sorted(RELEASE_FILES) + ["extra.bin"]},
    {"files": "config.json"},
])
def test_untrusted_pointer_fields_are_rejected(change):
    pointer = publish({}, "1")
    with pytest.raises(ReleaseError) as raised:
        parse_pointer(json.dumps({**pointer, **change}).encode())
    assert raised.value.code == "invalid_pointer"


def test_malformed_pointer_documents_and_unsafe_job_names():
    for raw in [b"not json", b"[]", b"\xff", b"null"]:
        with pytest.raises(ReleaseError, match="invalid_pointer"):
            parse_pointer(raw)
    pointer = publish({}, "1", pointer_changes={"pipeline_job": "job\nforged log line"})
    assert parse_pointer(json.dumps(pointer).encode())["pipeline_job"] is None
    pointer["pipeline_job"] = 42
    assert parse_pointer(json.dumps(pointer).encode())["pipeline_job"] is None


def test_release_swaps_scorer_and_removes_only_the_previous_release(bucket, workdir, caplog):
    baked = scorer([1, 2])
    reranker = CandidateReranker("active", baked)
    loader = loader_for(reranker, bucket, workdir)
    first = publish(bucket.objects, "1")
    with caplog.at_level("INFO", logger="uvicorn.error.reranker"):
        assert loader.check_once() is True
    status = reranker.status()
    assert reranker.scorer is not baked
    assert status["model_version"] == first["model_version"]
    assert status["available"] is True and status["error_type"] is None
    assert status["release"]["source"] == "release"
    assert status["release"]["manifest_sha256"] == first["manifest_sha256"]
    assert status["release"]["pipeline_job"] == "reranker-1"  # no project number
    assert status["release"]["loaded_at"] and status["release"]["error_type"] is None
    first_dir = next(workdir.iterdir())
    assert {file.name for file in first_dir.iterdir()} == RELEASE_FILES
    applied = reranker.apply("claim", records(2))
    assert {row["reranking"]["model_version"] for row in applied} == {first["model_version"]}

    bucket.reads.clear()
    assert loader.check_once() is False  # unchanged pointer: no download
    assert bucket.reads == ["rag/current.json"]

    second = publish(bucket.objects, "2")
    assert loader.check_once() is True
    assert reranker.status()["release"]["model_version"] == second["model_version"]
    assert len(list(workdir.iterdir())) == 1 and not first_dir.exists()
    assert "antagonist-reranker-releases" not in caplog.text
    assert str(workdir) not in caplog.text


@pytest.mark.parametrize("break_release,code", [
    (lambda objects, p: p.update(manifest_sha256="0" * 64), "manifest_hash_mismatch"),
    (lambda objects, p: objects.update({f"rag/{p['prefix']}/model.safetensors": b"tampered"}), "artifact_rejected"),
    (lambda objects, p: p.update(model_version="cross-encoder-0123456789abcdef"), "pointer_mismatch"),
])
def test_rejected_release_keeps_scorer_and_is_not_downloaded_again(bucket, workdir, break_release, code):
    baked = scorer([1, 2])
    reranker = CandidateReranker("active", baked)
    loader = loader_for(reranker, bucket, workdir)
    pointer = publish(bucket.objects, "1")
    break_release(bucket.objects, pointer)
    bucket.objects["rag/current.json"] = json.dumps(pointer).encode()
    assert loader.check_once() is False
    assert reranker.scorer is baked
    assert reranker.status()["release"]["error_type"] == code
    assert reranker.status()["release"]["source"] == "image"
    assert list(workdir.iterdir()) == []  # failed downloads are cleaned up
    bucket.reads.clear()
    assert loader.check_once() is False
    assert bucket.reads == ["rag/current.json"]
    assert reranker.status()["release"]["error_type"] == code
    fixed = publish(bucket.objects, "2")
    assert loader.check_once() is True
    assert reranker.status()["model_version"] == fixed["model_version"]


def test_corrected_pointer_for_the_same_manifest_is_tried_again(bucket, workdir):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir)
    pointer = publish(bucket.objects, "1")
    bucket.objects["rag/current.json"] = json.dumps(
        {**pointer, "model_version": "cross-encoder-0123456789abcdef"}
    ).encode()
    assert loader.check_once() is False
    assert reranker.status()["release"]["error_type"] == "pointer_mismatch"
    bucket.objects["rag/current.json"] = json.dumps(pointer).encode()
    assert loader.check_once() is True


def test_interrupted_load_removes_its_download(bucket, workdir):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir, loader=Mock(side_effect=KeyboardInterrupt))
    publish(bucket.objects, "1")
    with pytest.raises(KeyboardInterrupt):
        loader.check_once()
    assert list(workdir.iterdir()) == []
    assert reranker.scorer is None


def test_load_failure_keeps_previous_release_without_exception_text(bucket, workdir, caplog):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir)
    publish(bucket.objects, "1")
    assert loader.check_once() is True
    loaded = reranker.scorer
    loader.loader = Mock(side_effect=RuntimeError("private /tmp/path detail"))
    publish(bucket.objects, "2")
    with caplog.at_level("INFO", logger="uvicorn.error.reranker"):
        assert loader.check_once() is False
    assert reranker.scorer is loaded
    assert reranker.status()["release"]["error_type"] == "artifact_rejected"
    assert len(list(workdir.iterdir())) == 1
    assert "private" not in caplog.text and "/tmp" not in caplog.text
    assert [r.exception_type for r in caplog.records if r.message == "reranker_release_unavailable"] == ["RuntimeError"]


def test_transient_failures_are_retried_on_the_next_check(bucket, workdir):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir)
    assert loader.check_once() is False
    assert reranker.status()["release"]["error_type"] == "not_found"
    pointer = publish(bucket.objects, "1")
    weights = f"rag/{pointer['prefix']}/model.safetensors"
    bucket.failures[weights] = "network_error"
    assert loader.check_once() is False
    assert reranker.status()["available"] is False
    assert reranker.status()["release"]["error_type"] == "network_error"
    assert list(workdir.iterdir()) == []
    del bucket.failures[weights]
    assert loader.check_once() is True
    status = reranker.status()
    assert status["available"] is True and status["release"]["error_type"] is None


def test_unexpected_errors_never_escape_a_check(bucket, workdir):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir)
    publish(bucket.objects, "1")
    with patch.object(reranker_release.tempfile, "mkdtemp", side_effect=OSError("disk")):
        assert loader.check_once() is False
    assert reranker.status()["release"]["error_type"] == "unexpected_error"
    assert loader.check_once() is True


def test_unset_release_uri_makes_no_loader_and_no_requests():
    for env in [{"RERANKER_MODE": "active"}, {"RERANKER_MODE": "off", "RERANKER_RELEASE_URI": URI}]:
        with (
            patch.dict("os.environ", env, clear=True),
            patch.object(reranker_release, "GcsReader") as reader,
        ):
            reranker = CandidateReranker(env["RERANKER_MODE"])
            assert ReleaseLoader.from_env(reranker, "encoder") is None
        reader.assert_not_called()
        assert reranker.status()["release"] == {
            "configured": False, "source": None, "model_version": None,
            "manifest_sha256": None, "pipeline_job": None, "loaded_at": None,
            "last_checked_at": None, "error_type": None,
        }


def test_from_env_builds_a_loader_without_requests_or_threads(bucket):
    env = {"RERANKER_MODE": "shadow", "RERANKER_RELEASE_URI": URI,
           "RERANKER_RELEASE_POLL_SECONDS": "-5"}  # retired setting: ignored
    with (
        patch.dict("os.environ", env),
        patch.object(reranker_release, "GcsReader", return_value=bucket) as reader,
    ):
        reranker = CandidateReranker("shadow")
        loader = ReleaseLoader.from_env(reranker, "encoder")
    reader.assert_called_once_with("antagonist-reranker-releases")
    assert bucket.reads == []
    assert reranker.status()["release"]["configured"] is True
    assert not hasattr(reranker_release, "parse_poll_seconds")
    assert not hasattr(loader, "start") and not hasattr(loader, "stop")
    with patch.dict("os.environ", {**env, "RERANKER_RELEASE_URI": "gs://bucket/"}):
        with pytest.raises(ValueError, match="RERANKER_RELEASE_URI"):
            ReleaseLoader.from_env(CandidateReranker("shadow"), "encoder")


def test_check_stops_starting_reads_after_its_deadline(bucket, workdir):
    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir)
    publish(bucket.objects, "1")
    with patch.object(reranker_release, "CHECK_DEADLINE_SECONDS", -1):
        assert loader.check_once() is False
    assert reranker.status()["release"]["error_type"] == "timeout"
    assert bucket.downloads == [] and list(workdir.iterdir()) == []
    assert loader.check_once() is True  # retryable: not remembered as rejected


def test_status_keeps_existing_keys_and_adds_release_provenance(artifact):
    path, manifest = artifact
    with (
        patch.dict("os.environ", {"RERANKER_MODE": "shadow", "RERANKER_MODEL_PATH": str(path)}),
        patch.object(SeriesReranker, "load", return_value=SeriesReranker(Mock(), manifest)),
    ):
        reranker = CandidateReranker.from_env("encoder")
    status = reranker.status()
    assert set(status) == STATUS_KEYS and set(status["release"]) == RELEASE_KEYS
    assert status["release"]["source"] == "image"
    assert status["release"]["configured"] is False
    assert status["release"]["manifest_sha256"] == sha256((path / "manifest.json").read_bytes())
    assert status["release"]["model_version"] == manifest["model_version"]
    assert str(path) not in json.dumps(status)


def test_in_flight_request_finishes_with_the_scorer_it_started_with():
    started, release = Event(), Event()
    old = scorer([1, 2])
    old.version = "cross-encoder-old"

    def slow_predict(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return np.array([1, 2])

    old.model.predict.side_effect = slow_predict
    new = scorer([2, 1])
    new.version = "cross-encoder-new"
    reranker = CandidateReranker("active", old)
    with ThreadPoolExecutor(max_workers=1) as pool:
        running = pool.submit(reranker.apply, "claim", records(2))
        try:
            assert started.wait(5)
            reranker.install_release(new, {"model_version": new.version, "manifest_sha256": "a" * 64})
        finally:
            release.set()
        rows = running.result()
    assert {row["reranking"]["model_version"] for row in rows} == {"cross-encoder-old"}
    new.model.predict.assert_not_called()
    rows = reranker.apply("claim", records(2))
    assert {row["reranking"]["model_version"] for row in rows} == {"cross-encoder-new"}


def test_gcs_reader_uses_metadata_token_without_forwarding_or_logging_it(caplog):
    reader = GcsReader("antagonist-reranker-releases")
    requests = []

    def open_(request, timeout):
        requests.append(request)
        if request.full_url.startswith("http://metadata.google.internal/"):
            return io.BytesIO(json.dumps({"access_token": "secret-token", "expires_in": 3599}).encode())
        if request.full_url.endswith("missing?alt=media"):
            raise HTTPError(request.full_url, 404, "Not Found", {}, None)
        return io.BytesIO(b"x" * 10)

    with caplog.at_level("INFO"), patch.object(reader._opener, "open", side_effect=open_):
        assert reader.read("rag/current.json", 10) == b"x" * 10
        with pytest.raises(ReleaseError, match="release_too_large"):
            reader.read("rag/current.json", 9)
        with pytest.raises(ReleaseError, match="not_found"):
            reader.read("missing", 10)
    token, gcs = requests[0], requests[1]
    assert token.get_header("Metadata-flavor") == "Google"
    assert gcs.full_url == (
        "https://storage.googleapis.com/storage/v1/b/antagonist-reranker-releases/o/rag%2Fcurrent.json?alt=media"
    )
    assert gcs.unredirected_hdrs == {"Authorization": "Bearer secret-token"}
    assert "Authorization" not in gcs.headers  # not copied onto a redirect
    assert "secret-token" not in caplog.text


def test_gcs_reader_download_is_bounded(tmp_path):
    reader = GcsReader("antagonist-reranker-releases")

    def open_(request, timeout):
        if request.full_url.startswith("http://metadata.google.internal/"):
            return io.BytesIO(b'{"access_token": "secret-token"}')
        return io.BytesIO(b"y" * (reranker_release.CHUNK_BYTES + 5))

    with patch.object(reader._opener, "open", side_effect=open_):
        reader.download("rag/x/model.safetensors", tmp_path / "ok", reranker_release.CHUNK_BYTES + 5)
        assert (tmp_path / "ok").stat().st_size == reranker_release.CHUNK_BYTES + 5
        with pytest.raises(ReleaseError, match="release_too_large"):
            reader.download("rag/x/model.safetensors", tmp_path / "big", reranker_release.CHUNK_BYTES)
    assert not any(isinstance(h, reranker_release.ProxyHandler) and h.proxies for h in reader._opener.handlers)


def test_gcs_reader_refuses_redirects_and_maps_token_failures():
    reader = GcsReader("antagonist-reranker-releases")
    redirect = [h for h in reader._opener.handlers if isinstance(h, reranker_release._NoRedirect)]
    assert redirect and redirect[0].redirect_request(None, None, 302, "Found", {}, "https://elsewhere") is None
    with patch.object(reader._opener, "open", side_effect=OSError("down")):
        with pytest.raises(ReleaseError, match="token_unavailable"):
            reader.read("rag/current.json", 10)
    with patch.object(reader._opener, "open", return_value=io.BytesIO(b"{}")):
        with pytest.raises(ReleaseError, match="token_unavailable"):
            reader.read("rag/current.json", 10)


def test_gcs_reader_stops_at_the_deadline_without_opening_a_connection():
    reader = GcsReader("antagonist-reranker-releases")
    with patch.object(reader._opener, "open") as open_:
        with pytest.raises(ReleaseError, match="timeout"):
            reader.read("rag/current.json", 10, deadline=reranker_release.monotonic() - 1)
    open_.assert_not_called()


# ---- On-demand refresh ------------------------------------------------------

INVOKER = "reranker-pipeline@test-project.iam.gserviceaccount.com"


def id_token(payload, signature="SIGNATURE_REMOVED_BY_GOOGLE"):
    def part(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()
    return f"{part({'alg': 'RS256', 'typ': 'JWT'})}.{part(payload)}.{signature}"


def bearer(email=INVOKER, verified=True):
    return {"Authorization": f"Bearer {id_token({'email': email, 'email_verified': verified})}"}


class SpyLock:
    """A Lock that reports how many callers have tried to take it."""

    def __init__(self):
        self._lock, self.attempts, self.second = threading.Lock(), 0, Event()

    def __enter__(self):
        self.attempts += 1
        if self.attempts == 2:
            self.second.set()
        return self._lock.__enter__()

    def __exit__(self, *exc):
        return self._lock.__exit__(*exc)


def test_invoker_allowlist_and_token_payload_checks():
    assert parse_invokers(None) == parse_invokers(" , ") == frozenset()
    assert parse_invokers(f" {INVOKER} ,other@p.iam.gserviceaccount.com,") == {
        INVOKER, "other@p.iam.gserviceaccount.com"}
    invokers = parse_invokers(INVOKER)

    def caller(header):
        return verified_caller({} if header is None else {"authorization": header}, invokers)

    assert caller(bearer()["Authorization"]) == INVOKER
    assert caller(bearer()["Authorization"].replace("Bearer", "bearer")) == INVOKER
    padded = "Bearer " + id_token({"email": INVOKER, "email_verified": True, "x": "ab"})
    assert caller(padded) == INVOKER
    for header in [
        None, "", "Bearer", "Bearer ", "Basic abc", "Bearer a.b",
        bearer()["Authorization"].replace("Bearer", "Basic"), "Bearer a.b.c.d", "Bearer ..",
        "Bearer a.!!!.c", "Bearer a.é.c", "Bearer a." + "A" * 9000 + ".c",
        "Bearer " + id_token(["not", "a", "dict"]),
        "Bearer a." + base64.urlsafe_b64encode(b"\xff\xfe").decode() + ".c",
        "Bearer a." + base64.urlsafe_b64encode(b"[" * 5000 + b"]" * 5000).decode() + ".c",
        bearer(email="intruder@test-project.iam.gserviceaccount.com")["Authorization"],
        bearer(email=INVOKER.upper())["Authorization"],
        bearer(verified=False)["Authorization"],
        bearer(verified="true")["Authorization"],
        "Bearer " + id_token({"email": INVOKER}),
        "Bearer " + id_token({"email": [INVOKER], "email_verified": True}),
    ]:
        assert caller(header) is None, header
    assert verified_caller({"authorization": bearer()["Authorization"]}, frozenset()) is None


def test_cloud_run_checked_header_wins_over_an_unchecked_authorization_header():
    """With both headers, Cloud Run verifies only X-Serverless-Authorization and
    passes Authorization through, so a forged Authorization payload is ignored."""
    invokers = parse_invokers(INVOKER)
    forged = bearer()["Authorization"]
    other = bearer(email="api-runtime@test-project.iam.gserviceaccount.com")["Authorization"]
    assert verified_caller({"x-serverless-authorization": other, "authorization": forged}, invokers) is None
    assert verified_caller({"x-serverless-authorization": "", "authorization": forged}, invokers) is None
    assert verified_caller({"x-serverless-authorization": forged, "authorization": other}, invokers) == INVOKER


def test_gcs_reader_checks_the_deadline_between_chunks_and_caps_socket_timeouts():
    reader = GcsReader("antagonist-reranker-releases", timeout=30)
    timeouts, clock = [], [100.0]

    class Body:
        """Exposes only read1: the reader must not block on a full read()."""

        def __init__(self):
            self.chunks = [b"a", b"b", b""]

        def read1(self, size):
            clock[0] += 50  # each receive takes 50 s on the fake clock
            return self.chunks.pop(0)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def open_(request, timeout):
        timeouts.append(timeout)
        if request.full_url.startswith("http://metadata.google.internal/"):
            return io.BytesIO(b'{"access_token": "secret-token"}')
        return Body()

    with (
        patch.object(reranker_release, "monotonic", lambda: clock[0]),
        patch.object(reader._opener, "open", side_effect=open_),
    ):
        with pytest.raises(ReleaseError, match="timeout"):
            reader.read("rag/current.json", 10, deadline=140.0)
    assert timeouts == [30, 30]
    clock[0] = 100.0
    timeouts.clear()
    with (
        patch.object(reranker_release, "monotonic", lambda: clock[0]),
        patch.object(reader._opener, "open", side_effect=open_),
    ):
        assert reader.read("rag/current.json", 10, deadline=500.0) == b"ab"
    assert timeouts == [30, 30]
    clock[0] = 100.0
    with (
        patch.object(reranker_release, "monotonic", lambda: clock[0]),
        patch.object(reader._opener, "open", side_effect=open_),
    ):
        timeouts.clear()
        with pytest.raises(ReleaseError, match="timeout"):
            reader.read("rag/current.json", 10, deadline=112.5)
    assert timeouts == [12.5, 12.5]  # socket timeout capped by the remaining budget


def test_refresh_serializes_concurrent_calls_into_one_download(bucket, workdir):
    entered, release = Event(), Event()

    def slow_load(path, embedding_revision):
        entered.set()
        assert release.wait(5)
        return gated_load(path, embedding_revision)

    reranker = CandidateReranker("active")
    loader = loader_for(reranker, bucket, workdir, loader=slow_load)
    loader._lock = spy = SpyLock()
    pointer = publish(bucket.objects, "1")
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(loader.refresh)
        assert entered.wait(5)
        second = pool.submit(loader.refresh)
        assert spy.second.wait(5)  # the second caller is waiting for the first check
        release.set()
        assert first.result(5) is True and second.result(5) is True
    assert bucket.reads.count("rag/current.json") == 1
    assert bucket.downloads.count(f"rag/{pointer['prefix']}/model.safetensors") == 1
    assert loader.refresh() is False  # a later call runs its own check
    assert bucket.reads.count("rag/current.json") == 2


@pytest.fixture
def api_env(bucket, monkeypatch):
    """The real app with a fake vector store, bucket and model load; no Chroma."""
    monkeypatch.setenv("RERANKER_MODE", "shadow")
    monkeypatch.setenv("RERANKER_MODEL_PATH", "")  # no baked model
    monkeypatch.setenv("RERANKER_RELEASE_URI", URI)
    monkeypatch.setenv("RERANKER_REFRESH_INVOKERS", f"{INVOKER},other@test-project.iam.gserviceaccount.com")
    monkeypatch.setattr("services.rag_api.api.FredVectorStore", Mock())
    monkeypatch.setattr(reranker_release, "GcsReader", Mock(return_value=bucket))
    monkeypatch.setattr(SeriesReranker, "load", Mock(side_effect=lambda path, _revision: gated_load(path, "encoder")))
    return monkeypatch


def test_startup_loads_the_current_release_before_serving(api_env, bucket):
    pointer = publish(bucket.objects, "1")

    def slow_load(path, _revision):
        Event().wait(0.3)  # a load in a background thread would still be running
        return gated_load(path, "encoder")

    calls = []
    original = ReleaseLoader.refresh

    def counted(self):
        calls.append(threading.current_thread().name)
        return original(self)

    api_env.setattr(SeriesReranker, "load", Mock(side_effect=slow_load))
    api_env.setattr(ReleaseLoader, "refresh", counted)
    with TestClient(app) as client:
        assert len(calls) == 1  # the lifespan used the serialized entry point
        # Loaded synchronously in the lifespan, before the first request.
        assert bucket.reads[0] == "rag/current.json"
        status = app.state.reranker.status()
        assert status["available"] is True
        assert status["release"]["source"] == "release"
        assert status["release"]["model_version"] == pointer["model_version"]
        bucket.reads.clear()
        response = client.post("/internal/reranker/refresh", headers=bearer(), content=b"ignored")
    assert response.status_code == 200
    assert response.json()["changed"] is False
    assert bucket.reads == ["rag/current.json"]
    assert len(calls) == 2  # the route also goes through refresh()


def test_startup_check_failure_keeps_serving_without_a_model(api_env, bucket):
    with TestClient(app) as client:
        status = app.state.reranker.status()
        assert status["available"] is False
        assert status["release"]["error_type"] == "not_found"
        publish(bucket.objects, "1")
        response = client.post("/internal/reranker/refresh", headers=bearer())
    assert response.status_code == 200 and response.json()["changed"] is True


@pytest.mark.parametrize("env", [
    {"RERANKER_MODE": "off"}, {"RERANKER_RELEASE_URI": ""}, {"RERANKER_REFRESH_INVOKERS": ""},
    {"RERANKER_REFRESH_INVOKERS": " , "},
])
def test_refresh_is_not_found_when_releases_or_invokers_are_not_configured(api_env, bucket, env):
    publish(bucket.objects, "1")
    for name, value in env.items():
        api_env.setenv(name, value)
    with TestClient(app) as client:
        reads = list(bucket.reads)
        response = client.post("/internal/reranker/refresh", headers=bearer())
    assert response.status_code == 404
    assert response.json() == {"detail": "Reranker releases are not configured."}
    assert bucket.reads == reads


def test_refresh_rejects_callers_outside_the_allowlist(api_env, bucket, caplog):
    secret = id_token({"email": "intruder@test-project.iam.gserviceaccount.com", "email_verified": True})
    with caplog.at_level("DEBUG"), TestClient(app) as client:
        bucket.reads.clear()
        for headers in [
            {}, {"Authorization": "Bearer not-a-jwt"}, {"Authorization": f"Basic {secret}"},
            {"Authorization": f"Bearer {secret}"}, bearer(verified=False),
            {**bearer(), "X-Serverless-Authorization": f"Bearer {secret}"},
        ]:
            response = client.post("/internal/reranker/refresh", headers=headers)
            assert response.status_code == 403, headers
            assert response.json() == {"detail": "Caller is not allowed to refresh the reranker."}
    assert bucket.reads == []
    assert secret not in caplog.text and "SIGNATURE_REMOVED_BY_GOOGLE" not in caplog.text
    completed = [r for r in caplog.records if r.message == "request_completed"]
    assert [(r.path, r.status_code, r.levelname) for r in completed][-1] == (
        "/internal/reranker/refresh", 403, "WARNING")


def test_refresh_installs_a_new_release_once_and_reports_it(api_env, bucket, caplog):
    with TestClient(app) as client:
        pointer = publish(bucket.objects, "1")
        with caplog.at_level("INFO"):
            first = client.post("/internal/reranker/refresh", headers=bearer(), json={"force": True})
            second = client.post("/internal/reranker/refresh", headers=bearer())
            ready_release = app.state.reranker.status()["release"]
    assert first.status_code == second.status_code == 200
    assert first.json()["changed"] is True and second.json()["changed"] is False
    release = second.json()["release"]
    assert set(release) == RELEASE_KEYS and release == ready_release
    assert release["manifest_sha256"] == pointer["manifest_sha256"]
    assert release["model_version"] == pointer["model_version"]
    assert release["source"] == "release" and release["error_type"] is None
    assert bucket.downloads.count(f"rag/{pointer['prefix']}/model.safetensors") == 1
    requested = [r for r in caplog.records if r.message == "reranker_refresh_requested"]
    completed = [r for r in caplog.records if r.message == "reranker_refresh_completed"]
    assert [r.caller for r in requested] == [INVOKER, INVOKER]
    assert [(r.caller, r.changed, r.model_version, r.error_type) for r in completed] == [
        (INVOKER, True, pointer["model_version"], None),
        (INVOKER, False, pointer["model_version"], None),
    ]
    assert "Bearer" not in caplog.text and "SIGNATURE_REMOVED_BY_GOOGLE" not in caplog.text


def test_refresh_returns_the_stored_error_for_a_rejected_pointer(api_env, bucket):
    pointer = publish(bucket.objects, "1")
    bucket.objects["rag/current.json"] = json.dumps({**pointer, "manifest_sha256": "0" * 64}).encode()
    with TestClient(app) as client:
        assert app.state.reranker.status()["release"]["error_type"] == "manifest_hash_mismatch"
        bucket.reads.clear()
        response = client.post("/internal/reranker/refresh", headers=bearer())
    assert response.status_code == 200
    assert response.json()["changed"] is False
    assert response.json()["release"]["error_type"] == "manifest_hash_mismatch"
    assert response.json()["release"]["source"] is None
    assert bucket.reads == ["rag/current.json"] and bucket.downloads == []
