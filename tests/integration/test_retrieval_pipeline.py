# Integration: catalog, chunks, real Chroma, then search.
"""Catalog -> chunks -> real Chroma -> retrieval, offline with a fake encoder.

The encoder is a deterministic hashed bag of words, so ranking follows word overlap
and can be asserted. No model download, FRED call or network access is involved;
this does not measure the quality of the real embedding model.
"""

import hashlib
import re
from unittest.mock import patch

import chromadb
import numpy as np
import pytest
from chromadb.api.shared_system_client import SharedSystemClient
from chromadb.errors import InvalidArgumentError
from fastapi.testclient import TestClient

from services.rag_api import api, ingest
from services.rag_api.catalog import FINGERPRINT, IDS, RECORDS
from services.rag_api.chroma_store import (
    COLLECTION,
    INDEX_METADATA,
    REVISION,
    FredVectorStore,
)
from services.rag_api.chunking import DOCUMENT_VERSION, EXPECTED_IDS, build_chunks

MODULE = "services.rag_api.chroma_store"
SEPARATOR = "#"


class FakeEncoder:
    """Hashed bag-of-words vectors: shared words mean a small cosine distance."""

    def __init__(self, dim: int = 64) -> None:
        self.dim = dim
        self.encoded: list[str] = []

    def vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            bucket = int.from_bytes(hashlib.sha256(word.encode()).digest()[:4], "big")
            vec[bucket % self.dim] += 1.0
        norm = np.linalg.norm(vec)
        return vec / norm if norm else vec

    def encode(self, documents, **_):
        self.encoded.extend(documents)
        return np.array([self.vector(doc) for doc in documents], dtype=np.float32)

    def encode_query(self, queries, **_):
        return np.array([self.vector(query) for query in queries], dtype=np.float32)


SERIES = [
    {
        "id": "UNRATE",
        "title": "Unemployment Rate",
        "units": "Percent",
        "frequency": "Monthly",
        "seasonal_adjustment": "Seasonally Adjusted",
        "notes": (
            "The unemployment rate is the share of jobless workers in the labor force. "
            "Copyright, 2026, Example Publisher. "
            "See https://example.org/unrate for details."
        ),
    },
    {
        "id": "CPIAUCSL",
        "title": "Consumer Price Index for All Urban Consumers",
        "units": "Index 1982-1984=100",
        "frequency": "Monthly",
        "seasonal_adjustment": "Seasonally Adjusted",
        "notes": "Prices paid by urban consumers for a basket of goods and services.",
    },
    {
        "id": "MORTGAGE30US",
        "title": "30-Year Fixed Rate Mortgage Average",
        "units": "Percent",
        "frequency": "Weekly",
        "notes": "Average interest rate on home mortgage loans.",
    },
]


def build_store(path, encoder=None, **kwargs) -> tuple[FredVectorStore, FakeEncoder]:
    encoder = encoder or FakeEncoder()
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        return FredVectorStore(path, **kwargs), encoder


def stored(store) -> dict:
    return store.collection.get(include=["documents", "metadatas"])


@pytest.fixture
def store(tmp_path):
    store, _ = build_store(tmp_path)
    store.add(SERIES)
    return store


def test_query_returns_the_series_the_encoder_ranks_closest(store):
    jobs = store.semantic_search("jobless workers in the labor force", top_k=3)
    prices = store.semantic_search("prices paid by urban consumers", top_k=3)
    assert jobs[0]["id"] == "UNRATE"
    assert prices[0]["id"] == "CPIAUCSL"
    assert {row["id"] for row in jobs} == {item["id"] for item in SERIES}
    for rows in (jobs, prices):
        distances = [row["distance"] for row in rows]
        assert distances == sorted(distances)
        assert all(0.0 <= distance <= 1.0 + 1e-6 for distance in distances)
        assert {row["match_type"] for row in rows} == {"semantic"}


def test_querying_a_stored_document_finds_it_at_zero_cosine_distance(store):
    rows = stored(store)
    document = rows["documents"][rows["ids"].index("MORTGAGE30US#0")]
    top = store.semantic_search(document, top_k=1)[0]
    assert (top["id"], top["chunk_id"]) == ("MORTGAGE30US", "MORTGAGE30US#0")
    assert top["document"] == document
    assert top["distance"] == pytest.approx(0.0, abs=1e-5)


