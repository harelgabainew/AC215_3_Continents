"""Focused, offline checks for the FRED metadata functions."""

import io
import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from xml.etree.ElementTree import ParseError

import pandas as pd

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
        self.assertEqual(get_popular_series(api_key=API_KEY), records)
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

    @patch(f"{MODULE}.Fred.get_series_info", autospec=True)
    def test_individual_metadata_uses_fredapi_and_environment_key(
        self, get_series_info: MagicMock
    ) -> None:
        record = {"id": "UNRATE", "title": "Example", "popularity": "100"}
        get_series_info.return_value = pd.Series(record)
        with patch.dict("os.environ", {"FRED_API_KEY": API_KEY}):
            metadata = get_series_metadata(" UNRATE ")
        self.assertEqual(metadata, {**record, "popularity": 100})
        self.assertNotIn("notes", metadata)
        get_series_info.assert_called_once()
        client, series_id = get_series_info.call_args.args
        self.assertEqual(client.api_key, API_KEY)
        self.assertEqual(series_id, "UNRATE")

    @patch(f"{MODULE}.urlopen")
    def test_missing_key(self, urlopen: MagicMock) -> None:
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(ValueError, "FRED_API_KEY"):
                get_popular_series()
        urlopen.assert_not_called()

    @patch(f"{MODULE}.urlopen")
    def test_incomplete_search_response(self, urlopen: MagicMock) -> None:
        for payload in ({}, {"seriess": []}):
            with self.subTest(payload=payload), self.assertRaises(RuntimeError):
                urlopen.return_value = mock_response(payload)
                get_popular_series(limit=1, api_key=API_KEY)
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"not JSON"
        urlopen.return_value = response
        with self.assertRaisesRegex(RuntimeError, "FRED search failed"):
            get_popular_series(api_key=API_KEY)

    @patch(f"{MODULE}.urlopen")
    def test_search_failures_do_not_retry_or_expose_key(self, urlopen: MagicMock) -> None:
        failures = [
            HTTPError(f"https://example.test?api_key={API_KEY}", 429, API_KEY, {}, io.BytesIO()),
            URLError(API_KEY),
            TimeoutError(API_KEY),
        ]
        for failure in failures:
            with self.subTest(failure=type(failure).__name__):
                urlopen.reset_mock()
                urlopen.side_effect = failure
                with self.assertRaises(RuntimeError) as error:
                    get_popular_series(api_key=API_KEY)
                urlopen.assert_called_once()
                self.assertNotIn(API_KEY, str(error.exception))
                self.assertTrue(error.exception.__suppress_context__)

    @patch(f"{MODULE}.Fred", autospec=True)
    def test_metadata_failures_do_not_retry_or_expose_key(self, fred: MagicMock) -> None:
        for failure in (URLError(API_KEY), ValueError(API_KEY), ParseError(API_KEY)):
            with self.subTest(failure=type(failure).__name__):
                fred.return_value.get_series_info.reset_mock()
                fred.return_value.get_series_info.side_effect = failure
                with self.assertRaises(RuntimeError) as error:
                    get_series_metadata("UNRATE", api_key=API_KEY)
                fred.return_value.get_series_info.assert_called_once_with("UNRATE")
                self.assertNotIn(API_KEY, str(error.exception))
                self.assertTrue(error.exception.__suppress_context__)

if __name__ == "__main__":
    unittest.main()
