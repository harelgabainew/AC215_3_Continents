# Jev grounding compiler: decoding answers and periods.
"""Branch checks for the Jev grounding compiler: decode, period normalization,
claim construction and the static eligibility policy.

Offline and synthetic: frames and requests are built by hand (no model, provider
or retrieval call), and the real series catalog supplies metadata. Complements
``test_jev_relative_month.py``, which covers the active ``last month`` path.
"""

import pytest

from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.grounding_compiler import (
    compile_frame,
    decode,
    eligibility,
    normalize_period,
)
from antagonist_ml.inference.jev_questions import build_request
from antagonist_ml.periods import ANNUAL_MEAN

REFERENCE = "2026-01-01"


# --- decode -----------------------------------------------------------------


def two_option_request(*names):
    options = {"a": "first", "b": "second"}
    return {"questions": {n: {"criteria": dict(options)} for n in names}, "state": {}}


def choice(pick, a, b, kind="choice"):
    return {"type": kind, "choice": pick, "probabilities": {"a": a, "b": b}}


def test_decode_rejects_missing_or_extra_answer_keys():
    request = two_option_request("scope", "calculation")
    for answers in ({"scope": choice("a", 1, 0)},
                    {"scope": choice("a", 1, 0), "calculation": choice("a", 1, 0),
                     "extra": choice("a", 1, 0)}):
        with pytest.raises(ValueError, match="Answer keys do not match questions"):
            decode({"answers": answers}, request)
    with pytest.raises(ValueError, match="Answer keys do not match questions"):
        decode({}, request)


@pytest.mark.parametrize(
    "answer",
    [
        choice("a", 1, 0, kind="text"),
        {"choice": "a", "probabilities": {"a": 1, "b": 0}},
        choice("zzz", 1, 0),
        {"type": "choice", "choice": "a", "probabilities": {"a": 1}},
        {"type": "choice", "choice": "a", "probabilities": {"a": 1, "b": 0, "c": 0}},
        {"type": "choice", "choice": "a"},
    ],
    ids=["wrong-type", "no-type", "unknown-choice", "missing-prob-key", "extra-prob-key",
         "no-probabilities"],
)
def test_decode_rejects_malformed_choice_answers(answer):
    with pytest.raises(ValueError, match="Invalid Choice shape: scope"):
        decode({"answers": {"scope": answer}}, two_option_request("scope"))


@pytest.mark.parametrize(
    "a,b",
    [(1.5, -0.5), (0.5, 0.4), (0.7, 0.7), (True, 0), ("0.5", "0.5"), (None, 1)],
    ids=["out-of-range", "sum-below-one", "sum-above-one", "bool", "strings", "none"],
)
def test_decode_rejects_invalid_probabilities(a, b):
    with pytest.raises(ValueError, match="Invalid probabilities: scope"):
        decode({"answers": {"scope": choice("a", a, b)}}, two_option_request("scope"))


def test_decode_rejects_a_selection_that_is_not_the_argmax():
    with pytest.raises(ValueError, match="Selected option is not an argmax"):
        decode({"answers": {"scope": choice("a", 0.4, 0.6)}}, two_option_request("scope"))


def full_request_and_answers(**overrides):
    text = "UNRATE was higher in June 2020 than in May 2020."
    request = build_request(text, [{"series_id": "UNRATE"}], "2020-07-15", "UTC")
    selections = {"scope": "single", "metric0": "UNRATE", "metric1": "none",
                  "period_count": "two", "calculation": "compare_level", **overrides}
    answers = {}
    for key, question in request["questions"].items():
        options = question["criteria"]
        picked = selections.get(key, "none" if "none" in options else next(iter(options)))
        answers[key] = {"type": "choice", "choice": picked,
                        "probabilities": {name: float(name == picked) for name in options}}
    return request, answers


def test_decode_derives_calculation_fields_and_maps_metric_options():
    request, answers = full_request_and_answers(calculation="change_yoy")
    answers["calculation"]["probabilities"] = {
        name: 0.0 for name in request["questions"]["calculation"]["criteria"]}
    answers["calculation"]["probabilities"]["change_yoy"] = 1.0
    frame = decode({"answers": answers}, request)
    for key, value in {"form": "change", "view0": "yoy", "view1": "level",
                       "aggregation": "observation"}.items():
        assert frame["decisions"][key] == {
            "choice": value, "probability": 1.0, "derived_from": "calculation"}
    assert frame["scope"] == "single"
    assert frame["metric0"] == ["UNRATE"]
    assert frame["metric1"] == []


