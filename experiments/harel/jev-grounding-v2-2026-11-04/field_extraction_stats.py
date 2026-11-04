"""Post-hoc date/amount/unit diagnostics of frozen final responses; no API calls.

This analyzes existing positive references only. It neither changes predictions
nor treats schema completeness, source-span confidence or abstention as meaning.
"""
import calendar
from collections import Counter
from decimal import Decimal
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COHORTS = {"golden": "h2-model-golden-final", "reserved": "h2-model-blind-final"}
VERSION = "field-extraction-diagnostics-v1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native_scale(meta):
    unit = meta["units"].lower()
    return Decimal(10**9 if "billions" in unit else 10**6 if "millions" in unit else 1000 if "thousands" in unit else 1)


def locate_period(text, period):
    """Evaluation-only explicit mention locator, independent of model spans."""
    year = period[:4]
    patterns = []
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        _, month, day = map(int, period.split("-"))
        month = calendar.month_name[month]
        patterns = [re.escape(period), rf"\b{month}\s+{day}(?:st|nd|rd|th)?[,]?\s+{year}\b"]
    elif re.fullmatch(r"\d{4}-\d{2}", period):
        month = calendar.month_name[int(period[5:])]
        patterns = [rf"\b{month}\s+{year}\b"]
        matches = list(re.finditer(rf"\b{month}\b", text, re.I))
        # A unique month and unique explicitly written year can share context.
        years = set(re.findall(r"\b(?:19|20)\d{2}\b", text))
        if len(matches) == 1 and years == {year}:
            patterns += [rf"\b{month}\b"]
    elif re.fullmatch(r"\d{4}Q[1-4]", period):
        quarter = int(period[-1]); word = ("first", "second", "third", "fourth")[quarter - 1]
        patterns = [rf"\b{word}\s+quarter\s+(?:of\s+)?{year}\b", rf"\bQ{quarter}\s+{year}\b"]
        if quarter == 4:
            patterns += [rf"\bend\s+of\s+{year}\b"]
        if set(re.findall(r"\b(?:19|20)\d{2}\b", text)) == {year} and len(re.findall(rf"\b{word}\b", text, re.I)) == 1:
            patterns += [rf"\b{word}\b"]
    elif re.fullmatch(r"\d{4}", period):
        patterns = [rf"\b{year}\b"]
    for pattern in patterns:
        matches = list(re.finditer(pattern, text, re.I))
        if len(matches) == 1:
            m = matches[0]
            return {"start": m.start(), "end": m.end(), "text": m[0]}
    return None


