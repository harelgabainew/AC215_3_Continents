# Golden-dataset labeling rules, on synthetic series.
"""Rules of golden_dataset/verify_claims.py, on synthetic series (no FRED, no catalog)."""

from datetime import date
from decimal import Decimal

import pytest

from golden_dataset.verify_claims import (
    Evidence,
    evaluate,
    interval,
    label,
    months_before,
    prepare,
)

CATALOG = {
    "RATE": {"title": "A rate", "units": "Percent", "frequency": "Monthly", "seasonal_adjustment": "SA"},
    "INDEX": {"title": "A price index", "units": "Index 2017=100", "frequency": "Monthly", "seasonal_adjustment": "SA"},
    "BAL": {"title": "A balance", "units": "Millions of Dollars", "frequency": "Monthly", "seasonal_adjustment": "SA"},
    "FY": {"title": "A fiscal series", "units": "Millions of Dollars", "frequency": "Annual, Fiscal Year",
           "seasonal_adjustment": "NSA"},
    "DAILY": {"title": "A daily series", "units": "Percent", "frequency": "Daily", "seasonal_adjustment": "NSA"},
}
VALUES = {
    "RATE": {"2020-01-01": "3.5", "2020-02-01": "4.4", "2020-03-01": "14.8", "2020-04-01": "4.4", "2020-05-01": None},
    "INDEX": {"2019-01-01": "100.0", "2020-01-01": "110.0", "2021-01-01": "121.0"},
    "BAL": {"2020-01-01": "-50.0", "2020-02-01": "-40.0"},
    "FY": {"2019-09-30": "-984.0", "2020-09-30": "-3096.0"},
    "DAILY": {"2023-12-22": "3.90", "2023-12-25": None},
}


def evidence() -> Evidence:
    return Evidence(CATALOG, fetch=lambda s: {"observations": [{"date": d, "value": v} for d, v in VALUES[s].items()]})


def compare(op, *readings, **extra):
    return prepare({"kind": "compare", "op": op, "readings": list(readings)} | extra)


def value(cmp, quantity, *readings, **extra):
    return prepare({"kind": "value", "cmp": cmp, "quantity": quantity, "readings": list(readings)} | extra)


def change(direction, cmp, quantity, *readings, **extra):
    return prepare({"kind": "change", "direction": direction, "cmp": cmp, "quantity": quantity,
                    "readings": list(readings)} | extra)


def verdict_of(check):
    return evaluate(check, check["readings"][0], evidence())[0]


def test_rounding_interval_follows_the_written_precision():
    assert interval("9.1") == (Decimal("9.05"), Decimal("9.15"))
    assert interval("2") == (Decimal("1.5"), Decimal("2.5"))
    assert interval("-37") == (Decimal("-37.5"), Decimal("-36.5"))


def test_months_before_crosses_years():
    assert months_before(date(2020, 1, 1), 1) == date(2019, 12, 1)
    assert months_before(date(2020, 3, 1), 12) == date(2019, 3, 1)


def test_fiscal_year_is_found_by_year():
    assert evidence().resolve("FY", "2020") == date(2020, 9, 30)


