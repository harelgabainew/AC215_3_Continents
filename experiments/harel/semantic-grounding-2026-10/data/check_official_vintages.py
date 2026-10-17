"""Check 12 frozen BLS excerpts against FRED as known on the release date.

Run from the repository root after other FRED acquisition finishes:
uv run --env-file .env --no-project python experiments/harel/semantic-grounding-2026-10/data/check_official_vintages.py

This experiment does not change production vintage behavior. It checks numerical
annotations directly, not model extraction or a natural-language end-to-end path.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "official_releases.jsonl"
OUTPUT = HERE.parent / "runs/official-vintage"
SELECTED = {f"official-{number:03d}" for number in range(1, 14)} - {"official-005"}
ENDPOINT = "https://api.stlouisfed.org/fred/series/observations"


def fetch(series_id, start, end, vintage, api_key):
    params = {
        "series_id": series_id,
        "observation_start": start,
        "observation_end": end,
        "realtime_start": vintage,
        "realtime_end": vintage,
        "file_type": "json",
    }
    url = ENDPOINT + "?" + urlencode(params | {"api_key": api_key})
    error_kind = None
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                payload = json.load(response)
            return {
                "request": params,
                "provider": ENDPOINT,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "response": payload,
            }
        except HTTPError as error:
            error_kind = f"HTTP {error.code}"
            if error.code not in (429, 500, 502, 503, 504):
                break
        except (URLError, TimeoutError, json.JSONDecodeError) as error:
            error_kind = type(error).__name__
        time.sleep(2 * (attempt + 1))
    # Do not print exception URLs: they contain the API key.
    raise RuntimeError(f"FRED request failed: {error_kind}")


def within_reported_precision(actual, reported):
    """A one-decimal release number denotes rounding, not infinite precision."""
    expected = Decimal(reported)
    step = Decimal(10) ** expected.as_tuple().exponent
    return actual.quantize(step, rounding=ROUND_HALF_UP) == expected


def evaluate(row, snapshot):
    reading = row["source_reading"]
    observations = {
        item["date"]: Decimal(item["value"])
        for item in snapshot["response"]["observations"]
        if item["value"] != "."
    }
    dates = reading.get("periods") or [reading["period_a"], reading["period_b"]]
    missing = [day for day in dates if day not in observations]
    if missing:
        return {"passed": False, "reason": "MISSING_VINTAGE_OBSERVATIONS", "missing_dates": missing}
    result = {
        "observations": [{"date": day, "value": str(observations[day])} for day in dates],
        "operation": reading["operation"],
        "checks": {},
    }
    checks = result["checks"]
    operation = reading["operation"]
    if operation == "level_equality":
        checks["all_reported_levels_equal"] = all(
            observations[day] == Decimal(reading["quantity"]) for day in dates
        )
    else:
        a, b = (observations[day] for day in dates)
        if operation == "relative_percent_change":
            if a <= 0:
                return result | {"passed": False, "reason": "NONPOSITIVE_BASELINE"}
            actual = Decimal(100) * (b - a) / a
            result["computed_percent_change"] = str(actual)
            checks["change_matches_reported_precision"] = within_reported_precision(actual, reading["quantity"])
        else:
            scale = Decimal(reading.get("series_scale", "1"))
            actual = (b - a) * scale
            result["computed_change"] = str(actual)
            checks["exact_change_matches"] = actual == Decimal(reading["quantity"])
            if operation == "difference_and_level":
                checks["exact_level_matches"] = b * scale == Decimal(reading["level"])
            elif operation == "difference_and_rounded_level":
                # The exact source phrase is "6.5 million", rounded to 100,000 people.
                actual_level = b * scale
                target = Decimal(reading["level"])
                checks["rounded_level_matches"] = target - 50000 <= actual_level < target + 50000
    result["passed"] = all(checks.values())
    return result


def main():
    api_key = os.environ.get("FRED_API_KEY")
    if not api_key:
        raise SystemExit("FRED_API_KEY is required; load the existing root .env without printing it.")
    rows = [json.loads(line) for line in SOURCE.read_text(encoding="utf-8").splitlines()]
    rows = [row for row in rows if row["id"] in SELECTED]
    assert len(rows) == 12
    raw_dir = OUTPUT / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for row in rows:
        assert len(row["relevant_series_ids"]) == 1
        sid = row["relevant_series_ids"][0]
        reading = row["source_reading"]
        dates = reading.get("periods") or [reading["period_a"], reading["period_b"]]
        vintage = row["source"]["release_date"]
        raw_file = raw_dir / f"{sid}--{vintage}.json"
        try:
            if raw_file.exists():
                snapshot = json.loads(raw_file.read_text(encoding="utf-8"))
            else:
                snapshot = fetch(sid, min(dates), max(dates), vintage, api_key)
                raw_file.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8", newline="\n")
                time.sleep(0.9)
            assert snapshot["request"]["realtime_start"] == vintage
            assert snapshot["request"]["realtime_end"] == vintage
            assert snapshot["response"]["realtime_start"] == vintage
            assert snapshot["response"]["realtime_end"] == vintage
            result = evaluate(row, snapshot)
        except (RuntimeError, ValueError, KeyError, AssertionError) as error:
            result = {"passed": False, "reason": str(error) if isinstance(error, RuntimeError) else type(error).__name__}
        results.append({"id": row["id"], "series_id": sid, "release_vintage": vintage, "source_url": row["source"]["urls"][0], "snapshot": str(raw_file.relative_to(OUTPUT)), **result})
        print(row["id"], sid, "PASS" if result["passed"] else "FAIL")
    report = {
        "dataset_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "count": len(results),
        "passed": sum(row["passed"] for row in results),
        "evidence": "Live FRED API with realtime_start=realtime_end set to each original BLS release date; cached provider snapshots retained without credentials.",
        "scope": "Direct verification of 12 annotated numeric excerpts. This is not a trained-model accuracy test or a production end-to-end test. It does not implement historical vintages in the application.",
        "results": results,
    }
    (OUTPUT / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{report['passed']}/{len(results)} original-vintage numeric checks passed")
    if report["passed"] != len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
