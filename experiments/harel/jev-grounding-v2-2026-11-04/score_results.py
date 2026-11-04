"""Offline full-semantics scoring in the locked production ML environment.

Usage: uv run --project ml --locked python .../score_results.py --results RUN/results.json
       --cases runs/cases-dev.json --baseline runs/baseline-dev-k5.json --output RUN/scored.json

Errors/invalid proposals never receive safe-abstention credit. Validation does
not repair selections, fill missing meaning from gold, or substitute candidates.
Unsafe proposals and post-validation unsafe acceptances are separate: e.g. the
baseline can propose CPI percentage-point change, while its later verifier would
reject that unit. This experiment measures grounding, not actual truth verdicts.
"""
import argparse
from collections import Counter
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for source in (ROOT / "ml/src", ROOT / "packages/contracts/src", ROOT / "services/api/src"):
    if str(source) not in sys.path:
        sys.path.insert(0, str(source))

from antagonist_contracts import ClaimSpec
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import required_observations
from antagonist_api.verification.quantitative_verifier import claim_problem
from dataset import ABSTENTION, VERSION, canonicalize_claim


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def validate_claim(raw, text, candidate_ids=None):
    """Use existing contract/eligibility rules; never inspect expected answers.

The extra static restrictions mirror checks that currently happen only while
verifying numerical evidence (pp/native units and cross-series compatibility).
They require metadata, not fetching observations or learning their values.
"""
    claim = ClaimSpec.model_validate(raw)
    if claim.claim_text != text:
        raise ValueError("claim_text differs from the submitted sentence")
    if claim.unresolved_fields:
        raise ValueError("Grounded proposal contains unresolved fields")
    issue = claim_problem(claim)
    if issue:
        raise ValueError(issue.code + ": " + issue.message)
    selected = {claim.series_id}
    check = claim.verification_check
    if check is not None:
        required_observations(check, CATALOG["series"])
        selected.update(check.left.series)
        if check.right:
            selected.update(check.right.series)
        if check.kind == "change" and check.measure in {"pp", "percent_or_pp"}:
            if any(CATALOG["series"][sid]["units"] != "Percent" for sid in check.left.series):
                raise ValueError("UNIT_MISMATCH: percentage points require a percentage-valued metric")
        if check.kind == "cross":
            if check.left.transform != check.right.transform:
                raise ValueError("UNIT_MISMATCH: cross-series transforms differ")
            if check.left.transform == "level":
                for left in check.left.series:
                    for right in check.right.series:
                        a, b = CATALOG["series"][left]["units"], CATALOG["series"][right]["units"]
                        if a != b and not ({a.lower(), b.lower()} <= {"millions of dollars", "billions of dollars"} or {left, right} == {"JTSJOL", "UNEMPLOY"}):
                            raise ValueError("UNIT_MISMATCH: unreviewed cross-series conversion")
    if candidate_ids is not None and not selected <= set(candidate_ids):
        raise ValueError("Selected series absent from the shared retrieval context")
    return claim.model_dump(mode="json")


def score_one(case, result, *, candidate_ids=None, baseline=False):
    """Return exact and safety outcomes; error status always defeats null gold."""
    raw_status = result.get("status")
    raw_claim = result.get("raw_claim") if baseline else result.get("prediction")
    expected = case["expected"]
    allowed = case.get("allowed_references", [expected])
    is_negative = expected["status"] == "abstained"
    canonical = None
    status, reason = raw_status, result.get("reason")
    if raw_status not in {"grounded", "abstained", "error", "invalid_response", "not_attempted", "code_rejected", "unrepresentable", "retrieval_error"}:
        status, reason = "invalid_response", "Unknown or missing result status"
    elif raw_status == "abstained":
        if not baseline and result.get("prediction") is not None:
            status, reason = "invalid_response", "Abstention unexpectedly contains a prediction"
        else:
            canonical = dict(ABSTENTION)
    elif raw_status == "grounded":
        try:
            validated = validate_claim(raw_claim, case["text"], candidate_ids)
            canonical = canonicalize_claim(validated, CATALOG["series"])
            if canonical["status"] != "grounded":
                raise ValueError("Grounded proposal canonicalizes to abstention")
        except Exception as error:
            status, reason = "invalid_proposal", type(error).__name__ + ": " + str(error)
    exact = status in {"grounded", "abstained"} and canonical in allowed
    if exact:
        failure = None
    elif status not in {"grounded", "abstained"}:
        failure = "operational_or_validation_failure"
    elif is_negative:
        failure = "unsafe_interpretation"
    elif status == "abstained":
        failure = "missed_groundable_claim"
    else:
        failure = "wrong_interpretation"
    return {"status": status, "raw_status": raw_status, "canonical": canonical,
            "exact": exact, "failure": failure, "reason": reason,
            "unsafe_proposal": is_negative and raw_status == "grounded",
            "unsafe_acceptance": is_negative and status == "grounded",
            "would_verifier_reject": raw_status == "grounded" and status == "invalid_proposal"}


