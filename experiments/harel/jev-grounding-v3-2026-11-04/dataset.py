"""Offline semantic references for the broad grounding experiment.

Canonicalization compares predicates, not factual verdicts or six legacy slots.
All alternative readings must be preserved. Exact rational arithmetic removes
unit spelling/scale differences; about intervals retain the original decimal
precision (2 and 2.0 are different tolerances). It never consults observations,
retrieval scores, model predictions or claim text to repair a proposed check.
The legacy exact-amount policy remains distinct from compositional `about`.

These are existing regression/catalog examples and agent-authored challenges,
not a human-held-out natural-claim benchmark. Golden missing-observation and
negative-baseline cases still have meaningful grounding references. Their later
verification abstention is not a reason for grounding to discard the assertion.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERSION = "canonical-predicates-v1"
ANNUAL_MEAN = "Calendar-year mean of 12 monthly observations"
ABSTENTION = {"status": "abstained", "readings": []}


def load_catalog():
    """Metadata only; explicit reviewed overrides mirror configs/catalog.yaml.

The small override list is pinned by the source hashes in dataset exports.
Production callers may instead pass CATALOG['series'] directly.
"""
    result = {r["id"]: dict(r) for r in json.loads((ROOT / "configs/fred_catalog.json").read_bytes())["series"]}
    result["FYFSD"].update(annual_observation_day="09-30", annual_first_year=1977)
    for sid, units in {
        "UNRATE": {"percentage points": "1", "percentage point": "1"},
        "PAYEMS": {"jobs": "0.001", "persons": "0.001", "thousand jobs": "1", "thousand persons": "1"},
        "CPIAUCSL": {"index points": "1", "index point": "1"},
    }.items():
        result[sid].update(annual_average=True, quantity_units=units)
    return result


def unit_scale(meta):
    units = meta["units"].lower()
    return Fraction(10**9 if "billions" in units else 10**6 if "millions" in units else 1000 if "thousands" in units else 1)


def _fraction(value):
    """JSON-safe exact rational; no float rounding or decimal normalization."""
    return str(Fraction(value))


def _day(sid, period, catalog, *, legacy=False):
    meta = catalog[sid]
    frequency = meta["frequency_short"]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        value = date.fromisoformat(period)
        if not legacy and frequency not in {"D", "W"}:
            raise ValueError("Native checks require frequency-specific period tokens")
        return value.isoformat()
    if frequency == "M" and re.fullmatch(r"\d{4}-\d{2}", period):
        return date.fromisoformat(period + "-01").isoformat()
    if frequency == "Q" and re.fullmatch(r"\d{4}Q[1-4]", period):
        return f"{period[:4]}-{int(period[-1]) * 3 - 2:02}-01"
    if frequency == "A" and re.fullmatch(r"\d{4}", period):
        if int(period) < meta.get("annual_first_year", 1):
            raise ValueError("Unreviewed fiscal calendar")
        if "Fiscal" in meta["frequency"] and "annual_observation_day" not in meta:
            raise ValueError("Fiscal calendar requires a reviewed anchor")
        return date.fromisoformat(period + "-" + meta.get("annual_observation_day", "01-01")).isoformat()
    raise ValueError(f"Period does not match {sid} frequency")


def _operand(sid, period, catalog, transform="level", magnitude=False, *, legacy=False, annual=False):
    if annual:
        if not catalog[sid].get("annual_average"):
            raise ValueError("Annual mean not reviewed for series")
        year = int(period[:4])
        dates = [f"{year}-{month:02}-01" for month in range(1, 13)]
        transform = "mean"
    else:
        day = _day(sid, period, catalog, legacy=legacy)
        dates = [day]
        if transform in {"yoy", "yoy_pct"}:
            if catalog[sid]["frequency_short"] != "M":
                raise ValueError("Year-over-year rates require monthly observations")
            dates = [date.fromisoformat(day).replace(year=int(day[:4])-1).isoformat(), day]
            transform = "yoy_pct"
        elif transform != "level":
            raise ValueError("Unknown transform")
    factor = Fraction(1) if transform == "yoy_pct" else unit_scale(catalog[sid])
    return {"series_id": sid, "dates": dates, "transform": transform,
            "factor": _fraction(-factor if magnitude else factor)}


def _flip(op):
    return {"higher": "lower", "lower": "higher", "same": "same", ">": "<", "<": ">", "==": "=="}[op]


def _identity(operand):
    return json.dumps({k: v for k, v in operand.items() if k != "factor"}, sort_keys=True)


def _compare(a, b, operator):
    """b OP a, invariant to swapped operands and a common positive unit scale."""
    a, b = deepcopy(a), deepcopy(b)
    operator = {"unchanged": "same"}.get(operator, operator)
    if operator not in {"higher", "lower", "same"}:
        raise ValueError("Invalid comparison")
    if _identity(a) > _identity(b):
        a, b, operator = b, a, _flip(operator)
    if Fraction(a["factor"]) < 0 and Fraction(b["factor"]) < 0:
        a["factor"], b["factor"] = _fraction(-Fraction(a["factor"])), _fraction(-Fraction(b["factor"]))
        operator = _flip(operator)
    common = abs(Fraction(b["factor"]))
    a["factor"], b["factor"] = _fraction(Fraction(a["factor"]) / common), _fraction(Fraction(b["factor"]) / common)
    return {"operation": "compare", "a": a, "b": b, "operator": operator}


def _condition(operator, quantity):
    q = Fraction(quantity)
    if operator == "about":
        exponent = Decimal(quantity).as_tuple().exponent
        half = Fraction(Decimal(5).scaleb(exponent - 1))
        return {"operator": "interval", "lower": _fraction(q-half), "upper": _fraction(q+half),
                "lower_inclusive": True, "upper_inclusive": False}
    if operator not in {"above", "below", "equal", "more", "less"}:
        raise ValueError("Invalid quantity comparator")
    return {"operator": {"above": ">", "below": "<", "equal": "==", "more": ">", "less": "<"}[operator], "value": _fraction(q)}


def _scale_condition(condition, factor):
    """Multiply predicate coordinates by factor, preserving boundary inclusion."""
    result = dict(condition)
    factor = Fraction(factor)
    if factor == 0:
        raise ValueError("Zero predicate scale")
    if result["operator"] == "interval":
        result["lower"] = _fraction(Fraction(result["lower"]) * factor)
        result["upper"] = _fraction(Fraction(result["upper"]) * factor)
        if factor < 0:
            result["lower"], result["upper"] = result["upper"], result["lower"]
            result["lower_inclusive"], result["upper_inclusive"] = result["upper_inclusive"], result["lower_inclusive"]
    else:
        result["value"] = _fraction(Fraction(result["value"]) * factor)
        if factor < 0:
            result["operator"] = _flip(result["operator"])
    return result


def _value(at, operator, quantity, scale):
    at = deepcopy(at)
    condition = _scale_condition(_condition(operator, quantity), Fraction(scale) / Fraction(at.pop("factor")))
    return {"operation": "value", "at": at, "condition": condition}


def _change(a, b, operator, quantity, scale, measure, direction):
    a, b = deepcopy(a), deepcopy(b)
    if a["series_id"] != b["series_id"] or a["transform"] != b["transform"] or a["factor"] != b["factor"]:
        raise ValueError("Change must use one consistently transformed metric")
    if a["dates"][-1] >= b["dates"][-1] or direction not in {-1, 1}:
        raise ValueError("Changes require chronological distinct observations and a direction")
    factor = Fraction(a.pop("factor"))
    b.pop("factor")
    if measure in {"percent", "pct"}:
        operation = "relative_percent_change"
        condition = _condition(operator, quantity)
        baseline_sign = 1 if factor > 0 else -1
    else:
        operation = "difference"
        condition = _scale_condition(_condition(operator, quantity), Fraction(scale) / abs(factor))
        direction *= 1 if factor > 0 else -1
        baseline_sign = None
    return {"operation": operation, "a": a, "b": b, "direction": direction,
            "condition": condition, "positive_directed_change": True,
            "required_baseline_sign": baseline_sign}


def _result(readings):
    if not readings:
        raise ValueError("Grounded result has no readings")
    unique = {json.dumps(r, sort_keys=True, separators=(",", ":")): r for r in readings}
    return {"status": "grounded", "readings": [unique[key] for key in sorted(unique)]}


def canonicalize_golden(check, catalog_by_id=None):
    catalog = catalog_by_id or load_catalog()
    kind = check["kind"]
    if kind == "outside_catalog":
        return deepcopy(ABSTENTION)
    readings = []
    for r in check["readings"]:
        transform = r.get("transform", "level")
        if kind == "value":
            at = _operand(*r["at"], catalog, transform)
            scale = Fraction(r.get("scale", "1")) * Fraction(at["factor"])
            readings.append(_value(at, check["cmp"], check["quantity"], scale))
        else:
            a = _operand(*r["a"], catalog, transform)
            b = _operand(*r["b"], catalog, transform)
            if kind == "compare":
                if "convert" in r:
                    a["factor"] = _fraction(Fraction(r["convert"]) * Fraction(b["factor"]))
                readings.append(_compare(a, b, check["op"]))
            elif kind == "change":
                measure = r["measure"]
                scale = Fraction(r.get("scale", "1")) * Fraction(a["factor"]) if measure == "abs" else Fraction(a["factor"])
                readings.append(_change(a, b, check["cmp"], check["quantity"], scale, measure, 1 if check["direction"] == "rose" else -1))
            else:
                raise ValueError("Unknown golden kind")
    return _result(readings)


def canonicalize_check(check, catalog_by_id=None):
    """Map a valid native VerificationCheck to all of its numeric predicates.

