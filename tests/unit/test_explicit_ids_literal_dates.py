# Explicit series IDs and written dates in the claim.
"""Direct checks of explicit-series-ID spans and literal source-date candidates.

Offline: pure string parsing against a tiny in-memory catalog; no providers.
"""

import pytest

from antagonist_ml.inference.explicit_ids import (
    explicit_series_ids,
    explicit_series_mentions,
)
from antagonist_ml.inference.literal_dates import candidates

CATALOG_IDS = {"UNRATE": {}, "PCE": {}, "GDP": {}}


@pytest.mark.parametrize("text", [
    "The PCE price index increased 0.1 percent.",
    "Real gross domestic product (GDP) rose in 2024.",
    "Personal consumption expenditures (PCE) price index rose.",
])
def test_economic_abbreviations_are_not_deliberate_identifiers(text):
    assert explicit_series_ids(text, CATALOG_IDS) == []


@pytest.mark.parametrize("text", [
    "Real gross domestic product, series id: GDP, rose.",
    "Real gross domestic product (`GDP`) rose.",
    "The PCE price index (series id: GDP) rose.",
])
def test_explicit_syntax_keeps_definition_conflicts_visible(text):
    assert explicit_series_ids(text, CATALOG_IDS) == ["GDP"]


def mention(series_id, start, end, text, kind):
    return {"series_id": series_id, "start": start, "end": end, "text": text, "kind": kind}


# --- explicit_ids -----------------------------------------------------------


@pytest.mark.parametrize("bad", [None, b"UNRATE fell", 42, ["UNRATE"]])
def test_explicit_ids_require_raw_claim_text(bad):
    with pytest.raises(TypeError, match="raw claim text"):
        explicit_series_mentions(bad, CATALOG_IDS)
    with pytest.raises(TypeError):
        explicit_series_ids(bad, CATALOG_IDS)


def test_catalog_ids_that_collide_under_casefold_are_rejected():
    with pytest.raises(ValueError, match="collide"):
        explicit_series_mentions("(abc) rose", {"ABC": {}, "abc": {}})


@pytest.mark.parametrize(
    "text,expected",
    [
        ("(unrate) fell", mention("UNRATE", 1, 7, "unrate", "parenthesized")),
        ("see `Unrate` today", mention("UNRATE", 5, 11, "Unrate", "backticked")),
        ("Series ID: unrate fell", mention("UNRATE", 11, 17, "unrate", "series_id_label")),
        ("series id `UNRATE`", mention("UNRATE", 11, 17, "UNRATE", "backticked")),
        ("The unrate fell", mention("UNRATE", 4, 10, "unrate", "leading_id")),
        ("  gdp rose", mention("GDP", 2, 5, "gdp", "leading_id")),
    ],
)
def test_ids_match_case_insensitively_and_report_canonical_id_with_source_span(text, expected):
    found = explicit_series_mentions(text, CATALOG_IDS)
    assert found == [expected]
    assert text[expected["start"]:expected["end"]] == expected["text"]


@pytest.mark.parametrize(
    "text",
    [
        "(FOO) was high",
        "FOO fell",
        "In 2020 UNRATE fell",  # a bare id after other words is not syntax
        "unemployment (rate) fell",
    ],
)
def test_unknown_or_unmarked_tokens_are_not_series_mentions(text):
    assert explicit_series_mentions(text, CATALOG_IDS) == []


def test_mentions_are_in_source_order_and_ids_are_deduplicated():
    text = "UNRATE (UNRATE) vs `GDP` and (pce)"
    mentions = explicit_series_mentions(text, CATALOG_IDS)
    assert [(m["series_id"], m["kind"]) for m in mentions] == [
        ("UNRATE", "leading_id"),
        ("UNRATE", "parenthesized"),
        ("GDP", "backticked"),
        ("PCE", "parenthesized"),
    ]
    assert [m["start"] for m in mentions] == sorted(m["start"] for m in mentions)
    assert explicit_series_ids(text, CATALOG_IDS) == ["UNRATE", "GDP", "PCE"]


def test_reviewed_metric_phrase_suppresses_a_misleading_leading_token_only():
    # Depends on the live configs/metric_phrases.json containing "PCE inflation".
    # "PCE inflation" is a reviewed phrase that is not the PCE series itself.
    assert explicit_series_mentions("PCE inflation rose", CATALOG_IDS) == []
    # Explicit marker syntax stays explicit even inside such a phrase.
    assert explicit_series_ids("(PCE) inflation rose", CATALOG_IDS) == ["PCE"]
    # A leading token with no covering reviewed phrase is still recognized.
    assert explicit_series_ids("UNRATE inflation rose", CATALOG_IDS) == ["UNRATE"]


