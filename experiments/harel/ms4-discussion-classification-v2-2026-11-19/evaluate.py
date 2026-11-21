"""Development labels are read here, never by the inference adapter."""

from collections import Counter
import json
from pathlib import Path
import statistics

FIELDS = ("stance", "relevance", "content_types", "inflammatory_present")
CLAIM_FIELDS = ("attribution", "attributed_source_id", "endorsement", "stance")
BOUNDARY_TRIM = ' \t\r\n.,;:"\u201c\u201d\u2018\u2019'


def normalized_span(text):
    """Only enclosing punctuation/whitespace; no paraphrase or value rewriting."""
    return text.strip(BOUNDARY_TRIM)


def compare_claims(expected, actual):
    """One-to-one mention matching; duplicates cannot earn extra credit."""
    remaining = list(actual)
    matched = []
    missing = []
    for gold in expected:
        index = next((i for i, pred in enumerate(remaining)
                      if normalized_span(pred["text"]) == normalized_span(gold["text"])), None)
        if index is None:
            missing.append(gold["text"])
            continue
        pred = remaining.pop(index)
        matched.append({"text": gold["text"], "fields": {
            key: {"expected": gold[key], "actual": pred.get(key),
                  "correct": pred.get(key) == gold[key]} for key in CLAIM_FIELDS
        }})
    return {"expected_count": len(expected), "predicted_count": len(actual),
            "matched": matched, "missing": missing,
            "extra": [p["text"] for p in remaining],
            "all_correct": not missing and not remaining and all(
                all(f["correct"] for f in m["fields"].values()) for m in matched)}


def score_case(case, receipt, validate):
    output = receipt.get("output")
    structural_error = None
    if output is not None:
        try:
            validate(case["input"], output)
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            structural_error = type(exc).__name__
    predictions = {i["id"]: i for i in output["items"]} if output and not structural_error else {}
    rows = []
    for source_id, gold in case["expected"]["items"].items():
        pred = predictions.get(source_id)
        fields = {}
        for key in FIELDS:
            if key not in gold:
                continue
            got = pred.get(key) if pred else None
            equal = set(got) == set(gold[key]) if key == "content_types" and isinstance(got, list) else got == gold[key]
            fields[key] = {"expected": gold[key], "actual": got, "correct": equal}
        claims = compare_claims(gold.get("claims", []), pred.get("claims", []) if pred else [])
        rows.append({"source_id": source_id, "is_comment": source_id != case["input"]["main_post"]["id"],
                     "available": pred is not None, "status": pred.get("status") if pred else "missing",
                     "uncertainties": pred.get("uncertainties", []) if pred else [],
                     "fields": fields, "claims": claims,
                     "all_selected_correct": pred is not None and all(x["correct"] for x in fields.values()) and claims["all_correct"],
                     "complete_and_correct": pred is not None and pred.get("status") == "complete"
                         and not pred.get("uncertainties") and all(x["correct"] for x in fields.values()) and claims["all_correct"]})
    return {"case_id": case["id"], "receipt_status": receipt.get("status", "missing"),
            "output_status": output.get("status") if output else None,
            "structural_error": structural_error, "items": rows,
            "all_selected_correct": bool(rows) and all(r["all_selected_correct"] for r in rows),
            "complete_and_correct": bool(rows) and receipt.get("status") == "ok" and
                output is not None and output.get("status") == "complete" and not output.get("uncertainties") and
                all(r["complete_and_correct"] for r in rows)}


def summarize(scores, receipts):
    rows = [r for s in scores for r in s["items"]]
    comments = [r for r in rows if r["is_comment"]]
    dimensions = {}
    for field in FIELDS:
        eligible = [r for r in comments if field in r["fields"]]
        confusion = Counter((str(r["fields"][field]["expected"]), str(r["fields"][field]["actual"])) for r in eligible)
        dimensions[field] = {"correct_selected": sum(r["fields"][field]["correct"] for r in eligible),
                             "total": len(eligible),
                             "confusion": [{"expected": a, "actual": b, "count": n} for (a, b), n in sorted(confusion.items())]}
    tp = fp = fn = 0
    for row in comments:
        d = row["fields"].get("content_types", {})
        expected, actual = set(d.get("expected", [])), set(d.get("actual") or [])
        tp += len(expected & actual)
        fp += len(actual - expected)
        fn += len(expected - actual)
    claim_total = sum(r["claims"]["expected_count"] for r in rows)
    matches = [m for r in rows for m in r["claims"]["matched"]]
    durations = [r["duration_seconds"] for r in receipts if "duration_seconds" in r]
    return {
        "evidence_class": "agent-authored development expectations; not an independent accuracy benchmark",
        "scoring_note": "Selected-label scores include uncertain choices; complete_and_correct additionally requires no uncertainty. Errors and missing outputs stay in denominators.",
        "discussions": {"total": len(scores), "all_selected_correct": sum(s["all_selected_correct"] for s in scores),
                        "complete_and_correct": sum(s["complete_and_correct"] for s in scores)},
        "sources": {"total": len(rows), "available": sum(r["available"] for r in rows),
                    "partial_or_missing": sum(r["status"] != "complete" for r in rows),
                    "all_selected_correct": sum(r["all_selected_correct"] for r in rows),
                    "complete_and_correct": sum(r["complete_and_correct"] for r in rows)},
        "comments": len(comments), "dimensions": dimensions,
        "content_micro": {"tp": tp, "fp": fp, "fn": fn,
                          "precision": tp / (tp + fp) if tp + fp else None,
                          "recall": tp / (tp + fn) if tp + fn else None},
        "claims": {"expected": claim_total, "predicted": sum(r["claims"]["predicted_count"] for r in rows),
                   "matched_spans": len(matches), "missing": sum(len(r["claims"]["missing"]) for r in rows),
                   "extra": sum(len(r["claims"]["extra"]) for r in rows),
                   "fields": {field: {"correct_expected": sum(m["fields"][field]["correct"] for m in matches),
                                      "expected_total": claim_total, "aligned_total": len(matches)} for field in CLAIM_FIELDS}},
        "operations": {"receipt_errors": sum(r.get("status") != "ok" for r in receipts),
                       "structural_errors": sum(s["structural_error"] is not None for s in scores),
                       "model_calls": sum(r.get("usage", {}).get("calls", 0) for r in receipts),
                       "input_tokens": sum(r.get("usage", {}).get("input_tokens", 0) for r in receipts),
                       "output_tokens": sum(r.get("usage", {}).get("output_tokens", 0) for r in receipts),
                       "latency_seconds_median": statistics.median(durations) if durations else None,
                       "latency_seconds_max": max(durations) if durations else None},
    }


def write_report(cases, receipts, output_dir, validate):
    by_id = {r["case_id"]: r for r in receipts}
    if len(by_id) != len(receipts) or set(by_id) != {c["id"] for c in cases}:
        raise ValueError("Receipts must cover every selected case exactly once")
    scores = [score_case(case, by_id[case["id"]], validate) for case in cases]
    summary = summarize(scores, receipts)
    for name, value in (("scores.json", scores), ("summary.json", summary)):
        with (Path(output_dir) / name).open("x", encoding="utf-8") as handle:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    return summary
