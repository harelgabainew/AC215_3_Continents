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
            assert rows[0]["catalog_fingerprint"] == CATALOG["fingerprint"]
            for field in ("title", "units", "frequency", "seasonal_adjustment"):
                assert rows[0]["metadata"][field] == meta[field]
