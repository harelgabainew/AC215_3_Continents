"""Scoring safety: execution failures must not masquerade as correct abstention."""
from copy import deepcopy
import unittest

from score_results import CATALOG, digest, score_one, score_run
from dataset import ABSTENTION, canonicalize_claim


def claim(sid="UNRATE"):
    meta = CATALOG["series"][sid]
    return {"claim_text": "One test assertion.", "parser_version": "experiment-test",
            "series_id": sid, "metric": meta["title"], "unit": meta["units"], "geography": meta["geography"],
            "aggregation": meta["aggregation"], "period_a": "2023-05-01", "period_b": "2023-06-01", "operator": "higher"}


def case(negative=False):
    expected = dict(ABSTENTION) if negative else canonicalize_claim(claim(), CATALOG["series"])
    return {"id": "one", "text": "One test assertion.", "group": "test", "split": "test",
            "expected": expected, "allowed_references": [expected]}


class ScoringBoundaryTests(unittest.TestCase):
    def test_provider_errors_never_get_abstention_credit(self):
        for status in ("error", "invalid_response", "not_attempted", "code_rejected"):
            with self.subTest(status=status):
                scored = score_one(case(True), {"status": status, "prediction": None})
                self.assertFalse(scored["exact"])
        self.assertTrue(score_one(case(True), {"status": "abstained", "prediction": None})["exact"])

    def test_malformed_grounded_output_is_not_safe_abstention(self):
        result = score_one(case(True), {"status": "grounded", "prediction": {}})
        self.assertFalse(result["exact"])
        self.assertEqual(result["status"], "invalid_proposal")
        self.assertTrue(result["unsafe_proposal"])
        self.assertFalse(result["unsafe_acceptance"])

    def test_valid_proposal_compares_full_semantics(self):
        raw = claim()
        self.assertTrue(score_one(case(), {"status": "grounded", "prediction": raw}, candidate_ids=["UNRATE"])["exact"])
        raw["operator"] = "lower"
        self.assertEqual(score_one(case(), {"status": "grounded", "prediction": raw})["failure"], "wrong_interpretation")

    def test_missing_candidate_rejected_without_repair(self):
        result = score_one(case(), {"status": "grounded", "prediction": claim()}, candidate_ids=["CAUR"])
        self.assertEqual(result["status"], "invalid_proposal")
        self.assertIn("shared retrieval context", result["reason"])

    def test_explicit_metadata_mismatch_is_rejected(self):
        raw = claim()
        raw["geography"] = "California"
        result = score_one(case(), {"status": "grounded", "prediction": raw})
        self.assertEqual(result["status"], "invalid_proposal")
        self.assertIn("SEMANTIC_MISMATCH", result["reason"])

    def test_pp_on_index_is_unsafe_proposal_but_verifier_rejection(self):
        raw = claim("CPIAUCSL")
        raw["verification_check"] = {"kind": "change", "left": {"series": ["CPIAUCSL"]}, "periods": ["2023-05", "2023-06"], "operator": "about", "quantity": "2", "measure": "pp"}
        result = score_one(case(True), {"status": "grounded", "prediction": raw})
        self.assertTrue(result["unsafe_proposal"])
        self.assertFalse(result["unsafe_acceptance"])
        self.assertTrue(result["would_verifier_reject"])
        self.assertFalse(result["exact"])

    def test_status_abstained_cannot_hide_a_prediction(self):
        result = score_one(case(True), {"status": "abstained", "prediction": claim()})
        self.assertEqual(result["status"], "invalid_response")
        self.assertFalse(result["exact"])

    def test_missing_status_is_an_error_not_null_gold(self):
        result = score_one(case(True), {"prediction": None})
        self.assertEqual(result["status"], "invalid_response")
        self.assertFalse(result["exact"])

    def test_candidate_context_parity_is_required(self):
        contexts = {"one": [{"series_id": "UNRATE"}]}
        report = {"protocol": {"candidate_context_sha256": digest(contexts)}, "cases": [{**case(), "result": {"id": "one", "status": "grounded", "prediction": claim()}}]}
        baseline = {"results": [{"id": "one", "text": case()["text"], "status": "grounded", "raw_claim": claim(), "candidate_context_sha256": digest(contexts["one"])}]}
        scored = score_run(report, [case()], baseline, contexts)
        self.assertEqual(scored["summary"]["exact"], 1)
        baseline["results"][0]["candidate_context_sha256"] = "different"
        with self.assertRaisesRegex(ValueError, "different candidate contexts"):
            score_run(report, [case()], baseline, contexts)

    def test_extra_or_missing_ids_are_not_silently_ignored(self):
        report = {"cases": [{**case(), "result": {"id": "one", "status": "grounded", "prediction": claim()}}]}
        with self.assertRaisesRegex(ValueError, "IDs or lengths"):
            score_run(report, [])
        broken = deepcopy(report)
        broken["cases"][0]["result"]["id"] = "another"
        with self.assertRaisesRegex(ValueError, "result ID"):
            score_run(broken, [case()])


if __name__ == "__main__":
    unittest.main()
