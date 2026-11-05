"""FRED fetching functions copied from services.rag_api.fred."""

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


def get_data(
    series_id: str, start: date, end: date, *, api_key: str | None = None
) -> dict:
    """Fetch one series over a date range using FRED's current data vintage."""
    params = {
        "series_id": series_id.strip(),
        "observation_start": start,
        "observation_end": end,
    }
    response = request("series/observations", params, api_key)
    return {
        "series_id": series_id.strip(),
        "retrieved_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "realtime_start": response["realtime_start"],
        "realtime_end": response["realtime_end"],
        "observations": [
            {
                "date": item["date"],
                "value": None if item["value"] == "." else item["value"],
            }
            for item in response["observations"]
        ],
    }
