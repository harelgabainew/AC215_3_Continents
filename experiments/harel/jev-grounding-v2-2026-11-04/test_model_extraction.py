"""Offline component checks; fabricated answers test code, not model quality."""

import copy
import json
import unittest

import model_extraction as extraction


REFERENCE = "2024-03-15"
ZONE = "UTC"


def selected_span(text, fragment):
    start = text.index(fragment)
    end = start + len(fragment)
    tokens = extraction.source_tokens(text)
    left = next(i for i, token in enumerate(tokens) if token["start"] == start)
    right = next(i for i, token in enumerate(tokens) if token["end"] == end)
    return f"t{left}", f"t{right}"


def fake_answers(text, selections=None, reference=REFERENCE):
    selections = selections or {}
    questions = extraction.build_extraction_questions(text, reference, ZONE)
    answers = {}
    for key, q in questions.items():
        selected = selections.get(key.removeprefix("extract_"), "none" if "none" in q["criteria"] else next(iter(q["criteria"])))
        assert selected in q["criteria"], (key, selected)
        answers[key] = {"type": "choice", "choice": selected, "confidence": 1.0,
                        "probabilities": {option: float(option == selected) for option in q["criteria"]}}
    return answers


def period_selection(text, fragment, index=0, **components):
    start, end = selected_span(text, fragment)
    return {f"p{index}_{key}": value for key, value in {"start": start, "end": end, **components}.items()}


def decode(text, selections=None, reference=REFERENCE):
    return extraction.decode_extraction(fake_answers(text, selections, reference), text, reference, ZONE)


def quantity_choice(text, fragment):
    return next(key for key, option in extraction.quantity_candidates(text).items() if option["text"] == fragment)