def test_decode_keeps_a_tied_argmax_and_reports_its_probability():
    request, answers = full_request_and_answers()
    options = request["questions"]["relation"]["criteria"]
    answers["relation"]["choice"] = "higher"
    answers["relation"]["probabilities"] = {
        name: 0.5 if name in ("higher", "lower") else 0.0 for name in options}
    frame = decode({"answers": answers}, request)
    assert frame["decisions"]["relation"] == {"choice": "higher", "probability": 0.5}


@pytest.mark.parametrize("period_count,active", [("none", 0), ("one", 1), ("two", 2), ("more", 2)])
def test_decode_activates_zero_one_or_two_periods_and_falls_back_to_two_for_more(
        period_count, active):
    request, answers = full_request_and_answers(period_count=period_count)
    frame = decode({"answers": answers}, request)
    assert frame["extraction"]["active_periods"] == active


# --- normalize_period -------------------------------------------------------


def meta_for(sid):
    return {**CATALOG["series"][sid], "id": sid}


@pytest.mark.parametrize(
    "sid,expected",
    [("GDP", "2020Q4"), ("UNRATE", "2020-12"), ("GDPA", "2020"), ("DGS10", "2020-12-31")],
)
def test_end_of_year_maps_to_each_frequencys_year_end_label(sid, expected):
    source = {"kind": "year_end", "period": "2020"}
    assert normalize_period(source, meta_for(sid)) == expected


@pytest.mark.parametrize(
    "sid,day,expected",
    [
        ("UNRATE", "2020-05-01", "2020-05"),         # monthly first-of-month
        ("UNRATE", "2020-05-15", "2020-05-15"),      # mid-month day is not snapped
        ("GDP", "2020-04-01", "2020Q2"),             # quarter-start day -> quarter label
        ("GDP", "2020-01-01", "2020Q1"),
        ("GDP", "2020-10-01", "2020Q4"),
        ("GDP", "2020-05-01", "2020-05-01"),         # not a quarter start
        ("GDP", "2020-04-02", "2020-04-02"),
        ("GDPA", "2020-01-01", "2020"),              # annual observation day -> year
        ("GDPA", "2020-06-30", "2020-06-30"),        # not the observation day
        ("FYFSD", "2020-09-30", "2020"),             # reviewed fiscal calendar day
        ("FYFSD", "2020-01-01", "2020-01-01"),       # observation_day equality fails
        ("FYFSD", "1970-09-30", "1970-09-30"),       # before reviewed first year: kept, no raise
        ("DGS10", "2020-05-04", "2020-05-04"),       # daily keeps the exact day
    ],
)
def test_daily_source_dates_are_converted_only_when_they_are_the_exact_observation_day(
        sid, day, expected):
    assert normalize_period({"kind": "day", "period": day}, meta_for(sid)) == expected


@pytest.mark.parametrize(
    "kind,period,expected",
    [("month", "2020-05", "2020-05"), ("quarter", "2020Q2", "2020Q2"),
     ("year", "2020", "2020"), ("fiscal_year", "2018", "2018")],
)
def test_other_source_kinds_reuse_production_period_parsing(kind, period, expected):
    assert normalize_period({"kind": kind, "period": period}, meta_for("UNRATE")) == expected


# --- compile_frame / eligibility scaffolding ---------------------------------


DEFAULTS = dict(
    scope="single", form="compare", aggregation="observation", view0="level",
    view1="level", calculation="compare_level", metric0="UNRATE", metric1="none",
    period_count="two", comparison_target="p1", relation="higher",
    amount_comparator="none", change_direction="none", change_baseline="none",
    implicit_amount="none", definition_fit="yes",
)


def src(period, kind="month", text=None):
    return {"status": "resolved", "period": period, "kind": kind,
            "source_span": {"text": text or period}}


