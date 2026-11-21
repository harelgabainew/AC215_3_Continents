"""Synthetic fault injection tests; these are not live incidents."""
from pathlib import Path
import tempfile
import unittest

from monitor import read_logs, summarize


def receipt():
    return {"scope": "synthetic unit test", "cases": [{"id": "SYNTHETIC", "http_status": 200,
        "request_id": "req-1", "seconds": 1,
        "response": {"argument": {"status": "complete"}, "executions": [{"status": "verified"}],
            "relationships": [{"gate": "passed", "ere_status": "completed"}]},
        "scores": {"stage_failures": {}, "all_scored_checks_passed": True,
            "arithmetic": [{"passed": True}], "interpretation": [{"passed": True}]}}]}


class MonitorTests(unittest.TestCase):
    def test_absent_logs_and_gold_are_unmeasured(self):
        result = summarize(receipt())
        self.assertEqual(result["quality"]["retrieval"]["status"], "unmeasured")
        self.assertEqual(result["alerts"], [])

    def test_request_error_keeps_attempt_denominator(self):
        report = receipt()
        report["cases"].append({"id": "BAD", "error": "TimeoutError", "seconds": 60})
        result = summarize(report)
        self.assertEqual(result["quality"]["all_scored_checks_passed"]["rate"], .5)
        codes = {a["code"] for a in result["alerts"]}
        self.assertTrue({"request_failure", "unscored_request", "latency_budget"} <= codes)

    def test_provider_ere_and_quality_faults_are_separate(self):
        report = receipt()
        row = report["cases"][0]
        row["response"]["executions"][0]["status"] = "provider_error"
        row["response"]["relationships"][0]["ere_status"] = "error"
        row["scores"]["stage_failures"] = {"extraction": ["wrong_span"]}
        row["scores"]["all_scored_checks_passed"] = False
        result = summarize(report)
        self.assertTrue({"provider_error", "ere_availability", "regression_check_failed"} <= {a["code"] for a in result["alerts"]})

    def test_unsupported_and_clarification_are_not_failures(self):
        report = receipt()
        report["cases"][0]["response"]["executions"][0]["status"] = "needs_clarification"
        report["cases"][0]["response"]["relationships"][0].update(gate="unsupported", ere_status="unsupported")
        result = summarize(report)
        self.assertEqual(result["operational"]["clarification_rate"]["rate"], 1)
        self.assertEqual(result["alerts"], [])

    def test_query_gold_required_and_unrelated_requests_excluded(self):
        events = [{"message": "reranker_active", "correlation_id": "req-1", "outcome": "compared",
                   "query_sha256": "abc", "original_order": ["A", "B"], "proposed_order": ["B", "A"]},
                  {"message": "jev_stage_failed", "correlation_id": "someone-else"}]
        unknown = summarize(receipt(), events)
        self.assertEqual(unknown["quality"]["retrieval"]["labeled_events"], 0)
        result = summarize(receipt(), events, {"abc": ["A"]})
        self.assertEqual(result["logs"]["excluded_events"], 1)
        metrics = result["quality"]["retrieval"]["by_mode"]["active"]
        self.assertEqual(metrics["before"]["reciprocal_rank_at_k"], 1)
        self.assertEqual(metrics["after"]["reciprocal_rank_at_k"], .5)
        self.assertIn("reranking_regression", {a["code"] for a in result["alerts"]})

    def test_shadow_metrics_do_not_claim_served_order(self):
        event = {"event": "reranker_shadow", "correlation_id": "req-1", "outcome": "compared",
                 "query_sha256": "q", "original_order": ["A"], "proposed_order": ["A"]}
        result = summarize(receipt(), [event], {"q": ["A"]})
        self.assertEqual(set(result["quality"]["retrieval"]["by_mode"]), {"shadow"})

    def test_counter_reset_cannot_be_a_positive_health_rate(self):
        report = receipt()
        report.update(rag_before=[200, None, {"reranker": {"counts": {"failed": 5}}}],
                      rag_after=[200, None, {"reranker": {"counts": {"failed": 1}}}])
        self.assertIn("counter_reset", {a["code"] for a in summarize(report)["alerts"]})

    def test_unscored_arithmetic_is_a_coverage_gap(self):
        report = receipt()
        report["cases"][0]["scores"]["arithmetic"] = [{"passed": None, "unscored": "unsupported"}]
        result = summarize(report)
        self.assertEqual(result["quality"]["arithmetic_checks"], {"unscored": 1})
        self.assertIn("arithmetic_coverage_gap", {a["code"] for a in result["alerts"]})

    def test_log_formats_and_malformed_count(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.jsonl"
            path.write_text('api | {"message":"one"}\n{"jsonPayload":{"message":"two"}}\nplain text\n', encoding="utf-8")
            events, ignored = read_logs(path)
            self.assertEqual([e["message"] for e in events], ["one", "two"])
            self.assertEqual(ignored, 1)


if __name__ == "__main__":
    unittest.main()
