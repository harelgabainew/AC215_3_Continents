import json
import os
from datetime import UTC, date, datetime
from urllib.parse import urlencode
from urllib.request import urlopen

BASE_URL = "https://api.stlouisfed.org/fred/"
TIMEOUT = 30.0


def request(endpoint: str, params: dict, api_key: str | None = None) -> dict:
    api_key = api_key or os.environ.get("FRED_API_KEY")
    if not api_key:
        raise ValueError("Set FRED_API_KEY or pass api_key explicitly.")

    query = urlencode({**params, "api_key": api_key, "file_type": "json"})
    with urlopen(f"{BASE_URL}{endpoint}?{query}", timeout=TIMEOUT) as response:
        return json.load(response)


def get_popular_series(limit: int = 1000, *, api_key: str | None = None) -> list[dict]:
    # A wildcard series-ID search sorted by popularity returns the most popular series.
    params = {
        "search_text": "*",
        "search_type": "series_id",
        "order_by": "popularity",
        "sort_order": "desc",
        "limit": limit,
    }
    return request("series/search", params, api_key)["seriess"]


def get_series_metadata(series_id: str, *, api_key: str | None = None) -> dict:
    return request("series", {"series_id": series_id.strip()}, api_key)["seriess"][0]


def get_data(
    series_id: str, start: date, end: date, *, api_key: str | None = None
) -> dict:
    """Observations of one series between two dates, as FRED publishes them now (D14)."""
    params = {
        "series_id": series_id.strip(),
        "observation_start": start,
        "observation_end": end,
    }
    response = request("series/observations", params, api_key)
    return {
        "series_id": series_id.strip(),
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        # The revision of the data that FRED served; it changes when FRED revises the series.
        "realtime_start": response["realtime_start"],
        "realtime_end": response["realtime_end"],
        # Values stay strings to keep exact decimals; FRED's "." means missing, never zero.
        "observations": [
            {
                "date": item["date"],
                "value": None if item["value"] == "." else item["value"],
            }
            for item in response["observations"]
        ],
    }
