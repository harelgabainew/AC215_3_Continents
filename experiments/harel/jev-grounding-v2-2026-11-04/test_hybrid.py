"""Outcome-independent H4 selection and attribution, without a provider call."""
from copy import deepcopy
import inspect
import unittest

from hybrid import CATALOG, digest, replay, select_prediction
from score_results import score_one
from dataset import ABSTENTION


def native(text="The U.S. unemployment rate was about 2.0% in January 2020.", sid="UNRATE"):
    meta = CATALOG["series"][sid]
    return {"claim_text": text, "parser_version": "test-grounder", "series_id": sid,
            "metric": meta["title"], "unit": meta["units"], "geography": meta["geography"],
            "aggregation": meta["aggregation"], "unresolved_fields": [],
            "verification_check": {"kind": "value", "left": {"series": [sid]},
                                   "periods": ["2020-01"], "operator": "about", "quantity": "2.0",
                                   "measure": "percent", "scale": "1.00"}}


def context(*ids):
    return [{"series_id": sid} for sid in ids]


class HybridSelectionTests(unittest.TestCase):
    def test_native_baseline_precision_and_all_fields_are_preserved(self):
        original = native()
        original["claim_id"] = "original-native-id"
        frozen = deepcopy(original)
        model = {"status": "grounded", "prediction": {"wrong": "output"}}
        result = select_prediction(original["claim_text"], "grounded", original, model, context("UNRATE"))
        self.assertEqual(result["source"], "baseline")
        self.assertEqual(result["prediction"], frozen)
        self.assertEqual(original, frozen)
        self.assertEqual(result["prediction"]["verification_check"]["quantity"], "2.0")
        result["prediction"]["verification_check"]["quantity"] = "9"
        self.assertEqual(original, frozen)

    def test_valid_baseline_does_not_require_an_unused_provider_success(self):
        raw = native()
        result = select_prediction(raw["claim_text"], "grounded", raw, {"status": "error", "reason": "provider unavailable"}, context("UNRATE"))
        self.assertEqual(result["status"], "grounded")
        self.assertEqual(result["source"], "baseline")

    def test_fallback_provider_error_never_receives_abstention_credit(self):
        text = "An unsupported assertion."
        result = select_prediction(text, "abstained", None, {"status": "error", "reason": "provider unavailable"}, [])
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["source"], "jev_fallback")
        case = {"text": text, "expected": ABSTENTION, "allowed_references": [ABSTENTION]}
        self.assertFalse(score_one(case, result)["exact"])

    def test_schema_failure_is_an_error_not_guard_abstention(self):
        result = select_prediction("bad", "grounded", {}, {"status": "abstained", "prediction": None}, [])
        self.assertEqual(result["status"], "invalid_response")
        self.assertEqual(result["source"], "baseline")

    def test_unit_guard_has_deterministic_attribution(self):
        text = "CPIAUCSL rose by 2 percentage points between May 2023 and June 2023."
        raw = native(text, "CPIAUCSL")
        raw["verification_check"] = {"kind": "change", "left": {"series": ["CPIAUCSL"]}, "periods": ["2023-05", "2023-06"], "operator": "about", "quantity": "2", "measure": "pp"}
        result = select_prediction(text, "grounded", raw, {"status": "error"}, context("CPIAUCSL"))
        self.assertEqual(result["status"], "abstained")
        self.assertEqual(result["source"], "deterministic_guard")
        self.assertEqual(result["guarded_source"], "baseline")

    def test_explicit_identifier_substitution_abstains(self):
        text = "UNRATE, the California unemployment rate, was above 2 in January 2020."
        raw = native(text, "CAUR")
        result = select_prediction(text, "grounded", raw, {"status": "grounded", "prediction": native(text)}, context("UNRATE", "CAUR"))
        self.assertEqual(result["status"], "abstained")
        self.assertEqual(result["source"], "deterministic_guard")
        self.assertIsNone(result["prediction"])

    def test_single_explicit_identifier_cannot_expand_to_alternatives(self):
        text = "UNRATE was about 2.0% in January 2020."
        raw = native(text)
        raw["verification_check"]["left"]["series"] = ["UNRATE", "CAUR"]
        result = select_prediction(text, "grounded", raw, {"status": "abstained"}, context("UNRATE", "CAUR"))
        self.assertEqual(result["source"], "deterministic_guard")

    def test_valid_model_only_used_after_baseline_abstention(self):
        raw = native()
        result = select_prediction(raw["claim_text"], "abstained", None, {"status": "grounded", "prediction": raw}, context("UNRATE"))
        self.assertEqual(result["source"], "jev_fallback")
        self.assertEqual(result["prediction"], raw)
        error = select_prediction(raw["claim_text"], "error", None, {"status": "grounded", "prediction": raw}, context("UNRATE"))
        self.assertEqual(error["status"], "error")
        self.assertEqual(error["source"], "baseline")

    def test_selector_has_no_case_id_or_reference_input(self):
        self.assertEqual(list(inspect.signature(select_prediction).parameters),
                         ["text", "baseline_status", "baseline_raw_claim", "jev_result", "candidate_context"])
        raw = native()
        contexts = {"arbitrary-id": context("UNRATE")}
        cases = [{"id": "arbitrary-id", "text": raw["claim_text"], "expected": {"poison": True}, "exact": False,
                  "result": {"id": "arbitrary-id", "status": "abstained", "prediction": None}}]
        model = {"protocol": {"candidate_context_sha256": digest(contexts)}, "cases": cases}
        baseline = {"results": [{"id": "arbitrary-id", "text": raw["claim_text"], "status": "grounded", "raw_claim": raw,
                                 "exact": False, "expected": {"poison": True}, "candidate_context_sha256": digest(contexts["arbitrary-id"])}]}
        first = replay(model, baseline, contexts)[0]["result"]
        model["cases"][0]["expected"] = {"different": True}
        baseline["results"][0]["exact"] = True
        second = replay(model, baseline, contexts)[0]["result"]
        for result in (first, second):
            result.pop("latency_ms")
        self.assertEqual(first, second)
        self.assertEqual(first["prediction"], raw)

    def test_context_hash_mismatch_prevents_replay(self):
        raw = native()
        contexts = {"one": context("UNRATE")}
        model = {"protocol": {"candidate_context_sha256": digest(contexts)}, "cases": [{"id": "one", "text": raw["claim_text"], "result": {"id": "one", "status": "abstained", "prediction": None}}]}
        baseline = {"results": [{"id": "one", "text": raw["claim_text"], "status": "grounded", "raw_claim": raw, "candidate_context_sha256": "different"}]}
        with self.assertRaisesRegex(ValueError, "different candidate contexts"):
            replay(model, baseline, contexts)


if __name__ == "__main__":
    unittest.main()
