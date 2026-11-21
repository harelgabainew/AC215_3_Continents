"""Experiment-only live challenge evaluation. No production imports from here."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import baseline_evaluator as baseline
from arithmetic_audit import audit, UnsupportedAudit

baseline.ROOT = ROOT  # Frozen baseline's path is different inside this experiment.


def score(case, response, catalog):
    # Keep baseline graph/routing checks, then independently extend its numerical coverage.
    basic_case = deepcopy(case)
    for ref in basic_case.get("grounding_references", {}).values():
        for key in ("quantity", "measure", "scale", "direction"):
            ref.pop(key, None)
    result = baseline.score(basic_case, response, catalog)
    checks = result["stage_failures"]
    results = {r["claim"]["claim_id"]: r for r in response["claim_results"]}
    executions = {r["statement_id"]: r for r in response["executions"]}
    # Mirror cross-record invariants in AnalyzeResponse; these are structural
    # checks, not newly authored truth labels or production imports.
    linked_results = set()
    for sid, execution in executions.items():
        result_id = execution.get("result_id")
        if (execution.get("status") == "verified") != (result_id is not None):
            checks["routing"].append("execution_result_status:" + sid)
        if result_id is not None:
            linked_results.add(result_id)
            if result_id != sid or result_id not in results:
                checks["routing"].append("execution_result_reference:" + sid)
            elif results[result_id]["claim"].get("claim_text") != execution.get("resolved_text"):
                checks["routing"].append("execution_result_text:" + sid)
    if linked_results != set(results):
        checks["routing"].append("orphan_or_missing_result_reference")
    links = {link["id"]: link for link in response["argument"]["links"]}
    relationship_ids = [relation["link_id"] for relation in response["relationships"]]
    if len(relationship_ids) != len(set(relationship_ids)):
        checks["routing"].append("duplicate_relationship_assessment")
    for relation in response["relationships"]:
        link = links.get(relation["link_id"])
        if link is None:
            continue  # Baseline relationship coverage already reports this.
        expected_ids = set(link["premise_ids"]) | {link["conclusion_id"]}
        actual_ids = relation["required_statement_ids"]
        if set(actual_ids) != expected_ids or len(actual_ids) != len(expected_ids):
            checks["routing"].append("relationship_required_statements:" + relation["link_id"])
    for sid, expected in case.get("expected_executions", {}).items():
        if executions.get(sid, {}).get("status") != expected:
            checks["interpretation"].append("execution:" + sid)
    if "expected_relationships" in case and not baseline.subset(case["expected_relationships"], response["relationships"]):
        checks["routing"].append("annotated_relationship_outcome")
    for sid, ref in case.get("grounding_references", {}).items():
        actual = results.get(sid, {}).get("claim", {}).get("verification_check") or {}
        for key in ("quantity", "measure", "scale", "direction"):
            if key in ref:
                passed = actual.get(key) == ref[key]
                result["interpretation"].append({"statement": sid, "field": key, "expected": ref[key], "observed": actual.get(key), "passed": passed})
                if not passed:
                    checks["interpretation"].append(sid + ":" + key)
    # Retain missing-result failures, replace only old arithmetic scoring.
    checks["verification"] = [x for x in checks["verification"] if x.startswith("verified_without_result:")]
    result["arithmetic"] = []
    for sid, emitted in results.items():
        if emitted.get("verdict") not in ("SUPPORTED", "REFUTED"):
            # Legitimate provenance or missing-data abstention cannot be scored
            # by this numerical auditor. Preserve its denominator without
            # claiming that the application made an arithmetic error.
            result["arithmetic"].append({"statement": sid, "passed": None,
                "unscored": "nondecisive_verdict_requires_evidence_review",
                "emitted_verdict": emitted.get("verdict")})
            continue
        row = {"statement": sid}
        try:
            independent = audit(emitted["claim"], emitted["observations"], catalog)
            passed = independent["verdict"] == emitted["verdict"]
            if independent.get("displayed_result") is not None:
                passed = passed and Decimal(independent["displayed_result"]) == Decimal(emitted["calculation"]["result"])
            row.update(passed=passed, independent=independent)
        except (NotImplementedError, UnsupportedAudit) as error:
            row.update(passed=None, unscored=str(error))
        except (ValueError, KeyError, ArithmeticError, TypeError, LookupError) as error:
            row.update(passed=False, audit_error=type(error).__name__)
        result["arithmetic"].append(row)
        if row["passed"] is False:
            checks["verification"].append(sid)
    result["evaluation_complete"] = all(row["passed"] is not None for row in result["arithmetic"])
    result["all_scored_checks_passed"] = (result["evaluation_complete"] and
        not any(checks.values()) and not result["dependency_errors"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", type=Path, default=HERE / "challenge_cases.json")
    parser.add_argument("--case", action="append")
    parser.add_argument("--include-baseline", action="store_true")
    parser.add_argument("--base-url", default="http://127.0.0.1:5175")
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()
    cases = baseline.read(args.cases)["cases"]
    input_files = [args.cases, ROOT / "configs/fred_catalog.json", ROOT / "tests/argument_arithmetic.py"]
    if args.include_baseline:
        old_cases, old_hashes = baseline.load_cases()
        cases = old_cases + cases
        input_files += [ROOT / p for p in old_hashes]
    if args.case:
        if set(args.case) - {c["id"] for c in cases}:
            parser.error("Unknown case ID")
        cases = [c for c in cases if c["id"] in args.case]
    if len({c["id"] for c in cases}) != len(cases):
        parser.error("Duplicate case IDs")
    input_files += list(HERE.glob("*.py"))
    input_files += [ROOT / p for p in ("services/api/uv.lock", "services/rag_api/uv.lock", "services/ere/uv.lock", "packages/contracts/src/antagonist_contracts/models.py")]
    hashes = {str(p.resolve().relative_to(ROOT)): baseline.digest(p) for p in input_files}
    args.output.mkdir(parents=True, exist_ok=False)
    snapshot = args.output / "sources"
    snapshot.mkdir()
    for p in input_files:
        if p.parent == HERE or p.name == "argument_arithmetic.py":
            (snapshot / p.name).write_bytes(p.read_bytes())
    report = {"scope": "Agent-authored development challenge, not human-reviewed holdout or model accuracy", "started_at": datetime.now(timezone.utc).isoformat(), "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(), "source_hashes": hashes, "case_ids": [c["id"] for c in cases], "cases": [], "base_url": args.base_url}
    def save():
        report["summary"] = baseline.summarize(report["cases"])
        report["summary"]["evaluation_incomplete_cases"] = sum(
            row.get("scores", {}).get("evaluation_complete") is False for row in report["cases"])
        (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    save()  # Freeze before model calls.
    catalog = {s["id"]: s for s in baseline.read(ROOT / "configs/fred_catalog.json")["series"]}
    try:
        report["rag_before"] = baseline.http(args.rag_url + "/ready")
        ready = report["rag_before"][2]
        if report["rag_before"][0] != 200 or not ready.get("ready") or ready.get("reranker", {}).get("mode") != "active" or not ready.get("reranker", {}).get("available"):
            raise ValueError("Active ready reranker required")
        report["api_readiness"] = baseline.http(args.base_url + "/api/v1/ready")
        if report["api_readiness"][0] != 200 or not report["api_readiness"][2].get("ready"):
            raise ValueError("API not ready")
        for case in cases:
            start = time.monotonic()
            row = {"id": case["id"], "request": baseline.request_payload(case)}
            try:
                status, request_id, response = baseline.http(args.base_url + "/api/v1/analyze", row["request"])
                row.update(http_status=status, request_id=request_id, response=response)
                if status == 200:
                    row["scores"] = score(case, response, catalog)
                else:
                    row["error"] = "HTTP_" + str(status)
            except Exception as error:
                row["error"] = type(error).__name__
            row["seconds"] = round(time.monotonic() - start, 3)
            report["cases"].append(row)
            save()
            print(case["id"], row.get("error") or row["scores"]["stage_failures"], flush=True)
        report["rag_after"] = baseline.http(args.rag_url + "/ready")
        def identity(r):
            return {k: v for k, v in r.items() if k != "reranker"} | {"reranker": {k: v for k, v in r.get("reranker", {}).items() if k != "counts"}}
        report["runtime_identity_stable"] = identity(report["rag_before"][2]) == identity(report["rag_after"][2])
        report["source_hashes_unchanged"] = all(baseline.digest(ROOT / p) == h for p, h in hashes.items())
    except Exception as error:
        report["run_error"] = type(error).__name__ + ": " + str(error)
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        save()
    print(json.dumps(report["summary"], indent=2))
    return 0 if not report.get("run_error") and report.get("runtime_identity_stable") and report.get("source_hashes_unchanged") and report["summary"]["all_scored_checks_passed"] == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