def summarize(rows):
    n = len(rows)
    result = {"cases": n, "exact": sum(r["model"]["exact"] for r in rows),
              "statuses": dict(sorted(Counter(r["model"]["status"] for r in rows).items())),
              "unsafe_proposals": sum(r["model"]["unsafe_proposal"] for r in rows),
              "unsafe_acceptances": sum(r["model"]["unsafe_acceptance"] for r in rows),
              "positive_cases": sum(r["expected_status"] == "grounded" for r in rows),
              "positive_exact": sum(r["expected_status"] == "grounded" and r["model"]["exact"] for r in rows),
              "negative_cases": sum(r["expected_status"] == "abstained" for r in rows),
              "negative_exact": sum(r["expected_status"] == "abstained" and r["model"]["exact"] for r in rows)}
    result["exact_rate"] = result["exact"] / n if n else None
    if all(r["baseline"] is not None for r in rows) and rows:
        result.update(baseline_exact=sum(r["baseline"]["exact"] for r in rows),
                      baseline_unsafe_proposals=sum(r["baseline"]["unsafe_proposal"] for r in rows),
                      baseline_unsafe_acceptances=sum(r["baseline"]["unsafe_acceptance"] for r in rows),
                      regressions=sum(r["regression"] for r in rows), improvements=sum(r["improvement"] for r in rows),
                      new_unsafe_acceptances=sum(r["new_unsafe_acceptance"] for r in rows),
                      new_unsafe_proposals=sum(r["new_unsafe_proposal"] for r in rows))
    return result


def score_run(report, cases, baseline_report=None, contexts=None):
    """Validate exact ID/text membership and candidate parity before scoring."""
    source_rows = report["cases"]
    by_id = {r["id"]: r for r in source_rows}
    if len(by_id) != len(source_rows) or len({c["id"] for c in cases}) != len(cases) or set(by_id) != {c["id"] for c in cases}:
        raise ValueError("Runner/canonical IDs or lengths differ")
    baseline_rows = baseline_report["results"] if baseline_report else []
    baseline_by_id = {r["id"]: r for r in baseline_rows}
    if baseline_report and (len(baseline_by_id) != len(baseline_rows) or set(baseline_by_id) != set(by_id)):
        raise ValueError("Baseline IDs or lengths differ")
    if contexts is not None:
        if set(contexts) != set(by_id):
            raise ValueError("Context IDs differ")
        expected_digest = report.get("protocol", {}).get("candidate_context_sha256")
        if expected_digest and digest(contexts) != expected_digest:
            raise ValueError("Runner context hash differs from protocol")
    rows = []
    for case in cases:
        row = by_id[case["id"]]
        if row["text"] != case["text"] or row["result"]["id"] != case["id"]:
            raise ValueError("Runner case text/result ID mismatch")
        candidates = [r["series_id"] for r in contexts[case["id"]]] if contexts is not None else None
        model = score_one(case, row["result"], candidate_ids=candidates)
        base = None
        if baseline_report:
            b = baseline_by_id[case["id"]]
            if b["text"] != case["text"]:
                raise ValueError("Baseline text differs")
            if contexts is not None and b.get("candidate_context_sha256") != digest(contexts[case["id"]]):
                raise ValueError("Baseline and model saw different candidate contexts")
            base = score_one(case, b, candidate_ids=candidates, baseline=True)
        frequencies = sorted({CATALOG["series"][part["series_id"]]["frequency_short"]
            for reading in case["expected"]["readings"] for key, part in reading.items()
            if key in {"a", "b", "at"}})
        operations = sorted({r["operation"] for r in case["expected"]["readings"]}) or ["abstention"]
        rows.append({"id": case["id"], "text": case["text"], "group": case.get("group", "unknown"),
                     "split": case.get("split", "unknown"), "reference_kind": case.get("reference_kind", "catalog_compare"),
                     "frequencies": frequencies, "operations": operations, "expected_status": case["expected"]["status"],
                     "model": model, "baseline": base,
                     "regression": bool(base and base["exact"] and not model["exact"]),
                     "improvement": bool(base and not base["exact"] and model["exact"]),
                     "new_unsafe_acceptance": bool(base and model["unsafe_acceptance"] and not base["unsafe_acceptance"]),
                     "new_unsafe_proposal": bool(base and model["unsafe_proposal"] and not base["unsafe_proposal"])})
    strata = {}
    for field in ("group", "split", "reference_kind"):
        strata[field] = {value: summarize([r for r in rows if r[field] == value]) for value in sorted({r[field] for r in rows})}
    strata["frequency"] = {f: summarize([r for r in rows if f in r["frequencies"]]) for f in sorted({f for r in rows for f in r["frequencies"]})}
    strata["operation"] = {op: summarize([r for r in rows if op in r["operations"]]) for op in sorted({op for r in rows for op in r["operations"]})}
    return {"canonical_version": VERSION, "summary": summarize(rows), "strata": strata, "results": rows,
            "interpretation": "Grounding meaning, not factual-verdict accuracy. Errors and invalid proposals do not earn abstention credit. Unsafe proposals include outputs rejected by static verifier rules; unsafe acceptances survived those rules. Frequency strata can overlap for multi-frequency references."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", required=True, type=Path)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--contexts", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_bytes())
    if isinstance(cases, dict):
        cases = cases["cases"]
    contexts_path = args.contexts or args.results.parent / "contexts.json"
    if not contexts_path.is_file():
        parser.error("Frozen contexts.json is required to validate shared candidate boundaries")
    source_paths = [args.results, args.cases, contexts_path, Path(__file__), HERE / "dataset.py"]
    baseline = json.loads(args.baseline.read_bytes()) if args.baseline else None
    if args.baseline:
        source_paths.append(args.baseline)
    scored = score_run(json.loads(args.results.read_bytes()), cases, baseline, json.loads(contexts_path.read_bytes()))
    scored["source_sha256"] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(scored, out, indent=2, ensure_ascii=False, allow_nan=False)
        out.write("\n")
    print(json.dumps({"saved": str(args.output), **scored["summary"]}))


if __name__ == "__main__":
    main()
