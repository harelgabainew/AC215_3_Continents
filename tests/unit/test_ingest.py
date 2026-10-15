import unittest
from unittest.mock import MagicMock, patch

from services.rag_api.ingest import main

MODULE = "services.rag_api.ingest"


@patch(f"{MODULE}.FredVectorStore")
@patch(f"{MODULE}.get_popular_series")
class IngestTests(unittest.TestCase):
    def test_popular_series_are_added_to_the_store(self, get_popular_series: MagicMock, store_factory: MagicMock) -> None:
        get_popular_series.return_value = [{"id": "UNRATE", "title": "Unemployment Rate"}]
        store = main(["--limit", "10"])
        get_popular_series.assert_called_once_with(10)
        store.add.assert_called_once_with(get_popular_series.return_value)
        self.assertIs(store, store_factory.return_value)

    def test_default_limit_is_1000(self, get_popular_series: MagicMock, store_factory: MagicMock) -> None:
        main([])
        get_popular_series.assert_called_once_with(1000)

    def test_fred_failure_leaves_the_store_unopened(self, get_popular_series: MagicMock, store_factory: MagicMock) -> None:
        get_popular_series.side_effect = ValueError("Set FRED_API_KEY or pass api_key explicitly.")
        with self.assertRaises(ValueError):
            main([])
        store_factory.assert_not_called()


if __name__ == "__main__":
    unittest.main()
