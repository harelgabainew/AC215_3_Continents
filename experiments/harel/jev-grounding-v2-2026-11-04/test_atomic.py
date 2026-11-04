"""Offline unit-policy checks with fabricated answers, not model evaluations."""

import copy
import unittest

import atomic


CONTEXT = [
    {"series_id": "UNRATE", "title": "Unemployment Rate", "units": "Percent",
     "frequency": "Monthly", "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
    {"series_id": "PAYEMS", "title": "All Employees, Total Nonfarm", "units": "Thousands of Persons",
     "frequency": "Monthly", "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
    {"series_id": "CPIAUCSL", "title": "Consumer Price Index for All Urban Consumers", "units": "Index 1982-1984=100",
     "frequency": "Monthly", "seasonal_adjustment": "Seasonally Adjusted", "provider": "FRED"},
]


def setup_claim(series="PAYEMS", unit="percent", semantics="relative_percent", amount="2"):
    text = f"{series} increased by {amount} {unit} from May 2024 to June 2024."
    request = atomic.build_request(text, CONTEXT)
    selected = {"scope": "simple", "series": series, "period_scope": "two_months",
                "period_a": "date_0", "period_b": "date_1", "operator": "higher",
                "amount": "amount_0", "amount_unit": "unit_0", "amount_semantics": semantics}
    return request, fabricate(request, selected)


def fabricate(request, selected):
    return {"answers": {
        key: {"type": "choice", "choice": selected[key], "confidence": 1.0,
              "probabilities": {option: float(option == selected[key]) for option in question["criteria"]}}
        for key, question in request["questions"].items()
    }}


class AtomicUnitPolicyTests(unittest.TestCase):
    def test_unit_compatibility_is_local_and_has_no_provider_question(self):
        request, _ = setup_claim()
        self.assertEqual(atomic.VERSION, "atomic-v3")
        self.assertEqual(len(request["questions"]), 9)
        self.assertNotIn("unit_applicability", request["questions"])

    def test_percent_change_supported_for_each_fixed_measure(self):
        for sid in ("UNRATE", "PAYEMS", "CPIAUCSL"):
            with self.subTest(series=sid):
                request, payload = setup_claim(series=sid)
                result = atomic.interpret_response(payload, request)
                self.assertEqual(result["status"], "grounded")
                self.assertEqual(result["prediction"]["claimed_quantity_unit"], "percent")
                self.assertNotIn("unit_applicability", result["decisions"])
                guard = result["local_guards"][0]
                self.assertEqual((guard["source"], guard["status"]), ("deterministic_local_policy", "passed"))
                self.assertEqual(guard["series_id"], sid)

    def test_cpi_percentage_points_is_explicit_guard_abstention(self):
        request, payload = setup_claim(series="CPIAUCSL", unit="percentage points", semantics="absolute")
        result = atomic.interpret_response(payload, request)
        self.assertEqual(result["status"], "abstained")
        self.assertIsNone(result["prediction"])
        self.assertIn("Local unit compatibility guard", result["reason"])
        self.assertEqual(result["local_guards"][0]["status"], "rejected")

    def test_absolute_unit_matrix_is_preserved(self):
        cases = [("UNRATE", "percentage points", True), ("PAYEMS", "thousand jobs", True),
                 ("CPIAUCSL", "index points", True), ("PAYEMS", "percentage points", False),
                 ("UNRATE", "jobs", False), ("CPIAUCSL", "persons", False)]
        for sid, unit, allowed in cases:
            with self.subTest(series=sid, unit=unit):
                request, payload = setup_claim(series=sid, unit=unit, semantics="absolute")
                result = atomic.interpret_response(payload, request)
                self.assertEqual(result["status"], "grounded" if allowed else "abstained")
                self.assertEqual(result["local_guards"][0]["status"], "passed" if allowed else "rejected")

    def test_meaning_still_requires_model_confidence(self):
        request, payload = setup_claim()
        a = payload["answers"]["amount_semantics"]
        a["probabilities"]["relative_percent"] = 0.51
        a["probabilities"]["absolute"] = 0.49
        result = atomic.interpret_response(payload, request)
        self.assertEqual(result["status"], "abstained")
        self.assertIn("amount_semantics", result["reason"])
        self.assertEqual(result["local_guards"], [])

    def test_no_amount_does_not_need_amount_unit_semantics(self):
        request = atomic.build_request("UNRATE did not change from May 2024 to June 2024.", CONTEXT)
        payload = fabricate(request, {"scope": "simple", "series": "UNRATE", "period_scope": "two_months",
                "period_a": "date_0", "period_b": "date_1", "operator": "unchanged",
                "amount": "none", "amount_unit": "none", "amount_semantics": "none"})
        result = atomic.interpret_response(payload, request)
        self.assertEqual(result["status"], "grounded")
        self.assertEqual(result["local_guards"], [])
        self.assertIsNone(result["prediction"]["claimed_quantity"])

    def test_provider_failure_payload_is_not_a_correct_abstention(self):
        request, _ = setup_claim(series="CPIAUCSL", unit="percentage points", semantics="absolute")
        for payload in (None, {}, {"error": "provider_error"}, {"answers": None}):
            with self.subTest(payload=payload):
                result = atomic.interpret_response(payload, request)
                self.assertEqual(result["status"], "invalid_response")
                self.assertEqual(result["local_guards"], [])

    def test_malformed_answers_do_not_become_policy_abstentions(self):
        request, valid = setup_claim(series="CPIAUCSL", unit="percentage points", semantics="absolute")
        for bad in (None, {"type": "choice", "choice": []},
                    {"type": "choice", "choice": "CPIAUCSL", "probabilities": None}):
            payload = copy.deepcopy(valid)
            payload["answers"]["series"] = bad
            with self.subTest(bad=bad):
                result = atomic.interpret_response(payload, request)
                self.assertEqual(result["status"], "invalid_response")
                self.assertEqual(result["local_guards"], [])

    def test_incoherent_unit_semantics_remains_code_rejection(self):
        request, payload = setup_claim(semantics="absolute")
        result = atomic.interpret_response(payload, request)
        self.assertEqual(result["status"], "code_rejected")
        self.assertIsNone(result["prediction"])

    def test_invalid_magnitude_remains_code_rejection(self):
        for amount in ("0", "-2"):
            with self.subTest(amount=amount):
                request, payload = setup_claim(amount=amount)
                result = atomic.interpret_response(payload, request)
                self.assertEqual(result["status"], "code_rejected")
                self.assertEqual(result["local_guards"], [])


if __name__ == "__main__":
    unittest.main()
