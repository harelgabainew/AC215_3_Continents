# Period labels and month shifting when building a check.
"""Check construction helpers and exact-observation planning.

Offline: ``check_periods`` takes its catalog as an argument, so these tests use a
tiny synthetic frequency catalog instead of the full series catalog.
"""

import pytest

from antagonist_contracts import VerificationMetric
from antagonist_ml.inference.check_construction import make_check, period, shift
from antagonist_ml.inference.check_periods import (
    observation_day,
    reading_days,
    required_observations,
)

CATALOG = {
    "M": {"frequency_short": "M", "frequency": "Monthly"},
    "M2": {"frequency_short": "M", "frequency": "Monthly"},
    "BOPGSTB": {"frequency_short": "M", "frequency": "Monthly"},
    "Q": {"frequency_short": "Q", "frequency": "Quarterly"},
    "A": {"frequency_short": "A", "frequency": "Annual"},
    "A1990": {"frequency_short": "A", "frequency": "Annual", "annual_first_year": 1990},
    "FY": {"frequency_short": "A", "frequency": "Annual, Fiscal Year"},
    "FYFSD": {
        "frequency_short": "A", "frequency": "Annual, Fiscal Year",
        "annual_observation_day": "09-30", "annual_first_year": 1977,
    },
    "D": {"frequency_short": "D", "frequency": "Daily"},
    "W": {"frequency_short": "W", "frequency": "Weekly, Ending Thursday"},
}


def metric(*series, transform="level", magnitude=False):
    return VerificationMetric(series=list(series), transform=transform, magnitude=magnitude)


def check(kind, left, periods, operator, right=None, quantity=None):
    return make_check(kind, left, right, periods, operator, quantity)


# --- check_construction.period ---------------------------------------------


@pytest.mark.parametrize(
    "text,expected",
    [
        ("first quarter 2020", "2020Q1"),
        ("the Fourth quarter of 2018", "2018Q4"),
        ("second quarter, 2019", "2019Q2"),
        ("end of 2019", "2019Q4"),
        ("fiscal year 2018", "2018"),
        ("2020", "2020"),
        ("2020-05", "2020-05"),
        ("2020-05-04", "2020-05-04"),
        ("2020q2", "2020Q2"),
        ("May 2020", "2020-05"),
        ("the december 2019", "2019-12"),
        ("June 15, 2020", "2020-06-15"),
        ("May 1 2020", "2020-05-01"),
    ],
)
def test_period_text_normalizes_to_catalog_period_labels(text, expected):
    assert period(text) == expected


@pytest.mark.parametrize(
    "text,error",
    [
        ("Smarch 2020", ValueError),            # unknown month name
        ("1 May 2020", ValueError),             # day-first text is unsupported
        ("February 30 2020", ValueError),       # impossible calendar date
        ("zeroth quarter 2020", KeyError),      # unknown quarter ordinal
    ],
)
def test_unparseable_period_text_raises_instead_of_guessing(text, error):
    with pytest.raises(error):
        period(text)


@pytest.mark.parametrize(
    "value,months,expected",
    [("2020-05", -1, "2020-04"), ("2020-01", -1, "2019-12"), ("2020-05", -12, "2019-05"),
     ("2020-12", 1, "2021-01"), ("2020-03", 0, "2020-03")],
)
def test_shift_moves_monthly_periods_across_year_boundaries(value, months, expected):
    assert shift(value, months) == expected


@pytest.mark.parametrize("value", ["2020Q1", "2020", "2020-01-01", "May 2020"])
def test_shift_rejects_non_monthly_periods(value):
    with pytest.raises(ValueError, match="requires monthly data"):
        shift(value, -1)


def test_make_check_keeps_defaults_and_passes_fields_through():
    built = make_check("value", metric("M"), None, ["2020-05"], "above", "5")
    assert (built.kind, built.periods, built.operator, built.quantity) == (
        "value", ["2020-05"], "above", "5")
    assert (built.measure, built.scale, built.direction, built.right) == ("absolute", "1", 1, None)


def test_make_check_passes_non_default_measure_scale_direction_and_right():
    right = metric("M2", transform="yoy")
    built = make_check("change", metric("M"), right, ["2020-04", "2020-05"], "less", "2.5",
                       measure="pp", scale="1000", direction=-1)
    assert (built.measure, built.scale, built.direction) == ("pp", "1000", -1)
    assert built.right == right
    assert built.quantity == "2.5"


# --- check_periods.observation_day / reading_days ---------------------------