def test_metadata_and_cleaned_documents_round_trip_through_chroma(store):
    rows = stored(store)
    by_id = dict(zip(rows["ids"], zip(rows["documents"], rows["metadatas"])))
    assert set(by_id) == {"UNRATE#0", "CPIAUCSL#0", "MORTGAGE30US#0"}
    document, metadata = by_id["UNRATE#0"]
    assert metadata == {
        "series_id": "UNRATE",
        "title": "Unemployment Rate",
        "units": "Percent",
        "frequency": "Monthly",
        "seasonal_adjustment": "Seasonally Adjusted",
    }
    assert document == build_chunks(SERIES[0])[0]
    assert document.startswith(
        "title: Unemployment Rate | text: Units: Percent. Frequency: Monthly. "
        "Seasonally Adjusted. The unemployment rate is the share"
    )
    # Boilerplate and links are removed before embedding and storage.
    assert "Copyright" not in document and "https://" not in document
    # A series without seasonal adjustment stores no such key at all.
    assert by_id["MORTGAGE30US#0"][1] == {
        "series_id": "MORTGAGE30US",
        "title": "30-Year Fixed Rate Mortgage Average",
        "units": "Percent",
        "frequency": "Weekly",
    }


def test_only_the_cleaned_chunk_text_is_encoded(tmp_path):
    store, encoder = build_store(tmp_path)
    store.add(SERIES[:1])
    assert encoder.encoded == build_chunks(SERIES[0])
    assert not any("Copyright" in text for text in encoder.encoded)


def test_reindexing_the_same_records_does_not_duplicate_them(store):
    before = stored(store)
    store.add(SERIES)
    store.add(SERIES[:2])
    after = stored(store)
    assert store.collection.count() == len(SERIES)
    assert dict(zip(after["ids"], after["documents"])) == dict(
        zip(before["ids"], before["documents"])
    )
    assert len(store.semantic_search("percent", top_k=20)) == len(SERIES)


def test_reindexing_one_series_leaves_the_others_untouched(store):
    before = dict(zip(*(stored(store)[key] for key in ("ids", "documents"))))
    store.add([{**SERIES[1], "notes": "Revised description of consumer prices."}])
    after = dict(zip(*(stored(store)[key] for key in ("ids", "documents"))))
    assert after["CPIAUCSL#0"].endswith("Revised description of consumer prices.")
    assert {key: after[key] for key in ("UNRATE#0", "MORTGAGE30US#0")} == {
        key: before[key] for key in ("UNRATE#0", "MORTGAGE30US#0")
    }
    top = store.semantic_search("revised description of consumer prices", top_k=1)
    assert top[0]["id"] == "CPIAUCSL"


def test_index_survives_reopening_the_same_directory(tmp_path):
    first, _ = build_store(tmp_path)
    first.add(SERIES)
    expected = first.semantic_search("jobless workers", top_k=3)
    del first
    # Chroma caches clients by path; drop the cache so the data is read from disk.
    SharedSystemClient.clear_system_cache()
    reopened, encoder = build_store(tmp_path)
    assert reopened.collection.count() == len(SERIES)
    assert reopened.collection.metadata == INDEX_METADATA
    assert reopened.semantic_search("jobless workers", top_k=3) == expected
    assert encoder.encoded == []  # reading the index never re-encodes it


def test_index_built_for_another_embedding_revision_is_rejected(tmp_path):
    client = chromadb.PersistentClient(path=str(tmp_path))
    client.create_collection(
        name=COLLECTION, metadata={**INDEX_METADATA, "embedding_revision": "old"}
    )
    with pytest.raises(RuntimeError, match="Incompatible index metadata"):
        build_store(tmp_path)


def test_query_with_a_different_embedding_dimension_fails(tmp_path):
    store, _ = build_store(tmp_path)
    store.add(SERIES)
    store.model = FakeEncoder(dim=32)
    with pytest.raises(InvalidArgumentError, match="dimension"):
        store.semantic_search("jobless workers")


def test_dimension_mismatch_on_add_fails_instead_of_continuing(tmp_path):
    store, _ = build_store(tmp_path)
    store.add(SERIES)
    store.model = FakeEncoder(dim=32)
    with pytest.raises(InvalidArgumentError, match="dimension"):
        store.add(SERIES[:1])
    # add() deletes the series' old chunks before inserting, by design: "Interrupted
    # writes are repaired by ingestion" and /ready reports 503 until then. So only the
    # series being re-added is at risk; the others must still be served.
    assert {"CPIAUCSL#0", "MORTGAGE30US#0"} <= set(
        store.collection.get(include=[])["ids"]
    )


def test_search_on_an_empty_index_returns_nothing_without_encoding(tmp_path):
    store, encoder = build_store(tmp_path)
    store.add([])
    assert store.collection.count() == 0
    assert store.semantic_search("unemployment") == []
    assert store.search("unemployment") == []
    assert store.search("   ") == []
    assert encoder.encoded == []


