# Decoding quantities and periods from Jev output.
"""Jev model-extraction decoding: quantities, relative periods, answers and errors.

Offline: answers are synthetic one-hot selections and no model or provider runs.
test_jev_relative_month.py already pins the active ``last month`` path and the
happy-path decoder for two literal/relative dates; this file covers the numeric
normalizer, the relative-period arithmetic, malformed-answer handling and the
remaining decoder branches.
"""

from datetime import date

import pytest

from antagonist_ml.inference import model_extraction as me
from antagonist_ml.inference.model_extraction import (
    _component_questions,
    _span,
    _whole_words,
    build_extraction_questions,
    decode_extraction,
    normalize_quantity,
    quantity_candidates,
    source_tokens,
)
from tests.unit.test_jev_relative_month import answer_questions

TEXT = "Payrolls rose by 2 million jobs from May 2020 to June 2020."
ANCHOR, ZONE = "2020-07-15", "UTC"


# ------------------------------------------------------------ number normalization


@pytest.mark.parametrize("span,quantity,scale,scaled", [
    ("3.5%", "3.5", "1", "3.5"),
    ("-3.5%", "-3.5", "1", "-3.5"),
    ("5 %", "5", "1", "5"),
    ("$3.5", "3.5", "1", "3.5"),
    ("-$3.5", "-3.5", "1", "-3.5"),  # sign before the currency symbol
    ("$-3.5", "-3.5", "1", "-3.5"),
    ("+5", "5", "1", "5"),
    ("US$1,234.50", "1234.50", "1", "1234.50"),  # trailing zero precision is kept
    ("£2 million", "2", "1000000", "2000000"),
    ("€ 5", "5", "1", "5"),
    ("¥100", "100", "1", "100"),
    ("−3", "-3", "1", "-3"),  # unicode minus
    ("(5)", "5", "1", "5"),
    ("'5'", "5", "1", "5"),
    ("1234.", "1234", "1", "1234"),  # sentence period stripped
    ("0.0", "0.0", "1", "0.0"),
    ("1.5 million", "1.5", "1000000", "1500000.0"),
    ("1,000 thousand", "1000", "1000", "1000000"),
    ("two million", "2", "1000000", "2000000"),
    ("two  million", "2", "1000000", "2000000"),
    ("a million", "1", "1000000", "1000000"),
    ("a thousand", "1", "1000", "1000"),
    ("three hundred forty-two million", "342", "1000000", "342000000"),
    ("nine hundred ninety-nine thousand", "999", "1000", "999000"),
    ("two billion three million", "2003000000", "1", "2003000000"),  # explicit scale chain is summed
    ("twenty-one", "21", "1", "21"),
    ("forty five", "45", "1", "45"),
    ("one hundred and five", "105", "1", "105"),
    ("one hundred five", "105", "1", "105"),
    ("hundred", "100", "1", "100"),
    ("minus two", "-2", "1", "-2"),
    ("plus three", "3", "1", "3"),
    ("three point one four", "3.14", "1", "3.14"),
    ("point five", "0.5", "1", "0.5"),
    ("half", "0.5", "1", "0.5"),
    ("a quarter", "0.25", "1", "0.25"),
    ("one and a half", "1.5", "1", "1.5"),
])
def test_normalize_quantity_accepts_supported_syntax(span, quantity, scale, scaled):
    assert normalize_quantity(span) == {"quantity": quantity, "scale": scale, "scaled_quantity": scaled}


@pytest.mark.parametrize("span,message", [
    ("", "No numeric text"),
    ("   ", "No numeric text"),
    (".", "No numeric text"),
    ("1,23,456", "Invalid digit grouping"),
    ("minus", "Sign without numeric value"),
    ("positive", "Sign without numeric value"),
    ("and", "A conjunction is not a numeric value"),
    ("one and", "A conjunction is not a numeric value"),
    ("and one", "A conjunction is not a numeric value"),
    ("twelve three", "Ambiguous number-word sequence"),
    ("forty twenty", "Ambiguous number-word sequence"),
    ("two hundred hundred", "Invalid hundreds expression"),
    ("one thousand million", "Number-word scales must descend"),
    ("two million three billion", "Number-word scales must descend"),
    ("one point two point three", "Multiple decimal points"),
    ("three point", "Decimal words must name individual digits"),
    ("three point ten", "Decimal words must name individual digits"),
    ("2 million thousand", "Unsupported numeric word"),
    ("five million of", "Unsupported numeric word"),
    ("three quarters", "Unsupported numeric word"),
    ("1e5", "Unsupported numeric word"),
    ("NaN", "Unsupported numeric word"),
    ("inf", "Unsupported numeric word"),
    ("++5", "Unsupported numeric word"),
    ("12.5.3", "Unsupported numeric word"),
    ("5 percent", "Unsupported numeric word"),  # the unit word is selected separately
])
def test_normalize_quantity_rejects_unsupported_or_ambiguous_syntax(span, message):
    with pytest.raises(ValueError, match=message):
        normalize_quantity(span)