Schema/eligibility validation is separate: this routine does not certify that
free-form model JSON satisfies the production contract or its unit restrictions.
Callers must reject invalid proposed checks before awarding grounded credit.
"""
    catalog = catalog_by_id or load_catalog()
    kind, left, periods = check["kind"], check["left"], check["periods"]
    right = check.get("right")
    if (kind == "cross") != bool(right) or len(periods) != (1 if kind in {"cross", "value"} else 2):
        raise ValueError("Check operand/period shape mismatch")
    scale = Fraction(check.get("scale", "1"))
    if scale <= 0:
        raise ValueError("Scale must be positive")
    readings = []
    for sid in left["series"]:
        metric = lambda p: _operand(sid, p, catalog, left.get("transform", "level"), left.get("magnitude", False))
        if kind == "value":
            at = metric(periods[0])
            # Production value checks scale even a yoy transform when explicitly
            # marked absolute. Preserve this behavior rather than repairing it.
            if check.get("measure", "absolute") != "absolute":
                scale_for_value = abs(Fraction(at["factor"]))
            else:
                scale_for_value = scale * abs(Fraction(at["factor"])) / unit_scale(catalog[sid])
            readings.append(_value(at, check["operator"], check["quantity"], scale_for_value))
        elif kind == "cross":
            for rhs in right["series"]:
                if (len(left["series"]) > 1 and len(right["series"]) > 1 and
                    catalog[sid]["seasonal_adjustment"] != catalog[rhs]["seasonal_adjustment"]):
                    continue
                a = _operand(rhs, periods[0], catalog, right.get("transform", "level"), right.get("magnitude", False))
                readings.append(_compare(a, metric(periods[0]), check["operator"]))
        elif kind == "compare":
            readings.append(_compare(metric(periods[0]), metric(periods[1]), check["operator"]))
        elif kind == "change":
            measures = ["percent", "pp"] if check.get("measure") == "percent_or_pp" else [check.get("measure", "absolute")]
            for measure in measures:
                a, b = metric(periods[0]), metric(periods[1])
                change_scale = scale * abs(Fraction(a["factor"])) / unit_scale(catalog[sid]) if measure == "absolute" else abs(Fraction(a["factor"]))
                readings.append(_change(a, b, check["operator"], check["quantity"], change_scale, measure, check.get("direction", 1)))
        else:
            raise ValueError("Unknown check kind")
    return _result(readings)


def canonicalize_claim(claim, catalog_by_id=None):
    """Map resolved ClaimSpec, honoring its check before legacy display fields."""
    catalog = catalog_by_id or load_catalog()
    if claim.get("unresolved_fields"):
        return deepcopy(ABSTENTION)
    if claim.get("verification_check") is not None:
        return canonicalize_check(claim["verification_check"], catalog)
    sid = claim["series_id"]
    annual = claim.get("aggregation") == ANNUAL_MEAN
    a = _operand(sid, claim["period_a"], catalog, legacy=True, annual=annual)
    b = _operand(sid, claim["period_b"], catalog, legacy=True, annual=annual)
    quantity = claim.get("claimed_quantity")
    if quantity is None:
        return _result([_compare(a, b, claim["operator"])])
    direction = {"higher": 1, "lower": -1}[claim["operator"]]
    if claim.get("transformation") == "relative_percent_change":
        return _result([_change(a, b, "about", quantity, 1, "percent", direction)])
    multiplier = catalog[sid].get("quantity_units", {})[claim["claimed_quantity_unit"]]
    scale = Fraction(multiplier) * unit_scale(catalog[sid])
    return _result([_change(a, b, "equal", quantity, scale, "absolute", direction)])


def _jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _case(case_id, text, group, split, family_id, expected, source, **extra):
    return {"id": case_id, "text": text, "group": group, "split": split, "family_id": family_id,
            "expected": expected, "allowed_references": [expected], "source": source,
            "reference_date": "2026-10-18", "time_zone": "UTC", **extra}


def load_cases(*, catalog_mode="none", split="all", include_golden=True):
    catalog = load_catalog()
    cases = []
    if include_golden:
        claims = _jsonl(ROOT / "golden_dataset/golden_claims.jsonl")
        checks = {r["id"]: r for r in _jsonl(ROOT / "golden_dataset/checks.jsonl")}
        if len(claims) != 174 or set(checks) != {r["id"] for r in claims}:
            raise ValueError("Golden source IDs/count changed")
        for row in claims:
            check = checks[row["id"]]
            cases.append(_case(row["id"], row["claim"], "golden", "regression", row["id"], canonicalize_golden(check, catalog),
                {"path": "golden_dataset/checks.jsonl", "id": row["id"]}, reference_kind=check["kind"],
                verification_label=row["label"], verification_expectation=check.get("expect"),
                evaluation_note="Existing regression data, not held out. Outside-catalog labels test safe abstention, not a factual outside-catalog verdict."))
    challenge = json.loads((HERE / "challenge.json").read_bytes())
    if len(challenge) != 80 or {s: sum(r["split"] == s for r in challenge) for s in ("dev", "blind")} != {"dev": 40, "blind": 40}:
        raise ValueError("Frozen challenge count/split changed")
    family_splits = {}
    for row in challenge:
        family_splits.setdefault(row["family_id"], set()).add(row["split"])
        if split != "all" and row["split"] != split:
            continue
        ref = row["reference"]
        expected = deepcopy(ABSTENTION) if ref["kind"] == "abstention" else (
            canonicalize_check(ref["value"], catalog) if ref["kind"] == "verification_check" else canonicalize_claim(ref["value"], catalog))
        cases.append(_case(row["id"], row["text"], "challenge", row["split"], row["family_id"], expected,
            {"path": str((HERE / "challenge.json").relative_to(ROOT)).replace("\\", "/"), "id": row["id"]},
            tags=row["tags"], reference_kind=ref["kind"], evaluation_note=row["provenance"]["review"]))
    if any(len(s) != 1 for s in family_splits.values()):
        raise ValueError("Challenge family overlaps development and blind iteration sets")
    if catalog_mode not in {"none", "one", "all"}:
        raise ValueError("Unknown catalog mode")
    if catalog_mode != "none":
        templates = _jsonl(ROOT / "ml/data/examples/fred_popular_1000.jsonl")
        for row in templates:
            expected = row["expected"]
            if catalog_mode == "one" and expected["operator"] != "higher":
                continue
            sid = expected["series_id"]
            prediction = canonicalize_claim({**expected, "aggregation": "Exact observation comparison"}, catalog)
            cases.append(_case("catalog-" + row["example_id"].replace(":", "-"), row["text"], "catalog", "compatibility", row["family_id"], prediction,
                {"path": "ml/data/examples/fred_popular_1000.jsonl", "id": row["example_id"]}, frequency=catalog[sid]["frequency_short"],
                evaluation_note="Existing explicit-ID metadata-endpoint template; tests parser/catalog compatibility, not natural-language generalization or historical truth."))
    if len({r["id"] for r in cases}) != len(cases):
        raise ValueError("Duplicate normalized case IDs")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--catalog-mode", choices=["none", "one", "all"], default="none")
    parser.add_argument("--split", choices=["dev", "blind", "all"], default="all")
    parser.add_argument("--no-golden", action="store_true")
    parser.add_argument("--only-catalog", action="store_true")
    args = parser.parse_args()
    cases = load_cases(catalog_mode=args.catalog_mode, split=args.split, include_golden=not args.no_golden)
    if args.only_catalog:
        cases = [r for r in cases if r["group"] == "catalog"]
    sources = [ROOT / "golden_dataset/golden_claims.jsonl", ROOT / "golden_dataset/checks.jsonl", ROOT / "ml/data/examples/fred_popular_1000.jsonl", ROOT / "configs/fred_catalog.json", ROOT / "configs/catalog.yaml", HERE / "challenge.json", Path(__file__)]
    report = {"canonical_version": VERSION, "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}, "cases": cases}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")
    print(json.dumps({"saved": str(args.output), "cases": len(cases)}))


if __name__ == "__main__":
    main()
