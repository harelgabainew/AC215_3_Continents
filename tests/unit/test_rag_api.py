# RAG /search and /ready with a fake store.
import unittest
from unittest.mock import Mock, patch

import numpy as np
from fastapi.testclient import TestClient

from services.rag_api.api import app
from services.rag_api.catalog import FINGERPRINT, IDS
from services.rag_api.chroma_store import REVISION
from services.rag_api.chunking import DOCUMENT_VERSION, EXPECTED_IDS
from services.rag_api.reranker import CandidateReranker, SeriesReranker

MODULE = "services.rag_api.api"


class MetadataApiTests(unittest.TestCase):
    def setUp(self) -> None:
        env_patch = patch.dict("os.environ", {"RERANKER_MODE": "off"})
        env_patch.start()
        self.addCleanup(env_patch.stop)
        store_patch = patch(f"{MODULE}.FredVectorStore")
        self.store_factory = store_patch.start()
        self.addCleanup(store_patch.stop)
        self.store = self.store_factory.return_value
        self.store.search.return_value = [
            {
                "id": "UNRATE",
                "chunk_id": "UNRATE#1",
                "document": "title: Unemployment Rate | text: Labor market data.",
                "metadata": {"title": "Unemployment Rate", "units": "Percent"},
                "distance": 0.1,
                "match_type": "semantic",
            }
        ]
        self.client = self.enterContext(TestClient(app))

    def test_search_returns_flat_records(self) -> None:
        response = self.client.post("/search", json={"query": "US unemployment rate"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "id": "UNRATE",
                    "chunk_id": "UNRATE#1",
                    "document": "title: Unemployment Rate | text: Labor market data.",
                    "metadata": {"title": "Unemployment Rate", "units": "Percent"},
                    "distance": 0.1,
                    "embedding_revision": REVISION,
                    "catalog_fingerprint": FINGERPRINT,
                    "document_version": DOCUMENT_VERSION,
                    "match_type": "semantic",
                }
            ],
        )
        self.store.search.assert_called_once_with("US unemployment rate", top_k=5)

    def test_query_is_trimmed_and_store_is_reused(self) -> None:
        for _ in range(2):
            response = self.client.post(
                "/search", json={"query": "  US unemployment rate  ", "top_k": 3}
            )
            self.assertEqual(response.status_code, 200)
        self.store.search.assert_called_with("US unemployment rate", top_k=3)
        self.store_factory.assert_called_once_with()

    def test_invalid_search_requests_are_rejected(self) -> None:
        for body in (
            {},
            {"query": ""},
            {"query": "   "},
            {"query": None},
            {"query": 123},
            {"query": "jobs", "top_k": 0},
            {"query": "jobs", "top_k": -1},
            {"query": "jobs", "top_k": 1.5},
        ):
            with self.subTest(body=body):
                response = self.client.post("/search", json=body)
                self.assertEqual(response.status_code, 422)
        self.store.search.assert_not_called()

    def test_search_failure_is_not_silenced(self) -> None:
        self.store.search.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.client.post("/search", json={"query": "jobs"})

    def test_readiness_requires_ingested_series(self) -> None:
        self.store.collection.get.return_value = {"ids": []}
        self.assertEqual(self.client.get("/ready").status_code, 503)
        self.store.collection.get.return_value = {"ids": list(EXPECTED_IDS)}
        self.store.collection.count.return_value = len(EXPECTED_IDS)
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["embedding_revision"], REVISION)
        self.assertEqual(response.json()["count"], len(IDS))
        self.assertEqual(response.json()["chunk_count"], len(EXPECTED_IDS))
        missing_later_chunk = next(key for key in EXPECTED_IDS if key.endswith("#1"))
        self.store.collection.get.return_value = {
            "ids": list(EXPECTED_IDS - {missing_later_chunk})
        }
        self.assertEqual(self.client.get("/ready").status_code, 503)

    def test_raw_semantic_evaluation_does_not_use_alias_priority(self):
        self.store.semantic_search.return_value = self.store.search.return_value
        self.assertEqual(
            self.client.post(
                "/search", json={"query": "UNRATE", "semantic_only": True}
            ).status_code,
            200,
        )
        self.store.semantic_search.assert_called_once_with("UNRATE", top_k=5)
        self.store.search.assert_not_called()

    def test_shadow_success_and_failure_preserve_the_entire_search_response(self):
        self.store.search.return_value *= 2
        baseline = self.client.post("/search", json={"query": "jobs"}).json()
        scorer = Mock(version="test-model")
        scorer.rank.return_value = {"original_order": ["A", "B"], "proposed_order": ["B", "A"], "scores": []}
        app.state.reranker = CandidateReranker("shadow", scorer)
        self.assertEqual(self.client.post("/search", json={"query": "jobs"}).json(), baseline)
        scorer.rank.side_effect = RuntimeError("inference failed")
        self.assertEqual(self.client.post("/search", json={"query": "jobs"}).json(), baseline)
        self.assertEqual(app.state.reranker.status()["counts"], {"compared": 1, "failed": 1})

    def test_optional_shadow_failure_does_not_fail_catalog_readiness(self):
        self.store.collection.get.return_value = {"ids": list(EXPECTED_IDS)}
        self.store.collection.count.return_value = len(EXPECTED_IDS)
        app.state.reranker = CandidateReranker("shadow", error="FileNotFoundError")
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["reranker"]["available"])
        self.assertTrue(response.json()["ready"])

    def test_active_search_applies_scores_but_raw_evaluation_bypasses_them(self):
        first = self.store.search.return_value[0]
        second = {**first, "id": "PAYEMS", "chunk_id": "PAYEMS#0", "distance": 0.4}
        self.store.search.return_value = [first, second]
        self.store.semantic_search.return_value = [first, second]
        model = Mock()
        model.predict.return_value = np.array([1, 5])
        app.state.reranker = CandidateReranker("active", SeriesReranker(model, {"max_candidates": 5, "model_version": "test"}))
        rows = self.client.post("/search", json={"query": "jobs"}).json()
        self.assertEqual([r["id"] for r in rows], ["PAYEMS", "UNRATE"])
        self.assertEqual(rows[0]["distance"], 0.4)
        self.assertEqual(rows[0]["reranking"]["original_rank"], 2)
        raw = self.client.post("/search", json={"query": "jobs", "semantic_only": True}).json()
        self.assertEqual([r["id"] for r in raw], ["UNRATE", "PAYEMS"])
        self.assertNotIn("reranking", raw[0])
        self.assertEqual(model.predict.call_count, 1)

    def test_missing_active_weights_preserve_readiness_and_label_fallback(self):
        self.store.collection.get.return_value = {"ids": list(EXPECTED_IDS)}
        self.store.collection.count.return_value = len(EXPECTED_IDS)
        app.state.reranker = CandidateReranker("active", error="FileNotFoundError")
        self.assertEqual(self.client.get("/ready").status_code, 200)
        row = self.client.post("/search", json={"query": "jobs"}).json()[0]
        self.assertEqual(row["id"], "UNRATE")
        self.assertEqual(row["reranking"]["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