def build(decisions=None, periods=("2020-05", "2020-06"), metric0=("UNRATE",), metric1=(),
          quantity=None, unit="none", unit_span=None, claim="Unrated claim.",
          weak=None, extraction=None, used=(), explicit=(), candidates=None):
    """Return (frame, request) for hand-built Jev selections."""
    chosen = {**DEFAULTS, **(decisions or {})}
    d = {key: {"choice": value, "probability": (weak or {}).get(key, 1.0)}
         for key, value in chosen.items()}
    ext = {
        "status": "decoded", "issues": [], "used_components": list(used),
        "periods": [p if isinstance(p, dict) else src(p) for p in periods],
        "quantity": quantity, "scale": "1", "unit": unit, "unit_span": unit_span,
    }
    ext.update(extraction or {})
    frame = {"decisions": d, "extraction": ext, "metric0": list(metric0),
             "metric1": list(metric1), "unit": unit, "scope": chosen["scope"],
             "quantity": quantity, "scale": "1", "source_dates": []}
    selected = set(metric0) | set(metric1)
    request = {"state": {
        "claim": claim, "reference_date": REFERENCE,
        "user_explicit_series_ids": list(explicit),
        "series_candidates": {sid: {} for sid in (candidates if candidates is not None else selected)},
    }}
    return frame, request


def compiled_for(**kwargs):
    frame, request = build(**kwargs)
    return compile_frame(frame, request)


def check_of(compiled):
    assert compiled["status"] == "constructed", compiled
    return compiled["claim"]["verification_check"]


def unresolved(reason):
    return {"status": "unresolved_selection", "reason": reason, "claim": None}


# --- compile_frame: early exits ----------------------------------------------


@pytest.mark.parametrize("decisions,status,reason", [
    ({"scope": "causal"}, "unsupported_scope", "causal"),
    ({"scope": "multiple"}, "unsupported_scope", "multiple"),
    ({"form": "other"}, "unsupported_calculation", "calculation_not_supported"),
])
def test_unsupported_scope_or_form_is_reported_without_a_claim(decisions, status, reason):
    assert compiled_for(decisions=decisions) == {
        "status": status, "reason": reason, "claim": None}


def test_missing_metric_selection_is_unresolved():
    assert compiled_for(metric0=()) == unresolved("metric")
    cross = {"form": "cross", "comparison_target": "p0"}
    assert compiled_for(decisions=cross, metric0=("UNRATE",), metric1=()) == unresolved("metric")


def test_undecoded_extraction_reports_its_issues_in_order():
    result = compiled_for(extraction={"status": "unresolved", "issues": ["p0 missing", "p1 missing"]})
    assert result == unresolved("p0 missing; p1 missing")


def test_no_resolved_period_is_unresolved():
    unresolved_period = {"status": "unresolved", "period": None, "kind": None, "source_span": None}
    assert compiled_for(periods=[unresolved_period]) == unresolved("period")


# --- compile_frame: compare / cross ------------------------------------------


@pytest.mark.parametrize("target,periods", [
    ("p1", ["2020-05", "2020-06"]),
    ("p0", ["2020-06", "2020-05"]),
])
def test_compare_orders_periods_so_the_target_is_last(target, periods):
    result = compiled_for(decisions={"comparison_target": target, "relation": "lower"})
    check = check_of(result)
    assert check["periods"] == periods
    assert check["operator"] == "lower"
    assert (result["claim"]["period_a"], result["claim"]["period_b"]) == (
        periods[0] + "-01", periods[1] + "-01")


def test_comparison_target_must_be_p0_or_p1():
    assert compiled_for(decisions={"comparison_target": "none"}) == unresolved("comparison role")
    cross = {"form": "cross", "comparison_target": "none"}
    assert compiled_for(decisions=cross, periods=["2020-05"], metric1=("FEDFUNDS",)) == unresolved(
        "comparison role")


def test_cross_target_p1_swaps_the_metrics_and_claim_series():
    cross = {"form": "cross", "calculation": "cross_level", "relation": "higher"}
    kept = compiled_for(decisions={**cross, "comparison_target": "p0"}, periods=["2020-05"],
                        metric1=("FEDFUNDS",))
    swapped = compiled_for(decisions={**cross, "comparison_target": "p1"}, periods=["2020-05"],
                           metric1=("FEDFUNDS",))
    assert check_of(kept)["left"]["series"] == ["UNRATE"]
    assert kept["claim"]["series_id"] == "UNRATE"
    assert check_of(swapped)["left"]["series"] == ["FEDFUNDS"]
    assert check_of(swapped)["right"]["series"] == ["UNRATE"]
    assert swapped["claim"]["series_id"] == "FEDFUNDS"
    assert swapped["claim"]["metric"] == CATALOG["series"]["FEDFUNDS"]["title"]


