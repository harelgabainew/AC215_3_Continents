import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from data.metadata_ingestion.api import app

MODULE = "data.metadata_ingestion.api"


class MetadataApiTests(unittest.TestCase):
    def setUp(self) -> None:
        store_patch = patch(f"{MODULE}.FredVectorStore")
        self.store_factory = store_patch.start()
        self.addCleanup(store_patch.stop)
        self.store = self.store_factory.return_value
        self.store.collection.count.return_value = 50
        self.store.search.return_value = {
            "ids": [["UNRATE"]],
            "documents": [["title: Unemployment Rate | text: Labor market data."]],
            "metadatas": [[{"title": "Unemployment Rate", "units": "Percent"}]],
            "distances": [[0.1]],
        }
        self.store.collection.get.return_value = {
            "ids": ["UNRATE"],
            "documents": ["title: Unemployment Rate | text: Labor market data."],
            "metadatas": [{"title": "Unemployment Rate", "units": "Percent"}],
        }
        self.client = self.enterContext(TestClient(app))

    def test_search_returns_flat_records(self) -> None:
        response = self.client.post("/search", json={"query": "US unemployment rate"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "id": "UNRATE",
                    "document": "title: Unemployment Rate | text: Labor market data.",
                    "metadata": {"title": "Unemployment Rate", "units": "Percent"},
                    "distance": 0.1,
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

    def test_top_k_is_limited_to_available_records(self) -> None:
        response = self.client.post("/search", json={"query": "jobs", "top_k": 100})
        self.assertEqual(response.status_code, 200)
        self.store.search.assert_called_once_with("jobs", top_k=50)

    def test_empty_collection_returns_no_matches(self) -> None:
        self.store.collection.count.return_value = 0
        response = self.client.post("/search", json={"query": "jobs"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
        self.store.search.assert_not_called()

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

    def test_lookup_returns_stored_record(self) -> None:
        response = self.client.get("/series/UNRATE")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "id": "UNRATE",
                "document": "title: Unemployment Rate | text: Labor market data.",
                "metadata": {"title": "Unemployment Rate", "units": "Percent"},
            },
        )
        self.store.collection.get.assert_called_once_with(
            ids=["UNRATE"], include=["documents", "metadatas"]
        )
        self.store.search.assert_not_called()

    def test_unknown_series_returns_404(self) -> None:
        self.store.collection.get.return_value = {
            "ids": [], "documents": [], "metadatas": []
        }
        response = self.client.get("/series/UNKNOWN")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Series not found."})

    def test_search_failure_is_not_silenced(self) -> None:
        self.store.search.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.client.post("/search", json={"query": "jobs"})

    def test_incomplete_search_response_is_rejected(self) -> None:
        self.store.search.return_value["distances"] = None
        with self.assertRaisesRegex(RuntimeError, "missing requested fields"):
            self.client.post("/search", json={"query": "jobs"})

    def test_incomplete_lookup_response_is_rejected(self) -> None:
        self.store.collection.get.return_value["metadatas"] = None
        with self.assertRaisesRegex(RuntimeError, "missing requested fields"):
            self.client.get("/series/UNRATE")


if __name__ == "__main__":
    unittest.main()
