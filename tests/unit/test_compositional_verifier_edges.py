# Verifier edge cases: boundaries, precision, "about" claims.
"""Edge behavior of the exact compositional verifier that the grounding tests do not reach.

Every claim is built by hand from a ``VerificationCheck`` so that each test controls
exactly which guard it exercises. Evidence is created with the neighbour helper in
``test_compositional_grounding`` and mutated only where a test needs corrupt evidence.
"""

from datetime import UTC, datetime
from fractions import Fraction

import pytest
from test_compositional_grounding import evidence_for

from antagonist_api.verification.compositional_verifier import (
    check_problem,
    predicate,
    verify_check,
)
from antagonist_contracts import ClaimSpec, VerificationMetric
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_construction import make_check

SERIES = CATALOG["series"]
UNSUPPORTED = "Use valid catalog metrics, operations, quantities and matching observation periods."


def metric(*series, transform="level"):
    return VerificationMetric(series=list(series), transform=transform, magnitude=False)


def claim_for(check, **overrides):
    meta = SERIES[check.left.series[0]]
    fields = {
        "claim_text": "synthetic claim",
        "series_id": check.left.series[0],
        "unit": meta["units"],
        "geography": meta["geography"],
        "parser_version": "test",
        "verification_check": check,
    }
    return ClaimSpec(**{**fields, **overrides})


def value_claim(operator, quantity, *series, period="2020-05", claim_fields=None, **check_fields):
    check = make_check("value", metric(*series), None, [period], operator, quantity, **check_fields)
    return claim_for(check, **(claim_fields or {}))


def rows_for(claim, values):
    return evidence_for(claim, values)


def abstention(result, code):
    assert result.verdict == "INSUFFICIENT_EVIDENCE"
    assert [reason.code for reason in result.reasons] == [code]
    assert result.calculation is None


# --- check_problem ----------------------------------------------------------


@pytest.mark.parametrize(
    "build",
    [
        pytest.param(lambda: value_claim("above", "5", "UNRATE", scale="0"), id="zero-scale"),
        pytest.param(lambda: value_claim("above", "5", "UNRATE", scale="-1000"), id="negative-scale"),
        pytest.param(
            lambda: claim_for(make_check("change", metric("UNRATE"), None, ["2020-04", "2020-05"], "more", "0", measure="pp")),
            id="change-zero-quantity",
        ),
        pytest.param(
            lambda: claim_for(make_check("change", metric("UNRATE"), None, ["2020-04", "2020-05"], "more", "-1", measure="pp")),
            id="change-negative-quantity",
        ),
        pytest.param(lambda: value_claim("above", "0.0000001", "UNRATE"), id="seven-decimal-places"),
        pytest.param(lambda: value_claim("above", "5", "UNRATE", claim_fields={"series_id": "UNRATENSA"}), id="displayed-metric-differs"),
        pytest.param(lambda: value_claim("above", "5", "UNRATE", claim_fields={"unit": "Billions of Dollars"}), id="displayed-unit-differs"),
        pytest.param(lambda: value_claim("above", "5", "UNRATE", claim_fields={"geography": "Canada"}), id="displayed-geography-differs"),
    ],
)
def test_check_problem_blocks_inconsistent_checks_with_one_generic_reason(build):
    reason = check_problem(build())
    assert (reason.code, reason.message) == ("UNSUPPORTED_INTERPRETATION", UNSUPPORTED)


@pytest.mark.parametrize(
    "operator,quantity,fields",
    [
        pytest.param("above", "0", {}, id="value-zero-threshold"),
        pytest.param("below", "-1", {}, id="value-negative-threshold"),
        pytest.param("above", "0.000001", {}, id="six-decimal-places"),
        pytest.param("above", "5", {"scale": "1000"}, id="positive-scale"),
    ],
)
def test_check_problem_accepts_the_boundary_values_it_is_meant_to_allow(operator, quantity, fields):
    claim = value_claim(operator, quantity, "UNRATE", **fields)
    assert check_problem(claim) is None


# --- predicate --------------------------------------------------------------