def test_compare_with_a_source_amount_would_discard_it_and_is_unresolved():
    assert compiled_for(quantity="2") == unresolved("would discard source amount")
    cross = {"form": "cross", "comparison_target": "p0"}
    assert compiled_for(decisions=cross, periods=["2020-05"], metric1=("FEDFUNDS",),
                        quantity="2") == unresolved("would discard source amount")


def test_compare_without_a_stated_relation_has_no_operator():
    assert compiled_for(decisions={"relation": "none"}) == unresolved("operator")


@pytest.mark.parametrize("relation", ["higher", "lower", "same"])
def test_compare_relation_becomes_the_check_operator(relation):
    assert check_of(compiled_for(decisions={"relation": relation}))["operator"] == relation


# --- compile_frame: year-over-year endpoints ---------------------------------


YOY = {"aggregation": "year_over_year_endpoints", "calculation": "prior_year_level"}


@pytest.mark.parametrize("direction,operator", [
    ("increase", "higher"), ("decrease", "lower"), ("unchanged", "same")])
def test_prior_year_level_adds_the_year_earlier_operand_and_maps_direction(direction, operator):
    result = compiled_for(decisions={**YOY, "change_direction": direction}, periods=["2020-05"])
    check = check_of(result)
    assert check["periods"] == ["2019-05", "2020-05"]
    assert check["operator"] == operator
    assert check["direction"] == (-1 if direction == "decrease" else 1)


def test_prior_year_level_needs_exactly_one_period_and_a_direction():
    two = compiled_for(decisions={**YOY, "change_direction": "increase"})
    assert two == unresolved("year-earlier operands")
    assert compiled_for(decisions={**YOY, "change_direction": "none"},
                        periods=["2020-05"]) == unresolved("operator")


def test_prior_year_level_on_a_non_monthly_period_raises_the_shift_error():
    with pytest.raises(ValueError, match="requires monthly data"):
        compiled_for(decisions={**YOY, "change_direction": "increase"},
                     metric0=("GDP",), periods=["2020Q2"])


# --- compile_frame: annual mean ----------------------------------------------


ANNUAL = {"aggregation": "annual_mean", "calculation": "annual_mean"}


def years(*values):
    return [src(v, kind="year") for v in values]


def test_annual_mean_claims_are_ordered_chronologically_with_the_relation_flipped_to_match():
    straight = compiled_for(decisions={**ANNUAL, "comparison_target": "p1", "relation": "higher"},
                            periods=years("2019", "2020"))
    claim = straight["claim"]
    assert (claim["period_a"], claim["period_b"], claim["operator"]) == (
        "2019-01-01", "2020-01-01", "higher")
    assert claim["aggregation"] == ANNUAL_MEAN
    assert claim["verification_check"] is None
    assert straight["calendar_notes"] == []

    # "2019 was higher than 2020" stated out of order is "2020 lower than 2019".
    reversed_ = compiled_for(decisions={**ANNUAL, "comparison_target": "p1", "relation": "higher"},
                             periods=years("2020", "2019"))["claim"]
    assert (reversed_["period_a"], reversed_["period_b"], reversed_["operator"]) == (
        "2019-01-01", "2020-01-01", "lower")


@pytest.mark.parametrize("target,relation,stated,expected", [
    # (operator, period_a, period_b) always has period_a earlier than period_b.
    ("p1", "higher", ("2019", "2020"), ("higher", "2019-01-01", "2020-01-01")),
    ("p1", "lower", ("2019", "2020"), ("lower", "2019-01-01", "2020-01-01")),
    ("p0", "higher", ("2019", "2020"), ("lower", "2019-01-01", "2020-01-01")),
    ("p0", "lower", ("2019", "2020"), ("higher", "2019-01-01", "2020-01-01")),
    ("p0", "same", ("2019", "2020"), ("unchanged", "2019-01-01", "2020-01-01")),
    ("p1", "same", ("2020", "2019"), ("unchanged", "2019-01-01", "2020-01-01")),
])
def test_annual_mean_target_and_relation_tables(target, relation, stated, expected):
    result = compiled_for(
        decisions={**ANNUAL, "comparison_target": target, "relation": relation},
        periods=years(*stated))
    claim = result["claim"]
    assert (claim["operator"], claim["period_a"], claim["period_b"]) == expected


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(decisions={**ANNUAL, "form": "value", "calculation": "annual_mean"}),  # form
        dict(periods=years("2019")),                                               # one period
        dict(periods=[src("2019", kind="year"), src("2020-05", kind="month")]),    # not years
        dict(quantity="3"),                                                        # amount
        dict(metric0=("UNRATE", "PAYEMS")),                                        # alternatives
        dict(decisions={**ANNUAL, "view0": "yoy"}),                                # transform
        dict(decisions={**ANNUAL, "view0": "magnitude"}),                          # magnitude
    ],
    ids=["form", "one-period", "non-year", "amount", "alternatives", "yoy", "magnitude"],
)
def test_annual_mean_requires_two_years_of_one_plain_level_without_amount(kwargs):
    base = dict(decisions=ANNUAL, periods=years("2019", "2020"))
    base.update(kwargs)
    base["decisions"] = {**ANNUAL, **base["decisions"]}
    assert compiled_for(**base) == unresolved("annual mean shape")