class ModelExtractionTests(unittest.TestCase):
    def test_question_count_year_window_and_explicit_none(self):
        qs = extraction.build_extraction_questions("UNRATE rose in May 2024.", REFERENCE, ZONE)
        self.assertEqual(len(qs), 24)
        self.assertEqual(len(qs["extract_p0_year"]["criteria"]), 253)
        self.assertIn("out_of_range", qs["extract_p0_year"]["criteria"])
        self.assertIn("none", qs["extract_quantity"]["criteria"])
        self.assertTrue(all(q["type"] == "choice" for q in qs.values()))

    def test_span_overflow_is_explicit_not_truncated(self):
        self.assertEqual(len(extraction.source_tokens(" ".join(["x"] * 254))), 254)
        with self.assertRaisesRegex(ValueError, "254"):
            extraction.build_extraction_questions(" ".join(["x"] * 255), REFERENCE, ZONE)

    def test_number_words_and_exact_decimal_precision(self):
        cases = {
            "two hundred thousand": ("200", "1000"),
            "one million two hundred thousand": ("1200000", "1"),
            "two point zero": ("2.0", "1"),
            "zero point zero five": ("0.05", "1"),
            "one and a half million": ("1.5", "1000000"),
            "half a million": ("0.5", "1000000"),
            "a quarter of a million": ("0.25", "1000000"),
            "a million": ("1", "1000000"),
            "$1,234.50": ("1234.50", "1"),
            "2.0%": ("2.0", "1"),
            "2.0 million": ("2.0", "1000000"),
            "twenty-five": ("25", "1"),
            "negative two": ("-2", "1"),
            "-0.25": ("-0.25", "1"),
            "zero": ("0", "1"),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                result = extraction.normalize_quantity(raw)
                self.assertEqual((result["quantity"], result["scale"]), expected)

    def test_unknown_number_syntax_fails_without_guessing(self):
        for value in ("12,34", "one two", "about twenty", "1e3", "two thirds", "one million million", "and", "five and"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                extraction.normalize_quantity(value)

    def test_scale_multiplication_does_not_round_long_literals(self):
        raw = "123456789012345678901234567890.00"
        result = extraction.normalize_quantity(raw + " thousand")
        self.assertEqual(result["quantity"], raw)
        self.assertEqual(result["scaled_quantity"], "123456789012345678901234567890000.00")

    def test_month_does_not_need_a_day(self):
        text = "UNRATE increased in May 2024"
        selections = period_selection(text, "May 2024", kind="month", year="2024", month="5")
        result = decode(text, selections)
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(result["periods"][0]["period"], "2024-05")
        self.assertNotIn("extract_p0_day", result["used_components"])
        self.assertEqual(result["periods"][1]["status"], "absent")

    def test_source_order_is_not_chronological_order(self):
        text = "June 2024 was lower than May 2024"
        selections = period_selection(text, "June 2024", kind="month", year="2024", month="6")
        selections.update(period_selection(text, "May 2024", 1, kind="month", year="2024", month="5"))
        result = decode(text, selections)
        self.assertEqual(result["status"], "decoded")
        self.assertEqual([p["period"] for p in result["periods"]], ["2024-06", "2024-05"])

    def test_provenance_order_warning_does_not_override_typed_operands(self):
        text = "June 2024 was lower than May 2024"
        selections = period_selection(text, "May 2024", kind="month", year="2024", month="5")
        selections.update(period_selection(text, "June 2024", 1, kind="month", year="2024", month="6"))
        result = decode(text, selections)
        self.assertEqual(result["status"], "decoded")
        self.assertIn("mention order", " ".join(result["provenance_issues"]))

    def test_missing_year_does_not_use_reference_year(self):
        text = "UNRATE increased in May"
        selections = period_selection(text, "May", kind="month", year="none", month="5")
        result = decode(text, selections)
        self.assertEqual(result["status"], "unresolved")
        self.assertIsNone(result["periods"][0]["period"])

    def test_explicitly_shared_year_can_apply_to_both_mentions(self):
        text = "UNRATE increased between May and June 2024"
        selections = period_selection(text, "May", kind="month", year="2024", month="5")
        selections.update(period_selection(text, "June 2024", 1, kind="month", year="2024", month="6"))
        result = decode(text, selections)
        self.assertEqual([p["period"] for p in result["periods"]], ["2024-05", "2024-06"])
        self.assertEqual(result["periods"][0]["source_span"]["text"], "May")

    def test_calendar_validation_rejects_impossible_day(self):
        for year, status in (("2024", "decoded"), ("2023", "unresolved")):
            text = f"DGS10 rose on February 29 {year}"
            selections = period_selection(text, f"February 29 {year}", kind="day", year=year, month="2", day="29")
            with self.subTest(year=year):
                self.assertEqual(decode(text, selections)["status"], status)

    def test_quarter_and_fiscal_year_keep_distinct_semantics(self):
        text = "GDP in the first quarter of 2024 exceeded fiscal year 2023"
        selections = period_selection(text, "the first quarter of 2024", kind="quarter", year="2024", quarter="1")
        selections.update(period_selection(text, "fiscal year 2023", 1, kind="fiscal_year", year="2023"))
        result = decode(text, selections)
        self.assertEqual(result["periods"][0]["period"], "2024Q1")
        self.assertEqual(result["periods"][1]["period"], "2023")
        self.assertEqual(result["periods"][1]["kind"], "fiscal_year")
        self.assertIsNone(result["periods"][1]["start"])

    def test_year_end_does_not_choose_a_series_calendar(self):
        text = "Debt at the end of 2024 exceeded a threshold"
        selections = period_selection(text, "the end of 2024", kind="year_end", year="2024")
        result = decode(text, selections)
        self.assertEqual(result["periods"][0]["kind"], "year_end")
        self.assertEqual(result["periods"][0]["period"], "2024")
        self.assertIsNone(result["periods"][0]["start"])

    def test_relative_calendar_boundaries(self):
        cases = [
            ("last month", "last_month", "2024-01-15", "2023-12"),
            ("yesterday", "yesterday", "2024-03-01", "2024-02-29"),
            ("last quarter", "last_quarter", "2024-01-15", "2023Q4"),
            ("last year", "last_year", "2024-03-15", "2023"),
        ]
        for phrase, mode, reference, expected in cases:
            text = "The measure changed " + phrase
            selections = period_selection(text, phrase, kind="relative", relative=mode)
            with self.subTest(phrase=phrase):
                result = decode(text, selections, reference)
                self.assertEqual(result["periods"][0]["period"], expected)
                self.assertNotIn("extract_p0_year", result["used_components"])

    def test_relative_week_is_a_range_not_a_guessed_observation(self):
        text = "The measure changed last week"
        selections = period_selection(text, "last week", kind="relative", relative="last_week")
        result = decode(text, selections, "2024-01-15")
        row = result["periods"][0]
        self.assertEqual((row["kind"], row["period"], row["start"], row["end"]),
                         ("week", None, "2024-01-08", "2024-01-14"))

    def test_counted_relative_dates(self):
        text = "The measure changed 366 days ago"
        selections = period_selection(text, "366 days ago", kind="relative", relative="days_ago",
                                      offset_hundreds="3", offset_remainder="66")
        self.assertEqual(decode(text, selections, "2024-03-01")["periods"][0]["period"], "2023-03-01")
        selections["p0_offset_remainder"] = "99"
        self.assertEqual(decode(text, selections)["status"], "unresolved")

    def test_equality_without_numeric_literal_keeps_amount_null(self):
        text = "UNRATE did not change"
        result = decode(text)
        self.assertIsNone(result["quantity"])
        self.assertNotIn("extract_unit_concept", result["used_components"])

    def test_model_selected_written_quantity_and_unit(self):
        text = "Employment rose by two hundred thousand jobs"
        us, ue = selected_span(text, "jobs")
        result = decode(text, {"quantity": quantity_choice(text, "two hundred thousand"), "unit_start": us,
                               "unit_end": ue, "unit_concept": "count"})
        self.assertEqual(result["status"], "decoded")
        self.assertEqual((result["quantity"], result["scale"], result["scaled_quantity"]), ("200", "1000", "200000"))
        self.assertEqual(result["quantity_span"]["text"], "two hundred thousand")

    def test_percent_unit_does_not_depend_on_native_series_unit(self):
        text = "PAYEMS rose by 2.0%"
        qs, qe = selected_span(text, "2.0%")
        result = decode(text, {"quantity": quantity_choice(text, "2.0%"), "unit_start": qs,
                               "unit_end": qe, "unit_concept": "relative_percent"})
        self.assertEqual(result["quantity"], "2.0")
        self.assertEqual(result["unit"], "relative_percent")
        self.assertEqual(result["unit_span"]["text"], "2.0%")

    def test_partial_unit_span_is_provenance_only(self):
        text = "PAYEMS rose by 2 percent"
        start, _ = selected_span(text, "percent")
        result = decode(text, {"quantity": quantity_choice(text, "2"), "unit_start": start,
                               "unit_concept": "relative_percent"})
        self.assertEqual(result["status"], "decoded")
        self.assertIsNone(result["unit_span"])
        self.assertTrue(result["provenance_issues"])
        self.assertNotIn("extract_unit_start", result["used_components"])

    def test_response_validation_and_other_question_isolation(self):
        text = "The measure was unchanged"
        good = fake_answers(text)
        good["semantic_question"] = {"type": "noul", "noul": 0.99}
        self.assertEqual(extraction.decode_extraction(good, text, REFERENCE, ZONE)["status"], "decoded")
        for bad_value in (float("nan"), float("inf"), True, 1.1, -0.1):
            bad = copy.deepcopy(good)
            bad["extract_p0_kind"]["probabilities"]["none"] = bad_value
            with self.subTest(value=bad_value):
                self.assertEqual(extraction.decode_extraction(bad, text, REFERENCE, ZONE)["status"], "invalid_response")

    def test_malformed_choice_value_does_not_raise(self):
        text = "The measure was unchanged"
        answers = fake_answers(text)
        answers["extract_p0_kind"]["choice"] = []
        self.assertEqual(extraction.decode_extraction(answers, text, REFERENCE, ZONE)["status"], "invalid_response")

    def test_second_period_without_first_is_unresolved(self):
        text = "The measure changed in May 2024"
        selections = period_selection(text, "May 2024", 1, kind="month", year="2024", month="5")
        self.assertEqual(decode(text, selections)["status"], "unresolved")

    def test_one_active_period_ignores_nonexistent_second_operand_components(self):
        text = "GDP was above 32.00 trillion dollars in the second quarter of 2023"
        selections = {"p0_kind": "quarter", "p0_year": "2023", "p0_quarter": "2",
                      "p1_kind": "quarter", "p1_year": "none", "p1_quarter": "2",
                      "quantity": quantity_choice(text, "32.00 trillion"), "unit_concept": "currency"}
        answers = fake_answers(text, selections)
        result = extraction.decode_extraction(answers, text, REFERENCE, ZONE, active_periods=1)
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(len(result["periods"]), 1)
        self.assertEqual(result["periods"][0]["period"], "2023Q2")
        self.assertFalse(any(key.startswith("extract_p1_") for key in result["used_components"]))
        self.assertIn("extract_p1_year", result["raw_components"])
        self.assertEqual(result["raw_components"]["extract_p1_year"]["choice"], "none")
        self.assertFalse(any(message.startswith("p1:") for message in result["provenance_issues"]))
        self.assertEqual(extraction.decode_extraction(answers, text, REFERENCE, ZONE)["status"], "unresolved")

    def test_inactive_period_answers_still_require_valid_api_structure(self):
        text = "GDP in 2023"
        answers = fake_answers(text, {"p0_kind": "year", "p0_year": "2023"})
        answers["extract_p1_year"]["probabilities"]["none"] = float("nan")
        result = extraction.decode_extraction(answers, text, REFERENCE, ZONE, active_periods=1)
        self.assertEqual(result["status"], "invalid_response")

    def test_zero_active_periods_retains_raw_answers_without_temporal_gates(self):
        text = "The measure is exactly 2"
        answers = fake_answers(text, {"p0_kind": "day", "p1_kind": "quarter", "quantity": quantity_choice(text, "2")})
        result = extraction.decode_extraction(answers, text, REFERENCE, ZONE, active_periods=0)
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(result["periods"], [])
        self.assertFalse(any(key.startswith(("extract_p0_", "extract_p1_")) for key in result["used_components"]))
        self.assertIn("extract_p0_day", result["raw_components"])

    def test_active_period_count_is_explicit_and_bounded(self):
        text = "The measure was unchanged"
        answers = fake_answers(text)
        for count in (True, False, -1, 3, "1", None):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "active_periods"):
                extraction.decode_extraction(answers, text, REFERENCE, ZONE, active_periods=count)

    def test_unit_provenance_does_not_override_typed_unit_concept(self):
        text = "PAYEMS rose by 2 percent"
        us, ue = selected_span(text, "percent")
        result = decode(text, {"quantity": quantity_choice(text, "2"), "unit_start": us,
                               "unit_end": ue, "unit_concept": "none"})
        self.assertEqual(result["status"], "decoded")
        self.assertTrue(result["provenance_issues"])

    def test_quantity_candidates_keep_distractors_and_complete_literals(self):
        text = "In May 2024, employment rose by two hundred thousand jobs and 2.0 percent"
        spans = {option["text"]: option for option in extraction.quantity_candidates(text).values()}
        self.assertIn("2024,", spans)
        self.assertIn("two hundred thousand", spans)
        self.assertNotIn("two hundred thousand jobs", spans)
        self.assertEqual(spans["two hundred thousand"]["scaled_quantity"], "200000")
        self.assertEqual(spans["2.0"]["quantity"], "2.0")
        for option in spans.values():
            self.assertEqual(option["text"], text[option["start"]:option["end"]])

    def test_numeric_candidate_overflow_is_explicit(self):
        text = " ".join(["one hundred"] * 100)
        with self.assertRaisesRegex(ValueError, "254 candidates"):
            extraction.quantity_candidates(text)

    def test_no_date_boundaries_are_required_for_typed_calendar_components(self):
        text = "UNRATE increased in May 2024"
        result = decode(text, {"p0_kind": "month", "p0_year": "2024", "p0_month": "5"})
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(result["periods"][0]["period"], "2024-05")
        self.assertIsNone(result["periods"][0]["source_span"])
        self.assertTrue(result["provenance_issues"])
        self.assertNotIn("extract_p0_start", result["used_components"])
        self.assertNotIn("extract_p0_end", result["used_components"])

    def test_low_confidence_date_provenance_is_excluded_from_gating(self):
        text = "UNRATE increased in May 2024"
        selection = period_selection(text, "May 2024", kind="month", year="2024", month="5")
        answers = fake_answers(text, selection)
        answer = answers["extract_p0_start"]
        answer["probabilities"][answer["choice"]] = 0.51
        answer["probabilities"]["none"] = 0.49
        result = extraction.decode_extraction(answers, text, REFERENCE, ZONE)
        self.assertEqual(result["status"], "decoded")
        self.assertNotIn("extract_p0_start", result["used_components"])
        self.assertEqual(result["component_probabilities"]["extract_p0_start"], 0.51)

    def test_clear_unit_concept_does_not_require_source_boundaries(self):
        text = "Employment rose by two hundred thousand jobs"
        result = decode(text, {"quantity": quantity_choice(text, "two hundred thousand"), "unit_concept": "count"})
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(result["unit"], "count")
        self.assertIsNone(result["unit_span"])
        self.assertIn("extract_unit_concept", result["used_components"])

    def test_unclear_unit_concept_remains_unresolved(self):
        text = "The measure rose by 2"
        result = decode(text, {"quantity": quantity_choice(text, "2"), "unit_concept": "unclear"})
        self.assertEqual(result["status"], "unresolved")

    def test_probabilities_are_evidence_not_a_hidden_threshold(self):
        text = "The measure was unchanged"
        answers = fake_answers(text)
        answer = answers["extract_p0_kind"]
        answer["probabilities"]["none"] = 0.6
        answer["probabilities"]["day"] = 0.4
        result = extraction.decode_extraction(answers, text, REFERENCE, ZONE)
        self.assertEqual(result["status"], "decoded")
        self.assertEqual(result["component_probabilities"]["extract_p0_kind"], 0.6)


if __name__ == "__main__":
    unittest.main()
