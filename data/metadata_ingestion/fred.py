import json
import os
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from xml.etree.ElementTree import ParseError

from fredapi import Fred


def get_popular_series(
    limit: int = 50, *, api_key: str | None = None, timeout: float = 30.0
) -> list[dict[str, object]]:
    api_key = api_key if api_key is not None else os.environ.get("FRED_API_KEY")
    if not api_key:
        raise ValueError("Set FRED_API_KEY or pass api_key explicitly.")

    params = {
        "api_key": api_key,
        "file_type": "json",
        "search_text": "*",
        "search_type": "series_id",
        "order_by": "popularity",
        "sort_order": "desc",
        "limit": limit,
    }
    url = "https://api.stlouisfed.org/fred/series/search?" + urlencode(params)
    try:
        with urlopen(url, timeout=timeout) as response:
            series = json.load(response)["seriess"]
    except (URLError, TimeoutError, ValueError, KeyError):
        raise RuntimeError("FRED search failed. Check the API key and connection.") from None

    return series


def get_series_metadata(
    series_id: str, *, api_key: str | None = None
) -> dict[str, object]:
    client = Fred(api_key=api_key)

    try:
        metadata = client.get_series_info(series_id.strip()).to_dict()
        for field in ("popularity", "group_popularity"):
            if field in metadata:
                metadata[field] = int(metadata[field])
    except (URLError, TimeoutError, ValueError, ParseError):
        raise RuntimeError(
            "Could not fetch FRED metadata. Check the API key, series ID, and connection."
        ) from None

    return metadata
