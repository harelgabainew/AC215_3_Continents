"""Read-only real FRED acquisition, reproducible cache and deterministic arithmetic."""

from datetime import date, datetime, timezone
from decimal import Decimal
from itertools import product
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from grounding import Unresolved

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def key_from_environment():
    key = os.getenv("FRED_API_KEY")
    if not key:
        for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("FRED_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("\"'")
                break
    if not key:
        raise RuntimeError("FRED_API_KEY missing; no LLM credentials are required")
    return key


class Evidence:
    def __init__(self, catalog, *, refresh=False):
        self.catalog = catalog
        self.refresh = refresh
        self.records = {}
        self.trace = []

    def snapshot(self, sid):
        if sid not in self.catalog:
            raise Unresolved("Series outside pinned catalog")
        if sid not in self.records:
            path = HERE / "cache" / f"{sid}.json"
            if path.exists() and not self.refresh:
                record = json.loads(path.read_text())
            else:
                params = {"series_id": sid, "api_key": key_from_environment(), "file_type": "json",
                          "observation_start": "1947-01-01", "observation_end": date.today().isoformat(),
                          "units": "lin", "limit": 100000, "sort_order": "asc"}
                for attempt in range(4):
                    try:
                        with urlopen("https://api.stlouisfed.org/fred/series/observations?" + urlencode(params), timeout=40) as response:
                            payload = json.load(response)
                        if payload.get("units") != "lin" or int(payload["count"]) != len(payload["observations"]):
                            raise ValueError("Incomplete or transformed evidence")
                        record = {"series_id": sid, "acquired_at": datetime.now(timezone.utc).isoformat(),
                                  "realtime_start": payload["realtime_start"], "realtime_end": payload["realtime_end"],
                                  "observations": [{"date": x["date"], "value": None if x["value"] == "." else x["value"]} for x in payload["observations"]]}
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(json.dumps(record) + "\n", encoding="utf-8")
                        time.sleep(.55)
                        break
                    except Exception as error:
                        if attempt == 3:
                            raise RuntimeError(f"FRED acquisition failed for {sid} ({type(error).__name__}); URL omitted") from None
                        time.sleep(2 ** attempt)
            self.records[sid] = record
        return self.records[sid]

    def day(self, sid, period):
        frequency = self.catalog[sid]["frequency"].split(",")[0]
        if frequency == "Monthly" and re.fullmatch(r"\d{4}-\d{2}", period):
            return period + "-01"
        if frequency == "Quarterly" and re.fullmatch(r"\d{4}Q[1-4]", period):
            return f"{period[:4]}-{3 * int(period[-1]) - 2:02}-01"
        if frequency == "Annual" and re.fullmatch(r"\d{4}", period):
            dates = [x["date"] for x in self.snapshot(sid)["observations"] if x["date"].startswith(period + "-")]
            if len(dates) > 1:
                raise Unresolved("Multiple annual observations")
            return dates[0] if dates else period + "-01-01"
        if frequency in ("Daily", "Weekly") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
            return date.fromisoformat(period).isoformat()
        raise Unresolved(f"{period} does not fit {sid}'s {frequency} observations")

    def read(self, sid, period, transform="level", magnitude=False):
        day = self.day(sid, period)
        record = self.snapshot(sid)
        values = {x["date"]: x["value"] for x in record["observations"]}
        days = [day]
        if transform == "yoy":
            if self.catalog[sid]["frequency"].split(",")[0] != "Monthly":
                raise Unresolved("Year-over-year transformation only enabled for monthly levels")
            d = date.fromisoformat(day)
            days = [d.replace(year=d.year - 1).isoformat(), day]
        raws = [values.get(d) for d in days]
        self.trace.extend({"series_id": sid, "date": d, "value": value,
                           "acquired_at": record["acquired_at"], "realtime_start": record["realtime_start"],
                           "source_url": f"https://fred.stlouisfed.org/series/{sid}"} for d, value in zip(days, raws))
        if None in raws:
            return None
        nums = [Decimal(v) for v in raws]
        if not all(n.is_finite() for n in nums):
            raise ValueError("Non-finite observation")
        if transform == "yoy":
            if nums[0] <= 0:
                raise Unresolved("Year-over-year transform requires a positive baseline")
            x = 100 * (nums[1] / nums[0] - 1)
        else:
            x = nums[0]
        # Deficit is the negative of the reported signed balance, not abs(balance).
        return -x if magnitude else x

    def manifest(self):
        return [{"series_id": sid, "acquired_at": record["acquired_at"],
                 "realtime_start": record["realtime_start"], "realtime_end": record["realtime_end"],
                 "observation_count": len(record["observations"]),
                 "sha256": hashlib.sha256((HERE / "cache" / f"{sid}.json").read_bytes()).hexdigest()}
                for sid, record in sorted(self.records.items())]


