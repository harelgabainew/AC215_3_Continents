"""Focused, offline checks for the FRED metadata functions."""

import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from data.metadata_ingestion.fred import get_popular_series, get_series_metadata

API_KEY = "a" * 32
MODULE = "data.metadata_ingestion.fred"


def mock_response(payload: object) -> MagicMock:
    response = MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(payload).encode()
    return response


class MetadataIngestionTests(unittest.TestCase):
    @patch(f"{MODULE}.urlopen")
    def test_top_50_request_and_metadata(self, urlopen: MagicMock) -> None:
        records = [
            {"id": f"S{index}", "title": "Example", "popularity": 100 - index}
            for index in range(50)
        ]
        urlopen.return_value = mock_response({"seriess": records})
        self.assertEqual(get_popular_series(limit=50, api_key=API_KEY), records)
        url, = urlopen.call_args.args
        self.assertEqual(urlsplit(url).path, "/fred/series/search")
        self.assertEqual(
            parse_qs(urlsplit(url).query),
            {
                "api_key": [API_KEY],
                "file_type": ["json"],
                "search_text": ["*"],
                "search_type": ["series_id"],
                "order_by": ["popularity"],
                "sort_order": ["desc"],
                "limit": ["50"],
            },
        )
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 30.0)

    @patch(f"{MODULE}.urlopen")
    def test_individual_metadata_uses_environment_key(self, urlopen: MagicMock) -> None:
        record = {"id": "UNRATE", "title": "Example", "popularity": 100}
        urlopen.return_value = mock_response({"seriess": [record]})
        with patch.dict("os.environ", {"FRED_API_KEY": API_KEY}):
            self.assertEqual(get_series_metadata(" UNRATE "), record)
        url, = urlopen.call_args.args
        self.assertEqual(urlsplit(url).path, "/fred/series")
        self.assertEqual(
            parse_qs(urlsplit(url).query),
            {"series_id": ["UNRATE"], "api_key": [API_KEY], "file_type": ["json"]},
        )

    @patch(f"{MODULE}.urlopen")
    def test_missing_key(self, urlopen: MagicMock) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(ValueError, "FRED_API_KEY"):
                get_popular_series()
        urlopen.assert_not_called()

if __name__ == "__main__":
    unittest.main()
