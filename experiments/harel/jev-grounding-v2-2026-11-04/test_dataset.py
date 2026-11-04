"""Offline tests of the experiment's scoring boundary; no model or data services."""
from copy import deepcopy
import unittest

from dataset import (ABSTENTION, ANNUAL_MEAN, canonicalize_check, canonicalize_claim,
                     canonicalize_golden, load_cases, load_catalog)


def check(kind="compare", sid="UNRATE", periods=None, operator="higher", **kwargs):
    return {"kind": kind, "left": {"series": [sid], "transform": "level", "magnitude": False},
            "right": None, "periods": periods or ["2020-01", "2020-06"], "operator": operator,
            "measure": "absolute", "scale": "1", "direction": 1, **kwargs}


class CanonicalSemanticsTests(unittest.TestCase):
    def test_reversed_comparison_is_equivalent(self):
        a = check()
        b = check(periods=list(reversed(a["periods"])), operator="lower")
        self.assertEqual(canonicalize_check(a), canonicalize_check(b))
        b["operator"] = "higher"
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))

    def test_about_precision_is_not_erased(self):
        a = check("value", periods=["2020-01"], operator="about", quantity="2", measure="percent")
        b = {**a, "quantity": "2.0"}
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))
        self.assertEqual(canonicalize_check(a)["readings"][0]["condition"]["lower"], "3/2")
        self.assertEqual(canonicalize_check(b)["readings"][0]["condition"]["lower"], "39/20")

    def test_equivalent_money_scales_preserve_about_precision(self):
        a = check("value", "GFDEBTN", ["2023Q4"], "about", quantity="34", scale="1000000000000")
        gold = {"kind": "value", "cmp": "about", "quantity": "34",
                "readings": [{"at": ["GFDEBTN", "2023Q4"], "scale": "1000000"}]}
        self.assertEqual(canonicalize_check(a), canonicalize_golden(gold))
        b = {**a, "quantity": "34000", "scale": "1000000000"}
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))
        a["operator"], b["operator"] = "above", "above"
        self.assertEqual(canonicalize_check(a), canonicalize_check(b))

    def test_cross_series_unit_conversion(self):
        a = check("cross", "GFDEBTN", ["2023Q4"])
        a["right"] = {"series": ["GDP"], "transform": "level"}
        gold = {"kind": "compare", "op": "higher", "readings": [{"a": ["GDP", "2023Q4"], "b": ["GFDEBTN", "2023Q4"], "convert": "1000"}]}
        self.assertEqual(canonicalize_check(a), canonicalize_golden(gold))
        gold["readings"][0]["convert"] = "1"
        self.assertNotEqual(canonicalize_check(a), canonicalize_golden(gold))

    def test_deficit_magnitude_reverses_direction(self):
        a = check("compare", "FYFSD", ["2019", "2020"])
        a["left"]["magnitude"] = True
        gold = {"kind": "compare", "op": "lower", "readings": [{"a": ["FYFSD", "2019"], "b": ["FYFSD", "2020"]}]}
        self.assertEqual(canonicalize_check(a), canonicalize_golden(gold))
        self.assertIn("2019-09-30", canonicalize_check(a)["readings"][0]["a"]["dates"])

    def test_deficit_value_sign_and_scale(self):
        a = check("value", "FYFSD", ["2020"], "above", quantity="3", scale="1000000000000")
        a["left"]["magnitude"] = True
        gold = {"kind": "value", "cmp": "below", "quantity": "-3", "readings": [{"at": ["FYFSD", "2020"], "scale": "1000000"}]}
        self.assertEqual(canonicalize_check(a), canonicalize_golden(gold))

    def test_all_alternative_readings_required(self):
        a = check()
        b = deepcopy(a)
        b["left"]["series"] = ["UNRATE", "CAUR"]
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))
        b["left"]["series"].reverse()
        c = deepcopy(b)
        c["left"]["series"].reverse()
        self.assertEqual(canonicalize_check(b), canonicalize_check(c))

    def test_pp_and_percent_are_distinct(self):
        a = check("change", operator="about", quantity="2", measure="pp")
        b = {**a, "measure": "percent"}
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))
        both = {**a, "measure": "percent_or_pp"}
        self.assertEqual(len(canonicalize_check(both)["readings"]), 2)

    def test_legacy_exact_amount_not_rounded_absolute(self):
        legacy = {"series_id": "PAYEMS", "period_a": "2023-12-01", "period_b": "2024-01-01", "operator": "higher", "claimed_quantity": "300000", "claimed_quantity_unit": "jobs"}
        native = check("change", "PAYEMS", ["2023-12", "2024-01"], "about", quantity="300000")
        self.assertNotEqual(canonicalize_claim(legacy), canonicalize_check(native))
        self.assertEqual(canonicalize_claim(legacy)["readings"][0]["condition"], {"operator": "==", "value": "300"})

    def test_legacy_percent_matches_directed_rounded_percent(self):
        legacy = {"series_id": "UNRATE", "period_a": "2020-01-01", "period_b": "2020-06-01", "operator": "lower", "claimed_quantity": "2.0", "claimed_quantity_unit": "percent", "transformation": "relative_percent_change"}
        native = check("change", operator="about", quantity="2.0", measure="percent", direction=-1)
        self.assertEqual(canonicalize_claim(legacy), canonicalize_check(native))

    def test_annual_mean_not_point(self):
        a = {"series_id": "UNRATE", "period_a": "2018-01-01", "period_b": "2019-01-01", "operator": "higher"}
        b = {**a, "aggregation": ANNUAL_MEAN}
        self.assertNotEqual(canonicalize_claim(a), canonicalize_claim(b))
        self.assertEqual(len(canonicalize_claim(b)["readings"][0]["a"]["dates"]), 12)

    def test_yoy_rate_not_level(self):
        a = check(sid="CPIAUCSL")
        b = deepcopy(a)
        b["left"]["transform"] = "yoy"
        self.assertNotEqual(canonicalize_check(a), canonicalize_check(b))
        self.assertEqual(len(canonicalize_check(b)["readings"][0]["a"]["dates"]), 2)

    def test_unresolved_has_priority_over_a_partial_check(self):
        self.assertEqual(canonicalize_claim({"unresolved_fields": ["series_id"], "verification_check": check()}), ABSTENTION)

    def test_changes_cannot_reverse_the_percentage_baseline(self):
        with self.assertRaises(ValueError):
            canonicalize_check(check("change", periods=["2020-06", "2020-01"], operator="about", quantity="2", measure="percent"))

    def test_full_dataset_counts_and_split_families(self):
        cases = load_cases(catalog_mode="all")
        self.assertEqual(len(cases), 3254)
        self.assertEqual(sum(c["group"] == "golden" for c in cases), 174)
        self.assertEqual(sum(c["group"] == "catalog" for c in cases), 3000)
        self.assertEqual(len(load_catalog()), 1000)
        challenge = [c for c in cases if c["group"] == "challenge"]
        dev = {c["family_id"] for c in challenge if c["split"] == "dev"}
        blind = {c["family_id"] for c in challenge if c["split"] == "blind"}
        self.assertFalse(dev & blind)
        for split in ("dev", "blind"):
            rows = [c for c in challenge if c["split"] == split]
            self.assertEqual(len(rows), 40)
            self.assertEqual(sum(c["expected"]["status"] == "grounded" for c in rows), 30)


if __name__ == "__main__":
    unittest.main()
