"""Evaluation adapter to Martin's actual semantic search, without alias priority."""

import httpx
from antagonist_ml.catalog import CATALOG


def retrieve(text, base_url="http://127.0.0.1:8001"):
    response = httpx.post(
        f"{base_url.rstrip('/')}/search",
        json={"query": text, "top_k": 5, "semantic_only": True},
        timeout=120,
    )
    response.raise_for_status()
    records = response.json()
    if any(
        r["embedding_revision"] != CATALOG["embedding_revision"]
        or r["catalog_fingerprint"] != CATALOG["fingerprint"]
        for r in records
    ):
        raise ValueError("Incompatible retrieval index")
    return [record["id"] for record in records]