def holds(value, op, quantity):
    q = Decimal(quantity)
    if op == "about":
        half = Decimal(5).scaleb(q.as_tuple().exponent - 1)
        return q - half <= value < q + half
    return {"above": value > q, "below": value < q, "equal": value == q,
            "more": value > q, "less": 0 < value < q}[op]


def dollar_unit_scale(meta):
    units = meta["units"].lower()
    return Decimal(10**9 if "billions" in units else 10**6 if "millions" in units else 1000 if "thousands" in units else 1)


def verify(spec, evidence):
    if spec.measure == "percent_or_pp":
        readings = [verify(replace(spec, measure=m), evidence) for m in ("percent", "pp")]
        labels = {v for v, _ in readings}
        return (readings[0][0] if len(labels) == 1 else "NO_CONCLUSION"), [c for _, cs in readings for c in cs]
    outcomes, calculations = [], []
    right_series = spec.right.series if spec.right else [None]
    for left_sid, right_sid in product(spec.left.series, right_series):
        if (spec.right and len(spec.left.series) > 1 and len(spec.right.series) > 1
                and evidence.catalog[left_sid]["seasonal_adjustment"] != evidence.catalog[right_sid]["seasonal_adjustment"]):
            continue  # Compare paired SA/NSA alternatives, not arbitrary mixed bases.
        read = lambda sid, p, metric: evidence.read(sid, p, metric.transform, metric.magnitude)
        if spec.kind == "value":
            value = read(left_sid, spec.periods[0], spec.left)
            if value is None:
                outcomes.append("NO_CONCLUSION"); continue
            value = value * dollar_unit_scale(evidence.catalog[left_sid]) / Decimal(spec.scale)
            # Percent/index observations are already in their advertised units.
            if spec.measure in ("percent", "pp"):
                value = read(left_sid, spec.periods[0], spec.left)
            result = holds(value, spec.operator, spec.quantity)
            calculations.append(f"{value} {spec.operator} {spec.quantity}")
        else:
            if spec.kind == "cross":
                b = read(left_sid, spec.periods[0], spec.left)
                a = read(right_sid, spec.periods[0], spec.right)
                if spec.left.transform == spec.right.transform == "level":
                    if evidence.catalog[left_sid]["units"] != evidence.catalog[right_sid]["units"]:
                        units = [evidence.catalog[s]["units"].lower() for s in (left_sid, right_sid)]
                        counts = all("thousands" in u and ("persons" in u or "level" in u) for u in units)
                        dollars = all(u in ("millions of dollars", "billions of dollars") for u in units)
                        if counts:
                            pass  # Reviewed count dimensions; both expressed in thousands.
                        elif dollars:
                            b *= dollar_unit_scale(evidence.catalog[left_sid])
                            a *= dollar_unit_scale(evidence.catalog[right_sid])
                        else:
                            outcomes.append("NO_CONCLUSION"); continue
            else:
                a, b = [read(left_sid, p, spec.left) for p in spec.periods]
            if a is None or b is None:
                outcomes.append("NO_CONCLUSION"); continue
            if spec.kind in ("compare", "cross"):
                result = {"higher": b > a, "lower": b < a, "same": b == a}[spec.operator]
                calculations.append(f"{b} {spec.operator} {a}")
            else:
                if spec.measure == "percent":
                    if a <= 0:
                        outcomes.append("NO_CONCLUSION"); continue
                    change = 100 * (b - a) / a
                elif spec.measure == "pp":
                    if not evidence.catalog[left_sid]["units"].startswith("Percent"):
                        raise Unresolved("Percentage-point change needs percent units")
                    change = b - a
                else:
                    change = (b - a) * dollar_unit_scale(evidence.catalog[left_sid]) / Decimal(spec.scale)
                size = spec.direction * change
                result = size > 0 and holds(size, spec.operator, spec.quantity)
                calculations.append(f"directed change {size} {spec.operator} {spec.quantity} ({spec.measure})")
        outcomes.append("SUPPORTED" if result else "REFUTED")
    unique = set(outcomes)
    return (outcomes[0] if len(unique) == 1 else "NO_CONCLUSION"), calculations
