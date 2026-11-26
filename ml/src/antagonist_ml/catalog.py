"""Metadata catalog shared by grounding and verification; no observation data."""

import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "configs/catalog.yaml").read_text(encoding="utf-8"))
RAW_METADATA = (ROOT / "configs" / CONFIG["metadata_file"]).read_bytes()
SNAPSHOT = json.loads(RAW_METADATA)
FINGERPRINT = hashlib.sha256(RAW_METADATA).hexdigest()
SERIES = {}
for record in SNAPSHOT["series"]:
    series_id = record["id"]
    reviewed = CONFIG["series"].get(series_id, {})
    for field in ("title", "units", "frequency", "seasonal_adjustment"):
        if field in reviewed and record[field] != reviewed[field]:
            raise ValueError(
                f"Reviewed {series_id} {field} differs from the metadata catalog"
            )
    SERIES[series_id] = {
        **record,
        "provider": "FRED",
        "source_url": f"https://fred.stlouisfed.org/series/{series_id}",
        "geography": "As defined by the FRED series",
        "first_period": record["observation_start"],
        "aggregation": "Exact observation comparison",
        "operators": ["higher", "lower", "unchanged"],
        "difference_unit": "percentage points"
        if record["units"] == "Percent"
        else record["units"],
        **CONFIG["series"].get(series_id, {}),
    }
CATALOG = {
    **CONFIG,
    "series": SERIES,
    "metadata_version": SNAPSHOT["version"],
    "fingerprint": FINGERPRINT,
    "document_version": yaml.safe_load(
        (ROOT / "configs/chunking_policy.yaml").read_text(encoding="utf-8")
    )["document_version"],
}


def valid_value(value, meta):
    """Bounds are series-specific; negative values are valid for many FRED series."""
    from decimal import Decimal

    return value.is_finite() and all(
        bound not in meta or check(value, Decimal(meta[bound]))
        for bound, check in (
            ("minimum", lambda a, b: a >= b),
            ("maximum", lambda a, b: a <= b),
        )
    )