def test_annual_mean_target_must_be_p0_or_p1():
    result = compiled_for(decisions={**ANNUAL, "comparison_target": "none"},
                          periods=years("2019", "2020"))
    assert result == unresolved("comparison role")


# --- compile_frame: value and change -----------------------------------------


@pytest.mark.parametrize("baseline,periods", [
    ("p0", ["2020-05", "2020-06"]),
    ("p1", ["2020-06", "2020-05"]),
])
def test_change_baseline_p0_keeps_and_p1_reverses_source_order(baseline, periods):
    result = compiled_for(
        decisions={"form": "change", "change_baseline": baseline, "amount_comparator": "more"},
        quantity="1")
    assert check_of(result)["periods"] == periods


def test_previous_month_baseline_prepends_the_prior_month_for_a_single_period():
    decisions = {"form": "change", "change_baseline": "previous_month", "amount_comparator": "less"}
    check = check_of(compiled_for(decisions=decisions, periods=["2020-01"], quantity="1"))
    assert check["periods"] == ["2019-12", "2020-01"]
    assert check["operator"] == "less"


@pytest.mark.parametrize("baseline,periods", [
    ("previous_month", ["2020-05", "2020-06"]),   # two stated periods: nothing to prepend
    ("none", ["2020-05", "2020-06"]),
    ("none", ["2020-06"]),
])
def test_unusable_change_baselines_are_unresolved(baseline, periods):
    decisions = {"form": "change", "change_baseline": baseline, "amount_comparator": "more"}
    assert compiled_for(decisions=decisions, periods=periods, quantity="1") == unresolved(
        "change baseline")


@pytest.mark.parametrize("form,comparator,operator", [
    ("value", "above", "above"), ("value", "below", "below"), ("value", "equal", "equal"),
    ("value", "about", "about"), ("change", "more", "more"), ("change", "less", "less"),
    ("change", "about", "about"),
])
def test_amount_comparator_becomes_the_check_operator(form, comparator, operator):
    decisions = {"form": form, "amount_comparator": comparator, "change_baseline": "p0"}
    periods = ["2020-05"] if form == "value" else ["2020-05", "2020-06"]
    check = check_of(compiled_for(decisions=decisions, periods=periods, quantity="5"))
    assert check["operator"] == operator
    assert check["quantity"] == "5"


@pytest.mark.parametrize("form,implicit,quantity,operator", [
    ("value", "zero_below", "0", "below"),
    ("value", "zero_above", "0", "above"),
    ("value", "binary_one", "1", "equal"),
])
def test_implicit_value_amounts_supply_the_quantity_and_operator(form, implicit, quantity, operator):
    result = compiled_for(decisions={"form": form, "implicit_amount": implicit}, periods=["2020-05"])
    check = check_of(result)
    assert (check["quantity"], check["operator"]) == (quantity, operator)
    assert result["claim"]["claimed_quantity"] == quantity


@pytest.mark.parametrize("implicit,quantity", [("double", "100"), ("half", "50")])
def test_doubling_and_halving_are_percent_changes_of_fixed_size(implicit, quantity):
    decisions = {"form": "change", "change_baseline": "p0", "implicit_amount": implicit,
                 "amount_comparator": "more"}
    check = check_of(compiled_for(decisions=decisions))
    assert (check["quantity"], check["measure"]) == (quantity, "percent")


