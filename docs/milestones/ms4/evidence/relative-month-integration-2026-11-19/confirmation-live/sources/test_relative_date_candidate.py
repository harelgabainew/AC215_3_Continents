"""Candidate generation checks only; not a fixed end-to-end Jev result."""
import unittest

from relative_date_candidate import _LITERAL, candidates


class RelativeCandidateTests(unittest.TestCase):
    def test_ch018_missing_choice_is_added_without_rewriting_text(self):
        text = "UNRATE fell from May 2020 to last month"
        original = _LITERAL.candidates(text)
        self.assertEqual([row["period"] for row in original.values()], ["2020-05"])
        proposed = candidates(text, reference_date="2020-07-15")
        self.assertEqual([row["period"] for row in proposed.values()], ["2020-05", "2020-06"])
        self.assertEqual(proposed["d0"], original["d0"])
        row = proposed["d1"]
        self.assertEqual(row["text"], "last month")
        self.assertEqual(text[row["start"]:row["end"]], "last month")
        self.assertEqual(row["relative_anchor"], {"expression": "last_month", "reference_date": "2020-07-15", "time_zone": "UTC"})

    def test_january_rollover(self):
        row = candidates("last month", reference_date="2021-01-15")["d0"]
        self.assertEqual(row["period"], "2020-12")
        self.assertEqual(row["calendar_end"], "2020-12-31")

    def test_leap_month_calendar_end(self):
        row = candidates("last month", reference_date="2020-03-01")["d0"]
        self.assertEqual(row["period"], "2020-02")
        self.assertEqual(row["calendar_end"], "2020-02-29")
        self.assertEqual(candidates("last month", reference_date="2021-03-01")["d0"]["calendar_end"], "2021-02-28")

    def test_vague_unsupported_and_alternate_anchors_stay_unrepresented(self):
        for text in ("recently", "last quarter", "a month ago", "last month of 2020", "last month before May 2020", "second last month"):
            self.assertEqual(candidates(text, reference_date="2020-07-15"), _LITERAL.candidates(text))

    def test_explicit_dates_are_unchanged(self):
        text = "UNRATE fell from May 2020 to June 2020."
        self.assertEqual(candidates(text, reference_date="2020-07-15"), _LITERAL.candidates(text))

    def test_source_order_and_case_preserved(self):
        text = "Last Month was lower than May 2020."
        result = candidates(text, reference_date="2020-07-15")
        self.assertEqual([row["period"] for row in result.values()], ["2020-06", "2020-05"])
        self.assertEqual(result["d0"]["text"], "Last Month")

    def test_reference_date_is_required_and_valid(self):
        for value in (None, "", "2020-02-30", "July 2020", "20200715", True):
            with self.assertRaises(ValueError):
                candidates("last month", reference_date=value)
        with self.assertRaises(ValueError):
            candidates("last month", reference_date="2020-07-15", time_zone="Asia/Jerusalem")

    def test_multiple_mentions_retain_distinct_spans(self):
        text = "last month and last month"
        result = candidates(text, reference_date="2020-07-15")
        self.assertEqual(len(result), 2)
        self.assertNotEqual(result["d0"]["start"], result["d1"]["start"])
        self.assertEqual(result["d0"]["period"], result["d1"]["period"])

    def test_candidate_limit_raises_without_truncation(self):
        with self.assertRaisesRegex(ValueError, "Too many date candidates"):
            candidates(" and ".join(["last month"] * 251), reference_date="2020-07-15")


if __name__ == "__main__":
    unittest.main()
