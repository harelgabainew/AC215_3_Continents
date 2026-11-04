"""Constructed typed responses exercise assembly guards, not model accuracy.

No provider calls or recorded blind outputs are used. Source periods, semantic
roles and quantity selections are supplied explicitly to isolate code behavior.
"""
import unittest

from model_extraction import quantity_candidates
import semantic


def month(index, year, value):
    return {f"extract_p{index}_kind": "month", f"extract_p{index}_year": str(year), f"extract_p{index}_month": str(value)}


def year(index, value):
    return {f"extract_p{index}_kind": "year", f"extract_p{index}_year": str(value)}


def day(index, year, month, value):
    return {f"extract_p{index}_kind": "day", f"extract_p{index}_year": str(year), f"extract_p{index}_month": str(month), f"extract_p{index}_day": str(value)}


def quantity(text, literal, unit):
    selected = next(key for key, value in quantity_candidates(text).items() if value["text"].rstrip(".,") == literal)
    return {"extract_quantity": selected, "extract_unit_concept": unit}


def typed_response(text, ids, choices, reference="2026-10-18"):
    request = semantic.build_request(text, [{"series_id": sid} for sid in ids], reference_date=reference)
    selections = {"scope": "single", "form": "compare", "period_count": "two", "metric0": ids[0],
                  "metric1": "none", "relation": "higher", "comparison_target": "p1", "aggregation": "observation",
                  "view0": "level", "view1": "level", **choices}
    answers = {}
    for key, question in request["questions"].items():
        options = question["criteria"]
        selected = selections.get(key, "none" if "none" in options else next(iter(options)))
        assert selected in options, (key, selected)
        answers[key] = {"type": "choice", "choice": selected, "confidence": 1.0,
                        "probabilities": {option: float(option == selected) for option in options}}
    return request, {"answers": answers}


def interpret(text, ids, choices, reference="2026-10-18"):
    request, response = typed_response(text, ids, choices, reference)
    return semantic.interpret_response(response, request)