def reference(case, golden, challenge, catalog):
    text = case["text"]
    if case["group"] == "golden":
        raw = golden[case["id"]]
        kind = raw["kind"]
        pairs = [r[key] for r in raw["readings"] for key in ("at", "a", "b") if key in r]
        target = raw["readings"][0].get("b", [None, None])[1]
        cross = kind == "compare" and any(r["a"][0] != r["b"][0] for r in raw["readings"])
        quantity = raw.get("quantity")
        r = raw["readings"][0]
        sid = (r.get("at") or r.get("a"))[0]
        scale = Decimal(r.get("scale", "1"))
        if quantity is not None and r.get("measure", "abs") == "abs" and r.get("transform", "level") == "level":
            scale *= native_scale(catalog[sid])
        if quantity is not None and "deficit" in text.lower():
            quantity = str(abs(Decimal(quantity)))
    else:
        raw = challenge[case["id"]]["reference"]
        value = raw["value"]
        if raw["kind"] == "verification_check":
            kind = value["kind"]
            pairs = [[sid, period] for sid in value["left"]["series"] for period in value["periods"]]
            target = value["periods"][-1]
            cross = kind == "cross"
            quantity = value.get("quantity")
            scale = Decimal(value.get("scale", "1"))
        else:
            kind = "change" if value.get("claimed_quantity") is not None else "compare"
            annual = value.get("aggregation", "").startswith("Calendar-year mean")
            pairs = [[value["series_id"], value[k][:4] if annual else value[k][:7]] for k in ("period_a", "period_b")]
            target = pairs[-1][1]
            cross = False
            quantity = value.get("claimed_quantity")
            scale = Decimal(1)
    periods = sorted({p for _, p in pairs})
    located = [{"period": p, "span": locate_period(text, p)} for p in periods]
    missing = [row["period"] for row in located if row["span"] is None]
    found = [row for row in located if row["span"]]
    implicit_prior = kind == "change" and len(periods) == 2 and len(found) == 1
    if missing and not implicit_prior:
        date_scorable = False
    else:
        date_scorable = True
    found.sort(key=lambda row: row["span"]["start"])
    source_periods = [row["period"] for row in found]
    comparison_target = "p0" if cross else (f"p{source_periods.index(target)}" if target in source_periods else None)
    if kind not in {"compare", "cross"}:
        comparison_target = None
    # Equality has no directed subject: the frozen prompt permits p0.
    if raw.get("op") == "same" or raw.get("value", {}).get("operator") in {"same", "unchanged"}:
        comparison_target = "p0"
    implicit = quantity is not None and (
        re.search(r"\b(?:doubled|half)\b", text, re.I)
        or (kind == "value" and Decimal(quantity) in {Decimal(0), Decimal(1)} and
            (re.search(r"\b(?:negative|positive|inverted|recession|shrank)\b", text, re.I)
             or "than a year earlier" in text.lower())))
    amount_kind = "implicit_operation" if implicit else "literal" if quantity is not None else "absent"
    # No unit is asserted merely because the measure's name contains dollars.
    # Locate a matching literal solely to inspect adjacent source unit wording.
    amount_span = None
    if amount_kind == "literal":
        q = Decimal(quantity)
        for m in re.finditer(r"(?<![\w.])[-+]?[$£€¥]?\d[\d,]*(?:\.\d+)?%?|\bone\b", text, re.I):
            raw_number = re.sub(r"[$£€¥,%]", "", m[0])
            try:
                number = Decimal(1) if raw_number.lower() == "one" else Decimal(raw_number)
            except Exception:
                continue
            if number == q and not any(row["span"] and m.start() >= row["span"]["start"] and m.end() <= row["span"]["end"] for row in located):
                amount_span = {"text": m[0], "start": m.start(), "end": m.end()}
                break
    if amount_kind == "literal" and amount_span:
        tail = text[amount_span["start"]:amount_span["end"] + 65]
        tail = re.split(r"\b(?:in|on|from|between|than|during|at)\b", tail, maxsplit=1, flags=re.I)[0]
        unit = ("percentage_points" if re.search(r"percentage\s+points?", tail, re.I) else
                "basis_points" if re.search(r"basis\s+points?", tail, re.I) else
                "index_points" if re.search(r"index\s+points?", tail, re.I) else
                "relative_percent" if re.search(r"%|\bpercent\b", tail, re.I) else
                "currency" if re.search(r"[$£€¥]|\b(?:dollars?|yen|euros?|pounds?)\b", tail, re.I) else
                "count" if re.search(r"\b(?:jobs?|people|persons?|homes?|vehicles?|claims?)\b", tail, re.I) else
                "physical" if re.search(r"\b(?:hours?|barrels?|gallons?)\b", tail, re.I) else "none")
        if unit == "none" and re.search(r"(?:yen|dollar|euro|pound).{0,30}exchange\s+quote", text, re.I):
            # The quote definition supplies contextual units; the source does
            # not label the amount separately. Do not count either reading wrong.
            unit = None
    else:
        unit = None
    return {"kind": kind, "cross": cross, "reference_periods": periods,
            "source_ordered_dates": found, "source_periods": source_periods,
            "date_scorable": date_scorable, "unlocated_reference_periods": missing,
            "implicit_prior_endpoint": missing if implicit_prior else [],
            "period_count": len(source_periods) if date_scorable else None,
            "comparison_target": comparison_target if date_scorable else None,
            "amount_kind": amount_kind, "quantity": quantity, "scale": str(scale),
            "amount_source_span": amount_span, "unit": unit,
            "amount_scorable": amount_kind != "literal" or amount_span is not None}


def normalize_extracted_period(row, expected):
    value = row.get("period")
    if row.get("status") != "resolved" or value is None:
        return None
    if value in expected:
        return value
    if row.get("kind") == "year_end":
        for alternative in (value + "Q4", value + "-12", value + "-12-31"):
            if alternative in expected:
                return alternative
    if row.get("kind") == "day" and value.endswith("-01") and value[:7] in expected:
        return value[:7]
    return value


def verdict(correct, scorable=True):
    return "correct" if scorable and correct else "wrong" if scorable else "unscorable"


