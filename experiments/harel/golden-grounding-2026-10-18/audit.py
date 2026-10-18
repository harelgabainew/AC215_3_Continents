"""Post-inference audit ONLY. Gold specifications are scoring references, never hints."""

import argparse
from copy import deepcopy
from collections import Counter
from decimal import Decimal
from itertools import product
import json
from pathlib import Path
import sys

from evidence import ROOT, dollar_unit_scale

HERE = Path(__file__).resolve().parent


def signature(kind, op, readings, quantity=None, direction=None):
    return json.dumps({"kind": kind, "op": op, "readings": readings,
                       "quantity": str(Decimal(quantity).normalize()) if quantity is not None else None,
                       "direction": direction}, sort_keys=True)


def expected_signatures(check):
    result = set()
    for r in check.get("readings", []):
        transform = r.get("transform", "level")
        sides = {k: r[k] for k in ("a", "b", "at") if k in r}
        sides["transform"] = transform
        if check["kind"] == "change":
            sides["measure"] = r["measure"]
        q = check.get("quantity")
        if q is not None:
            q = Decimal(q) * Decimal(r.get("scale", "1"))
        if "convert" in r:
            sides["convert"] = str(Decimal(r["convert"]).normalize())
        result.add(signature(check["kind"], check.get("op", check.get("cmp")), sides, q, check.get("direction")))
    return result


def actual_signatures(spec, catalog):
    if spec["measure"] == "percent_or_pp":
        alternatives = []
        for measure in ("percent", "pp"):
            alternative = deepcopy(spec)
            alternative["measure"] = measure
            alternatives.append(actual_signatures(alternative, catalog))
        return set.union(*alternatives)
    result = set()
    kind = "compare" if spec["kind"] == "cross" else spec["kind"]
    for left, right in product(spec["left"]["series"], spec["right"]["series"] if spec["right"] else [None]):
        if (spec["right"] and len(spec["left"]["series"]) > 1 and len(spec["right"]["series"]) > 1
                and catalog[left]["seasonal_adjustment"] != catalog[right]["seasonal_adjustment"]):
            continue
        transform = "yoy_pct" if spec["left"]["transform"] == "yoy" else "level"
        sides = {"transform": transform}
        op, q, direction = spec["operator"], spec["quantity"], None
        if kind == "value":
            sides["at"] = [left, spec["periods"][0]]
        elif spec["kind"] == "cross":
            sides.update(a=[right, spec["periods"][0]], b=[left, spec["periods"][0]])
            if transform == "level" and catalog[left]["units"] != catalog[right]["units"]:
                sides["convert"] = str((dollar_unit_scale(catalog[right]) / dollar_unit_scale(catalog[left])).normalize())
        else:
            sides.update(a=[left, spec["periods"][0]], b=[left, spec["periods"][1]])
        if kind == "change":
            direction = "rose" if spec["direction"] > 0 else "fell"
            sides["measure"] = {"absolute": "abs", "percent": "pct", "pp": "pp"}[spec["measure"]]
        if q is not None and spec["measure"] == "absolute":
            q = Decimal(q) * Decimal(spec["scale"]) / dollar_unit_scale(catalog[left])
        if spec["left"]["magnitude"]:
            if kind == "compare":
                op = {"higher": "lower", "lower": "higher", "same": "same"}[op]
            elif kind == "value":
                op = {"above": "below", "below": "above", "about": "about", "equal": "equal"}[op]
                q = -Decimal(q)
        result.add(signature(kind, op, sides, q, direction))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("report")
    parser.add_argument("--output", default="results/interpretation-audit.json")
    args = parser.parse_args()
    report = json.loads((HERE / args.report).read_text())
    checks = {r["id"]: r for r in map(json.loads, (ROOT / "golden_dataset/checks.jsonl").read_text().splitlines())}
    catalog = {r["id"]: r for r in json.loads((ROOT / "configs/fred_catalog.json").read_text())["series"]}
    rows = []
    for row in report["variants"]["compositional"]["results"]:
        spec, check = row["spec"], checks[row["id"]]
        expected = expected_signatures(check)
        actual = actual_signatures(spec, catalog) if spec else set()
        rows.append({"id": row["id"], "label_correct": row["correct"],
                     "all_interpretations_match": bool(expected) and actual == expected,
                     "any_interpretation_matches": bool(expected & actual),
                     "expected_only": [json.loads(x) for x in sorted(expected - actual)],
                     "actual_only": [json.loads(x) for x in sorted(actual - expected)]})
    summary = {"total": len(rows), "all_interpretations_match": sum(r["all_interpretations_match"] for r in rows),
               "any_interpretation_matches": sum(r["any_interpretation_matches"] for r in rows),
               "label_and_all_interpretations_correct": sum(r["label_correct"] and r["all_interpretations_match"] for r in rows)}
    output = HERE / args.output
    if output.exists():
        raise SystemExit("Refusing to overwrite existing audit")
    output.write_text(json.dumps({"note": "Post-inference comparison, never used to generate predictions. Exact interpretation equality is stricter than label agreement.",
                                  "summary": summary, "results": rows}, indent=2) + "\n")
    print(json.dumps(summary))
    for r in rows:
        if r["label_correct"] and not r["all_interpretations_match"]:
            print(r["id"], "missing", json.dumps(r["expected_only"]), "extra", json.dumps(r["actual_only"]))


if __name__ == "__main__":
    main()