class SemanticAssemblyTests(unittest.TestCase):
    def test_explicit_identifier_substitution_is_rejected(self):
        text = "The US unemployment rate (UNRATE) rose from May 2024 to June 2024."
        result = interpret(text, ["UNRATE", "CAUR"], {"metric0": "CAUR", **month(0, 2024, 5), **month(1, 2024, 6)})
        self.assertEqual(result["status"], "abstained")
        self.assertIn("explicit series ID", result["reason"])

    def test_explicit_identifier_cannot_become_alternative_metric(self):
        text = "UNRATE rose from May 2024 to June 2024."
        result = interpret(text, ["UNRATE", "CAUR"], {"metric0": "alternatives:UNRATE|CAUR", **month(0, 2024, 5), **month(1, 2024, 6)})
        self.assertEqual(result["status"], "abstained")
        self.assertIn("alternative", result["reason"])

    def test_later_mentioned_first_is_target_not_reversed_direction(self):
        text = "UNRATE was higher in June 2024 than in May 2024."
        result = interpret(text, ["UNRATE"], {"comparison_target": "p0", **month(0, 2024, 6), **month(1, 2024, 5)})
        self.assertEqual(result["status"], "grounded")
        check = result["prediction"]["verification_check"]
        self.assertEqual((check["periods"], check["operator"]), (["2024-05", "2024-06"], "higher"))

    def test_earlier_target_preserves_asserted_operand_roles(self):
        text = "UNRATE was higher in May 2024 than in June 2024."
        result = interpret(text, ["UNRATE"], {"comparison_target": "p0", **month(0, 2024, 5), **month(1, 2024, 6)})
        self.assertEqual(result["status"], "grounded")
        check = result["prediction"]["verification_check"]
        self.assertEqual((check["periods"], check["operator"]), (["2024-06", "2024-05"], "higher"))

    def test_cross_series_second_target_updates_left_and_display_metadata(self):
        text = "Compared with the two-year yield (DGS2), the ten-year yield (DGS10) was higher on May 1, 2024."
        result = interpret(text, ["DGS2", "DGS10"], {"form": "cross", "period_count": "one", "metric1": "DGS10", "comparison_target": "p1", **day(0, 2024, 5, 1)})
        self.assertEqual(result["status"], "grounded")
        raw = result["prediction"]
        self.assertEqual(raw["series_id"], "DGS10")
        self.assertEqual(raw["metric"], semantic.catalog()["DGS10"]["title"])
        self.assertEqual(raw["verification_check"]["left"]["series"], ["DGS10"])
        self.assertEqual(raw["verification_check"]["right"]["series"], ["DGS2"])
        self.assertEqual(raw["verification_check"]["operator"], "higher")

    def test_inactive_phantom_second_date_does_not_poison_one_period_value(self):
        text = "UNRATE was above 3.50 percent in June 2024."
        request, response = typed_response(text, ["UNRATE"], {"form": "value", "period_count": "one", "amount_comparator": "above", **month(0, 2024, 6), "extract_p1_kind": "quarter", "extract_p1_year": "none", "extract_p1_quarter": "2", **quantity(text, "3.50", "relative_percent")})
        answer = response["answers"]["extract_p1_year"]
        answer["probabilities"]["none"] = 0.5
        answer["probabilities"]["2024"] = 0.5
        answer["confidence"] = 0.5
        result = semantic.interpret_response(response, request)
        self.assertEqual(result["status"], "grounded")
        self.assertEqual(result["prediction"]["verification_check"]["periods"], ["2024-06"])
        self.assertFalse(any(key.startswith("extract_p1_") for key in result["extraction"]["used_components"]))
        self.assertIn("extract_p1_year", result["extraction"]["raw_components"])

    def test_quantity_decimal_precision_and_scale_survive_native_assembly(self):
        text = "GFDEBTN was about 32.00 trillion dollars in the second quarter of 2023."
        result = interpret(text, ["GFDEBTN"], {"form": "value", "period_count": "one", "amount_comparator": "about", "extract_p0_kind": "quarter", "extract_p0_year": "2023", "extract_p0_quarter": "2", **quantity(text, "32.00 trillion", "currency")})
        self.assertEqual(result["status"], "grounded")
        check = result["prediction"]["verification_check"]
        self.assertEqual((check["quantity"], check["scale"], check["measure"], check["operator"]), ("32.00", "1000000000000", "absolute", "about"))

    def test_relative_percent_change_keeps_count_series_and_precision(self):
        text = "PAYEMS rose by about 2.0 percent from May 2024 to June 2024."
        result = interpret(text, ["PAYEMS"], {"form": "change", "amount_comparator": "about", "change_direction": "increase", "change_baseline": "p0", **month(0, 2024, 5), **month(1, 2024, 6), **quantity(text, "2.0", "relative_percent")})
        self.assertEqual(result["status"], "grounded")
        check = result["prediction"]["verification_check"]
        self.assertEqual((check["quantity"], check["measure"], check["scale"]), ("2.0", "percent", "1"))

    def test_incompatible_index_percentage_points_abstain(self):
        text = "CPIAUCSL rose by about 2.0 percentage points from May 2024 to June 2024."
        result = interpret(text, ["CPIAUCSL"], {"form": "change", "amount_comparator": "about", "change_direction": "increase", "change_baseline": "p0", **month(0, 2024, 5), **month(1, 2024, 6), **quantity(text, "2.0", "percentage_points")})
        self.assertEqual(result["status"], "abstained")
        self.assertIn("percentage", result["reason"].lower())

    def test_comparison_cannot_drop_a_selected_numeric_amount(self):
        text = "UNRATE rose by 2.0 percentage points from May 2024 to June 2024."
        result = interpret(text, ["UNRATE"], {**month(0, 2024, 5), **month(1, 2024, 6), **quantity(text, "2.0", "percentage_points")})
        self.assertEqual(result["status"], "abstained")
        self.assertIn("discard", result["reason"])

    def test_future_native_observation_is_rejected_at_request_reference_date(self):
        text = "UNRATE rose from May 2024 to June 2029."
        result = interpret(text, ["UNRATE"], {**month(0, 2024, 5), **month(1, 2029, 6)})
        self.assertEqual(result["status"], "abstained")
        self.assertIn("future observation", result["reason"])

    def test_future_guard_uses_supplied_reference_not_wall_clock(self):
        text = "UNRATE rose from May 2024 to June 2024."
        selections = {**month(0, 2024, 5), **month(1, 2024, 6)}
        self.assertEqual(interpret(text, ["UNRATE"], selections, "2024-05-31")["status"], "abstained")
        self.assertEqual(interpret(text, ["UNRATE"], selections, "2024-07-01")["status"], "grounded")

    def test_unfinished_annual_mean_rejected_and_finished_mean_preserved(self):
        text = "The U.S. unemployment rate annual average increased from 2023 to 2024."
        selections = {"aggregation": "annual_mean", **year(0, 2023), **year(1, 2024)}
        before = interpret(text, ["UNRATE"], selections, "2024-06-01")
        self.assertEqual(before["status"], "abstained")
        self.assertIn("completed calendar years", before["reason"])
        after = interpret(text, ["UNRATE"], selections, "2025-01-01")
        self.assertEqual(after["status"], "grounded")
        self.assertEqual(after["prediction"]["aggregation"], "Calendar-year mean of 12 monthly observations")
        self.assertEqual((after["prediction"]["period_a"], after["prediction"]["period_b"]), ("2023-01-01", "2024-01-01"))

    def test_annual_mean_cannot_silently_drop_alternative_series(self):
        text = "The unemployment rate annual average increased from 2023 to 2024."
        result = interpret(text, ["UNRATE", "CAUR"], {"aggregation": "annual_mean", "metric0": "alternatives:UNRATE|CAUR", **year(0, 2023), **year(1, 2024)})
        self.assertEqual(result["status"], "abstained")

    def test_annual_mean_cannot_silently_drop_a_selected_yoy_view(self):
        text = "The unemployment rate annual average increased from 2023 to 2024."
        result = interpret(text, ["UNRATE"], {"aggregation": "annual_mean", "view0": "yoy", **year(0, 2023), **year(1, 2024)})
        self.assertEqual(result["status"], "abstained")


if __name__ == "__main__":
    unittest.main()
