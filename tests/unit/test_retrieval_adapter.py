# The API RAG client rejects mismatched metadata or embedding versions.
import httpx
import pytest

from antagonist_api.catalog import CATALOG
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.retrieval import SeriesRetriever


def record(candidate):
    return {
        "id": candidate.series_id,
        "chunk_id": f"{candidate.series_id}#2",
        "document_version": CATALOG["document_version"],
        "document": "test document",
        "distance": 0.2,
        "metadata": {
            k: getattr(candidate, k)
            for k in ("title", "units", "frequency", "seasonal_adjustment")
        },
        "embedding_revision": candidate.embedding_revision,
        "catalog_fingerprint": CATALOG["fingerprint"],
    }


def reply(body):
    return httpx.Response(
        200, json=body, request=httpx.Request("POST", "http://rag/search")
    )


def test_calls_real_boundary_and_keeps_distance(monkeypatch, candidate):
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return reply([record(candidate)])

    monkeypatch.setattr(httpx, "post", post)
    rows = SeriesRetriever("http://rag").retrieve("claim")
    assert calls[0][0] == "http://rag/search"
    assert calls[0][1]["json"] == {"query": "claim", "top_k": 5}
    assert rows[0].chunk_id == "UNRATE#2"
    assert rows[0].score == 0.2
    assert "lower is closer" in rows[0].score_type
    assert rows[0].snapshot_id is None


def test_rejects_metadata_drift(monkeypatch, candidate):
    row = record(candidate)
    row["metadata"]["units"] = "Index"
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


def test_filters_unsupported_catalog(monkeypatch, candidate):
    row = record(candidate)
    row["id"] = "NOT_IN_CATALOG"
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    assert SeriesRetriever().retrieve("claim") == []


def test_rejects_embedding_revision_drift(monkeypatch, candidate):
    row = record(candidate)
    row["embedding_revision"] = "unreviewed"
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


def test_malformed_metadata_is_operational_error(monkeypatch, candidate):
    row = record(candidate)
    row["metadata"] = None
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


@pytest.mark.parametrize("body", [{}, [{}], None])
def test_malformed_search_is_an_operational_error(monkeypatch, body):
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply(body))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


@pytest.mark.parametrize(
    "field,value",
    [
        ("document_version", "old"),
        ("catalog_fingerprint", "old"),
        ("chunk_id", "PAYEMS#0"),
        ("chunk_id", "UNRATE"),
        ("chunk_id", "UNRATE#-1"),
        ("chunk_id", None),
    ],
)
def test_rejects_incompatible_chunk_provenance(monkeypatch, candidate, field, value):
    row = record(candidate)
    row[field] = value
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


def ranking():
    return {
        "status": "applied",
        "model_version": "cross-encoder-test",
        "policy_version": "policy-v2",
        "score": 3.5,
        "original_rank": 2,
        "rank": 1,
    }


def test_reranking_provenance_does_not_replace_cosine_distance(monkeypatch, candidate):
    row = {**record(candidate), "reranking": ranking()}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    hit = SeriesRetriever().retrieve("claim")[0]
    assert hit.score == 0.2 and hit.reranking.score == 3.5
    assert hit.reranking.original_rank == 2 and hit.reranking.rank == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("score", None),
        ("model_version", None),
        ("status", "invented"),
        ("rank", 0),
        ("rank", 21),
        ("policy_version", ""),
    ],
)
def test_rejects_incomplete_reranking_provenance(monkeypatch, candidate, field, value):
    row = {**record(candidate), "reranking": {**ranking(), field: value}}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: reply([row]))
    with pytest.raises(DependencyUnavailable):
        SeriesRetriever().retrieve("claim")


def test_cancellation_stops_supplemental_series_lookup(monkeypatch):
    from threading import Event

    cancelled = Event()
    calls = []

    def post(url, **kwargs):
        calls.append(kwargs)
        cancelled.set()
        return reply([])

    monkeypatch.setattr(httpx, "post", post)
    with pytest.raises(DependencyUnavailable, match="cancelled"):
        SeriesRetriever(cancel_event=cancelled).retrieve("UNRATE rose")
    assert len(calls) == 1


def test_retrieval_deadline_bounds_each_lookup(monkeypatch):
    from time import monotonic

    monkeypatch.setattr(
        httpx, "post", lambda *a, **k: pytest.fail("expired request must not run")
    )
    with pytest.raises(DependencyUnavailable, match="budget"):
        SeriesRetriever(deadline=monotonic() - 1).retrieve("UNRATE rose")


@pytest.mark.parametrize("text,forbidden", [
    ("PCE price index rose 0.3 percent.", "PCE"),
    ("Real gross domestic product (GDP) rose.", "GDP"),
])
def test_prose_acronyms_do_not_force_conflicting_id_lookup(monkeypatch, text, forbidden):
    calls = []
    def search(self, query, top_k):
        calls.append(query)
        return []
    monkeypatch.setattr(SeriesRetriever, "_search", search)
    SeriesRetriever().retrieve(text)
    assert calls[0] == text and forbidden not in calls[1:]


def test_intentional_id_still_requests_actual_record(monkeypatch):
    calls = []
    def search(self, query, top_k):
        calls.append(query)
        return []
    monkeypatch.setattr(SeriesRetriever, "_search", search)
    SeriesRetriever().retrieve("Real GDP, series id: GDP, increased.")
    assert "GDP" in calls