@pytest.mark.parametrize(
    "value,operator,quantity,expected",
    [
        # "about" is a half-open interval of half a unit in the last stated place.
        (Fraction("4.5"), "about", "5", True),
        (Fraction("5.4999"), "about", "5", True),
        (Fraction("5.5"), "about", "5", False),
        (Fraction("4.4999"), "about", "5", False),
        (Fraction("3.45"), "about", "3.5", True),
        (Fraction("3.55"), "about", "3.5", False),
        (Fraction("3.4"), "about", "3.5", False),
        (Fraction("99.5"), "about", "100", True),
        (Fraction("95"), "about", "100", False),
        # A "less than" change must still be a positive size.
        (Fraction(0), "less", "5", False),
        (Fraction(-1), "less", "5", False),
        (Fraction(4), "less", "5", True),
        (Fraction(5), "less", "5", False),
        (Fraction(5), "equal", "5", True),
        (Fraction(5), "above", "5", False),
        (Fraction(5), "below", "5", False),
    ],
)
def test_predicate_boundaries(value, operator, quantity, expected):
    assert predicate(value, operator, quantity) is expected


def test_about_claim_is_decided_by_the_stated_precision_end_to_end():
    claim = value_claim("about", "5.5", "UNRATE")
    supported = verify_check(claim, rows_for(claim, ["5.54"]))
    refuted = verify_check(claim, rows_for(claim, ["5.55"]))
    assert (supported.verdict, refuted.verdict) == ("SUPPORTED", "REFUTED")


# --- evidence guards --------------------------------------------------------


def two_period_compare():
    return claim_for(make_check("compare", metric("UNRATE"), None, ["2020-04", "2020-05"], "higher"))


@pytest.mark.parametrize("damage", ["dropped", "nearby-date", "extra"])
def test_exact_observation_set_is_required_and_nearby_dates_are_never_substituted(damage):
    claim = two_period_compare()
    rows = rows_for(claim, ["4", "5"])
    if damage == "dropped":
        rows = rows[:1]
    elif damage == "nearby-date":
        rows[1].date = "2020-05-02"
        rows[1].observation_id = "UNRATE:2020-05-02"
    else:
        rows.append(rows[1].model_copy(update={"date": "2020-06-01", "observation_id": "UNRATE:2020-06-01"}))
    result = verify_check(claim, rows)
    abstention(result, "MISSING_OBSERVATIONS")
    assert result.reasons[0].message == "Every exact observation is required; nearby dates are never substituted."
    assert result.observations == rows


@pytest.mark.parametrize("start,end", [("2026-10-19", "2026-10-18"), ("not-a-date", "2026-10-18"), ("2026-10-18", "2026-13-01")])
def test_realtime_interval_must_be_a_valid_ordered_date_range(start, end):
    claim = value_claim("above", "5", "UNRATE")
    rows = rows_for(claim, ["6"])
    rows[0].realtime_start, rows[0].realtime_end = start, end
    abstention(verify_check(claim, rows), "INVALID_PROVENANCE")


def test_single_day_realtime_interval_is_valid_provenance():
    claim = value_claim("above", "5", "UNRATE")
    rows = rows_for(claim, ["6"])
    rows[0].realtime_start = rows[0].realtime_end = "2026-10-18"
    assert verify_check(claim, rows).verdict == "SUPPORTED"


@pytest.mark.parametrize("value", ["100.01", "-0.01", "1000"])
def test_values_outside_the_series_bounds_are_invalid_evidence(value):
    claim = value_claim("above", "5", "UNRATE")
    result = verify_check(claim, rows_for(claim, [value]))
    abstention(result, "INVALID_EVIDENCE")
    assert result.reasons[0].message == "Observation is not a valid finite value for this metric."


@pytest.mark.parametrize("value,verdict", [("100", "SUPPORTED"), ("0", "REFUTED")])
def test_values_on_the_series_bounds_are_accepted(value, verdict):
    claim = value_claim("above", "5", "UNRATE")
    assert verify_check(claim, rows_for(claim, [value])).verdict == verdict


@pytest.mark.parametrize(
    "field,newvalue",
    [
        ("acquired_at", datetime(2026, 10, 19, 12, tzinfo=UTC)),
        ("realtime_start", "2026-10-17"),
        ("realtime_end", "2026-10-19"),
    ],
)
def test_all_observations_must_share_one_retrieval_and_realtime_interval(field, newvalue):
    claim = two_period_compare()
    rows = rows_for(claim, ["4", "5"])
    setattr(rows[1], field, newvalue)
    result = verify_check(claim, rows)
    abstention(result, "INCONSISTENT_RETRIEVAL")
    assert result.reasons[0].message == "All observations must share one retrieval and provider realtime interval."


# --- year-over-year baselines ------------------------------------------------


