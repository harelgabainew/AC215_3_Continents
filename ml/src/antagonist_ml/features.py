"""One pinned feature service for both training and inference."""

import math
import os
import httpx
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.grounding import normalize_subject

FEATURE_VERSION = "normalized-query-subject-v1"
DIMENSION = 768


class FeatureUnavailable(RuntimeError):
    pass


class EmbeddingClient:
    def __init__(self, base_url=None):
        self.base_url = (
            base_url or os.getenv("RAG_API_URL", "http://127.0.0.1:8001")
        ).rstrip("/")

    def encode(self, subjects):
        result = []
        try:
            for start in range(0, len(subjects), 16):
                texts = [normalize_subject(s) for s in subjects[start : start + 16]]
                response = httpx.post(
                    f"{self.base_url}/embed", json={"texts": texts}, timeout=180
                )
                response.raise_for_status()
                body = response.json()
                if (
                    body["embedding_revision"] != CATALOG["embedding_revision"]
                    or body["catalog_fingerprint"] != CATALOG["fingerprint"]
                    or body["feature_version"] != FEATURE_VERSION
                ):
                    raise ValueError("Incompatible encoder")
                vectors = body["embeddings"]
                if len(vectors) != len(texts) or any(
                    len(v) != DIMENSION
                    or any(
                        not isinstance(x, (int, float)) or not math.isfinite(x)
                        for x in v
                    )
                    or not 0.99 <= sum(x * x for x in v) <= 1.01
                    for v in vectors
                ):
                    raise ValueError("Invalid embeddings")
                result.extend(vectors)
            return result
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise FeatureUnavailable(
                "The pinned embedding service is unavailable or incompatible."
            ) from None
