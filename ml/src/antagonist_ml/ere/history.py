"""Immutable, bounded FRED history snapshots for offline ERE experiments.

This module does not train models, infer series semantics, or silently fill gaps.
Raw responses and source vintage are retained so fitting can run without FRED.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from time import monotonic
from typing import Mapping

import httpx


MARTIN_SERIES = {
    "unemployment": "UNRATE",
    "cpi": "CPIAUCSL",
    "industrial_production": "INDPRO",
    "policy_rate": "FEDFUNDS",
    "retail_sales": "RSAFS",
    "business_loans": "BUSLOANS",
    "oil_price": "MCOILWTICO",
}
ENDPOINT = "https://api.stlouisfed.org/fred/series/observations"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_OBSERVATIONS = 10_000
MAX_SERIES = 32
SCHEMA_VERSION = "ere-history-1"


class SnapshotError(ValueError):
    """A stable reason whose message never contains provider URLs or secrets."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _fail(code: str, message: str):
    raise SnapshotError(code, message) from None


def _canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _date(value) -> date:
    if not isinstance(value, str):
        _fail("invalid_date", "Expected an ISO calendar date.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        _fail("invalid_date", "Expected an ISO calendar date.")
    if parsed.isoformat() != value:
        _fail("invalid_date", "Expected an ISO calendar date.")
    return parsed


def _configuration(series, start, end, vintage):
    if not isinstance(series, Mapping) or not 1 <= len(series) <= MAX_SERIES:
        _fail("invalid_series", "Supply between one and 32 named series.")
    if any(
        not isinstance(name, str)
        or re.fullmatch(r"[a-z][a-z0-9_]{0,63}", name) is None
        or not isinstance(sid, str)
        or re.fullmatch(r"[A-Za-z0-9_]{1,80}", sid) is None
        for name, sid in series.items()
    ) or len(set(series.values())) != len(series):
        _fail("invalid_series", "Series names and identifiers must be unique and filename-safe.")
    first, last, vintage_date = _date(start), _date(end), _date(vintage)
    if first > last or (last - first).days > 366 * 50:
        _fail("invalid_window", "The requested window must be ordered and at most 50 years.")
    if last > vintage_date:
        _fail("invalid_window", "The history window cannot end after its vintage.")


def parse_history_response(raw: bytes, *, start: str, end: str, vintage: str, allow_empty=False):
    if len(raw) > MAX_RESPONSE_BYTES:
        _fail("response_too_large", "The provider response exceeds the snapshot bound.")
    try:
        payload = json.loads(raw)
    except (ValueError, UnicodeError):
        _fail("invalid_response", "The provider returned invalid JSON.")
    if not isinstance(payload, dict):
        _fail("invalid_response", "The provider response must be an object.")
    if payload.get("realtime_start") != vintage or payload.get("realtime_end") != vintage:
        _fail("vintage_mismatch", "The provider did not preserve the requested vintage.")
    rows = payload.get("observations")
    if not isinstance(rows, list) or len(rows) > MAX_OBSERVATIONS or (not rows and not allow_empty):
        _fail("invalid_observations", "The response does not contain the required bounded observation list.")
    count = payload.get("count")
    if type(count) is not int or count != len(rows) or payload.get("offset") != 0:
        _fail("incomplete_response", "The response is incomplete or requires pagination.")
    first, last = _date(start), _date(end)
    normalized, previous = [], None
    for row in rows:
        if not isinstance(row, dict):
            _fail("invalid_observations", "Each observation must be an object.")
        current = _date(row.get("date"))
        if not first <= current <= last or (previous is not None and current <= previous):
            _fail("invalid_observation_dates", "Observation dates must be unique, ascending and within the requested window.")
        if row.get("realtime_start") != vintage or row.get("realtime_end") != vintage:
            _fail("vintage_mismatch", "An observation has inconsistent vintage metadata.")
        value = row.get("value")
        if not isinstance(value, str):
            _fail("invalid_observation_value", "Observation values must be decimal strings or the missing-value marker.")
        if value != ".":
            try:
                number = Decimal(value)
            except InvalidOperation:
                _fail("invalid_observation_value", "An observation is not a finite decimal value.")
            if not number.is_finite():
                _fail("invalid_observation_value", "An observation is not a finite decimal value.")
        normalized.append({"date": current.isoformat(), "value": None if value == "." else value})
        previous = current
    return normalized


def prepare_snapshot(
    destination: str | Path,
    *,
    api_key: str,
    series: Mapping[str, str] = MARTIN_SERIES,
    start: str = "2000-01-01",
    end: str = "2025-09-30",
    vintage: str | None = None,
    transport=None,
    total_timeout: float = 240,
    request_timeout: float = 30,
) -> dict:
    """Fetch an immutable snapshot with no retries, then commit its manifest last.

    FRED native observations are requested without transformations or aggregation.
    A monthly profile's semantic metadata and gap eligibility belong to the
    separate reviewed profile/features layer. An existing destination is never
    overwritten. Incomplete responses fail rather than imply full coverage.
    """
    destination = Path(destination)
    if destination.exists():
        _fail("snapshot_exists", "Snapshot destination already exists; choose a new directory.")
    if not isinstance(api_key, str) or not api_key.strip():
        _fail("missing_key", "A FRED credential is required for acquisition.")
    if not 0 < request_timeout <= 60 or not 0 < total_timeout <= 600:
        _fail("invalid_budget", "Acquisition timeouts must remain within configured bounds.")
    vintage = vintage or datetime.now(timezone.utc).date().isoformat()
    _configuration(series, start, end, vintage)
    started = monotonic()
    entries, raw_files = {}, {}
    with httpx.Client(transport=transport, follow_redirects=False) as client:
        for variable, sid in series.items():
            remaining = total_timeout - (monotonic() - started)
            if remaining <= 0:
                _fail("acquisition_timeout", "The history acquisition budget was exhausted.")
            params = {
                "series_id": sid,
                "observation_start": start,
                "observation_end": end,
                "realtime_start": vintage,
                "realtime_end": vintage,
                "file_type": "json",
                "sort_order": "asc",
                "offset": 0,
                "limit": MAX_OBSERVATIONS,
            }
            try:
                with client.stream(
                    "GET", ENDPOINT, params={**params, "api_key": api_key},
                    timeout=min(request_timeout, remaining),
                ) as response:
                    if response.status_code != 200:
                        _fail("provider_failure", "FRED did not return a successful history response.")
                    body = bytearray()
                    for chunk in response.iter_bytes():
                        if monotonic() - started > total_timeout:
                            _fail("acquisition_timeout", "The history acquisition budget was exhausted.")
                        body.extend(chunk)
                        if len(body) > MAX_RESPONSE_BYTES:
                            _fail("response_too_large", "The provider response exceeds the snapshot bound.")
            except httpx.HTTPError:
                raise SnapshotError("provider_failure", "FRED history acquisition failed; check connectivity and credentials.") from None
            raw = bytes(body)
            if api_key.encode() in raw:
                _fail("unsafe_response", "The provider response contains credential material and cannot be saved.")
            rows = parse_history_response(raw, start=start, end=end, vintage=vintage)
            filename = sid + ".json"
            raw_files[filename] = raw
            entries[variable] = {
                "series_id": sid,
                "source": ENDPOINT,
                "request": params,
                "acquired_at": datetime.now(timezone.utc).isoformat(),
                "realtime_start": vintage,
                "realtime_end": vintage,
                "raw_file": filename,
                "sha256": _digest(raw),
                "bytes": len(raw),
                "observation_count": len(rows),
                "missing_count": sum(row["value"] is None for row in rows),
                "first_date": rows[0]["date"],
                "last_date": rows[-1]["date"],
            }
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "evaluation_data_policy": "retrospective_revised_data",
        "start": start,
        "end": end,
        "vintage": vintage,
        "series": entries,
    }
    manifest["snapshot_id"] = _digest(_canonical(manifest))
    try:
        destination.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        _fail("snapshot_exists", "Snapshot destination already exists; choose a new directory.")
    for name, raw in raw_files.items():
        with (destination / name).open("xb") as output:
            output.write(raw)
    with (destination / "manifest.json").open("x", encoding="utf-8") as output:
        output.write(json.dumps(manifest, indent=2, allow_nan=False) + "\n")
    return manifest


