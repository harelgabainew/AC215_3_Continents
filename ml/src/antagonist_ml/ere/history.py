"""Strict parsing of bounded FRED history responses for on-demand ERE fits.

This module does not infer series semantics or silently fill gaps.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal, InvalidOperation

ENDPOINT = "https://api.stlouisfed.org/fred/series/observations"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_OBSERVATIONS = 10_000


class SnapshotError(ValueError):
    """A stable reason whose message never contains provider URLs or secrets."""

    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _fail(code: str, message: str):
    raise SnapshotError(code, message) from None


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


def parse_history_response(raw: bytes, *, start: str, end: str, vintage: str, allow_empty=False):
    if len(raw) > MAX_RESPONSE_BYTES:
        _fail("response_too_large", "The provider response exceeds its size bound.")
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