def test_whole_words_sums_descending_scales_and_rejects_bare_conjunctions():
    assert _whole_words([]) == 0
    assert _whole_words("one million two hundred thousand five".split()) == 1_200_005
    with pytest.raises(ValueError, match="conjunction"):
        _whole_words(["and"])


def test_quantity_candidates_enumerate_every_normalizable_span_with_source_offsets():
    options = quantity_candidates(TEXT)
    assert [(o["text"], o["quantity"], o["scaled_quantity"]) for o in options.values()] == [
        ("2", "2", "2"), ("2 million", "2", "2000000"), ("2020", "2020", "2020"), ("2020.", "2020", "2020")]
    for option in options.values():
        assert TEXT[option["start"]:option["end"]] == option["text"]
    assert list(options) == ["q0", "q1", "q2", "q3"]
    assert quantity_candidates("no numbers here") == {}


def test_quantity_candidates_refuse_to_truncate_when_over_254():
    # "twenty one" yields three normalizable spans per pair; 90 pairs exceed the 254 bound.
    with pytest.raises(ValueError, match="exceeds 254 candidates"):
        quantity_candidates("twenty one " * 90)
    assert len(quantity_candidates("twenty one " * 84)) == 252


def test_quantity_candidates_never_span_more_than_six_tokens():
    text = "one hundred and twenty one thousand five"  # seven tokens, a valid 121005
    assert normalize_quantity(text)["quantity"] == "121005"
    texts = [o["text"] for o in quantity_candidates(text).values()]
    assert "one hundred and twenty one thousand" in texts  # six tokens: accepted
    assert text not in texts  # seven tokens: not enumerated
    assert max(len(t.split()) for t in texts) == 6


def test_quantity_candidate_limit_is_exactly_254():
    # "twenty one" repeated yields three candidates per pair; "5 6" adds two more singles.
    at_limit = "twenty one " * 84 + "5 6"  # 252 + 2 = 254 candidates
    assert len(quantity_candidates(at_limit)) == 254
    with pytest.raises(ValueError, match="exceeds 254 candidates"):
        quantity_candidates(at_limit + " 7")  # 255th candidate


def test_whole_words_rejects_a_repeated_or_ascending_scale():
    for words in ("one million one million", "one thousand one thousand", "one thousand one million"):
        with pytest.raises(ValueError, match="Number-word scales must descend"):
            _whole_words(words.split())
        with pytest.raises(ValueError, match="Number-word scales must descend"):
            normalize_quantity(words)


# --------------------------------------------------------------- source helpers


def test_source_tokens_bounds():
    assert [t["text"] for t in source_tokens("UNRATE  rose\tfast")] == ["UNRATE", "rose", "fast"]
    assert len(source_tokens("w " * 254)) == 254
    with pytest.raises(ValueError, match="254 tokens"):
        source_tokens("w " * 255)
    source_tokens("a" * 8000)
    for bad in ("a" * 8001, "", "  \n", None, 5):
        with pytest.raises(ValueError, match="nonempty claim"):
            source_tokens(bad)


@pytest.mark.parametrize("reference", ["2020-02-30", "not-a-date", "2020/07/15"])
def test_component_questions_reject_an_invalid_reference_date(reference):
    with pytest.raises(ValueError):  # raised by date.fromisoformat; the message is CPython's
        _component_questions("UNRATE rose", reference, ZONE)


@pytest.mark.parametrize("zone", ["", "   ", None, 3])
def test_component_questions_require_a_time_zone_name(zone):
    with pytest.raises(ValueError, match="time-zone name is required"):
        _component_questions("UNRATE rose", ANCHOR, zone)


def test_choice_option_limit_is_enforced():
    assert me._choice("x", {str(i): "o" for i in range(255)})["type"] == "choice"
    for options in ({}, {str(i): "o" for i in range(256)}):
        with pytest.raises(ValueError, match="255-option limit"):
            me._choice("x", options)