@pytest.mark.parametrize(
    "sid,value,expected",
    [
        ("M", "2020-05", "2020-05-01"),
        ("Q", "2020Q1", "2020-01-01"),
        ("Q", "2020Q4", "2020-10-01"),
        ("A", "2020", "2020-01-01"),
        ("FYFSD", "2020", "2020-09-30"),
        ("D", "2020-05-04", "2020-05-04"),
        ("W", "2020-05-07", "2020-05-07"),
    ],
)
def test_observation_day_is_the_exact_series_calendar_date(sid, value, expected):
    assert observation_day(sid, value, CATALOG) == expected


@pytest.mark.parametrize(
    "sid,value",
    [("M", "2020Q1"), ("M", "2020-05-01"), ("Q", "2020-05"), ("A", "2020-01-01"),
     ("D", "2020-05"), ("W", "2020"), ("M", "2020-13")],
)
def test_observation_day_rejects_periods_that_do_not_match_frequency(sid, value):
    with pytest.raises(ValueError):
        observation_day(sid, value, CATALOG)


def test_fiscal_year_dates_require_a_reviewed_observation_calendar():
    with pytest.raises(ValueError, match="reviewed observation calendar"):
        observation_day("FY", "2020", CATALOG)
    # A plain calendar-year annual series needs no reviewed anchor.
    assert observation_day("A", "2020", CATALOG) == "2020-01-01"


def test_annual_years_before_the_reviewed_first_year_are_rejected():
    assert observation_day("A1990", "1990", CATALOG) == "1990-01-01"
    with pytest.raises(ValueError, match="not reviewed for this year"):
        observation_day("A1990", "1989", CATALOG)


def test_reading_days_level_is_one_day_and_yoy_adds_the_year_earlier_day():
    assert reading_days("M", "2020-05", "level", CATALOG) == ["2020-05-01"]
    assert reading_days("M", "2020-05", "yoy", CATALOG) == ["2019-05-01", "2020-05-01"]
    assert reading_days("M", "2020-02", "yoy", CATALOG) == ["2019-02-01", "2020-02-01"]


@pytest.mark.parametrize(
    "sid,value,transform",
    [("Q", "2020Q1", "yoy"), ("D", "2020-05-04", "yoy"), ("A", "2020", "yoy"),
     ("M", "2020-05", "magnitude")],
)
def test_yoy_requires_monthly_levels_and_unknown_transforms_are_rejected(sid, value, transform):
    with pytest.raises(ValueError, match="Year-over-year rates require monthly level"):
        reading_days(sid, value, transform, CATALOG)


# --- check_periods.required_observations ------------------------------------


def test_value_check_plans_one_exact_observation():
    c = check("value", metric("M"), ["2020-05"], "above", quantity="5")
    assert required_observations(c, CATALOG) == [("M", "2020-05-01")]


def test_yoy_value_check_plans_the_year_earlier_and_target_observations():
    c = check("value", metric("M", transform="yoy"), ["2020-05"], "above", quantity="5")
    assert required_observations(c, CATALOG) == [("M", "2019-05-01"), ("M", "2020-05-01")]


def test_compare_over_alternative_series_merges_and_sorts_all_observations():
    c = check("compare", metric("M", "M2"), ["2020-05", "2019-03"], "higher")
    assert required_observations(c, CATALOG) == [
        ("M", "2019-03-01"), ("M", "2020-05-01"),
        ("M2", "2019-03-01"), ("M2", "2020-05-01"),
    ]


def test_every_alternative_must_be_executable_for_the_stated_periods():
    # Quarter labels cannot be read from the annual alternative.
    c = check("compare", metric("Q", "A"), ["2020Q2", "2018Q1"], "higher")
    with pytest.raises(ValueError, match="needs a period matching"):
        required_observations(c, CATALOG)


def test_cross_series_plans_both_metrics_at_the_single_period():
    c = check("cross", metric("M"), ["2020-05"], "higher", right=metric("M2"))
    assert required_observations(c, CATALOG) == [("M", "2020-05-01"), ("M2", "2020-05-01")]


def test_compare_accepts_reverse_chronological_order_but_change_does_not():
    compare = check("compare", metric("M"), ["2020-06", "2020-05"], "lower")
    assert required_observations(compare, CATALOG) == [("M", "2020-05-01"), ("M", "2020-06-01")]
    change = check("change", metric("M"), ["2020-06", "2020-05"], "more", quantity="1")
    with pytest.raises(ValueError, match="chronological, different periods"):
        required_observations(change, CATALOG)


@pytest.mark.parametrize("kind,operator,quantity", [
    ("change", "more", "1"), ("compare", "same", None)])
def test_identical_temporal_periods_are_rejected(kind, operator, quantity):
    c = check(kind, metric("M"), ["2020-05", "2020-05"], operator, quantity=quantity)
    with pytest.raises(ValueError, match="different periods"):
        required_observations(c, CATALOG)