def analyze_case(case, request, decoder, golden, challenge, catalog):
    expected = reference(case, golden, challenge, catalog)
    result = case["result"]
    response = result.get("response") or {}
    answers = response.get("answers") or {}
    choices = {k: v.get("choice") for k, v in answers.items() if isinstance(v, dict)}
    count = {"none": 0, "one": 1, "two": 2}.get(choices.get("period_count"))
    complete = set(answers) == set(request["questions"])
    extraction = decoder.decode_extraction(answers, case["text"], case["reference_date"], case["time_zone"], active_periods=count if count is not None else 0)
    periods = [normalize_extracted_period(row, expected["source_periods"]) for row in extraction.get("periods", [])]
    usable = complete and extraction["status"] != "invalid_response" and count is not None
    date_scorable = expected["date_scorable"]
    metrics = {
        "period_count": verdict(count == expected["period_count"], date_scorable),
        "date_set": verdict(usable and None not in periods and sorted(set(periods)) == sorted(set(expected["source_periods"])), date_scorable),
        "date_source_order": verdict(usable and periods == expected["source_periods"], date_scorable),
        "comparison_target": verdict(choices.get("comparison_target") == expected["comparison_target"], expected["comparison_target"] is not None),
    }
    quantity = extraction.get("quantity")
    literal = expected["amount_kind"] == "literal"
    amount_scorable = expected["amount_scorable"] and literal
    quantity_ok = quantity is not None and Decimal(quantity) == Decimal(expected["quantity"]) if amount_scorable else False
    scale_ok = Decimal(extraction.get("scale", "1")) == Decimal(expected["scale"])
    precision_ok = quantity_ok and Decimal(quantity).as_tuple().exponent == Decimal(expected["quantity"]).as_tuple().exponent
    candidates = request["questions"].get("extract_quantity", {}).get("criteria", {})
    covering = [key for key, value in candidates.items() if isinstance(value, dict) and amount_scorable
                and Decimal(value["quantity"]) == Decimal(expected["quantity"])
                and Decimal(value["scale"]) == Decimal(expected["scale"])]
    metrics.update(
        amount_presence=verdict((quantity is not None) == literal, expected["amount_scorable"] and expected["amount_kind"] != "implicit_operation"),
        literal_quantity_value=verdict(quantity_ok, amount_scorable),
        literal_quantity_precision=verdict(precision_ok, amount_scorable),
        literal_scale=verdict(scale_ok, amount_scorable and quantity is not None),
        literal_quantity_and_scale=verdict(quantity_ok and scale_ok, amount_scorable),
        literal_unit=verdict(choices.get("extract_unit_concept") == expected["unit"], amount_scorable and expected["unit"] is not None),
        candidate_numeric_coverage=verdict(bool(covering), amount_scorable),
        quantity_selection_given_coverage=verdict(quantity_ok and scale_ok, amount_scorable and bool(covering)),
    )
    probabilities = extraction.get("component_probabilities", {})
    weak = [key for key in extraction.get("used_components", []) if probabilities.get(key, 0) < 0.65]
    return {"id": case["id"], "text": case["text"], "final_status": result["status"],
            "final_reason": result.get("reason"), "answers_complete": complete,
            "expected": expected, "selected_period_count": choices.get("period_count"),
            "selected_comparison_target": choices.get("comparison_target"),
            "decoded_periods": periods, "decoded_quantity": quantity, "decoded_scale": extraction.get("scale"),
            "decoded_unit": extraction.get("unit"), "raw_unit_choice": choices.get("extract_unit_concept"),
            "raw_date_components": {key: {"choice": choices[key], "probability": answers[key].get("probabilities", {}).get(choices[key])}
                                    for key in choices if re.fullmatch(r"extract_p[01]_(?:kind|year|month|day|quarter|relative)", key)},
            "decoder_status": extraction["status"],
            "decoder_issues": extraction.get("issues", []), "provenance_issues": extraction.get("provenance_issues", []),
            "low_confidence_used_components": weak, "candidate_covering_keys": covering,
            "metrics": metrics}