# --- literal_dates ----------------------------------------------------------


def rows(text):
    return [(h["kind"], h["period"], h["text"]) for h in candidates(text).values()]


@pytest.mark.parametrize(
    "text,expected",
    [
        ("May 2020", [("month", "2020-05", "May 2020")]),
        ("Sep 2020", [("month", "2020-09", "Sep 2020")]),
        ("2020-05", [("month", "2020-05", "2020-05")]),
        ("Q1 2020", [("quarter", "2020Q1", "Q1 2020")]),
        ("q4 2019", [("quarter", "2019Q4", "q4 2019")]),
        ("2020Q3", [("quarter", "2020Q3", "2020Q3")]),
        ("first quarter 2020", [("quarter", "2020Q1", "first quarter 2020")]),
        ("the fourth quarter of 2018", [("quarter", "2018Q4", "fourth quarter of 2018")]),
        ("fiscal year 2018", [("fiscal_year", "2018", "fiscal year 2018")]),
        ("end of 2019", [("year_end", "2019", "end of 2019")]),
        ("May 1st, 2020", [("day", "2020-05-01", "May 1st, 2020")]),
        ("1st May 2020", [("day", "2020-05-01", "1st May 2020")]),
        ("5 May 2020", [("day", "2020-05-05", "5 May 2020")]),
        ("May. 5 2020", [("day", "2020-05-05", "May. 5 2020")]),
        ("2020-05-05", [("day", "2020-05-05", "2020-05-05")]),
        ("in 1999, 2005 and 1850", [
            ("year", "1999", "1999"), ("year", "2005", "2005"), ("year", "1850", "1850")]),
    ],
)
def test_literal_forms_parse_to_one_normalized_candidate(text, expected):
    assert rows(text) == expected


def test_longer_explicit_forms_absorb_their_component_month_and_year():
    # No separate month/year candidates are emitted inside an explicit day.
    assert rows("on May 5, 2020 and in 2021") == [
        ("day", "2020-05-05", "May 5, 2020"),
        ("year", "2021", "2021"),
    ]


def test_candidate_ids_are_sequential_in_source_order_with_exact_spans():
    text = "UNRATE fell from June 2020 to May 2020."
    found = candidates(text)
    assert list(found) == ["d0", "d1"]
    assert [h["period"] for h in found.values()] == ["2020-06", "2020-05"]
    for h in found.values():
        assert text[h["start"]:h["end"]] == h["text"]
        assert "relative_anchor" not in h


def test_coordinated_months_and_quarters_share_the_trailing_year_without_year_guessing():
    assert rows("May and June 2020") == [
        ("month", "2020-05", "May"), ("month", "2020-06", "June 2020")]
    assert rows("from the first to the third quarter of 2020") == [
        ("quarter", "2020Q1", "first"), ("quarter", "2020Q3", "third quarter of 2020")]


# Current behavior, pinned exactly. The month leftover for "30 Feb 2020" and
# "2020-02-30" (the impossible day is dropped but the month part is kept) is an
# unreviewed side effect of overlapping patterns and may deserve a decision.
@pytest.mark.parametrize(
    "text,expected",
    [
        ("Feb 30, 2020", [("year", "2020", "2020")]),
        ("April 31st, 2020", [("year", "2020", "2020")]),
        ("Feb 29, 2021", [("year", "2021", "2021")]),
        ("2020-13-01", [("year", "2020", "2020")]),
        ("30 Feb 2020", [("month", "2020-02", "Feb 2020")]),
        ("2020-02-30", [("month", "2020-02", "2020-02")]),
    ],
)
def test_impossible_days_are_dropped_without_raising_leaving_only_the_valid_remainder(
        text, expected):
    assert rows(text) == expected


def test_leap_day_is_accepted_only_in_leap_years():
    assert rows("Feb 29, 2020") == [("day", "2020-02-29", "Feb 29, 2020")]
    assert not [k for k, _, _ in rows("Feb 29, 2021") if k == "day"]


def test_text_without_dates_has_no_candidates():
    assert candidates("Unemployment was low.") == {}


def test_equivalent_dates_keep_all_occurrences_without_splitting_choices():
    from antagonist_ml.inference.literal_dates import distinct_candidates
    text = "May 2024 (2024-05), June 2024, May 2025 and 2024-05-01."
    choices = list(distinct_candidates(text).values())
    assert [(c["kind"], c["period"]) for c in choices] == [
        ("month", "2024-05"), ("month", "2024-06"), ("month", "2025-05"), ("day", "2024-05-01")]
    assert [c["text"] for c in choices[0]["occurrences"]] == ["May 2024", "2024-05"]
    assert all(text[c["start"]:c["end"]] == c["text"] for c in choices[0]["occurrences"])
