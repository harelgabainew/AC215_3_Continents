"""Post-run, offline field diagnostics; does not change the frozen experiment.

Score raw typed choices even when the adapter abstained. These are reference-slot
matches, not independent causal attributions or calibrated field probabilities.
Gold cross-series examples were manually checked: the first-mentioned metric is
the target stored in reading.b, and the second is reading.a. Alternatives must be
preserved as a complete set. No provider or production mutation is involved.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    run = HERE / "runs/h2-model-golden-final"
    report = json.loads((run / "results.json").read_bytes())
    requests = json.loads((run / "requests.json").read_bytes())
    checks_path = ROOT / "golden_dataset/checks.jsonl"
    checks = {r["id"]: r for r in map(json.loads, checks_path.read_text().splitlines())}
    fields = {}
    for case, request in zip(report["cases"], requests):
        check = checks[case["id"]]
        if check["kind"] == "outside_catalog":
            continue
        answers = case["result"]["response"]["answers"]
        readings, kind = check["readings"], check["kind"]
        cross = kind == "compare" and any(r["a"][0] != r["b"][0] for r in readings)
        first_slot = "at" if kind == "value" else "b" if cross else "a"
        first_ids = sorted({r[first_slot][0] for r in readings})
        deficit_magnitude = "deficit" in case["text"].lower() and set(first_ids) <= {"FYFSD", "BOPGSTB"}
        transformed = any(r.get("transform") == "yoy_pct" for r in readings)
        expected = {
            "scope": "single", "form": "cross" if cross else kind,
            "metric0": first_ids,
            "view0": "magnitude_yoy" if transformed and deficit_magnitude else "yoy" if transformed else "magnitude" if deficit_magnitude else "level",
            "aggregation_route": "observation",
        }
        if cross:
            expected["metric1"] = sorted({r["a"][0] for r in readings})
            expected["view1"] = "yoy" if transformed else "level"
            expected["comparison_target_cross"] = "p0"
        if kind == "compare":
            expected["relation"] = {"higher": "lower", "lower": "higher", "same": "same"}[check["op"]] if deficit_magnitude else check["op"]
        if kind == "change":
            expected["change_direction"] = "increase" if check["direction"] == "rose" else "decrease"
        if kind in {"value", "change"}:
            # Zero/sign/binary thresholds without a literal quantity are composed
            # from implicit_amount, not from amount_comparator. Keep them separate.
            implicit = None
            text = case["text"].lower()
            if kind == "change" and "doubled" in text:
                implicit = "double"
            elif kind == "change" and "half" in text:
                implicit = "half"
            elif kind == "value" and "recession" in text:
                implicit = "binary_one"
            elif kind == "value" and check["quantity"] == "0":
                implicit = "zero_below" if check["cmp"] == "below" else "zero_above"
            if implicit:
                expected["implicit_amount"] = implicit
            if not implicit or kind == "change":
                comparator = check["cmp"]
                if deficit_magnitude and float(check["quantity"]) < 0:
                    comparator = {"above": "below", "below": "above"}.get(comparator, comparator)
                expected["amount_comparator"] = comparator

        for field, target in expected.items():
            key = {"aggregation_route": "aggregation", "comparison_target_cross": "comparison_target"}.get(field, field)
            answer = answers[key]
            selected = answer["choice"]
            value = sorted(request["state"]["metric_options"][selected]["series"]) if field in {"metric0", "metric1"} else selected
            probability = answer["probabilities"][selected]
            fields.setdefault(field, []).append({
                "id": case["id"], "text": case["text"], "expected": target,
                "selected": value, "choice": selected, "correct": value == target,
                "selected_probability": probability, "below_configured_threshold": probability < 0.65,
                "actual_result_status": case["result"]["status"],
                "actual_result_reason": case["result"].get("reason"),
            })
    summary = {}
    for key, rows in fields.items():
        n, correct = len(rows), sum(r["correct"] for r in rows)
        summary[key] = {"eligible": n, "correct_raw_choice": correct, "wrong_raw_choice": n-correct,
            "raw_match_percent": 100*correct/n,
            "correct_but_below_threshold": sum(r["correct"] and r["below_configured_threshold"] for r in rows),
            "wrong_and_below_threshold": sum(not r["correct"] and r["below_configured_threshold"] for r in rows),
            "selected_none": sum(r["choice"] == "none" for r in rows)}
    output = HERE / "runs/field-analysis/semantic.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    body = {"cohort": "163 groundable golden claims; 11 outside-catalog negatives excluded", "summary": summary,
        "method": {
            "selection": "Raw typed answer, regardless of adapter acceptance. Only applicable slots are scored. Correct and low-confidence are separate.",
            "series": "Exact complete set of reference alternatives; cross first-mentioned metric equals gold b, second equals gold a in all 19 manually inspected examples.",
            "direction": "Surface relation relative to target; deficit-magnitude wording flips the signed-balance gold direction.",
            "aggregation_route": "Reference-compatible adapter route only, NOT independent semantic accuracy: explicit two-endpoint comparisons must use observation, while current year_over_year_endpoints branch accepts only one stated target. All golden references can use observation with the proper view.",
            "implicit_amount": "Reference-compatible route; ppi-year-earlier comparison has equivalent conceptual readings but a fixed gold form.",
            "limitations": "Fields are correlated and one error may affect several slots. This post-hoc analysis does not tune labels/model/thresholds. No temporal-role or change-baseline accuracy is claimed by this script.",
        }, "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [checks_path, run/"requests.json", run/"results.json", Path(__file__)]},
        "fields": fields}
    with output.open("x", encoding="utf-8") as out:
        json.dump(body, out, indent=2, ensure_ascii=False); out.write("\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