def test_exact_rule_match_requires_the_series_to_be_indexed(store):
    # UNRATE is a pinned catalog ID but absent from this three-series index.
    store.collection.delete(where={"series_id": "UNRATE"})
    assert store.exact_series("UNRATE", "exact_id") == []
    assert store.exact_series("NOTASERIES", "exact_id") == []


def test_exact_id_and_alias_rules_win_over_semantic_ranking(tmp_path):
    store, encoder = build_store(tmp_path)
    store.add(SERIES)
    encoder.encoded.clear()
    exact = store.search("The UNRATE rose last month.")
    assert [(row["id"], row["match_type"], row["distance"]) for row in exact] == [
        ("UNRATE", "exact_id", 0.0)
    ]
    assert encoder.encoded == []
    alias = store.search(
        "The U.S. unemployment rate rose, prices paid by consumers.", 3
    )
    assert alias[0]["id"] == "UNRATE"
    assert alias[0]["match_type"] == "reviewed_alias"
    assert [row["id"] for row in alias].count("UNRATE") == 1
    assert {row["match_type"] for row in alias[1:]} == {"semantic"}


# The next tests run the real ingestion entry point over the pinned 1000-series catalog.


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Full pinned catalog indexed once by ingest.main(); tests must not mutate it."""
    path = tmp_path_factory.mktemp("chroma-full")
    encoder = FakeEncoder()
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        with patch.object(ingest, "FredVectorStore", lambda: FredVectorStore(path)):
            store = ingest.main()
    return store, encoder, path


def test_ingest_indexes_exactly_the_pinned_catalog_chunks(built):
    store, encoder, _ = built
    assert set(store.collection.get(include=[])["ids"]) == EXPECTED_IDS
    assert store.collection.count() == len(EXPECTED_IDS) >= len(IDS) == 1000
    assert len(encoder.encoded) == len(EXPECTED_IDS)
    metadatas = store.collection.get(include=["metadatas"])["metadatas"]
    assert {meta["series_id"] for meta in metadatas} == IDS
    assert all(meta["title"] for meta in metadatas)


def test_rerunning_ingest_reuses_the_index_without_writing_or_encoding(built):
    store, encoder, path = built
    ids_before = set(store.collection.get(include=[])["ids"])
    encoded_before = len(encoder.encoded)
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        with patch.object(ingest, "FredVectorStore", lambda: FredVectorStore(path)):
            again = ingest.main()
    assert again.collection.count() == len(EXPECTED_IDS)
    assert set(again.collection.get(include=[])["ids"]) == ids_before
    assert len(encoder.encoded) == encoded_before


def test_interrupted_ingest_resumes_only_the_damaged_series(tmp_path):
    multi = next(
        (key, ids)
        for key, ids in sorted(ingest.EXPECTED_CHUNKS.items())
        if len(ids) > 1
    )
    series_id, chunk_ids = multi
    gone = [sorted(chunk_ids)[-1], f"{sorted(IDS)[0]}{SEPARATOR}0"]
    encoder = FakeEncoder()
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        with patch.object(ingest, "FredVectorStore", lambda: FredVectorStore(tmp_path)):
            store = ingest.main()
            store.collection.delete(ids=gone)
            assert set(store.collection.get(include=[])["ids"]) < EXPECTED_IDS
            encoder.encoded.clear()
            repaired = ingest.main()
    damaged = {chunk.rpartition(SEPARATOR)[0] for chunk in gone}
    assert series_id in damaged
    expected_documents = [
        doc
        for record in RECORDS
        if record["id"] in damaged
        for doc in build_chunks(record)
    ]
    assert sorted(encoder.encoded) == sorted(expected_documents)
    assert set(repaired.collection.get(include=[])["ids"]) == EXPECTED_IDS
    assert repaired.collection.count() == len(EXPECTED_IDS)


def test_ingest_fails_on_chunks_outside_the_pinned_catalog(tmp_path):
    encoder = FakeEncoder()
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        store = FredVectorStore(tmp_path)
        store.collection.add(
            ids=["NOTINCATALOG#0"],
            documents=["stray"],
            embeddings=encoder.encode(["stray"]),
            metadatas=[{"series_id": "NOTINCATALOG"}],
        )
        with patch.object(ingest, "FredVectorStore", lambda: store):
            with pytest.raises(RuntimeError, match="unexpected chunks"):
                ingest.main()
    assert store.collection.count() == 1  # nothing was indexed on top of the stray


def test_catalog_retrieval_ranks_a_series_by_its_own_description(built):
    store, _, _ = built
    for series_id in ("UNRATE", "CPIAUCSL", "PAYEMS", "DGS30"):
        record = next(item for item in RECORDS if item["id"] == series_id)
        query = build_chunks(record)[0]
        rows = store.semantic_search(query, top_k=5)
        assert len(rows) == 5
        assert len({row["id"] for row in rows}) == 5
        assert rows[0]["id"] == series_id
        assert rows[0]["chunk_id"] == f"{series_id}{SEPARATOR}0"
        assert rows[0]["metadata"]["title"] == record["title"]
        assert rows[0]["distance"] == pytest.approx(0.0, abs=1e-5)


def test_catalog_alias_and_exact_id_rules_on_the_built_index(built):
    store, encoder, _ = built
    encoded_before = len(encoder.encoded)
    exact = store.search("PAYEMS rose by 200,000 in June.")
    assert [(row["id"], row["match_type"]) for row in exact] == [("PAYEMS", "exact_id")]
    alias = store.search("The unemployment rate fell.", top_k=3)
    assert (alias[0]["id"], alias[0]["match_type"]) == ("UNRATE", "reviewed_alias")
    assert alias[0]["metadata"]["units"] == "Percent"
    assert len(alias) == 3 and len({row["id"] for row in alias}) == 3
    assert len(encoder.encoded) == encoded_before  # queries never add documents


@pytest.fixture
def client(built, monkeypatch):
    store, _, _ = built
    monkeypatch.setenv("RERANKER_MODE", "off")
    with patch.object(api, "FredVectorStore", lambda: store):
        with TestClient(api.app) as client:
            yield client


def test_api_reports_ready_for_the_complete_built_index(client):
    body = client.get("/ready").json()
    assert body["ready"] is True
    assert body["count"] == len(IDS)
    assert body["chunk_count"] == len(EXPECTED_IDS)
    assert body["embedding_revision"] == REVISION
    assert body["catalog_fingerprint"] == FINGERPRINT


def test_api_search_returns_context_with_series_distance_and_revision(client):
    record = next(item for item in RECORDS if item["id"] == "MORTGAGE30US")
    response = client.post(
        "/search",
        json={"query": build_chunks(record)[0], "top_k": 3, "semantic_only": True},
    )
    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 3
    first = rows[0]
    assert first["id"] == "MORTGAGE30US"
    assert first["chunk_id"] == f"MORTGAGE30US{SEPARATOR}0"
    assert first["match_type"] == "semantic"
    assert first["distance"] == pytest.approx(0.0, abs=1e-5)
    assert first["metadata"]["series_id"] == "MORTGAGE30US"
    for row in rows:
        assert row["embedding_revision"] == REVISION
        assert row["catalog_fingerprint"] == FINGERPRINT
        assert row["document_version"] == DOCUMENT_VERSION
    assert [row["distance"] for row in rows] == sorted(row["distance"] for row in rows)


def test_api_semantic_only_skips_the_exact_id_rule(client):
    rule = client.post("/search", json={"query": "UNRATE", "top_k": 3}).json()
    raw = client.post(
        "/search", json={"query": "UNRATE", "top_k": 3, "semantic_only": True}
    ).json()
    assert [row["match_type"] for row in rule] == ["exact_id"]
    assert len(raw) == 3
    assert {row["match_type"] for row in raw} == {"semantic"}
    assert all(row["distance"] > 0.0 for row in raw)


def test_api_exact_id_query_is_labelled_as_a_rule_match(client):
    rows = client.post("/search", json={"query": "UNRATE", "top_k": 5}).json()
    assert [(row["id"], row["match_type"], row["distance"]) for row in rows] == [
        ("UNRATE", "exact_id", 0.0)
    ]
    assert rows[0]["embedding_revision"] == REVISION


def test_api_is_not_ready_after_a_chunk_is_lost(tmp_path, monkeypatch):
    monkeypatch.setenv("RERANKER_MODE", "off")
    encoder = FakeEncoder()
    with patch(f"{MODULE}.SentenceTransformer", return_value=encoder):
        with patch.object(ingest, "FredVectorStore", lambda: FredVectorStore(tmp_path)):
            damaged = ingest.main()
    damaged.collection.delete(ids=["UNRATE#0"])
    with patch.object(api, "FredVectorStore", lambda: damaged):
        with TestClient(api.app) as client:
            response = client.get("/ready")
    assert response.status_code == 503
    assert response.json() == {
        "ready": False,
        "reason": "Ingest the complete pinned metadata catalog before starting "
        "real analysis.",
    }
