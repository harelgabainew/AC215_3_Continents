# LIVE, opt-in: all 1,000 series can be retrieved.
"""Live catalog coverage without fetching numerical observations."""

import os

import httpx
import pytest

from antagonist_ml.catalog import CATALOG


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("ANTAGONIST_LIVE_TESTS") != "1",
    reason="Opt in against the running RAG API",
)
def test_all_1000_ids_retrieve_the_correct_indexed_metadata():
    base = os.getenv("ANTAGONIST_RAG_URL", "http://127.0.0.1:8001")
    with httpx.Client(base_url=base, timeout=30) as client:
        ready = client.get("/ready")
        ready.raise_for_status()
        assert ready.json()["count"] == 1000
        assert ready.json()["chunk_count"] >= 1000
        for series_id, meta in CATALOG["series"].items():
            response = client.post(
                "/search",
                json={
                    "query": f"{series_id} increased from {meta['observation_start']} to {meta['observation_end']}."
                },
            )
            response.raise_for_status()
            rows = response.json()
            assert len(rows) == 1 and rows[0]["id"] == series_id
            assert rows[0]["match_type"] == "exact_id"
            assert rows[0]["chunk_id"] == f"{series_id}#0"
            assert rows[0]["document_version"] == CATALOG["document_version"]
            assert rows[0]["catalog_fingerprint"] == CATALOG["fingerprint"]
            for field in ("title", "units", "frequency", "seasonal_adjustment"):
                assert rows[0]["metadata"][field] == meta[field]


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("ANTAGONIST_LIVE_TESTS") != "1",
    reason="Opt in against the running RAG API",
)
@pytest.mark.parametrize("query", ["employment", "consumer prices", "interest rates"])
def test_semantic_results_are_distinct_series_with_real_chunk_ids(query):
    base = os.getenv("ANTAGONIST_RAG_URL", "http://127.0.0.1:8001")
    response = httpx.post(
        f"{base}/search",
        json={"query": query, "top_k": 5, "semantic_only": True},
        timeout=60,
    )
    response.raise_for_status()
    rows = response.json()
    assert len(rows) == len({row["id"] for row in rows}) == 5
    for row in rows:
        assert row["chunk_id"].startswith(row["id"] + "#")
        assert row["metadata"]["series_id"] == row["id"]
        assert row["document"].startswith(f"title: {row['metadata']['title']} | text: ")
        assert row["match_type"] == "semantic"
        assert row["document_version"] == CATALOG["document_version"]
