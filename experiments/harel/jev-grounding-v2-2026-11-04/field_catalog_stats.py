"""Offline raw-field agreement for the recorded explicit-ID/ISO-date templates."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def analyze():
    source = HERE / "runs/h2-model-catalog-final/results.json"
    report = json.loads(source.read_bytes())
    counts, mismatches = {}, {}
    for case in report["cases"]:
        answers = case["result"]["response"]["answers"]
        dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", case["text"])
        if len(dates) != 2:
            raise ValueError("This diagnostic requires two explicit ISO dates")
        expected = {"scope": "single", "form": "compare",
            "metric0": case["expected"]["readings"][0]["a"]["series_id"],
            "period_count": "two", "relation": "higher", "comparison_target": "p1",
            "view0": "level", "aggregation": "observation", "extract_quantity": "none"}
        for index, date in enumerate(dates):
            for part, value in zip(("year", "month", "day"), date.split("-")):
                expected[f"extract_p{index}_{part}"] = str(int(value))
        for key, target in expected.items():
            selected = answers[key]["choice"]
            probability = answers[key]["probabilities"][selected]
            row = counts.setdefault(key, Counter())
            row["applicable"] += 1
            row["matches"] += selected == target
            row["correct_but_low"] += selected == target and probability < .65
            row["wrong_and_low"] += selected != target and probability < .65
            if selected != target:
                mismatches.setdefault(key, []).append({"id": case["id"], "expected": target,
                    "choice": selected, "probability": probability})
    return {"cohort": "catalog1000; literal ISO components rather than general linguistic date accuracy",
        "counts": counts, "mismatches": mismatches,
        "source_result_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}


if __name__ == "__main__":
    result = analyze()
    original = HERE / "runs/field-analysis/catalog-components.json"
    if original.exists():
        if result != json.loads(original.read_bytes()):
            raise ValueError("Independent recomputation differs from the recorded diagnostic")
        print("Catalog field diagnostic independently reproduced")
    else:
        original.parent.mkdir(parents=True, exist_ok=True)
        with original.open("x", encoding="utf-8") as out:
            json.dump(result, out, indent=2); out.write("\n")
