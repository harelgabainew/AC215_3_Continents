# The evaluator marks a wrong calculation or wrong period as a failure.
"""Evaluator correctness, not provider/model accuracy."""
import unittest
from copy import deepcopy

from scripts.evaluate_arguments import (
    ROOT,
    load_cases,
    read,
    request_payload,
    score,
    subset,
    summarize,
)


class ArgumentEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.response = read(ROOT / "tests/fixtures/jev/ms4-evaluator-response.json")
        self.case = {"submitted_text": self.response["submitted_text"], "reference_date": "2026-10-18",
                     "expected": {k: deepcopy(self.response["argument"][k]) for k in ("statements", "links", "disjunction")},
                     "grounding_references": {"C1": {"status": "grounded", "series": ["UNRATE"],
                        "periods": ["2024-05", "2024-06"], "transform": "level", "kind": "compare", "operator": "higher"}}}
        self.catalog = {s["id"]: s for s in read(ROOT / "configs/fred_catalog.json")["series"]}

    def test_references_never_enter_request(self):
        cases, hashes = load_cases()
        self.assertEqual(len(cases), 12)
        self.assertEqual(len({c["id"] for c in cases}), 12)
        self.assertTrue(hashes)
        for case in cases:
            self.assertEqual(set(request_payload(case)), {"text", "input_type", "reference_date", "time_zone"})
            self.assertEqual(request_payload(case)["text"], case["submitted_text"])

    def test_recorded_arithmetic_passes(self):
        result = score(self.case, self.response, self.catalog)
        self.assertTrue(result["all_scored_checks_passed"])
        self.assertEqual(len(result["arithmetic"]), 1)

    def test_wrong_calculation_is_verification_failure(self):
        self.response["claim_results"][0]["calculation"]["result"] = "99"
        result = score(self.case, self.response, self.catalog)
        self.assertEqual(result["stage_failures"]["verification"], ["C1"])
        self.assertFalse(result["all_scored_checks_passed"])

    def test_wrong_period_is_interpretation_failure(self):
        self.response["claim_results"][0]["claim"]["verification_check"]["periods"] = ["2023-05", "2023-06"]
        self.assertEqual(score(self.case, self.response, self.catalog)["stage_failures"]["interpretation"], ["C1"])

    def test_extra_statement_not_ignored(self):
        self.response["argument"]["statements"].append(deepcopy(self.response["argument"]["statements"][0]))
        self.assertFalse(score(self.case, self.response, self.catalog)["graph_exact"])

    def test_ere_cannot_complete_after_failed_gate(self):
        self.response["relationships"] = [{"link_id": "L1", "required_statement_ids": ["C1"], "gate": "failed", "ere_status": "completed", "assessment_status": "not_assessed"}]
        self.assertIn("ere_completed_without_passed_gate", score(self.case, self.response, self.catalog)["stage_failures"]["routing"])

    def test_missing_execution_is_not_a_pass(self):
        self.response["executions"] = []
        self.assertIn("execution_statement_coverage", score(self.case, self.response, self.catalog)["stage_failures"]["routing"])

    def test_verified_without_result_is_failure(self):
        self.response["claim_results"] = []
        self.assertIn("verified_without_result:C1", score(self.case, self.response, self.catalog)["stage_failures"]["verification"])

    def test_errors_stay_in_denominator(self):
        counts = summarize([{"error": "HTTP_503"}, {"scores": score(self.case, self.response, self.catalog)}])
        self.assertEqual(counts["attempted"], 2)
        self.assertEqual(counts["request_or_scoring_errors"], 1)
        self.assertEqual(counts["graph_exact"], 1)

    def test_subset_requires_fields_but_allows_runtime_provenance(self):
        self.assertTrue(subset({"text": "x"}, {"text": "x", "provenance": "extra"}))
        self.assertFalse(subset({"text": "x"}, {}))


if __name__ == "__main__":
    unittest.main()