@pytest.mark.parametrize("form,implicit", [
    ("value", "none"), ("value", "double"), ("value", "half"),
    ("change", "none"), ("change", "zero_below"), ("change", "binary_one"),
])
def test_implicit_amounts_that_do_not_fit_the_form_leave_the_quantity_unresolved(form, implicit):
    decisions = {"form": form, "implicit_amount": implicit, "change_baseline": "p0"}
    periods = ["2020-05"] if form == "value" else ["2020-05", "2020-06"]
    assert compiled_for(decisions=decisions, periods=periods) == unresolved("quantity")


@pytest.mark.parametrize("sid,unit,claim,measure", [
    ("UNRATE", "relative_percent", "Unemployment rose 2% from May to June.", "percent_or_pp"),
    ("UNRATE", "relative_percent", "Unemployment rose 2% in relative terms.", "percent"),
    ("UNRATE", "relative_percent", "Unemployment rose 2 percent.", "percent"),
    ("CPIAUCSL", "relative_percent", "CPI rose 2% from May to June.", "percent"),
    ("UNRATE", "percentage_points", "Unemployment rose 2 percentage points.", "pp"),
    ("UNRATE", "none", "Unemployment rose by 2.", "absolute"),
])
def test_change_measure_follows_the_source_unit_and_series_units(sid, unit, claim, measure):
    decisions = {"form": "change", "change_baseline": "p0", "amount_comparator": "more"}
    result = compiled_for(decisions=decisions, metric0=(sid,), quantity="2", unit=unit, claim=claim)
    assert check_of(result)["measure"] == measure
    assert result["claim"]["claimed_quantity_unit"] == measure


def test_value_form_never_reinterprets_percent_units_and_direction_follows_decrease():
    value = check_of(compiled_for(
        decisions={"form": "value", "amount_comparator": "above"}, periods=["2020-05"],
        quantity="5", unit="relative_percent", claim="Unemployment was above 5% in May 2020."))
    assert value["measure"] == "absolute"
    change = {"form": "change", "change_baseline": "p0", "amount_comparator": "more",
              "change_direction": "decrease"}
    assert check_of(compiled_for(decisions=change, quantity="1"))["direction"] == -1


@pytest.mark.parametrize("form,sid,period,comparator,operator", [
    # "measured" is not offered by the amount_comparator question; it is honoured
    # only for hand-built frames: exact "equal" for the Fed target-rate upper bound.
    ("value", "DFEDTARU", "2020-05-04", "measured", "equal"),
    ("value", "UNRATE", "2020-05", "measured", "about"),
    ("change", "DFEDTARU", ("2020-05-04", "2020-05-05"), "measured", "about"),
    ("value", "UNRATE", "2020-05", "gt", "above"),
    ("value", "UNRATE", "2020-05", "lt", "below"),
    ("change", "UNRATE", ("2020-05", "2020-06"), "gt", "more"),
    ("change", "UNRATE", ("2020-05", "2020-06"), "lt", "less"),
])
def test_legacy_comparator_aliases_in_hand_built_frames(form, sid, period, comparator, operator):
    periods = [period] if isinstance(period, str) else list(period)
    decisions = {"form": form, "amount_comparator": comparator, "change_baseline": "p0"}
    result = compiled_for(decisions=decisions, metric0=(sid,), periods=periods, quantity="5")
    assert check_of(result)["operator"] == operator


def test_weak_fields_list_only_required_low_probability_decisions():
    result = compiled_for(
        decisions={"relation": "higher"}, weak={"relation": 0.6, "implicit_amount": 0.1,
                                                "metric0": 0.64, "calculation": 0.65})
    assert result["weak_fields"] == ["metric0", "relation"]


def test_calendar_mismatch_is_noted_while_the_typed_check_is_still_built():
    result = compiled_for(metric0=("DGS30",), periods=["2020-05", "2020-06"])
    assert result["status"] == "constructed"
    assert result["calendar_notes"] == ["DGS30 needs a period matching its Daily frequency."]
    assert result["claim"]["period_a"] is None and result["claim"]["period_b"] is None
    assert check_of(result)["periods"] == ["2020-05", "2020-06"]


def test_resolved_relative_periods_are_carried_as_public_provenance():
    relative = {"status": "resolved", "period": "2020-06", "kind": "month",
                "source_span": {"text": "last month"}, "start": "2020-06-01", "end": "2020-06-30",
                "relative_anchor": {"expression": "last_month"}}
    result = compiled_for(periods=["2020-05", relative])
    assert result["claim"]["resolved_periods"] == [{
        "expression": "last month", "start": "2020-06-01", "end": "2020-06-30",
        "granularity": "month"}]


