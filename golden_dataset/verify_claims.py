"""Verify every claim of golden_claims.jsonl and write its label.

golden_claims.jsonl holds the dataset: id, claim, label. checks.jsonl says, for each id, how the
claim is checked. Every label is computed from the series in our Chroma database and
observations fetched from FRED now (D14). The series in Chroma are those of the pinned catalog
configs/fred_catalog.json: ingestion builds the index from it and refuses an index that does
not match it. Nothing is written if any claim fails.

Rules:
- Every series a claim is checked against must be in the catalog; otherwise the run stops.
- Periods: "2020-04" (monthly), "2020Q2" (quarterly), "2020" (annual), "2023-12-25" (daily or
  weekly; the date FRED uses).
- A missing value (FRED's ".") or an unpublished period gives NO_CONCLUSION. A missing value
  is never treated as zero.
- yoy_pct = 100 * (x[t] / x[t - 12 months] - 1), computed from the published levels.
- Changes: "pp" = b - a (series in percent); "pct" = 100 * (b - a) / a, which needs a > 0;
  "abs" = (b - a) / scale, in the claim's unit. A claimed rise must be a rise, a fall a fall.
- "about q" holds when the actual value rounds to q at the claim's precision ("9.1" holds for
  [9.05, 9.15)). "above", "below", "more" and "less" are strict.
- A claim may have several readings ("inflation" as seasonally adjusted or unadjusted CPI);
  all readings must give the same verdict.
- Comparing two series needs the same units in the catalog, unless the reading declares a
  conversion factor for a; otherwise NO_CONCLUSION.
- An outside_catalog claim is OUT_OF_SCOPE when its FRED series is not in the catalog (and
  exists in FRED) and no catalog title matches its topic.
- Each check states what the claim is meant to test ("decided" by default, or a reason code);
  the run stops if the computed result disagrees, which catches claims that hit missing data
  by accident.

Run from the repository root with FRED_API_KEY set:
    uv run --no-project python -m golden_dataset.verify_claims
"""

import json
import re
import time
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.error import URLError

from services.rag_api.fred import get_data, get_series_metadata

HERE = Path(__file__).resolve().parent
DATASET = HERE / "golden_claims.jsonl"
CHECKS = HERE / "checks.jsonl"
CATALOG = HERE.parent / "configs" / "fred_catalog.json"
FETCH_START = date(1947, 1, 1)

SHAPES = {  # kind: the field naming the comparison, and its allowed values
    "compare": ("op", {"higher", "lower", "same"}),
    "value": ("cmp", {"about", "above", "below", "equal"}),
    "change": ("cmp", {"about", "more", "less"}),
}
PERIOD_FORMATS = {
    "Monthly": r"\d{4}-\d{2}",
    "Quarterly": r"\d{4}Q[1-4]",
    "Annual": r"\d{4}",
    "Weekly": r"\d{4}-\d{2}-\d{2}",
    "Daily": r"\d{4}-\d{2}-\d{2}",
}


def well_formed(check: dict) -> bool:
    kind = check.get("kind")
    if kind == "outside_catalog":
        return bool(check.get("absent") or check.get("absent_titles"))
    if kind not in SHAPES or check.get(SHAPES[kind][0]) not in SHAPES[kind][1] or not check.get("readings"):
        return False
    if kind != "compare" and "quantity" not in check:
        return False
    if kind == "change" and check.get("direction") not in ("rose", "fell"):
        return False
    sides = ("at",) if kind == "value" else ("a", "b")
    return all(all(s in r for s in sides) and r.get("transform", "level") in ("level", "yoy_pct")
               and (kind != "change" or r.get("measure") in ("pp", "pct", "abs"))
               and (r.get("measure") != "abs" or "scale" in r)
               for r in check["readings"])


def prepare(check: dict) -> dict:
    """The check with its defaults filled in. Stops on a malformed check."""
    if not well_formed(check):
        raise SystemExit(f"Malformed check: {json.dumps(check)}")
    check = {"expect": "decided", "absent": [], "absent_titles": []} | check
    check["readings"] = [{"transform": "level"} | ({"scale": "1"} if "at" in r else {}) | r
                         for r in check.get("readings", [])]
    return check