def test_compare_directions_and_equality():
    assert verdict_of(compare("higher", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"]})) == "SUPPORTED"
    assert verdict_of(compare("lower", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"]})) == "REFUTED"
    assert verdict_of(compare("same", {"a": ["RATE", "2020-02"], "b": ["RATE", "2020-04"]})) == "SUPPORTED"


def test_missing_or_unpublished_value_is_never_zero():
    for b in (["RATE", "2020-05"], ["RATE", "2026-12"]):
        check = compare("lower", {"a": ["RATE", "2020-04"], "b": b}, expect="MISSING_OBSERVATIONS")
        assert label(check, evidence()) == "NO_CONCLUSION"
    holiday = compare("higher", {"a": ["DAILY", "2023-12-22"], "b": ["DAILY", "2023-12-25"]},
                      expect="MISSING_OBSERVATIONS")
    assert label(holiday, evidence()) == "NO_CONCLUSION"


def test_different_units_need_a_declared_conversion():
    check = compare("higher", {"a": ["INDEX", "2020-01"], "b": ["RATE", "2020-01"]}, expect="UNIT_MISMATCH")
    assert label(check, evidence()) == "NO_CONCLUSION"
    converted = compare("lower", {"a": ["INDEX", "2020-01"], "b": ["RATE", "2020-01"], "convert": "1"})
    assert label(converted, evidence()) == "SUPPORTED"


def test_year_over_year_from_levels():
    check = value("about", "10", {"at": ["INDEX", "2021-01"], "transform": "yoy_pct"})
    assert evaluate(check, check["readings"][0], evidence())[2].endswith("x = 10.0000")
    assert verdict_of(compare("higher", {"a": ["INDEX", "2020-01"], "b": ["INDEX", "2021-01"],
                                         "transform": "yoy_pct"})) == "REFUTED"  # 10% then 10%


def test_percent_change_needs_a_positive_baseline():
    check = change("rose", "about", "20", {"a": ["BAL", "2020-01"], "b": ["BAL", "2020-02"], "measure": "pct"},
                   expect="NEGATIVE_BASELINE_UNSUPPORTED")
    assert label(check, evidence()) == "NO_CONCLUSION"


def test_a_claimed_fall_must_be_a_fall():
    assert verdict_of(change("fell", "less", "1", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"],
                                                   "measure": "pp"})) == "REFUTED"
    assert verdict_of(change("fell", "more", "10", {"a": ["RATE", "2020-03"], "b": ["RATE", "2020-04"],
                                                    "measure": "pp"})) == "SUPPORTED"


def test_amount_in_claim_units():
    # BAL is in millions; the claim is in billions: -50 -> -40 million is a rise of 0.01 billion.
    assert verdict_of(change("rose", "about", "0.01", {"a": ["BAL", "2020-01"], "b": ["BAL", "2020-02"],
                                                       "measure": "abs", "scale": "1000"})) == "SUPPORTED"


def test_scaled_threshold_with_a_negative_value():
    # A deficit above $3 trillion: FY 2020 is -3096 "millions" here, so scale 1000 gives -3.096.
    assert verdict_of(value("below", "-3", {"at": ["FY", "2020"], "scale": "1000"})) == "SUPPORTED"


def test_readings_must_agree():
    # 3.5 -> 4.4 is 0.9 points (about 1) but 25.7 percent (not about 1).
    disagree = change("rose", "about", "1", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"], "measure": "pp"},
                      {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"], "measure": "pct"},
                      expect="AMBIGUOUS_READING")
    assert label(disagree, evidence()) == "NO_CONCLUSION"
    agree = change("rose", "about", "2", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-03"], "measure": "pp"},
                   {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-03"], "measure": "pct"})
    assert label(agree, evidence()) == "REFUTED"


def test_run_stops_when_the_intent_is_wrong():
    check = compare("lower", {"a": ["RATE", "2020-04"], "b": ["RATE", "2020-05"]})  # meant decided, data missing
    with pytest.raises(SystemExit):
        label(check, evidence())


def test_series_outside_the_catalog_stops_the_run():
    with pytest.raises(SystemExit):
        label(compare("higher", {"a": ["NOPE", "2020-01"], "b": ["RATE", "2020-01"]}), evidence())


def test_malformed_checks_are_rejected():
    with pytest.raises(SystemExit):
        compare("bigger", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"]})
    with pytest.raises(SystemExit):
        change("rose", "more", "1", {"a": ["RATE", "2020-01"], "b": ["RATE", "2020-02"], "measure": "abs"})


def test_outside_catalog_title_check():
    with pytest.raises(SystemExit):
        label(prepare({"kind": "outside_catalog", "absent_titles": [["price index"]]}), evidence())
    assert label(prepare({"kind": "outside_catalog", "absent_titles": [["Vermont"]]}), evidence()) == "OUT_OF_SCOPE"
