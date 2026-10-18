"""Offline semantic/arithmetic checks independent of golden labels and provider access."""

from decimal import Decimal
import json
from pathlib import Path
import unittest

from evidence import Evidence, ROOT, holds, verify
from grounding import Grounder, Unresolved
from run import analyze, summarize


CATALOG = {r["id"]: r for r in json.loads((ROOT / "configs/fred_catalog.json").read_text())["series"]}


class FixtureEvidence(Evidence):
    def __init__(self, values):
        super().__init__(CATALOG)
        self.records = {sid: {"acquired_at": "synthetic", "realtime_start": "2005-01-01",
                              "observations": [{"date": d, "value": v} for d, v in rows.items()]}
                        for sid, rows in values.items()}

    def snapshot(self, sid):
        return self.records[sid]


class ExperimentTests(unittest.TestCase):
    def setUp(self):
        self.grounder = Grounder(CATALOG)

    def test_unseen_dates_values_and_operator_mutations(self):
        # 3 metrics x 4 baselines x 3 predicates x 2 surface forms = 72 cases.
        for subject, sid in [("unemployment rate", "UNRATE"), ("labor force participation rate", "CIVPART"), ("employment-population ratio", "EMRATIO")]:
            for first, second in [("2", "5"), ("5", "2"), ("3", "3"), ("0", "2")]:
                for op, expected in [("higher", Decimal(second) > Decimal(first)), ("lower", Decimal(second) < Decimal(first)), ("the same", second == first)]:
                    for text in [f"The {subject} was {op} in February 2004 {'as' if op == 'the same' else 'than'} in January 2004.",
                                 f"The {subject.upper()} was {op} in February 2004 {'as' if op == 'the same' else 'than'} in January 2004."]:
                        with self.subTest(text=text, first=first, second=second):
                            evidence = FixtureEvidence({sid: {"2004-01-01": first, "2004-02-01": second}})
                            result = analyze(text, self.grounder, evidence)
                            self.assertEqual(result["prediction"], "SUPPORTED" if expected else "REFUTED")

    def test_comparison_reference_can_be_later_than_subject(self):
        spec = self.grounder.ground("Unemployment was higher in January 2004 than in February 2004.")
        self.assertEqual(spec.periods, ["2004-02", "2004-01"])

    def test_between_and_and_from_to_are_equivalent(self):
        a = self.grounder.ground("Unemployment rose between January 2004 and February 2004.")
        b = self.grounder.ground("Unemployment rose from January 2004 to February 2004.")
        self.assertEqual(a, b)

    def test_shared_year(self):
        spec = self.grounder.ground("Unemployment rose 2% between January and June 2004.")
        self.assertEqual(spec.periods, ["2004-01", "2004-06"])
        self.assertEqual(spec.quantity, "2")

    def test_missing_exact_day_never_uses_nearest(self):
        evidence = FixtureEvidence({"DGS10": {"2004-01-02": "4"}})
        result = analyze("The 10-year Treasury yield was above 3% on January 1, 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "NO_CONCLUSION")

    def test_negative_and_zero_percent_change_baselines(self):
        for baseline in ("-5", "0"):
            evidence = FixtureEvidence({"DCOILWTICO": {"2004-01-02": baseline, "2004-01-05": "10"}})
            result = analyze("WTI crude rose more than 10% between January 2, 2004 and January 5, 2004.", self.grounder, evidence)
            self.assertEqual(result["prediction"], "NO_CONCLUSION")

    def test_fall_needs_actual_decrease(self):
        evidence = FixtureEvidence({"UNRATE": {"2004-01-01": "4", "2004-02-01": "5"}})
        result = analyze("Unemployment fell by less than 2 percentage points between January 2004 and February 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "REFUTED")

    def test_rounding_interval_and_strict_boundaries(self):
        self.assertTrue(holds(Decimal("3.85"), "about", "3.9"))
        self.assertFalse(holds(Decimal("3.95"), "about", "3.9"))
        self.assertFalse(holds(Decimal("4"), "above", "4"))
        self.assertFalse(holds(Decimal("4"), "below", "4"))

    def test_ambiguous_readings_require_agreement(self):
        evidence = FixtureEvidence({"CPIAUCSL": {"2004-01-01": "10", "2004-02-01": "11"},
                                    "CPIAUCNS": {"2004-01-01": "11", "2004-02-01": "10"}})
        result = analyze("Consumer prices were higher in February 2004 than in January 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "NO_CONCLUSION")

    def test_specific_metric_wins_over_generic_substring(self):
        spec = self.grounder.ground("The U-6 unemployment rate was above 7% in January 2004.")
        self.assertEqual(spec.left.series, ["U6RATE"])

    def test_metric_number_never_becomes_threshold(self):
        evidence = FixtureEvidence({"T10YIE": {"2004-01-02": "4"}})
        result = analyze("The 10-year breakeven inflation rate was above 3.5% on January 2, 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "SUPPORTED")
        self.assertEqual(result["spec"]["quantity"], "3.5")

    def test_gdp_growth_threshold_is_not_just_positive_growth(self):
        evidence = FixtureEvidence({"A191RL1Q225SBEA": {"2004-01-01": "3"}})
        result = analyze("Real GDP grew at an annualized rate of more than 5% in the first quarter of 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "REFUTED")

    def test_survey_expectations_are_not_realized_inflation(self):
        spec = self.grounder.ground("In January 2004, consumers in the University of Michigan survey expected inflation of more than 3% over the next year.")
        self.assertEqual(spec.left.series, ["MICH"])
        self.assertEqual(spec.left.transform, "level")

    def test_rate_percent_ambiguity_requires_agreement(self):
        evidence = FixtureEvidence({"UNRATE": {"2004-01-01": "10", "2004-02-01": "12"}})
        result = analyze("Unemployment rose 2% between January 2004 and February 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "NO_CONCLUSION")

    def test_surplus_does_not_become_deficit_by_absolute_value(self):
        evidence = FixtureEvidence({"FYFSD": {"2004-09-30": "5000000"}})
        result = analyze("The federal deficit exceeded $3 trillion in fiscal year 2004.", self.grounder, evidence)
        self.assertEqual(result["prediction"], "REFUTED")

    def test_quarter_date_mapping(self):
        evidence = FixtureEvidence({})
        self.assertEqual(evidence.day("GDPC1", "2004Q3"), "2004-07-01")
        with self.assertRaises(Unresolved):
            evidence.day("DGS10", "2004-01")

    def test_unknown_topic_and_negation_abstain(self):
        for text in ["Apple revenue was above $2 in January 2004.",
                     "Unemployment was not higher in February 2004 than in January 2004."]:
            with self.assertRaises(Unresolved):
                self.grounder.ground(text)

    def test_error_is_not_missing_data_or_correct(self):
        class Broken(FixtureEvidence):
            def snapshot(self, sid):
                raise RuntimeError("simulated provider outage")
        result = analyze("Unemployment was above 3% in January 2004.", self.grounder, Broken({}))
        self.assertEqual(result["prediction"], "ERROR")

    def test_all_cases_remain_in_accuracy_denominator(self):
        rows = [{"prediction": pred, "gold_label": "SUPPORTED", "correct": pred == "SUPPORTED"}
                for pred in ["SUPPORTED", "REFUTED", "ABSTAIN", "ERROR"]]
        self.assertEqual(summarize(rows)["exact_accuracy_percent"], 25)

    def test_inference_sources_never_import_gold_evaluator(self):
        for name in ("grounding.py", "evidence.py"):
            source = (Path(__file__).parent / name).read_text()
            self.assertNotIn("verify_claims", source)
            self.assertNotIn("checks.jsonl", source)
            self.assertNotIn("golden_claims.jsonl", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
