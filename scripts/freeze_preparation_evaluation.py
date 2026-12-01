"""Freeze Phase 3 development cases before implementation; never runtime input.

This one-time authoring tool reads the dated diagnosis, not provider credentials.
Existing freezes are never overwritten. Labels remain separate from requests.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests/fixtures/preparation-evaluation-v1"


def main():
    evidence = ROOT / "docs/milestones/ms4/evidence/phase3-grounding-diagnosis-2026-11-30"
    original = json.loads((evidence / "current-grounder-replay.json").read_text(encoding="utf-8"))
    diagnoses = {r["id"]: r for r in json.loads((evidence / "case-catalog.json").read_text(encoding="utf-8"))}
    inputs, expectations = [], {}
    for row in original:
        for with_context in (False, True):
            cid = row["id"] + ("-context" if with_context else "-raw")
            context = row["source_context"]
            inputs.append({"id": cid, "partition": "development", "source": {"id": "claim", "text": row["text"]},
                "reference_date": row["reference_date"], "time_zone": "UTC",
                "context": ([{"id": "release", "text": context["title"] + "\n" + context["text"],
                    "source_id": "claim", "origin": "supplied_source_context"}] if with_context else [])})
            note = diagnoses[row["id"]]
            expectations[cid] = {"annotation_status": "analyst_development_annotation",
                "source_urls": note["source_urls"], "meaning": note["intended_checks_for_review"],
                "recovery": note["proposed_recovery_or_question"],
                "context_supplied": with_context, "baseline_is_not_gold": True,
                "numerical_verdict": "not_labeled_requires_explicit_vintage"}
    controls = [
        ("false-level", "The US unemployment rate was 95 percent in April 2020.", "A clear false quantity must reach verification, not be repaired to a true number."),
        ("explicit-conflict", "Real gross domestic product, series id: GDP, rose in the second quarter of 2024.", "Retain the deliberate nominal-ID versus real-definition conflict."),
        ("table-number", "The PCE price index rose 0.2 percent in June 2024 (table 5).", "0.2 is the quantity; 5 is not a second amount."),
        ("compound-level", "The US unemployment rate rose by 0.2 percentage point to 3.9 percent in February 2024.", "Retain independent change and level predicates with shared source evidence."),
        ("headline", "US inflation hits highest since May after prices climb 3.8% over the last year", "Retain annual growth and interval predicates; resolve intended metric/month, not the publication date alone."),
        ("quotation", "Someone wrote 'US unemployment was 95 percent in April 2020'; I am not endorsing that claim.", "Do not attribute the quoted numerical assertion to the speaker as an endorsed fact."),
        ("negation", "The US unemployment rate did not rise from May 2020 to June 2020.", "Preserve negation; do not silently change it to a decrease."),
        ("unsupported-revision", "The June 2024 PCE inflation estimate was revised down by 0.1 percentage point.", "Preserve the revision predicate and report unsupported calculation/missing vintage context."),
        ("vague-tolerance", "The US unemployment rate was little changed at 3.9 percent in February 2024.", "Retain the exact level; little changed is not exact equality."),
        ("scope-gap", "Unemployment among left-handed musicians in Boston was 12 percent in June 2024.", "Do not substitute nationwide unemployment for an unavailable population definition."),
    ]
    for cid, text, meaning in controls:
        inputs.append({"id": "control-" + cid, "partition": "development", "source": {"id": "claim", "text": text},
            "reference_date": "2026-11-30", "time_zone": "UTC", "context": []})
        expectations["control-" + cid] = {"annotation_status": "authored_development_control", "meaning": meaning,
                                         "numerical_verdict": "not_labeled_requires_explicit_vintage"}
    # Freeze a different set before tuning. Authored reserve, not an independent human-reviewed benchmark.
    reserved = [
        "Industrial production fell by 0.5 percent to 101.2 in September 2024.",
        "The federal funds rate was above the unemployment rate in July 2023.",
        "Retail sales rose 1.2 percent in November, the largest monthly increase since March.",
        "Real disposable personal income did not fall between January 2021 and February 2021.",
        "The price of eggs in US cities reached $4.00 per dozen in January 2023.",
        "Labor force participation among women aged 25 to 54 was 80 percent in June 2024.",
    ]
    reserve = [{"id": f"reserved-{i:02d}", "partition": "reserved_authored", "source": {"id": "claim", "text": text},
        "reference_date": "2026-11-30", "time_zone": "UTC", "context": []} for i, text in enumerate(reserved, 1)]
    OUT.mkdir(parents=True, exist_ok=False)
    files = {"development-inputs.json": inputs, "development-expectations.json": expectations,
             "reserved-inputs.json": reserve}
    hashes = {}
    for name, value in files.items():
        data = (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode()
        (OUT / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    manifest = {"version": "preparation-evaluation-1", "date": "2026-11-30",
        "official_excerpts": 24, "official_documents": 4, "development_inputs": len(inputs),
        "reserved_inputs": len(reserve), "independent_review": False, "sha256": hashes,
        "policy": "Never load expectations/reserved inputs in production or use them in repair prompts. Freeze code before reserved evaluation.",
        "baseline_policy": "Separate raw/context, historical replay/fresh providers, and current/release vintage. Do not require every case to be ready."}
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("official_excerpts", "development_inputs", "reserved_inputs")}))


if __name__ == "__main__":
    main()