# --- eligibility -------------------------------------------------------------


def policy(frame_request, compiled=None):
    frame, request = frame_request
    compiled = compiled or compile_frame(frame, request)
    return eligibility(compiled, frame, request)


def issues(result):
    return [(i["kind"], i["detail"]) for i in result["issues"]]


def kinds(result):
    return {i["kind"] for i in result["issues"]}


def test_clean_selection_is_eligible_and_a_non_constructed_one_reports_its_reason():
    frame, request = build()
    assert policy((frame, request)) == {"eligible": True, "issues": []}
    assert issues(eligibility(unresolved("period"), frame, request)) == [("no_schema", "period")]
    scope = {"status": "unsupported_scope", "claim": None}
    assert issues(eligibility(scope, frame, request)) == [("unsupported_scope", "unsupported_scope")]


@pytest.mark.parametrize("fit,probability,blocked", [
    ("no", 1.0, True),
    ("yes", 0.5, True),
    ("yes", 0.6499, True),
    ("yes", 0.65, False),      # the threshold itself is accepted
    ("yes", 1.0, False),
])
def test_definition_fit_must_be_yes_with_probability_at_least_065(fit, probability, blocked):
    result = policy(build(decisions={"definition_fit": fit},
                          weak={"definition_fit": probability}))
    if blocked:
        assert issues(result) == [("definition", {"choice": fit, "probability": probability})]
        assert not result["eligible"]
    else:
        assert result == {"eligible": True, "issues": []}


def test_explicit_identifiers_cannot_be_substituted_or_expanded():
    assert kinds(policy(build(metric0=("FEDFUNDS",), explicit=["UNRATE"]))) == {"explicit_id"}
    expanded = build(metric0=("UNRATE", "PAYEMS"), explicit=["UNRATE"])
    assert kinds(policy(expanded)) == {"explicit_id"}
    assert policy(build(metric0=("UNRATE",), explicit=["UNRATE"]))["eligible"]


def test_selected_series_must_come_from_the_retrieval_context():
    result = policy(build(metric0=("UNRATE",), candidates=["FEDFUNDS"]))
    assert issues(result) == [("retrieval", "Selected series absent from retrieval context")]


CHANGE_PP = {"form": "change", "change_baseline": "p0", "amount_comparator": "more"}


@pytest.mark.parametrize("sid,unit,expected", [
    ("CPIAUCSL", "percentage_points", ["units", "source_unit"]),
    ("UNRATE", "percentage_points", []),
])
def test_percentage_point_changes_need_a_percent_valued_series(sid, unit, expected):
    result = policy(build(decisions=CHANGE_PP, metric0=(sid,), quantity="1", unit=unit))
    assert [k for k, _ in issues(result)] == expected
    if expected:
        assert result["issues"][0]["detail"] == (
            "Percentage points require a percentage-valued series")


def cross(view0="level", view1="level", left=("UNRATE",), right=("FEDFUNDS",), period="2020-05"):
    return build(
        decisions={"form": "cross", "comparison_target": "p0", "calculation": "cross_level",
                   "view0": view0, "view1": view1},
        periods=[period], metric0=left, metric1=right)


def test_cross_series_with_different_transforms_is_blocked():
    assert issues(policy(cross(view0="level", view1="yoy"))) == [
        ("units", "Cross-series transforms differ")]


@pytest.mark.parametrize("left,right,period", [
    (("UNRATE",), ("FEDFUNDS",), "2020-05"),     # same units
    (("GDP",), ("GFDEBTN",), "2020Q2"),          # billions vs millions of dollars
    (("JTSJOL",), ("UNEMPLOY",), "2020-05"),     # reviewed exception pair
])
def test_cross_series_level_units_that_match_or_are_reviewed_conversions_are_eligible(
        left, right, period):
    assert policy(cross(left=left, right=right, period=period)) == {
        "eligible": True, "issues": []}


@pytest.mark.parametrize("left,right,period", [
    (("UNRATE",), ("CPIAUCSL",), "2020-05"),     # percent vs index
    (("UNRATE",), ("PAYEMS",), "2020-05"),      # percent vs persons
])
def test_cross_series_level_units_without_a_reviewed_conversion_are_blocked(left, right, period):
    assert issues(policy(cross(left=left, right=right, period=period))) == [
        ("units", "Unreviewed cross-series conversion")]