@pytest.mark.parametrize(
    "kind,periods,right,message",
    [
        ("value", ["2020-04", "2020-05"], None, "requires one period"),
        ("cross", ["2020-04", "2020-05"], metric("M2"), "requires one period"),
        ("compare", ["2020-05"], None, "requires two periods"),
        ("change", ["2020-05"], None, "requires two periods"),
        ("value", ["2020-05"], metric("M2"), "Only cross-series"),
        ("compare", ["2020-04", "2020-05"], metric("M2"), "Only cross-series"),
        ("cross", ["2020-05"], None, "Only cross-series"),
    ],
)
def test_period_and_second_metric_arity_rules(kind, periods, right, message):
    operator = {"value": "above", "cross": "higher", "compare": "higher", "change": "more"}[kind]
    c = check(kind, metric("M"), periods, operator, right=right, quantity="1")
    with pytest.raises(ValueError, match=message):
        required_observations(c, CATALOG)


@pytest.mark.parametrize(
    "kind,operator,periods",
    [
        ("compare", "above", ["2020-04", "2020-05"]),
        ("cross", "equal", ["2020-05"]),
        ("value", "higher", ["2020-05"]),
        ("value", "more", ["2020-05"]),
        ("change", "above", ["2020-04", "2020-05"]),
        ("change", "same", ["2020-04", "2020-05"]),
    ],
)
def test_operator_must_belong_to_the_interpretation(kind, operator, periods):
    right = metric("M2") if kind == "cross" else None
    c = check(kind, metric("M"), periods, operator, right=right, quantity="1")
    with pytest.raises(ValueError, match="Operator does not match"):
        required_observations(c, CATALOG)


@pytest.mark.parametrize("kind,operator,periods", [
    ("value", "above", ["2020-05"]), ("change", "more", ["2020-04", "2020-05"])])
def test_threshold_and_change_checks_require_a_quantity(kind, operator, periods):
    c = check(kind, metric("M"), periods, operator, quantity=None)
    with pytest.raises(ValueError, match="quantity is required"):
        required_observations(c, CATALOG)


def test_compare_and_cross_do_not_need_a_quantity():
    compare = check("compare", metric("M"), ["2020-04", "2020-05"], "same")
    assert compare.quantity is None
    assert required_observations(compare, CATALOG) == [("M", "2020-04-01"), ("M", "2020-05-01")]
    cross = check("cross", metric("M"), ["2020-05"], "same", right=metric("M2"))
    assert cross.quantity is None
    assert required_observations(cross, CATALOG) == [("M", "2020-05-01"), ("M2", "2020-05-01")]


def test_duplicate_metric_alternatives_are_rejected_for_either_side():
    left_dup = check("value", metric("M", "M"), ["2020-05"], "above", quantity="1")
    right_dup = check("cross", metric("M"), ["2020-05"], "higher", right=metric("M2", "M2"))
    for c in (left_dup, right_dup):
        with pytest.raises(ValueError, match="Duplicate metric alternatives"):
            required_observations(c, CATALOG)


def test_unknown_catalog_series_is_rejected_even_beside_a_known_one():
    c = check("value", metric("M", "NOPE"), ["2020-05"], "above", quantity="1")
    with pytest.raises(ValueError, match="Unknown catalog series"):
        required_observations(c, CATALOG)


def test_signed_deficit_view_is_reviewed_only_for_fiscal_and_trade_balances():
    bad = check("value", metric("M", magnitude=True), ["2020-05"], "above", quantity="1")
    with pytest.raises(ValueError, match="Signed deficit views are reviewed only"):
        required_observations(bad, CATALOG)
    trade = check("value", metric("BOPGSTB", magnitude=True), ["2020-05"], "above", quantity="1")
    assert required_observations(trade, CATALOG) == [("BOPGSTB", "2020-05-01")]
    fiscal = check("value", metric("FYFSD", magnitude=True), ["2020"], "above", quantity="1")
    assert required_observations(fiscal, CATALOG) == [("FYFSD", "2020-09-30")]


def test_yoy_on_a_non_monthly_series_is_rejected_when_planning_observations():
    c = check("value", metric("Q", transform="yoy"), ["2020Q1"], "above", quantity="1")
    with pytest.raises(ValueError, match="Year-over-year rates require monthly level"):
        required_observations(c, CATALOG)


def test_fiscal_year_series_without_reviewed_calendar_cannot_be_planned():
    c = check("value", metric("FY"), ["2020"], "above", quantity="1")
    with pytest.raises(ValueError, match="reviewed observation calendar"):
        required_observations(c, CATALOG)
