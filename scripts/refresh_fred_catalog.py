"""Explicitly refresh the 1,000-series metadata catalog. Does not fetch observations.

uv run --project services/api --locked --env-file .env python scripts/refresh_fred_catalog.py
Then regenerate examples and rebuild/start the Docker stack.
"""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from configs.fred_catalog_schema import (
    STOCK_FLOW_FIELD,
    catalog_bytes,
    validate_stock_flow,
)
from services.rag_api.fred import get_popular_series

CATALOG_PATH = ROOT / "configs/fred_catalog.json"
DEFINITION_FIELDS = (
    "title", "notes", "units", "frequency", "frequency_short", "seasonal_adjustment",
)


def carry_stock_flow(records: list[dict], previous: list[dict], labels: dict) -> list[dict]:
    old_by_id = {row["id"]: row for row in previous}
    unknown = set(labels) - {row["id"] for row in records}
    if unknown:
        raise ValueError(f"Stock/flow labels for IDs not in the refreshed catalog: {', '.join(sorted(unknown))}")
    result = []
    for row in records:
        series_id = row["id"]
        old = old_by_id.get(series_id)
        label = labels.get(series_id)
        if series_id not in labels and old is not None and all(
            old.get(field) == row.get(field) for field in DEFINITION_FIELDS
        ):
            label = old.get(STOCK_FLOW_FIELD)
        result.append({**row, STOCK_FLOW_FIELD: label})
    validate_stock_flow(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, help="JSON object mapping refreshed FRED IDs to stock or flow")
    args = parser.parse_args()
    labels = json.loads(args.labels.read_bytes()) if args.labels else {}
    if not isinstance(labels, dict):
        raise ValueError("--labels must contain a JSON object mapping FRED IDs to stock or flow")
    previous = json.loads(CATALOG_PATH.read_bytes())
    records = get_popular_series(1000)
    if len(records) != 1000 or len({row["id"] for row in records}) != 1000:
        raise ValueError("Expected 1000 unique series")
    if not {"UNRATE", "PAYEMS", "CPIAUCSL"} <= {row["id"] for row in records}:
        raise ValueError("Reviewed aliases are absent from the popularity catalog")
    fields = (
        "id",
        *DEFINITION_FIELDS,
        "observation_start",
        "observation_end",
        "last_updated",
        "popularity",
    )
    acquired = datetime.now(UTC)
    result = {
        "version": f"fred-popular-1000-{acquired.date()}",
        "acquired_at": acquired.isoformat(),
        "source": "FRED series/search",
        "order_by": "popularity",
        "series": carry_stock_flow(
            [{key: row.get(key) for key in fields} for row in records],
            previous["series"],
            labels,
        ),
    }
    CATALOG_PATH.write_bytes(catalog_bytes(result))
    print("Saved metadata for 1000 series; no observations fetched.")


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        raise SystemExit(f"Metadata refresh failed: {exc}") from None
    except Exception as exc:
        raise SystemExit("Metadata refresh failed: " + type(exc).__name__) from None