@pytest.mark.parametrize("start,end,expected", [
    ("none", "none", None),
    ("t1", "t2", {"text": "rose by", "start": 9, "end": 16}),
    ("t2", "t2", {"text": "by", "start": 14, "end": 16}),
])
def test_span_selects_inclusive_token_range(start, end, expected):
    assert _span(start, end, source_tokens(TEXT), TEXT) == expected


@pytest.mark.parametrize("start,end,error,message", [
    ("t1", "none", ValueError, "Only one source-span boundary is absent"),
    ("none", "t1", ValueError, "Only one source-span boundary is absent"),
    ("t3", "t1", ValueError, "Reversed source-span boundaries"),
])
def test_span_rejects_inconsistent_boundaries(start, end, error, message):
    with pytest.raises(error, match=message):
        _span(start, end, source_tokens(TEXT), TEXT)


def test_span_boundary_past_the_last_token_raises_index_error():
    # Callers (decode_extraction) catch IndexError and downgrade it to a provenance issue.
    with pytest.raises(IndexError):
        _span("t0", "t999", source_tokens(TEXT), TEXT)


# ------------------------------------------------------------- relative periods


@pytest.mark.parametrize("anchor,mode,count,expected", [
    # days
    ("2024-03-31", "today", 0, ("day", "2024-03-31", "2024-03-31", "2024-03-31")),
    ("2024-01-01", "yesterday", 0, ("day", "2023-12-31", "2023-12-31", "2023-12-31")),
    ("2024-12-31", "tomorrow", 0, ("day", "2025-01-01", "2025-01-01", "2025-01-01")),
    ("2024-03-31", "days_ago", 45, ("day", "2024-02-15", "2024-02-15", "2024-02-15")),
    ("2024-03-31", "days_ahead", 366, ("day", "2025-04-01", "2025-04-01", "2025-04-01")),
    # ISO weeks run Monday..Sunday; a Sunday anchor belongs to the week that ends on it
    ("2024-03-31", "this_week", 0, ("week", None, "2024-03-25", "2024-03-31")),
    ("2024-01-02", "last_week", 0, ("week", None, "2023-12-25", "2023-12-31")),
    ("2024-12-31", "next_week", 0, ("week", None, "2025-01-06", "2025-01-12")),
    # months, including year rollover in both directions
    ("2024-03-31", "this_month", 0, ("month", "2024-03", "2024-03-01", "2024-03-31")),
    ("2024-01-02", "last_month", 0, ("month", "2023-12", "2023-12-01", "2023-12-31")),
    ("2024-12-31", "next_month", 0, ("month", "2025-01", "2025-01-01", "2025-01-31")),
    ("2024-03-31", "months_ago", 14, ("month", "2023-01", "2023-01-01", "2023-01-31")),
    ("2024-01-02", "months_ago", 14, ("month", "2022-11", "2022-11-01", "2022-11-30")),
    ("2024-12-31", "months_ahead", 10, ("month", "2025-10", "2025-10-01", "2025-10-31")),
    ("2024-03-31", "months_ago", 13, ("month", "2023-02", "2023-02-01", "2023-02-28")),
    ("2024-01-15", "months_ago", 11, ("month", "2023-02", "2023-02-01", "2023-02-28")),
    ("2024-03-15", "months_ago", 1, ("month", "2024-02", "2024-02-01", "2024-02-29")),  # leap February
    # quarters, including both rollovers
    ("2024-03-31", "this_quarter", 0, ("quarter", "2024Q1", "2024-01-01", "2024-03-31")),
    ("2024-01-02", "last_quarter", 0, ("quarter", "2023Q4", "2023-10-01", "2023-12-31")),
    ("2024-12-31", "last_quarter", 0, ("quarter", "2024Q3", "2024-07-01", "2024-09-30")),
    ("2024-12-31", "next_quarter", 0, ("quarter", "2025Q1", "2025-01-01", "2025-03-31")),
    ("2024-04-01", "this_quarter", 0, ("quarter", "2024Q2", "2024-04-01", "2024-06-30")),
    # years
    ("2024-06-30", "this_year", 0, ("year", "2024", "2024-01-01", "2024-12-31")),
    ("2024-01-02", "last_year", 0, ("year", "2023", "2023-01-01", "2023-12-31")),
    ("2024-12-31", "next_year", 0, ("year", "2025", "2025-01-01", "2025-12-31")),
    ("2024-06-30", "years_ago", 3, ("year", "2021", "2021-01-01", "2021-12-31")),
    ("2024-06-30", "years_ahead", 2, ("year", "2026", "2026-01-01", "2026-12-31")),
])
def test_relative_period_resolves_calendar_boundaries(anchor, mode, count, expected):
    kind, period, start, end = me._relative_period(date.fromisoformat(anchor), mode, count)
    assert (kind, period, start.isoformat(), end.isoformat()) == expected


