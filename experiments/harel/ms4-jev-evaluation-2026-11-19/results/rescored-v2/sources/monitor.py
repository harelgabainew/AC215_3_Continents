"""Offline monitoring prototype. Reads receipts/logs; never changes the application."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "rate": numerator / denominator if denominator else None}


def latency(values):
    values = sorted(v for v in values if isinstance(v, (int, float)) and math.isfinite(v) and v >= 0)
    return {"count": len(values), "p50": values[math.ceil(len(values) * .5) - 1] if values else None,
            "p95": values[math.ceil(len(values) * .95) - 1] if values else None,
            "max": max(values) if values else None, "method": "nearest-rank"}


def read_logs(path):
    """Accept plain JSONL, Compose-prefixed JSONL and Cloud jsonPayload JSONL."""
    records, ignored = [], 0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        try:
            value = json.loads(line[line.index("{"):])
            value = value.get("jsonPayload", value)
            if not isinstance(value, dict):
                raise ValueError("Not an object")
            records.append(value)
        except (ValueError, TypeError, AttributeError):
            ignored += 1
    return records, ignored


def retrieval_metrics(events, gold, k=5):
    """Gold maps exact query_sha256 to relevant series IDs; no inferred labels."""
    rows = []
    eligible = 0
    for event in events:
        name = event.get("event", event.get("message"))
        if name not in {"reranker_active", "reranker_shadow"} or event.get("outcome") != "compared":
            continue
        eligible += 1
        relevant = set(gold.get(event.get("query_sha256"), []))
        before, after = event.get("original_order"), event.get("proposed_order")
        if not relevant or not isinstance(before, list) or not isinstance(after, list):
            continue
        def measure(order):
            top = order[:k]
            return {"recall_at_k": len(set(top) & relevant) / len(relevant),
                    "reciprocal_rank_at_k": next((1 / i for i, sid in enumerate(top, 1) if sid in relevant), 0),
                    "top1": int(bool(top) and top[0] in relevant)}
        rows.append({"mode": "active" if name == "reranker_active" else "shadow",
                     "before": measure(before), "after": measure(after)})
    summary = {"status": "measured_on_labeled_events" if rows else "unmeasured",
               "k": k, "compared_events": eligible, "labeled_events": len(rows),
               "unlabeled_events": eligible - len(rows), "by_mode": {},
               "limits": "Query-event metrics; repeated queries count repeatedly. Proposed shadow order is not served order. Labels must be externally reviewed; scores are not truth probabilities."}
    for mode in ("active", "shadow"):
        group = [row for row in rows if row["mode"] == mode]
        if group:
            summary["by_mode"][mode] = {"events": len(group), **{
                phase: {key: sum(row[phase][key] for row in group) / len(group)
                        for key in ("recall_at_k", "reciprocal_rank_at_k", "top1")}
                for phase in ("before", "after")}}
    return summary


def summarize(report, logs=(), gold=None, *, p95_seconds=30.0):
    rows = report.get("cases", [])
    scores = [row["scores"] for row in rows if "scores" in row]
    responses = [row["response"] for row in rows if isinstance(row.get("response"), dict) and row.get("http_status") == 200]
    executions = [item for response in responses for item in response.get("executions", [])]
    relations = [item for response in responses for item in response.get("relationships", [])]
    execution_counts = Counter(item.get("status", "missing") for item in executions)
    ere_counts = Counter(item.get("ere_status", "missing") for item in relations)
    request_ids = {row["request_id"] for row in rows if row.get("request_id")}
    selected = [event for event in logs if event.get("correlation_id") in request_ids]
    events = Counter(event.get("message", event.get("event", "missing")) for event in selected)
    stage_latency = {}
    for name in ("jev_stage_completed", "search_completed", "ere_request_completed"):
        relevant = [event for event in selected if event.get("message") == name]
        for field in ("duration_ms", "retrieval_ms", "rerank_ms"):
            values = [event[field] for event in relevant if field in event]
            if values:
                stage_latency[name + "." + field] = latency(values)
    arithmetic = Counter("unscored" if item.get("passed") is None else "passed" if item["passed"] else "failed"
                         for score in scores for item in score.get("arithmetic", []))
    interpretation = Counter("passed" if item.get("passed") else "failed"
                             for score in scores for item in score.get("interpretation", []))
    request_failures = sum(row.get("http_status") != 200 for row in rows)
    scoring_failures = sum("scores" not in row for row in rows)
    stage_failures = {stage: sum(bool(score.get("stage_failures", {}).get(stage)) for score in scores)
                      for stage in ("extraction", "interpretation", "verification", "routing")}
    total_latency = latency([row.get("seconds") for row in rows])
    rr_before = (report.get("rag_before") or [None, None, {}])[2].get("reranker", {})
    rr_after = (report.get("rag_after") or [None, None, {}])[2].get("reranker", {})
    counter_delta = {name: rr_after.get("counts", {}).get(name, 0) - rr_before.get("counts", {}).get(name, 0)
                     for name in set(rr_before.get("counts", {})) | set(rr_after.get("counts", {}))}
    alerts = []
    def alert(condition, code, meaning):
        if condition:
            alerts.append({"code": code, "meaning": meaning})
    alert(bool(request_failures), "request_failure", "At least one non-200 or missing HTTP result.")
    alert(bool(scoring_failures), "unscored_request", "At least one attempted request could not be scored.")
    alert(arithmetic["unscored"] > 0, "arithmetic_coverage_gap", "At least one returned calculation is outside independent auditor coverage.")
    alert(not rows, "empty_run", "No request receipts were available; no success rate can be established.")
    alert(any(stage_failures.values()), "regression_check_failed", "Annotated evaluation checks failed; inspect stage failures.")
    alert(execution_counts["provider_error"] > 0, "provider_error", "At least one statement had a dependency error.")
    alert(ere_counts["error"] + ere_counts["unavailable"] > 0, "ere_availability", "Optional ERE context failed or was unavailable; factual results remain separate.")
    alert(total_latency["p95"] is not None and total_latency["p95"] > p95_seconds,
          "latency_budget", "Observed request p95 exceeded the proposed experiment budget.")
    alert(report.get("runtime_identity_stable") is False or report.get("source_hashes_unchanged") is False,
          "identity_changed", "Runtime or evaluation inputs changed during the run.")
    alert(bool(report.get("run_error")), "run_incomplete", "Runner reported a run-level error.")
    alert(any(value < 0 for value in counter_delta.values()), "counter_reset", "Process counters reset; interval deltas are not valid rates.")
    # Busy/unavailable can return before a per-query reranker event is logged.
    alert(any(counter_delta.get(name, 0) > 0 for name in ("failed", "busy", "unavailable")) or
          events["rag_search_failed"] > 0 or events["jev_stage_failed"] > 0,
          "dependency_degraded", "Observed a dependency failure or reranker fallback indicator.")
    retrieval = retrieval_metrics(selected, gold or {})
    alert(retrieval["unlabeled_events"] > 0, "retrieval_label_coverage_gap",
          "Some compared retrieval events lack exact query labels; quality remains unknown for those events.")
    alert(any(group["after"]["reciprocal_rank_at_k"] < group["before"]["reciprocal_rank_at_k"]
              for group in retrieval["by_mode"].values()), "reranking_regression",
          "Reranking reduced mean reciprocal rank on the labeled event sample.")
    return {"scope": "Experiment-only offline receipt/log aggregation; not deployed monitoring",
            "evidence_scope": report.get("scope"),
            "operational": {"attempted_requests": len(rows), "http_failures": ratio(request_failures, len(rows)),
                "request_or_scoring_errors": ratio(scoring_failures, len(rows)),
                "execution_statuses": dict(execution_counts), "statements": len(executions),
                "clarification_rate": ratio(execution_counts["needs_clarification"], len(executions)),
                "skipped_rate": ratio(execution_counts["skipped"], len(executions)),
                "provider_error_rate": ratio(execution_counts["provider_error"], len(executions)),
                "ere_statuses": dict(ere_counts), "relationships": len(relations),
                "factual_gates": dict(Counter(item.get("gate", "missing") for item in relations)),
                "graph_statuses": dict(Counter(response.get("argument", {}).get("status", "missing") for response in responses)),
                "request_latency_seconds": total_latency,
                "reranker_counter_delta": counter_delta,
                "counter_scope": "Whole RAG process interval; concurrent non-evaluation traffic can contribute.",
                "reranker_after": {key: rr_after.get(key) for key in ("mode", "available", "model_version", "policy_version")}},
            "quality": {"responses_scored": len(scores), "cases_with_stage_failures": stage_failures,
                "all_scored_checks_passed": ratio(sum(bool(score.get("all_scored_checks_passed")) for score in scores), len(rows)),
                "interpretation_checks": dict(interpretation), "arithmetic_checks": dict(arithmetic),
                "retrieval": retrieval,
                "limits": "Authored regression checks, not generalization accuracy. Clarification, skipping, refutation and ERE blocking may be correct. Arithmetic audits returned observations, not provider authenticity."},
            "logs": {"provided_events": len(logs), "correlated_events": len(selected),
                "excluded_events": len(logs) - len(selected), "event_counts": dict(events),
                "stage_latency_ms": stage_latency,
                "coverage": "Only events matching report request IDs; missing logs mean unknown, not zero incidents."},
            "alert_policy": {"status": "proposed_experiment_thresholds_not_production_SLOs",
                "p95_seconds": p95_seconds, "other_rules": "Any observed check failure, dependency failure, unavailable ERE, identity change or labeled rank regression."},
            "alerts": alerts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--logs", type=Path)
    parser.add_argument("--retrieval-gold", type=Path, help="JSON mapping exact query SHA256 to reviewed relevant series IDs")
    parser.add_argument("--p95-seconds", type=float, default=30)
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8-sig"))
    logs, ignored = read_logs(args.logs) if args.logs else ([], 0)
    gold = json.loads(args.retrieval_gold.read_text(encoding="utf-8-sig")) if args.retrieval_gold else {}
    if not isinstance(gold, dict) or any(not isinstance(v, list) or not v or any(not isinstance(x, str) for x in v) for v in gold.values()):
        parser.error("Retrieval gold must map query hashes to nonempty series-ID lists")
    result = summarize(report, logs, gold, p95_seconds=args.p95_seconds)
    result["logs"]["unparsed_lines"] = ignored
    result["input_sha256"] = {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in (args.report, args.logs, args.retrieval_gold) if path}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({"alerts": result["alerts"], "retrieval": result["quality"]["retrieval"]["status"]}, indent=2))


if __name__ == "__main__":
    main()