def load_snapshot(destination: str | Path) -> tuple[dict, dict[str, list[dict]]]:
    """Verify hashes/metadata and return raw-decimal observations without network."""
    destination = Path(destination)
    try:
        manifest_bytes = (destination / "manifest.json").read_bytes()
        if len(manifest_bytes) > MAX_RESPONSE_BYTES:
            _fail("invalid_manifest", "The snapshot manifest exceeds its size bound.")
        manifest = json.loads(manifest_bytes)
        if not isinstance(manifest, dict) or manifest.get("schema_version") != SCHEMA_VERSION:
            _fail("invalid_manifest", "Unrecognized snapshot manifest.")
        unsigned = {k: v for k, v in manifest.items() if k != "snapshot_id"}
        if _digest(_canonical(unsigned)) != manifest.get("snapshot_id"):
            _fail("manifest_hash_mismatch", "The snapshot manifest identity does not match its contents.")
        entries = manifest["series"]
        series = {name: entry["series_id"] for name, entry in entries.items()}
        _configuration(series, manifest["start"], manifest["end"], manifest["vintage"])
        observations = {}
        for variable, entry in entries.items():
            if entry["raw_file"] != entry["series_id"] + ".json":
                _fail("invalid_manifest", "Unexpected snapshot filename.")
            expected_request = {
                "series_id": entry["series_id"],
                "observation_start": manifest["start"],
                "observation_end": manifest["end"],
                "realtime_start": manifest["vintage"],
                "realtime_end": manifest["vintage"],
                "file_type": "json", "sort_order": "asc", "offset": 0,
                "limit": MAX_OBSERVATIONS,
            }
            if (
                entry["request"] != expected_request
                or entry["source"] != ENDPOINT
                or entry["realtime_start"] != manifest["vintage"]
                or entry["realtime_end"] != manifest["vintage"]
            ):
                _fail("metadata_mismatch", "Snapshot request metadata is inconsistent.")
            path = destination / entry["raw_file"]
            if path.is_symlink() or path.stat().st_size > MAX_RESPONSE_BYTES:
                _fail("invalid_manifest", "Unexpected snapshot file type or size.")
            raw = path.read_bytes()
            if _digest(raw) != entry["sha256"] or len(raw) != entry["bytes"]:
                _fail("raw_hash_mismatch", "A snapshot response does not match its recorded bytes.")
            rows = parse_history_response(raw, start=manifest["start"], end=manifest["end"], vintage=manifest["vintage"])
            if (
                len(rows) != entry["observation_count"]
                or sum(row["value"] is None for row in rows) != entry["missing_count"]
                or rows[0]["date"] != entry["first_date"]
                or rows[-1]["date"] != entry["last_date"]
            ):
                _fail("metadata_mismatch", "Snapshot metadata disagrees with the recorded response.")
            observations[variable] = rows
        return manifest, observations
    except SnapshotError:
        raise
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise SnapshotError("invalid_manifest", "The snapshot is missing, incomplete or malformed.") from None