@pytest.mark.parametrize("mode", ["unresolved", "none", "weekly", "last_decade"])
def test_relative_period_never_guesses_unknown_expressions(mode):
    with pytest.raises(ValueError, match="Unresolved relative expression"):
        me._relative_period(date(2024, 3, 31), mode, 0)


def test_month_helper_returns_period_and_inclusive_bounds():
    assert me._month(2023, 2) == ("2023-02", date(2023, 2, 1), date(2023, 2, 28))
    assert me._month(2024, 2)[2] == date(2024, 2, 29)


# --------------------------------------------------------- active decoder (dates)


def option_key(question, text):
    return next(k for k, v in question["criteria"].items() if isinstance(v, dict) and v["text"] == text)


def selections(questions, first=None, second=None, quantity=None, unit=None, unit_span=None):
    picks = {"extract_quantity": "none"}
    if first is not None:
        picks["extract_p0_date"] = first if first in ("none", "unresolved") else option_key(questions["extract_p0_date"], first)
    if second is not None:
        picks["extract_p1_date"] = second if second in ("none", "unresolved") else option_key(questions["extract_p1_date"], second)
    if quantity is not None:
        picks["extract_quantity"] = option_key(questions["extract_quantity"], quantity)
    if unit is not None:
        picks["extract_unit_concept"] = unit
    if unit_span is not None:
        for key, word in zip(("extract_unit_start", "extract_unit_end"), unit_span, strict=True):
            picks[key] = word if word == "none" else option_key(questions[key], word)
    return picks


def decode(text, active_periods=2, mutate=None, **kwargs):
    questions = build_extraction_questions(text, ANCHOR, ZONE)
    answers = answer_questions(questions, selections(questions, **kwargs))
    if mutate:
        mutate(answers)
    return decode_extraction(answers, text, ANCHOR, ZONE, active_periods)


def test_full_extraction_exact_result():
    result = decode(TEXT, first="May 2020", second="June 2020", quantity="2 million", unit="count",
                    unit_span=("jobs", "jobs"))
    jobs = TEXT.index("jobs")
    assert result["status"] == "decoded" and result["issues"] == [] and result["provenance_issues"] == []
    assert result["periods"] == [
        {"role": "p0", "status": "resolved", "kind": "month", "period": "2020-05", "start": None,
         "end": None, "source_span": {"text": "May 2020", "start": 37, "end": 45},
         "used_components": ["extract_p0_date"], "issues": []},
        {"role": "p1", "status": "resolved", "kind": "month", "period": "2020-06", "start": None,
         "end": None, "source_span": {"text": "June 2020", "start": 49, "end": 58},
         "used_components": ["extract_p1_date"], "issues": []},
    ]
    assert (result["quantity"], result["scale"], result["scaled_quantity"]) == ("2", "1000000", "2000000")
    assert result["quantity_span"] == {"text": "2 million", "start": 17, "end": 26}
    assert result["unit"] == "count" and result["unit_span"] == {"text": "jobs", "start": jobs, "end": jobs + 4}
    assert result["used_components"] == ["extract_p0_date", "extract_p1_date", "extract_quantity", "extract_unit_concept"]
    assert set(result["component_probabilities"].values()) == {1.0}
    assert set(result["raw_components"]) == set(build_extraction_questions(TEXT, ANCHOR, ZONE))


@pytest.mark.parametrize("text,first,second,expected", [
    ("Jobs grew from Q1 2020 to March 5, 2021.", "Q1 2020", "March 5, 2021", [
        ("quarter", "2020Q1"), ("day", "2021-03-05")]),
    ("Output rose in the first quarter of 2020 and in 2021.", "first quarter of 2020", "2021", [
        ("quarter", "2020Q1"), ("year", "2021")]),
])
def test_literal_candidates_carry_kind_and_period_but_no_calendar_bounds(text, first, second, expected):
    result = decode(text, first=first, second=second)
    assert result["status"] == "decoded"
    assert [(p["kind"], p["period"]) for p in result["periods"]] == expected
    # Only relative candidates (``last month``) supply calendar_start/end; literals leave bounds to the compiler.
    assert all(p["start"] is None and p["end"] is None and "relative_anchor" not in p for p in result["periods"])


