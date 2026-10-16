"""Explicitly refresh the 1,000-series metadata catalog. Does not fetch observations.

uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
Then regenerate examples and rebuild/start the Docker stack.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.rag_api.fred import get_popular_series


def main():
    records = get_popular_series(1000)
    if len(records) != 1000 or len({row["id"] for row in records}) != 1000:
        raise ValueError("Expected 1000 unique series")
    if not {"UNRATE", "PAYEMS", "CPIAUCSL"} <= {row["id"] for row in records}:
        raise ValueError("Reviewed aliases are absent from the popularity catalog")
    fields = (
        "id",
        "title",
        "notes",
        "units",
        "frequency",
        "frequency_short",
        "seasonal_adjustment",
        "observation_start",
        "observation_end",
        "last_updated",
        "popularity",
    )
    acquired = datetime.now(timezone.utc)
    result = {
        "version": f"fred-popular-1000-{acquired.date()}",
        "acquired_at": acquired.isoformat(),
        "source": "FRED series/search",
        "order_by": "popularity",
        "series": [{key: row.get(key) for key in fields} for row in records],
    }
    (ROOT / "configs/fred_catalog.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print("Saved metadata for 1000 series; no observations fetched.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit("Metadata refresh failed: " + type(exc).__name__) from None
