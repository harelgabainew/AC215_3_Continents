import io
import unittest
from datetime import date
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from fastapi.testclient import TestClient

from services.rag_api.api import app

MODULE = "services.rag_api.api"


class MetadataApiTests(unittest.TestCase):
    def setUp(self) -> None:
        store_patch = patch(f"{MODULE}.FredVectorStore")
        self.store_factory = store_patch.start()
        self.addCleanup(store_patch.stop)
        self.store = self.store_factory.return_value
        self.store.search.return_value = [
            {
                "id": "UNRATE",
                "chunk_id": "UNRATE#0",
                "document": "title: Unemployment Rate | text: Labor market data.",
                "metadata": {"series_id": "UNRATE", "title": "Unemployment Rate"},
                "distance": 0.1,
            }
        ]
        self.client = self.enterContext(TestClient(app))

    def test_search_returns_the_store_results(self) -> None:
        response = self.client.post("/search", json={"query": "US unemployment rate"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.store.search.return_value)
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

    @patch(f"{MODULE}.get_data")
    def test_data_returns_fred_observations(self, get_data: MagicMock) -> None:
        get_data.return_value = {"series_id": "UNRATE", "observations": []}
        response = self.client.get("/data/UNRATE", params={"start": "2023-01-01", "end": "2023-04-01"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"series_id": "UNRATE", "observations": []})
        get_data.assert_called_once_with("UNRATE", date(2023, 1, 1), date(2023, 4, 1))

    def test_data_rejects_malformed_dates(self) -> None:
        response = self.client.get("/data/UNRATE", params={"start": "January", "end": "2023-04-01"})
        self.assertEqual(response.status_code, 422)

    @patch(f"{MODULE}.get_data")
    def test_data_passes_on_fred_rejections(self, get_data: MagicMock) -> None:
        body = io.BytesIO(b'{"error_code": 400, "error_message": "Bad Request. The series does not exist."}')
        get_data.side_effect = HTTPError("https://fred.example", 400, "Bad Request", {}, body)
        response = self.client.get("/data/NOPE", params={"start": "2023-01-01", "end": "2023-04-01"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"detail": "Bad Request. The series does not exist."})


if __name__ == "__main__":
    unittest.main()