def yoy_value_claim(series="CPIAUCSL", quantity="3"):
    return claim_for(make_check("value", metric(series, transform="yoy"), None, ["2020-05"], "above", quantity))


@pytest.mark.parametrize("baseline", ["0", "-5"])
def test_year_over_year_rate_needs_a_positive_baseline(baseline):
    # BOPGSTB has no lower bound, so a non-positive baseline reaches the rate calculation.
    claim = yoy_value_claim("BOPGSTB")
    result = verify_check(claim, rows_for(claim, [baseline, "103"]))
    abstention(result, "NEGATIVE_BASELINE_UNSUPPORTED")
    assert result.reasons[0].message == "Year-over-year rates require a positive baseline."


def test_year_over_year_rate_is_computed_exactly_from_the_year_earlier_observation():
    claim = yoy_value_claim(quantity="3")
    # Required order: 2019-05 baseline, then 2020-05; exactly 3% does not exceed 3.
    at_threshold = verify_check(claim, rows_for(claim, ["100", "103"]))
    above = verify_check(claim, rows_for(claim, ["100", "103.01"]))
    assert at_threshold.verdict == "REFUTED" and above.verdict == "SUPPORTED"
    assert (above.calculation.result, above.calculation.unit) == ("3.01", "percent")


# --- cross-series unit handling ---------------------------------------------


def cross_claim(left, right, left_transform="level", right_transform="level", period="2020-05"):
    check = make_check("cross", metric(left, transform=left_transform), metric(right, transform=right_transform), [period], "higher")
    return claim_for(check)


def test_cross_series_readings_need_the_same_transformation():
    claim = cross_claim("UNRATE", "UNRATENSA", right_transform="yoy")
    result = verify_check(claim, rows_for(claim, ["5", "4", "6"]))
    abstention(result, "UNIT_MISMATCH")
    assert result.reasons[0].message == "Cross-series readings require compatible transformations."


@pytest.mark.parametrize("left,right", [("UNRATE", "CPIAUCSL"), ("PAYEMS", "UNRATE"), ("M2SL", "PAYEMS")])
def test_cross_series_with_unreviewed_unit_conversion_never_decide(left, right):
    claim = cross_claim(left, right)
    result = verify_check(claim, rows_for(claim, ["10", "20"]))
    abstention(result, "UNIT_MISMATCH")
    assert result.reasons[0].message == "Cross-series unit conversion is not reviewed for these metrics."


@pytest.mark.parametrize("left,right", [("JTSJOL", "UNEMPLOY"), ("UNEMPLOY", "JTSJOL")])
def test_job_openings_and_unemployed_persons_are_the_one_reviewed_unlike_unit_pair(left, right):
    claim = cross_claim(left, right)
    first, second = sorted([left, right])
    values = {first: "7000", second: "6000"}
    rows = rows_for(claim, [values[sid] for sid in (first, second)])
    result = verify_check(claim, rows)
    expected_left = Fraction(values[left])
    expected_right = Fraction(values[right])
    assert result.verdict == ("SUPPORTED" if expected_left > expected_right else "REFUTED")
    assert result.calculation.result == str(int(expected_left - expected_right))
    assert result.calculation.unit == SERIES[left]["difference_unit"]


# --- percentage points -------------------------------------------------------


def test_percentage_points_are_refused_for_a_metric_that_is_not_a_percentage():
    claim = claim_for(make_check("change", metric("GDP"), None, ["2020Q1", "2020Q2"], "more", "1", measure="pp"))
    result = verify_check(claim, rows_for(claim, ["20000", "21000"]))
    abstention(result, "UNIT_MISMATCH")
    assert result.reasons[0].message == "Percentage points require a percentage-valued metric."


def test_zero_baseline_is_distinguished_from_a_negative_one_for_relative_change():
    claim = claim_for(make_check("change", metric("CPIAUCSL"), None, ["2020-04", "2020-05"], "more", "5", measure="percent"))
    abstention(verify_check(claim, rows_for(claim, ["0", "10"])), "ZERO_BASELINE")


# --- disagreeing or absent readings ------------------------------------------


def test_alternative_series_that_disagree_do_not_get_a_verdict():
    claim = value_claim("above", "5", "UNRATE", "UNRATENSA")
    result = verify_check(claim, rows_for(claim, ["6", "4"]))
    abstention(result, "AMBIGUOUS_READING")
    message = result.reasons[0].message
    assert message.startswith("Reviewed interpretations do not agree: ")
    assert "UNRATE 2020-05: 6 above 5 — holds" in message
    assert "UNRATENSA 2020-05: 4 above 5 — does not hold" in message