def read_jsonl(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if repeated := sorted(i for i, n in Counter(r["id"] for r in rows).items() if n > 1):
        raise SystemExit(f"Repeated ids in {path.name}: {repeated}")
    return rows


def with_retries(call, *args):
    """FRED sometimes answers 502/503; retry those a few times, fail on anything else."""
    for attempt in range(4):
        try:
            return call(*args)
        except URLError as error:  # HTTPError is a URLError with a status code
            if getattr(error, "code", 500) < 500 or attempt == 3:
                raise
        time.sleep(2 * 2**attempt)


def load_catalog() -> dict[str, dict]:
    return {s["id"]: s for s in json.loads(CATALOG.read_text(encoding="utf-8"))["series"]}


def months_before(day: date, months: int) -> date:
    total = day.year * 12 + day.month - 1 - months
    return date(total // 12, total % 12 + 1, 1)


def interval(quantity: str) -> tuple[Decimal, Decimal]:
    """The values that round to quantity: "9.1" -> [9.05, 9.15)."""
    q = Decimal(quantity)
    half = Decimal(5).scaleb(q.as_tuple().exponent - 1)
    return q - half, q + half


def verdict(holds: bool) -> str:
    return "SUPPORTED" if holds else "REFUTED"


class Evidence:
    """The observations of every series used, one FRED request per series, so that all
    claims use the same retrieval."""

    def __init__(self, catalog: dict[str, dict], fetch=None) -> None:
        self.catalog = catalog
        self.fetch = fetch or (lambda series_id: with_retries(get_data, series_id, FETCH_START, date.today()))
        self.fetched: dict[str, dict[str, str | None]] = {}

    def values(self, series_id: str) -> dict[str, str | None]:
        if series_id not in self.catalog:
            raise SystemExit(f"{series_id} is not in the catalog: fix the check, do not label it.")
        if series_id not in self.fetched:
            observations = self.fetch(series_id)["observations"]
            self.fetched[series_id] = {item["date"]: item["value"] for item in observations}
        return self.fetched[series_id]

    def frequency(self, series_id: str) -> str:
        return self.catalog[series_id]["frequency"].split(",")[0]

    def units(self, series_id: str) -> str:
        return self.catalog[series_id]["units"]

    def resolve(self, series_id: str, period: str) -> date:
        self.values(series_id)  # stops the run if the series is not in the catalog
        frequency = self.frequency(series_id)
        if not re.fullmatch(PERIOD_FORMATS[frequency], period):
            raise SystemExit(f"{period} does not fit {series_id}'s frequency ({frequency}).")
        if frequency == "Monthly":
            return date.fromisoformat(period + "-01")
        if frequency == "Quarterly":
            year, quarter = period.split("Q")
            return date(int(year), 3 * int(quarter) - 2, 1)
        if frequency == "Annual":
            return self.annual_date(series_id, int(period))
        return date.fromisoformat(period)

    def annual_date(self, series_id: str, year: int) -> date:
        """FRED dates annual observations by the start of the year, or by the end of a fiscal
        year (FYFSD: 2020-09-30), so find the year's observation instead of assuming a date."""
        dates = [d for d in self.values(series_id) if d.startswith(f"{year}-")]
        if len(dates) > 1:
            raise SystemExit(f"{series_id} has several observations in {year}: {dates}")
        return date.fromisoformat(dates[0]) if dates else date(year, 1, 1)

    def year_earlier(self, series_id: str, day: date) -> date:
        frequency = self.frequency(series_id)
        if frequency in ("Daily", "Weekly"):
            raise SystemExit(f"yoy_pct needs a monthly, quarterly, or annual series, not {series_id}.")
        return self.annual_date(series_id, day.year - 1) if frequency == "Annual" else months_before(day, 12)


def evaluate(check: dict, reading: dict, evidence: Evidence) -> tuple[str, str | None, str]:
    """The verdict of one reading, its reason code if undecided, and the checked condition."""

    def read(side: list[str], transform: str) -> tuple[Decimal | None, str]:
        """A side's value and its name ("yoy% CPIAUCSL 2022-06-01"); None if a value is missing."""
        series_id, period = side
        day = evidence.resolve(series_id, period)
        days = [evidence.year_earlier(series_id, day), day] if transform == "yoy_pct" else [day]
        raws = [evidence.values(series_id).get(d.isoformat()) for d in days]
        if None in raws:
            return None, ""
        if transform == "level":
            return Decimal(raws[0]), f"{series_id} {day}"
        base, x = map(Decimal, raws)
        return 100 * (x / base - 1), f"yoy% {series_id} {day}"

    transform = reading["transform"]
    if check["kind"] == "value":
        x, name = read(reading["at"], transform)
        if x is None:
            return "NO_CONCLUSION", "MISSING_OBSERVATIONS", "a value is not published"
        x = x / Decimal(reading["scale"])
        q, cmp = Decimal(check["quantity"]), check["cmp"]
        if cmp == "about":
            low, high = interval(check["quantity"])
            return verdict(low <= x < high), None, f"{low} <= {name} < {high}; x = {x:.4f}"
        holds = {"above": x > q, "below": x < q, "equal": x == q}[cmp]
        return verdict(holds), None, f"{name} {cmp} {q}; x = {x:.4f}"

    a, name_a = read(reading["a"], transform)
    b, name_b = read(reading["b"], transform)
    units_a, units_b = evidence.units(reading["a"][0]), evidence.units(reading["b"][0])
    if transform == "level" and "convert" not in reading and units_a != units_b:
        return "NO_CONCLUSION", "UNIT_MISMATCH", f"{units_a} vs {units_b}"
    if a is None or b is None:
        return "NO_CONCLUSION", "MISSING_OBSERVATIONS", "a value is not published"
    a *= Decimal(reading.get("convert", "1"))

    if check["kind"] == "compare":
        holds = {"higher": b > a, "lower": b < a, "same": b == a}[check["op"]]
        return verdict(holds), None, f"{name_b} {check['op']} than {name_a}; {b:.4f} vs {a:.4f}"

    if reading["measure"] == "pp":
        if not re.match(r"Percent|Rate$", units_a):
            raise SystemExit(f"percentage points need a series in percent, not {units_a}.")
        change = b - a
    elif reading["measure"] == "pct":
        if a <= 0:
            code = "ZERO_BASELINE" if a == 0 else "NEGATIVE_BASELINE_UNSUPPORTED"
            return "NO_CONCLUSION", code, f"baseline {a}"
        change = 100 * (b - a) / a
    else:
        change = (b - a) / Decimal(reading["scale"])
    size = change if check["direction"] == "rose" else -change
    q, cmp = Decimal(check["quantity"]), check["cmp"]
    if cmp == "about":
        low, high = interval(check["quantity"])
        holds = size > 0 and low <= size < high
    elif cmp == "more":
        holds = size > q
    else:
        holds = 0 < size < q
    return verdict(holds), None, f"{check['direction']} {cmp} {q} ({reading['measure']}) from {name_a} to {name_b}; " \
                                 f"change {change:.4f}"


def check_outside_catalog(check: dict, evidence: Evidence) -> None:
    for series_id in check["absent"]:
        if series_id in evidence.catalog:
            raise SystemExit(f"{series_id} is in the catalog, so this is not OUTSIDE_CATALOG.")
        with_retries(get_series_metadata, series_id)  # raises if FRED does not know the series
    for group in check["absent_titles"]:
        matches = [s for s, m in evidence.catalog.items()
                   if all(re.search(p, m.get("title", ""), re.IGNORECASE) for p in group)]
        if matches:
            raise SystemExit(f"The catalog has {matches}, which match {group}.")


def label(check: dict, evidence: Evidence) -> str:
    """The claim's label. Stops if it is not what the check is meant to test."""
    if check["kind"] == "outside_catalog":
        check_outside_catalog(check, evidence)
        return "OUT_OF_SCOPE"
    results = [evaluate(check, reading, evidence) for reading in check["readings"]]
    verdicts = {v for v, _, _ in results}
    codes = {c for _, c, _ in results}
    if len(verdicts) == 1 and verdicts <= {"SUPPORTED", "REFUTED"}:
        final, code = verdicts.pop(), None
    elif not verdicts & {"SUPPORTED", "REFUTED"} and len(codes) == 1:
        final, code = "NO_CONCLUSION", codes.pop()
    else:
        final, code = "NO_CONCLUSION", "AMBIGUOUS_READING"
    if check["expect"] != (code or "decided"):
        details = " | ".join(f"{v}: {d}" for v, _, d in results)
        raise SystemExit(f"meant to test {check['expect']}, but computed {final} {code or ''}: {details}")
    return final


def main() -> None:
    claims, checks = read_jsonl(DATASET), {c["id"]: c for c in read_jsonl(CHECKS)}
    if unmatched := sorted({c["id"] for c in claims} ^ checks.keys()):
        raise SystemExit(f"Claims and checks do not match: {unmatched}")
    evidence = Evidence(load_catalog())
    labels, errors = {}, []
    for claim in claims:
        try:
            labels[claim["id"]] = label(prepare(checks[claim["id"]]), evidence)
        except SystemExit as error:
            errors.append(f"{claim['id']}: {error}")
    if errors:
        raise SystemExit("Nothing written; fix these checks:\n" + "\n".join(errors))
    changed = [c["id"] for c in claims if c.get("label") != labels[c["id"]]]

    rows = [{"id": c["id"], "claim": c["claim"], "label": labels[c["id"]]} for c in claims]
    temporary = DATASET.with_suffix(".tmp")
    temporary.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    temporary.replace(DATASET)
    print(f"{len(rows)} claims {dict(Counter(labels.values()))}; labels changed: {changed or 'none'}")


if __name__ == "__main__":
    main()
