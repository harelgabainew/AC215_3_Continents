"""No model downloads: artifact validation, ranking policy and shadow isolation."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Event
from unittest.mock import Mock, patch

import numpy as np
import pytest

from configs.fred_catalog_schema import reranker_catalog_fingerprint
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