def test_alternative_series_that_agree_are_decided_and_show_the_first_reading():
    claim = value_claim("above", "5", "UNRATE", "UNRATENSA")
    result = verify_check(claim, rows_for(claim, ["6", "7"]))
    assert result.verdict == "SUPPORTED"
    assert result.explanation.startswith("All reviewed readings agree: the claim is supported. ")
    assert result.calculation.result == "6"
    assert result.calculation.interpretation.endswith("The numeric result displays the first reading; all readings above determine the verdict.")


def test_percent_or_pp_is_ambiguous_when_the_two_readings_split():
    # 4% to 5%: +25% relative and +1 percentage point; "more than 20" holds only for the former.
    claim = claim_for(make_check("change", metric("UNRATE"), None, ["2020-04", "2020-05"], "more", "20", measure="percent_or_pp"))
    result = verify_check(claim, rows_for(claim, ["4", "5"]))
    abstention(result, "AMBIGUOUS_READING")
    assert "(percent)" in result.reasons[0].message and "(pp)" in result.reasons[0].message


def test_percent_or_pp_is_decided_when_both_readings_agree():
    claim = claim_for(make_check("change", metric("UNRATE"), None, ["2020-04", "2020-05"], "more", "0.5", measure="percent_or_pp"))
    result = verify_check(claim, rows_for(claim, ["4", "5"]))
    assert result.verdict == "SUPPORTED"
    assert result.calculation.result == "25" and result.calculation.unit == "percent change"


def test_no_comparable_alternative_pair_means_no_verdict():
    # Every left/right pair mixes seasonally adjusted and unadjusted series, so none is read.
    left = metric("UNRATE", "CIVPART")
    right = metric("UNRATENSA", "TB3MS")
    claim = claim_for(make_check("cross", left, right, ["2020-05"], "higher"))
    result = verify_check(claim, rows_for(claim, ["1", "2", "3", "4"]))
    abstention(result, "AMBIGUOUS_READING")
    assert result.reasons[0].message == "Reviewed interpretations do not agree: "


# --- remaining value handling -------------------------------------------------


def test_a_provider_reported_missing_value_never_gets_a_verdict():
    claim = value_claim("above", "5", "UNRATE")
    rows = rows_for(claim, ["6"])
    rows[0].value = None
    result = verify_check(claim, rows)
    abstention(result, "MISSING_OBSERVATIONS")
    assert result.reasons[0].message == "FRED reports a missing value for a required observation."


def test_cross_series_with_the_same_units_compare_directly_and_report_the_difference_unit():
    claim = cross_claim("UNRATE", "UNRATENSA")
    # Required order is sorted by series id: UNRATE, then UNRATENSA.
    result = verify_check(claim, rows_for(claim, ["6.5", "5"]))
    assert result.verdict == "SUPPORTED"
    assert (result.calculation.result, result.calculation.unit) == ("1.5", "percentage points")


@pytest.mark.parametrize(
    "operator,direction,values,verdict",
    [
        ("more", 1, ["30000000", "31500000"], "SUPPORTED"),
        ("more", 1, ["31500000", "30000000"], "REFUTED"),  # a fall is not a rise of any size
        ("more", -1, ["31500000", "30000000"], "SUPPORTED"),  # "fell by more than" reads the fall
        ("less", 1, ["30000000", "30500000"], "SUPPORTED"),
        ("less", 1, ["30000000", "31500000"], "REFUTED"),
    ],
)
def test_absolute_change_scales_stored_millions_to_the_stated_unit_and_direction(operator, direction, values, verdict):
    # GFDEBTN is stored in millions of dollars; the claim is stated in trillions.
    check = make_check("change", metric("GFDEBTN"), None, ["2020Q1", "2020Q2"], operator, "1", scale="1000000000000", direction=direction)
    claim = claim_for(check)
    result = verify_check(claim, rows_for(claim, values))
    assert result.verdict == verdict


def test_absolute_change_reports_the_stated_scale_and_units():
    check = make_check("change", metric("GFDEBTN"), None, ["2020Q1", "2020Q2"], "more", "1", scale="1000000000000")
    claim = claim_for(check)
    result = verify_check(claim, rows_for(claim, ["30000000", "31500000"]))
    assert (result.calculation.result, result.calculation.unit) == ("1.5", "trillions of U.S. dollars")
