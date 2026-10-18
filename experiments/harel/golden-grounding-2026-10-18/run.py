"""Score raw sentences AFTER inference. Gold specifications never enter the engine."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

from evidence import Evidence, ROOT, verify
from grounding import Grounder, Unresolved

HERE = Path(__file__).resolve().parent
DATASET = ROOT / "golden_dataset/golden_claims.jsonl"
PRIOR = ROOT / "docs/milestones/ms2/evidence/martin-2026-10-18/golden-raw-text-live.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(text, grounder, evidence, *, comparisons_only=False):
    evidence.trace = []
    spec = None
    try:
        spec = grounder.ground(text)
        if comparisons_only and (spec.kind != "compare" or spec.left.transform != "level"):
            raise Unresolved("Comparison-only ablation excludes thresholds, changes, cross-series and transforms")
        predicted, calculations = verify(spec, evidence)
        return {"prediction": predicted, "spec": spec.to_dict(), "calculations": calculations,
                "observations": evidence.trace.copy(), "reason": None}
    except Unresolved as error:
        return {"prediction": "ABSTAIN", "spec": spec.to_dict() if spec else None,
                "reason": str(error), "observations": evidence.trace.copy()}
    except Exception as error:
        # Never turn transport failures into correct missing-data abstentions.
        return {"prediction": "ERROR", "spec": spec.to_dict() if spec else None,
                "reason": f"{type(error).__name__}: experimental error (sensitive details omitted)",
                "observations": evidence.trace.copy()}


def summarize(rows):
    n = len(rows)
    correct = sum(r["correct"] for r in rows)
    decided = [r for r in rows if r["prediction"] in ("SUPPORTED", "REFUTED")]
    return {"total": n, "correct": correct, "exact_accuracy_percent": 100 * correct / n,
            "prediction_counts": dict(Counter(r["prediction"] for r in rows)),
            "wrong_decided": sum(not r["correct"] for r in decided),
            "decided_accuracy_percent": 100 * sum(r["correct"] for r in decided) / len(decided) if decided else None,
            "per_gold_label": {label: {"total": sum(r["gold_label"] == label for r in rows),
                                      "correct": sum(r["gold_label"] == label and r["correct"] for r in rows)}
                               for label in sorted({r["gold_label"] for r in rows})}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Fetch each used series freshly from FRED")
    parser.add_argument("--output", default="results/run.json")
    parser.add_argument("--parse-only", action="store_true")
    args = parser.parse_args()
    catpath = ROOT / "configs/fred_catalog.json"
    catalog = {r["id"]: r for r in json.loads(catpath.read_text())["series"]}
    grounder = Grounder(catalog)
    cases = [json.loads(line) for line in DATASET.read_text().splitlines() if line.strip()]
    if args.parse_only:
        counts = Counter()
        for case in cases:
            try:
                spec = grounder.ground(case["claim"])
                counts[spec.kind] += 1
                print(case["id"], json.dumps(spec.to_dict()))
            except Unresolved as error:
                counts["ABSTAIN"] += 1
                print(case["id"], "ABSTAIN", str(error))
        print(dict(counts)); return
    output = HERE / args.output
    if output.exists():
        raise SystemExit("Choose a new report path; existing evidence is never overwritten")
    evidence = Evidence(catalog, refresh=args.refresh)
    variants = {"comparison_only": [], "compositional": []}
    for i, case in enumerate(cases, 1):
        # Only raw text crosses the inference boundary. Labels/IDs are attached afterwards.
        results = {name: analyze(case["claim"], grounder, evidence, comparisons_only=name == "comparison_only") for name in variants}
        for name, result in results.items():
            variants[name].append({"id": case["id"], "claim": case["claim"], "gold_label": case["label"],
                                   **result, "correct": result["prediction"] == case["label"]})
        print(f"{i}/{len(cases)} {case['id']}: {results['compositional']['prediction']}", flush=True)
    report = {"created_at": datetime.now(timezone.utc).isoformat(),
              "experiment": "Raw-text domain grounding and extended deterministic verification; NOT production integration",
              "dataset_sha256": digest(DATASET), "catalog_sha256": digest(catpath),
              "source_sha256": {p.name: digest(p) for p in sorted(HERE.glob('*.py')) + [HERE / 'metrics.json']},
              "checkout_commit": subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              "uses_llm": False, "uses_gold_specs_at_inference": False,
              "development_status": "Golden-text-informed development benchmark, not an untouched holdout",
              "fresh_acquisition": args.refresh, "evidence_manifest": evidence.manifest(),
              "archived_production_baseline": {"path": str(PRIOR.relative_to(ROOT)), "sha256": digest(PRIOR),
                                               "metrics": json.loads(PRIOR.read_text())["metrics"]},
              "variants": {name: {"metrics": summarize(rows), "first20": summarize(rows[:20]), "results": rows} for name, rows in variants.items()}}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for name, rows in variants.items():
        print(name, json.dumps(summarize(rows)))


if __name__ == "__main__":
    main()
