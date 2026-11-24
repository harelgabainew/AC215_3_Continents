"""Pinned metadata catalog for reproducible indexing, without numerical observations."""

import hashlib
import json
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parents[2] / "configs/fred_catalog.json"
RAW = PATH.read_bytes()
SNAPSHOT = json.loads(RAW)
FINGERPRINT = hashlib.sha256(RAW).hexdigest()
RECORDS = SNAPSHOT["series"]
IDS = {item["id"] for item in RECORDS}
REVIEWED = yaml.safe_load((PATH.parent / "catalog.yaml").read_text(encoding="utf-8"))[
    "series"
]
ALIASES = {
    alias.lower(): series_id
    for series_id, meta in REVIEWED.items()
    for alias in meta.get("aliases", [])
}