def test_year_end_candidate_is_kept_distinct_from_a_whole_year():
    text = "GDP in 2020 vs the end of 2019."
    result = decode(text, first="2020", second="end of 2019")
    assert [(p["kind"], p["period"]) for p in result["periods"]] == [("year", "2020"), ("year_end", "2019")]
    assert result["status"] == "decoded" and result["issues"] == []


@pytest.mark.parametrize("active,count,components", [
    (0, 0, ["extract_quantity"]),
    (1, 1, ["extract_p0_date", "extract_quantity"]),
    (2, 2, ["extract_p0_date", "extract_p1_date", "extract_quantity"]),
])
def test_active_periods_limits_which_date_answers_are_used(active, count, components):
    result = decode(TEXT, active_periods=active, first="May 2020", second="June 2020")
    assert result["active_periods"] == active
    assert [p["period"] for p in result["periods"]] == ["2020-05", "2020-06"][:count]
    assert result["used_components"] == components
    assert result["status"] == "decoded"


@pytest.mark.parametrize("first,second,which", [
    ("none", "June 2020", 0), ("unresolved", "June 2020", 0),
    ("May 2020", "none", 1), ("May 2020", "unresolved", 1),
])
def test_absent_or_unresolved_selected_date_makes_extraction_unresolved(first, second, which):
    result = decode(TEXT, first=first, second=second)
    assert result["status"] == "unresolved"
    assert result["issues"] == [f"p{which}: source date absent or unresolved"]
    assert len(result["periods"]) == 1 and result["periods"][0]["role"] == f"p{1 - which}"
    assert result["used_components"][:2] == ["extract_p0_date", "extract_p1_date"]  # both were consulted


@pytest.mark.parametrize("first,second", [("June 2020", "May 2020"), ("May 2020", "May 2020")])
def test_dates_must_be_distinct_and_in_source_order(first, second):
    result = decode(TEXT, first=first, second=second)
    assert result["status"] == "unresolved"
    assert result["issues"] == ["Dates must remain distinct and in source order"]
    assert len(result["periods"]) == 2


# ------------------------------------------------------- active decoder (amounts)


def test_percent_amount_keeps_decimal_precision_and_unit_span_token():
    text = "UNRATE rose 3.50% from May 2020 to June 2020."
    result = decode(text, first="May 2020", second="June 2020", quantity="3.50%", unit="relative_percent",
                    unit_span=("3.50%", "3.50%"))
    assert (result["quantity"], result["scale"], result["scaled_quantity"]) == ("3.50", "1", "3.50")
    assert result["unit"] == "relative_percent"
    assert result["unit_span"] == {"text": "3.50%", "start": 12, "end": 17}
    assert result["status"] == "decoded"


def test_unit_concept_unclear_is_an_unresolved_issue_but_keeps_the_amount():
    result = decode(TEXT, first="May 2020", second="June 2020", quantity="2 million", unit="unclear")
    assert result["status"] == "unresolved" and result["issues"] == ["Amount unit unclear"]
    assert result["scaled_quantity"] == "2000000" and result["unit"] == "unclear"


@pytest.mark.parametrize("unit_span", [("jobs", "none"), ("none", "jobs"), ("from", "jobs")])
def test_inconsistent_unit_boundaries_only_cost_provenance(unit_span):
    result = decode(TEXT, first="May 2020", second="June 2020", quantity="2 million", unit="count", unit_span=unit_span)
    assert result["status"] == "decoded"
    assert result["unit_span"] is None
    assert result["provenance_issues"] == ["Unit span unresolved"]
    assert result["unit"] == "count"


def test_missing_unit_span_is_not_an_error():
    result = decode(TEXT, first="May 2020", second="June 2020", quantity="2 million", unit="count",
                    unit_span=("none", "none"))
    assert result["status"] == "decoded" and result["unit_span"] is None and result["provenance_issues"] == []


