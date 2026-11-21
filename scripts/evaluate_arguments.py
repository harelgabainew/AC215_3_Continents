"""MS4 graph-aware live regression evaluation. Never sends reference answers.

Run from root: python -m scripts.evaluate_arguments --output artifacts/ms4-baseline-NEW
Standard library only. Reuses authored development cases; not independent accuracy.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tests.argument_arithmetic import audit, UnsupportedAudit

ROOT = Path(__file__).resolve().parents[1]
SELECTION = {
    "edge-v1.json": ["EDGE-002", "EDGE-011", "EDGE-021", "EDGE-031", "EDGE-042", "EDGE-043", "EDGE-044", "EDGE-046"],
    "natural-v1.json": ["NAT-001", "NAT-011"],
    "v1.json": ["ARG-006"],
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cases():
    cases, hashes = [], {}
    for name, ids in SELECTION.items():
        path = ROOT / "golden_dataset/arguments" / name
        hashes[str(path.relative_to(ROOT))] = digest(path)
        by_id = {c["id"]: c for c in read(path)["cases"]}
        cases.extend(by_id[key] for key in ids)
    # A receipt-based integration regression, NOT independently annotated truth.
    path = ROOT / "golden_dataset/arguments/ms4-ere-regression.json"
    hashes[str(path.relative_to(ROOT))] = digest(path)
    cases.append(read(path))
    return cases, hashes


def request_payload(case):
    return {"text": case["submitted_text"], "input_type": "single_claim",
            "reference_date": case["reference_date"], "time_zone": "UTC"}


def http(url, body=None):
    request = Request(url, data=json.dumps(body).encode() if body is not None else None,
                      headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=330) as response:
            return response.status, response.headers.get("X-Request-ID"), json.load(response)
    except HTTPError as error:
        # Save sanitized application error JSON only; never request headers or keys.
        try:
            body = json.load(error)
        except ValueError:
            body = {"error": "non_json_http_error"}
        return error.code, error.headers.get("X-Request-ID"), body


def subset(expected, actual):
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(k in actual and subset(v, actual[k]) for k, v in expected.items())
    if isinstance(expected, list):
        return isinstance(actual, list) and len(expected) == len(actual) and all(subset(a, b) for a, b in zip(expected, actual))
    return expected == actual


def score(case, response, catalog):
    if response.get("submitted_text") != case["submitted_text"] or response.get("execution_mode") != "live":
        raise ValueError("Response identity/mode mismatch")
    graph = response["argument"]
    stages = {"extraction": [], "interpretation": [], "verification": [], "routing": []}
    for field in ("statements", "links", "disjunction"):
        if not subset(case["expected"][field], graph[field]):
            stages["extraction"].append(field)
    actual_by_span = {(s["start"], s["end"]): s for s in graph["statements"]}
    executions = {e["statement_id"]: e for e in response["executions"]}
    results = {r["claim"]["claim_id"]: r for r in response["claim_results"]}
    # Mirror cross-record invariants in AnalyzeResponse; these are structural
    # checks, not newly authored truth labels or production imports.
    linked_results = set()
    for sid, execution in executions.items():
        result_id = execution.get("result_id")
        if (execution.get("status") == "verified") != (result_id is not None):
            stages["routing"].append("execution_result_status:" + sid)
        if result_id is not None:
            linked_results.add(result_id)
            if result_id != sid or result_id not in results:
                stages["routing"].append("execution_result_reference:" + sid)
            elif results[result_id]["claim"].get("claim_text") != execution.get("resolved_text"):
                stages["routing"].append("execution_result_text:" + sid)
    if linked_results != set(results):
        stages["routing"].append("orphan_or_missing_result_reference")
    links = {link["id"]: link for link in response["argument"]["links"]}
    relationship_ids = [relation["link_id"] for relation in response["relationships"]]
    if len(relationship_ids) != len(set(relationship_ids)):
        stages["routing"].append("duplicate_relationship_assessment")
    for relation in response["relationships"]:
        link = links.get(relation["link_id"])
        if link is None:
            continue  # Baseline relationship coverage already reports this.
        expected_ids = set(link["premise_ids"]) | {link["conclusion_id"]}
        actual_ids = relation["required_statement_ids"]
        if set(actual_ids) != expected_ids or len(actual_ids) != len(expected_ids):
            stages["routing"].append("relationship_required_statements:" + relation["link_id"])
    statement_ids = {s["id"] for s in graph["statements"]}
    if set(executions) != statement_ids or len(executions) != len(response["executions"]):
        stages["routing"].append("execution_statement_coverage")
    if not set(results) <= statement_ids or len(results) != len(response["claim_results"]):
        stages["routing"].append("result_statement_ownership")
    if {r["link_id"] for r in response["relationships"]} != {link["id"] for link in graph["links"]}:
        stages["routing"].append("relationship_coverage")
    for key, execution in executions.items():
        if execution["status"] == "verified" and key not in results:
            stages["verification"].append("verified_without_result:" + key)
    interpretation = []
    for node in case["expected"]["statements"]:
        reference = case.get("grounding_references", {}).get(node["id"])
        if not reference or reference["status"] == "not_annotated":
            continue
        matched = actual_by_span.get((node["start"], node["end"]))
        result = results.get(matched["id"], {}) if matched else {}
        execution = executions.get(matched["id"], {}) if matched else {}
        check = result.get("claim", {}).get("verification_check") or {}
        if reference["status"] == "grounded":
            observed = {"series": (check.get("left") or {}).get("series"),
                        "transform": (check.get("left") or {}).get("transform"),
                        **{k: check.get(k) for k in ("periods", "kind", "operator")}}
            if "right_series" in reference:
                observed["right_series"] = (check.get("right") or {}).get("series")
            for field in ("quantity", "measure", "scale", "direction"):
                if field in reference:
                    observed[field] = check.get(field)
            expected = {k: v for k, v in reference.items() if k not in ("status", "reason")}
            passed = subset(expected, observed)
        else:
            observed = execution.get("status", "missing")
            expected = "skipped" if reference["status"] == "skipped_scope_or_type" else "needs_clarification"
            passed = matched is not None and observed == expected and not result.get("observations")
        interpretation.append({"statement": node["id"], "passed": passed, "expected": expected, "observed": observed})
        if not passed:
            stages["interpretation"].append(node["id"])
    for sid, expected in case.get("expected_executions", {}).items():
        if executions.get(sid, {}).get("status") != expected:
            stages["interpretation"].append("execution:" + sid)
    if "expected_relationships" in case and not subset(case["expected_relationships"], response["relationships"]):
        stages["routing"].append("annotated_relationship_outcome")
    arithmetic = []
    for key, result in results.items():
        if result.get("verdict") not in ("SUPPORTED", "REFUTED"):
            arithmetic.append({"statement": key, "passed": None,
                "unscored": "nondecisive_verdict_requires_evidence_review",
                "emitted_verdict": result.get("verdict")})
            continue
        try:
            independent = audit(result["claim"], result["observations"], catalog)
            passed = independent["verdict"] == result["verdict"]
            if independent.get("displayed_result") is not None:
                passed = passed and Decimal(independent["displayed_result"]) == Decimal(result["calculation"]["result"])
            arithmetic.append({"statement": key, "passed": passed, "independent": independent})
            if not passed:
                stages["verification"].append(key)
        except UnsupportedAudit as error:
            arithmetic.append({"statement": key, "passed": None, "unscored": str(error)})
        except (ValueError, KeyError, ArithmeticError, TypeError, LookupError) as error:
            arithmetic.append({"statement": key, "passed": False, "audit_error": type(error).__name__})
            stages["verification"].append(key)
    for relation in response["relationships"]:
        link = links.get(relation["link_id"])
        if relation["gate"] == "passed" and link:
            ids = set(link["premise_ids"]) | {link["conclusion_id"]}
            if (link["premise_combination"] != "all_of"
                    or link["relation"] != "asserted_inference"
                    or link["polarity"] != "positive"
                    or ids.intersection(graph["disjunction"])
                    or graph.get("uncertainties")
                    or graph.get("coverage", {}).get("model_assessment") != "complete"
                    or any(node["assertion_mode"] != "asserted"
                           or node["statement_type"] != "historical_numeric"
                           or node["negated"]
                           or node["date_context"] == "unresolved"
                           or node["subject_context"] == "unresolved"
                           for node in graph["statements"] if node["id"] in ids)):
                stages["routing"].append("gate_pass_without_resolved_structure")
            if any(results.get(sid, {}).get("eligibility") != "in_scope" for sid in ids):
                stages["routing"].append("gate_pass_without_eligible_facts")
        required = [results.get(key, {}).get("verdict") for key in relation["required_statement_ids"]]
        if relation["gate"] == "passed" and (not required or any(v != "SUPPORTED" for v in required)):
            stages["routing"].append("gate_pass_without_supported_facts")
        if relation.get("ere_status") == "completed" and relation["gate"] != "passed":
            stages["routing"].append("ere_completed_without_passed_gate")
        if relation.get("assessment_status") != "not_assessed":
            stages["routing"].append("unexpected_relationship_assessment")
    if case.get("expected_ere") and not any(r.get("ere_status") == case["expected_ere"] for r in response["relationships"]):
        stages["routing"].append("expected_ere_completion_missing")
    dependency_errors = [e["statement_id"] for e in response["executions"] if e["status"] == "provider_error"]
    evaluation_complete = all(row["passed"] is not None for row in arithmetic)
    return {"evaluation_complete": evaluation_complete, "stage_failures": stages, "interpretation": interpretation, "arithmetic": arithmetic,
            "dependency_errors": dependency_errors, "graph_exact": not stages["extraction"],
            "all_scored_checks_passed": evaluation_complete and not any(stages.values()) and not dependency_errors,
            "ere_statuses": [r.get("ere_status") for r in response["relationships"]],
            "limits": "Arithmetic audits emitted checks/returned observations, not provider authenticity. Unannotated meanings and unsupported arithmetic remain unscored."}


def summarize(rows):
    valid = [r["scores"] for r in rows if "scores" in r]
    return {"attempted": len(rows), "responses_scored": len(valid),
            "request_or_scoring_errors": sum("scores" not in r for r in rows),
            "evaluation_incomplete_cases": sum(not r.get("scores", {}).get("evaluation_complete", False) for r in rows),
            "graph_exact": sum(s["graph_exact"] for s in valid),
            "all_scored_checks_passed": sum(s["all_scored_checks_passed"] for s in valid),
            "stage_failure_cases": {k: sum(bool(s["stage_failures"][k]) for s in valid) for k in ("extraction", "interpretation", "verification", "routing")},
            "interpretation": dict(Counter("passed" if x["passed"] else "failed" for s in valid for x in s["interpretation"])),
            "arithmetic": dict(Counter("unscored" if x["passed"] is None else "passed" if x["passed"] else "failed" for s in valid for x in s["arithmetic"])),
            "dependency_error_cases": sum(bool(s["dependency_errors"]) for s in valid)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:5175")
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--case", action="append", help="Explicit case IDs; default frozen 12-case selection")
    args = parser.parse_args()
    cases, hashes = load_cases()
    for name in ("scripts/evaluate_arguments.py", "tests/argument_arithmetic.py", "configs/fred_catalog.json", "services/api/uv.lock", "services/rag_api/uv.lock",
                 "services/ere/uv.lock", "packages/contracts/src/antagonist_contracts/models.py"):
        hashes[name] = digest(ROOT / name)
    if args.case:
        if set(args.case) - {c["id"] for c in cases}:
            parser.error("Unknown case ID")
        cases = [c for c in cases if c["id"] in args.case]
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "evaluator.py").write_bytes(Path(__file__).read_bytes())
    (args.output / "arithmetic_auditor.py").write_bytes((ROOT / "tests/argument_arithmetic.py").read_bytes())
    catalog = {s["id"]: s for s in read(ROOT / "configs/fred_catalog.json")["series"]}
    report = {"scope": "Authored/reused development regression; not independent model accuracy", "started_at": datetime.now(timezone.utc).isoformat(),
              "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "source_hashes": hashes, "evaluator_sha256": digest(Path(__file__)),
              "auditor_sha256": digest(ROOT / "tests/argument_arithmetic.py"), "cases": [], "base_url": args.base_url,
              "case_ids": [c["id"] for c in cases]}
    def save():
        report["summary"] = summarize(report["cases"])
        (args.output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    save()  # Freeze selection and source identities before any provider calls.
    try:
        report["rag_before"] = http(args.rag_url + "/ready")
        ready = report["rag_before"][2]
        if report["rag_before"][0] != 200 or not ready.get("ready") or ready.get("reranker", {}).get("mode") != "active" or not ready.get("reranker", {}).get("available"):
            raise ValueError("Active ready reranker required for this baseline")
        report["api_readiness"] = http(args.base_url + "/api/v1/ready")
        if report["api_readiness"][0] != 200 or not report["api_readiness"][2].get("ready"):
            raise ValueError("API readiness failed")
        for case in cases:
            started = time.monotonic()
            row = {"id": case["id"], "request": request_payload(case)}
            try:
                status, request_id, response = http(args.base_url + "/api/v1/analyze", row["request"])
                row.update(http_status=status, request_id=request_id, response=response)
                if status != 200:
                    row["error"] = f"HTTP_{status}"
                else:
                    row["scores"] = score(case, response, catalog)
            except Exception as error:
                row["error"] = type(error).__name__
            row["seconds"] = round(time.monotonic() - started, 3)
            report["cases"].append(row)
            save()
            print(case["id"], row.get("error") or row["scores"]["stage_failures"], flush=True)
        report["rag_after"] = http(args.rag_url + "/ready")
        identity = lambda r: {k: v for k, v in r.items() if k != "reranker"} | {"reranker": {k: v for k, v in r.get("reranker", {}).items() if k != "counts"}}
        report["runtime_identity_stable"] = identity(report["rag_before"][2]) == identity(report["rag_after"][2])
        report["source_hashes_unchanged"] = all(digest(ROOT / path) == value for path, value in hashes.items())
    except Exception as error:
        report["run_error"] = type(error).__name__ + ": " + str(error)
    finally:
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        save()
    print(json.dumps(report["summary"], indent=2))
    return 0 if not report.get("run_error") and report.get("runtime_identity_stable") and report.get("source_hashes_unchanged") and report["summary"]["all_scored_checks_passed"] == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