def test_cross_series_yoy_skips_level_unit_comparison():
    result = policy(cross(view0="yoy", view1="yoy", left=("UNRATE",), right=("CPIAUCSL",)))
    assert "units" not in kinds(result)


def test_observations_after_the_reference_date_are_future():
    frame, request = build(periods=["2020-05", "2020-06"])
    request["state"]["reference_date"] = "2020-05-15"
    assert issues(policy((frame, request))) == [
        ("future", "Historical observations requested after reference date")]
    request["state"]["reference_date"] = "2020-06-01"
    assert policy((frame, request))["eligible"]


def test_annual_mean_for_an_incomplete_year_is_future():
    frame, request = build(decisions={**ANNUAL, "comparison_target": "p1"},
                           periods=years("2019", "2020"))
    request["state"]["reference_date"] = "2020-06-01"
    assert issues(policy((frame, request))) == [("future", "Annual mean year incomplete")]
    request["state"]["reference_date"] = "2020-12-31"
    assert policy((frame, request))["eligible"]
    request["state"]["reference_date"] = "2020-12-30"
    assert kinds(policy((frame, request))) == {"future"}


def test_calendar_incompatibility_is_reported_as_a_calendar_issue():
    result = policy(build(metric0=("DGS30",), periods=["2020-05", "2020-06"]))
    assert issues(result) == [("calendar", "DGS30 needs a period matching its Daily frequency.")]


@pytest.mark.parametrize("unit", ["basis_points", "unclear", "other"])
def test_unsupported_or_ambiguous_source_units_block(unit):
    assert issues(policy(build(unit=unit))) == [
        ("source_unit", "Unsupported or ambiguous source unit: " + unit)]


@pytest.mark.parametrize("unit,sid,message", [
    ("currency", "UNRATE", "Currency/native unit mismatch"),
    ("count", "UNRATE", "Count/native unit mismatch"),
    ("index_points", "UNRATE", "Index-point/native unit mismatch"),
    ("percentage_points", "CPIAUCSL", "Percentage points require a percentage-valued metric"),
    ("physical", "UNRATE", "Unreviewed physical unit"),
])
def test_source_units_must_fit_the_native_series_units(unit, sid, message):
    assert ("source_unit", message) in issues(policy(build(unit=unit, metric0=(sid,))))


@pytest.mark.parametrize("unit,sid", [
    ("currency", "GDP"), ("currency", "MSPUS"), ("count", "PAYEMS"), ("count", "HOUST"),
    ("index_points", "CPIAUCSL"), ("index_points", "SP500"), ("percentage_points", "UNRATE"),
    ("relative_percent", "UNRATE"),
])
def test_matching_source_and_native_units_are_eligible(unit, sid):
    frequency = CATALOG["series"][sid]["frequency_short"]
    periods = {"M": ["2020-05", "2020-06"], "Q": ["2020Q1", "2020Q2"],
               "D": ["2020-05-04", "2020-05-05"]}[frequency]
    assert policy(build(unit=unit, metric0=(sid,), periods=periods))["eligible"]


def test_percentage_points_on_a_yoy_transformed_metric_are_allowed():
    pair = build(decisions={"view0": "yoy"}, unit="percentage_points", metric0=("CPIAUCSL",),
                 periods=["2020-05", "2020-06"])
    assert "source_unit" not in kinds(policy(pair))


@pytest.mark.parametrize("sid,view,blocked", [
    ("GDP", "level", True), ("GDP", "yoy", False), ("UNRATE", "level", False)])
def test_relative_percent_on_a_level_threshold_needs_a_percent_native_unit(sid, view, blocked):
    pair = build(decisions={"form": "value", "amount_comparator": "above", "view0": view},
                 metric0=(sid,), periods=["2020-05"], quantity="5", unit="relative_percent")
    result = policy(pair)
    assert (("source_unit", "Percent/native level mismatch") in issues(result)) is blocked


@pytest.mark.parametrize("span,blocked", [
    ({"text": "barrels"}, False),
    ({"text": "Barrel"}, False),
    ({"text": "gallons"}, True),   # native unit is per barrel
    (None, True),
    ({}, True),
])
def test_physical_units_need_a_matching_word_in_both_the_span_and_native_unit(span, blocked):
    pair = build(metric0=("DCOILWTICO",), periods=["2020-05-04"], unit="physical", unit_span=span)
    result = policy(pair)
    assert (("source_unit", "Unreviewed physical unit") in issues(result)) is blocked
