import json
import os
from urllib.parse import urlencode
from urllib.request import urlopen

BASE_URL = "https://api.stlouisfed.org/fred/"
TIMEOUT = 30.0


def get_series(endpoint: str, params: dict, api_key: str | None = None) -> list[dict]:
    api_key = api_key or os.environ.get("FRED_API_KEY")
    if not api_key:
        raise ValueError("Set FRED_API_KEY or pass api_key explicitly.")

    query = urlencode({**params, "api_key": api_key, "file_type": "json"})
    with urlopen(f"{BASE_URL}{endpoint}?{query}", timeout=TIMEOUT) as response:
        return json.load(response)["seriess"]


def get_popular_series(limit: int = 1000, *, api_key: str | None = None) -> list[dict]:
    # A wildcard series-ID search sorted by popularity returns the most popular series.
    params = {
        "search_text": "*",
        "search_type": "series_id",
        "order_by": "popularity",
        "sort_order": "desc",
        "limit": limit,
    }
    return get_series("series/search", params, api_key)


def get_series_metadata(series_id: str, *, api_key: str | None = None) -> dict:
    return get_series("series", {"series_id": series_id.strip()}, api_key)[0]