def main():
    golden_path = ROOT / "golden_dataset/checks.jsonl"
    challenge_path = HERE / "challenge.json"
    golden = {row["id"]: row for row in map(json.loads, golden_path.read_text().splitlines()) if row}
    challenge = {row["id"]: row for row in json.loads(challenge_path.read_bytes())}
    catalog_path = ROOT / "configs/fred_catalog.json"
    catalog = {row["id"]: row for row in json.loads(catalog_path.read_bytes())["series"]}
    output = {"version": VERSION, "cohorts": {}, "source_sha256": {str(p.relative_to(ROOT)): digest(p) for p in (golden_path, challenge_path, catalog_path, Path(__file__))},
              "methodology": [
                  "Post-hoc diagnostic on positive frozen references only; no model or routing changes.",
                  "Saved raw answers are decoded with each run's frozen extraction source even when semantic routing had abstained. Model-selected active period count controls decoding.",
                  "Schema completeness, correctness, low confidence and optional span provenance are separate. Low confidence does not make a correctly selected field wrong.",
                  "Reference periods come from original checks, not expanded YOY observation histories. Source mention matching uses transparent evaluation-only patterns; unmatched ambiguities remain unscorable. A missing prior endpoint in a one-month change is labeled implicit, not required from extraction. Period-count alignment on explicit year-earlier wording is reference-representation-sensitive: two temporal operands can express the same meaning, so a count mismatch alone is not proof of hallucination.",
                  "Date sets ignore order; source-order and comparison-target fields are reported separately. End-of-year and first-day monthly aliases are compared at the original reference observation grain.",
                  "Literal amounts reverse golden native-unit scaling; explicit deficit magnitudes use positive source quantities. Implicit zero/one/double/half operations are excluded from literal amount scoring.",
                  "A reference amount absent from frozen numeric choices is a candidate-coverage failure, not a model choice failure. Conditional selection accuracy includes only covered literals.",
                  "Units score the raw model unit choice even if amount decoding returned none. Expectations come from words adjacent to the reference literal, not model-selected series or native units. Contextual FX-quote units without an adjacent amount label are unscorable. Scale is unscorable when no amount was extracted.",
                  "Quantity precision is decimal exponent, separate from numeric value and scale; these diagnostics do not establish full predicate correctness.",
              ]}
    for cohort, name in COHORTS.items():
        run = HERE / "runs" / name
        report = json.loads((run / "results.json").read_bytes())
        requests = json.loads((run / "requests.json").read_bytes())
        if len(requests) != len(report["cases"]) or any(request["state"]["claim"] != case["text"] for case, request in zip(report["cases"], requests)):
            raise ValueError("Saved request/case alignment differs")
        path = run / "source/model_extraction.py"
        expected_hash = report["protocol"]["source_lf_sha256"]["model_extraction.py"]
        if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != expected_hash:
            raise ValueError("Frozen decoder hash mismatch")
        spec = importlib.util.spec_from_file_location("frozen_extraction_" + cohort, path)
        decoder = importlib.util.module_from_spec(spec); spec.loader.exec_module(decoder)
        canonical_path = run / "source/dataset.py"
        if hashlib.sha256(canonical_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != report["protocol"]["source_lf_sha256"]["dataset.py"]:
            raise ValueError("Frozen reference canonicalizer hash mismatch")
        spec = importlib.util.spec_from_file_location("frozen_reference_" + cohort, canonical_path)
        canonicalizer = importlib.util.module_from_spec(spec); spec.loader.exec_module(canonicalizer)
        canonicalizer.ROOT = ROOT  # Frozen copy lives deeper than its original source location.
        reference_catalog = canonicalizer.load_catalog()
        for case in report["cases"]:
            if case["expected"]["status"] != "grounded":
                continue
            if cohort == "golden":
                current = canonicalizer.canonicalize_golden(golden[case["id"]], reference_catalog)
            else:
                ref = challenge[case["id"]]["reference"]
                current = (canonicalizer.canonicalize_check(ref["value"], reference_catalog) if ref["kind"] == "verification_check"
                           else canonicalizer.canonicalize_claim(ref["value"], reference_catalog))
            if current != case["expected"]:
                raise ValueError("Source reference differs from frozen case: " + case["id"])
        rows = [analyze_case(case, request, decoder, golden, challenge, catalog)
                for case, request in zip(report["cases"], requests) if case["expected"]["status"] == "grounded"]
        metrics = {}
        for key in rows[0]["metrics"]:
            groups = {status: [row["id"] for row in rows if row["metrics"][key] == status] for status in ("correct", "wrong", "unscorable")}
            metrics[key] = {**{status: len(ids) for status, ids in groups.items()}, "ids": groups}
        output["cohorts"][cohort] = {"run": name, "positive_cases": len(rows),
            "answers_complete": sum(row["answers_complete"] for row in rows),
            "decoder_statuses": dict(Counter(row["decoder_status"] for row in rows)),
            "cases_with_low_confidence_components": sum(bool(row["low_confidence_used_components"]) for row in rows),
            "cases_with_provenance_warnings": sum(bool(row["provenance_issues"]) for row in rows),
            "amount_kinds": dict(Counter(row["expected"]["amount_kind"] for row in rows)),
            "metrics": metrics, "cases": rows,
            "source_sha256": {name: digest(run / name) for name in ("results.json", "requests.json", "source/model_extraction.py")}}
    target = HERE / "runs/field-analysis/extraction.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, indent=2, ensure_ascii=False, allow_nan=False); stream.write("\n")
    for name, value in output["cohorts"].items():
        print(name, json.dumps({"positive_cases": value["positive_cases"], "answers_complete": value["answers_complete"], "metrics": {k: {s: v[s] for s in ("correct", "wrong", "unscorable")} for k, v in value["metrics"].items()}}, sort_keys=True))


if __name__ == "__main__":
    main()