@pytest.mark.parametrize("text", [
    "Payrolls rose by $2 from May 2020 to June 2020.",
    "Payrolls rose by £-2 from May 2020 to June 2020.",
    "Payrolls rose 3% from May 2020 to June 2020.",
    "Payrolls rose 3 % from May 2020 to June 2020.",
    "Payrolls rose 3.5 percent from May 2020 to June 2020.",
    "Rates rose 2 percentage points from May 2020 to June 2020.",
    "Payrolls rose by 1,200 jobs from May 2020 to June 2020.",
])
def test_explicit_amount_cannot_be_silently_dropped(text):
    result = decode(text, first="May 2020", second="June 2020")  # quantity: none
    assert result["status"] == "unresolved"
    assert result["issues"] == [
        "An explicit numeric amount must not be discarded or replaced by an implicit operation"]
    assert result["quantity"] is None and result["unit"] is None


@pytest.mark.parametrize("text", [
    "Payrolls rose from May 2020 to June 2020.",
    "Payrolls did not change from May 2020 to June 2020.",
    "Payrolls doubled from May 2020 to June 2020.",
])
def test_no_amount_means_no_issue(text):
    result = decode(text, first="May 2020", second="June 2020")
    assert result["status"] == "decoded" and result["issues"] == []
    assert result["scale"] == "1" and "scaled_quantity" not in result


def test_selected_amount_text_must_be_normalizable(monkeypatch):
    # Candidates are pre-filtered, so a hand-built option exercises the normalization failure.
    questions = build_extraction_questions(TEXT, ANCHOR, ZONE)
    answers = answer_questions(questions, selections(questions, first="May 2020", second="June 2020",
                                                     quantity="2 million", unit="count"))
    questions["extract_quantity"]["criteria"][answers["extract_quantity"]["choice"]]["text"] = "2 gazillion"
    monkeypatch.setattr(me, "build_extraction_questions", lambda *args: questions)
    with pytest.raises(ValueError, match="Unsupported numeric word"):
        decode_extraction(answers, TEXT, ANCHOR, ZONE)


# ---------------------------------------------------- malformed answers (active)


def corrupt(key, edit):
    def apply(answers):
        edit(answers, key)
    return apply


def drop(answers, key):
    del answers[key]


def set_field(field, value):
    return lambda answers, key: answers[key].update({field: value})


def set_probabilities(mapping_edit):
    def edit(answers, key):
        answers[key]["probabilities"] = mapping_edit(dict(answers[key]["probabilities"]), answers[key]["choice"])
    return edit


MALFORMED = {
    "missing answer": drop,
    "wrong type": set_field("type", "text"),
    "unknown choice": set_field("choice", "d99"),
    "choice null": set_field("choice", None),
    "probabilities missing": set_field("probabilities", {}),
    "extra probability key": set_probabilities(lambda p, c: {**p, "d99": 0.0}),
    "dropped probability key": set_probabilities(lambda p, c: {k: v for k, v in p.items() if k != "none"}),
    "bool probability": set_probabilities(lambda p, c: {**p, c: True}),
    "nan probability": set_probabilities(lambda p, c: {**p, c: float("nan")}),
    "string probability": set_probabilities(lambda p, c: {**p, c: "1"}),
    "probability above one": set_probabilities(lambda p, c: {**p, c: 1.5}),
    "negative probability": set_probabilities(lambda p, c: {**p, c: -0.5}),
    "sum not one": set_probabilities(lambda p, c: {**p, c: 0.9}),
    "choice not argmax": set_probabilities(lambda p, c: {**p, c: 0.2, "none": 0.8} if c != "none" else {**p, c: 0.2, "unresolved": 0.8}),
}


@pytest.mark.parametrize("name", MALFORMED)
@pytest.mark.parametrize("key", ["extract_p0_date", "extract_quantity", "extract_unit_concept"])
def test_decode_extraction_rejects_malformed_selection(name, key):
    result = decode(TEXT, first="May 2020", second="June 2020", quantity="2 million", unit="count",
                    mutate=corrupt(key, MALFORMED[name]))
    assert result["status"] == "invalid_response"
    assert result["issues"] == [f"Malformed selection: {key}"]
    assert result["periods"] == [] and result["quantity"] is None


def test_tied_probabilities_are_accepted_but_stay_recorded():
    def tie(answers):
        key = "extract_p0_date"
        names = list(answers[key]["probabilities"])
        other = next(n for n in names if n != answers[key]["choice"])
        answers[key]["probabilities"] = {n: 0.5 if n in (answers[key]["choice"], other) else 0.0 for n in names}

    result = decode(TEXT, first="May 2020", second="June 2020", mutate=tie)
    assert result["status"] == "decoded"
    assert result["component_probabilities"]["extract_p0_date"] == 0.5
