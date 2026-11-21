"""Run from repository root with unittest discover (see ARITHMETIC.md)."""
from decimal import Decimal
import json
from pathlib import Path
import unittest

from arithmetic_audit import UnsupportedAudit, audit

ROOT = Path(__file__).resolve().parents[3]
CATALOG = {"S": {"frequency_short": "M", "units": "Percent"}}


def example(a="100", b="110", **changes):
    check = {"kind": "change", "left": {"series": ["S"], "transform": "level", "magnitude": False},
             "right": None, "periods": ["2020-01", "2020-02"], "measure": "percent",
             "quantity": "5", "scale": "1", "direction": 1, "operator": "more"}
    check.update(changes)
    evidence = [{"series_id": "S", "date": period + "-01", "value": value}
                for period, value in zip(check["periods"], (a, b))]
    return {"verification_check": check}, evidence


class ArithmeticTests(unittest.TestCase):
    def test_recorded_live_ere_percentage(self):
        data = json.loads((ROOT / "docs/milestones/ms4/evidence/jev-baseline-2026-11-19/report.json").read_text())
        catalog = {s["id"]: s for s in json.loads((ROOT / "configs/fred_catalog.json").read_text())["series"]}
        row = next(c for c in data["cases"] if c["id"] == "ERE-RECEIPT-001")
        result = row["response"]["claim_results"][0]
        independent = audit(result["claim"], result["observations"], catalog)
        self.assertEqual(independent["verdict"], result["verdict"])
        self.assertEqual(Decimal(independent["displayed_result"]), Decimal(result["calculation"]["result"]))
        self.assertEqual(independent["readings"][0]["result_exact"], "62000/127901")

    def test_decrease_retains_signed_display(self):
        c, e = example("100", "90", direction=-1)
        result = audit(c, e, CATALOG)
        self.assertEqual(result["verdict"], "SUPPORTED")
        self.assertEqual(result["displayed_result"], "-10.000000")

    def test_wrong_direction_and_no_change_refute(self):
        for b in ("90", "100"):
            with self.subTest(b=b):
                c, e = example(b=b, operator="less")
                self.assertEqual(audit(c, e, CATALOG)["verdict"], "REFUTED")

    def test_strict_equality_threshold(self):
        for operator, expected in (("equal", "SUPPORTED"), ("more", "REFUTED"), ("less", "REFUTED")):
            c, e = example(quantity="10", operator=operator)
            self.assertEqual(audit(c, e, CATALOG)["verdict"], expected)

    def test_about_half_open_interval(self):
        for b, expected in (("100.95", "SUPPORTED"), ("101.049999", "SUPPORTED"), ("101.05", "REFUTED")):
            c, e = example(b=b, quantity="1.0", operator="about")
            self.assertEqual(audit(c, e, CATALOG)["verdict"], expected)

    def test_decimal_comparison_before_display_rounding(self):
        c, e = example("100", "100.0000005", quantity="0.000001", operator="less")
        result = audit(c, e, CATALOG)
        self.assertEqual(result["verdict"], "SUPPORTED")
        self.assertEqual(result["displayed_result"], "0.000001")

    def test_nonpositive_percent_baselines_abstain(self):
        for a in ("0", "-5"):
            c, e = example(a=a)
            self.assertEqual(audit(c, e, CATALOG)["reason"], "nonpositive_baseline")

    def test_missing_extra_and_duplicate_observations(self):
        c, e = example()
        variants = [e[:1], e + [dict(e[0])], e + [{"series_id": "S", "date": "2019-01-01", "value": "1"}]]
        for observations in variants:
            self.assertEqual(audit(c, observations, CATALOG)["verdict"], "INSUFFICIENT_EVIDENCE")

    def test_null_observation(self):
        c, e = example(a=None)
        self.assertEqual(audit(c, e, CATALOG)["verdict"], "INSUFFICIENT_EVIDENCE")

    def test_percentage_points(self):
        c, e = example("5", "6", measure="pp", quantity="1", operator="equal")
        self.assertEqual(audit(c, e, CATALOG)["verdict"], "SUPPORTED")
        catalog = {"S": {"frequency_short": "M", "units": "Index"}}
        self.assertEqual(audit(c, e, catalog)["reason"], "unit_mismatch")

    def test_percent_or_pp_disagreement(self):
        c, e = example("5", "6", measure="percent_or_pp", quantity="5")
        self.assertEqual(audit(c, e, CATALOG)["reason"], "ambiguous_readings")

    def test_absolute_scale(self):
        c, e = example("100", "102", measure="absolute", quantity="2000", scale="1", operator="equal")
        catalog = {"S": {"frequency_short": "M", "units": "Thousands of Persons"}}
        self.assertEqual(audit(c, e, catalog)["displayed_result"], "2000.000000")
        self.assertEqual(audit(c, e, catalog)["verdict"], "SUPPORTED")

    def test_multiple_series_must_agree(self):
        c, e = example()
        c["verification_check"]["left"]["series"].append("T")
        catalog = {**CATALOG, "T": CATALOG["S"]}
        e.extend([{"series_id": "T", "date": "2020-01-01", "value": "100"}, {"series_id": "T", "date": "2020-02-01", "value": "90"}])
        self.assertEqual(audit(c, e, catalog)["reason"], "ambiguous_readings")

    def test_unsupported_is_explicit(self):
        for transform in ("yoy", "annual_mean", "unknown"):
            c, e = example()
            c["verification_check"]["left"]["transform"] = transform
            with self.assertRaises(UnsupportedAudit):
                audit(c, e, CATALOG)

    def test_legacy_delegation(self):
        c, e = example()
        c["verification_check"].update(kind="compare", operator="higher")
        self.assertEqual(audit(c, e, CATALOG)["verdict"], "SUPPORTED")


if __name__ == "__main__":
    unittest.main()
