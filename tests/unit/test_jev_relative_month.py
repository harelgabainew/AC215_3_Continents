# Resolving "last month" style dates.
"""Active Jev candidate/decoder/compiler checks; synthetic selections, no providers."""

from datetime import UTC, datetime

import pytest

from antagonist_ml.inference.grounding_compiler import (
    compile_frame,
    decode,
    eligibility,
)
from antagonist_ml.inference.jev_questions import build_request
from antagonist_ml.inference.literal_dates import candidates
from antagonist_ml.inference.model_extraction import (
    build_extraction_questions,
    decode_extraction,
)
from antagonist_ml.inference.time_resolution import time_context

TEXT = "UNRATE fell from May 2020 to last month."


def relative_rows(text, anchor="2020-07-15", zone="UTC"):
    return [row for row in candidates(text, reference_date=anchor, time_zone=zone).values()
            if row.get("relative_anchor")]


def answer_questions(questions, selections):
    """Valid deterministic fixture probabilities; no inference is simulated."""
    answers = {}
    for key, question in questions.items():
        options = question["criteria"]
        selected = selections.get(key, "none" if "none" in options else next(iter(options)))
        assert selected in options, (key, selected)
        answers[key] = {"type": "choice", "choice": selected,
                        "probabilities": {name: float(name == selected) for name in options}}
    return answers


def source_selections(questions, first="May 2020", second="last month"):
    return {
        "extract_p0_date": next(key for key, row in questions["extract_p0_date"]["criteria"].items()
                                if isinstance(row, dict) and row["text"] == first),
        "extract_p1_date": next(key for key, row in questions["extract_p1_date"]["criteria"].items()
                                if isinstance(row, dict) and row["text"] == second),
        "extract_quantity": "none",
    }


def compile_example(text=TEXT, sid="UNRATE", anchor="2020-07-15", zone="UTC"):
    request = build_request(text, [{"series_id": sid}], anchor, zone)
    choices = {
        **source_selections(request["questions"]),
        "scope": "single", "metric0": sid, "metric1": "none", "period_count": "two",
        "calculation": "compare_level", "comparison_target": "p1", "relation": "lower",
        "definition_fit": "yes",
    }
    answers = answer_questions(request["questions"], choices)
    frame = decode({"answers": answers}, request)
    compiled = compile_frame(frame, request)
    return request, answers, frame, compiled


def test_last_month_candidate_preserves_original_source_and_anchor():
    rows = candidates(TEXT, reference_date="2020-07-15", time_zone="UTC")
    assert [row["period"] for row in rows.values()] == ["2020-05", "2020-06"]
    row = relative_rows(TEXT)[0]
    assert TEXT[row["start"]:row["end"]] == row["text"] == "last month"
    assert row["kind"] == "month"
    assert row["relative_anchor"] == {
        "expression": "last_month", "reference_date": "2020-07-15", "time_zone": "UTC"}
    assert (row["calendar_start"], row["calendar_end"]) == ("2020-06-01", "2020-06-30")


@pytest.mark.parametrize("anchor,period,end", [
    ("2025-01-01", "2024-12", "2024-12-31"),
    ("2024-03-01", "2024-02", "2024-02-29"),
    ("2023-03-31", "2023-02", "2023-02-28"),
])
def test_calendar_boundaries(anchor, period, end):
    row = relative_rows("last month", anchor)[0]
    assert row["period"] == period
    assert row["calendar_start"] == period + "-01"
    assert row["calendar_end"] == end


@pytest.mark.parametrize("zone", ["UTC", "Asia/Jerusalem", "America/Los_Angeles"])
def test_explicit_local_reference_date_is_not_converted_again(zone):
    row = relative_rows("last month", "2024-03-01", zone)[0]
    assert row["period"] == "2024-02"
    assert row["relative_anchor"]["time_zone"] == zone


def test_omitted_reference_uses_one_timezone_local_submission_clock():
    now = datetime(2024, 3, 1, 0, 30, tzinfo=UTC)
    west = time_context(time_zone="America/Los_Angeles", now=now)
    east = time_context(time_zone="Asia/Jerusalem", now=now)
    assert relative_rows("last month", west.reference_date.isoformat(), west.time_zone)[0]["period"] == "2024-01"
    assert relative_rows("last month", east.reference_date.isoformat(), east.time_zone)[0]["period"] == "2024-02"


@pytest.mark.parametrize("text", [
    "last month of 2020", "last month in 2020", "last month before January 2020",
    "last month after January 2020", "last month ending June 15, 2020", "last month ago",
    "second last month", "second-to-last month", "third to last month", "last month of last year",
    "last month but one", "last month but two", "next-to-last month", "last month-end",
    "recently", "last week", "last year", "this month",
])
def test_unsupported_qualifiers_and_other_relative_phrases_are_not_guessed(text):
    assert not relative_rows(text)


def test_missing_anchor_never_uses_wall_clock():
    assert not any(row.get("relative_anchor") for row in candidates(TEXT).values())


@pytest.mark.parametrize("anchor,zone", [
    ("2020-02-30", "UTC"), ("not-a-date", "UTC"), ("2020-07-15", "not/a-zone"),
    ("2020-07-15", ""), ("0001-01-01", "UTC"),
])
def test_bad_context_and_calendar_underflow_are_explicit(anchor, zone):
    with pytest.raises((ValueError, KeyError, OverflowError)):
        candidates("last month", reference_date=anchor, time_zone=zone)


def test_literal_only_candidates_unchanged_even_at_year_one_anchor():
    text = "UNRATE fell from May 2020 to June 2020."
    assert candidates(text) == candidates(text, reference_date="0001-01-01", time_zone="UTC")


def test_repeated_relative_mentions_have_distinct_verbatim_spans():
    text = "Last Month and last month"
    rows = relative_rows(text)
    assert len(rows) == 2
    assert rows[0]["start"] < rows[0]["end"] < rows[1]["start"]
    assert [text[r["start"]:r["end"]] for r in rows] == ["Last Month", "last month"]


def test_candidate_bound_never_silently_truncates():
    assert len(candidates("; ".join(["last month"] * 250), reference_date="2020-07-15")) == 250
    with pytest.raises(ValueError):
        candidates("; ".join(["last month"] * 251), reference_date="2020-07-15")


def test_active_decoder_preserves_anchor_and_source_span():
    questions = build_extraction_questions(TEXT, "2020-07-15", "Asia/Jerusalem")
    answers = answer_questions(questions, source_selections(questions))
    frame = decode_extraction(answers, TEXT, "2020-07-15", "Asia/Jerusalem")
    assert frame["status"] == "decoded"
    assert [p["period"] for p in frame["periods"]] == ["2020-05", "2020-06"]
    relative = frame["periods"][1]
    assert relative["source_span"]["text"] == "last month"
    assert relative["relative_anchor"]["reference_date"] == "2020-07-15"
    assert relative["relative_anchor"]["time_zone"] == "Asia/Jerusalem"
    assert (relative["start"], relative["end"]) == ("2020-06-01", "2020-06-30")


def test_compiler_emits_native_check_and_existing_public_provenance():
    request, _, _, compiled = compile_example()
    assert compiled["status"] == "constructed"
    claim = compiled["claim"]
    assert claim["claim_text"] == request["state"]["claim"] == TEXT
    assert claim["verification_check"]["periods"] == ["2020-05", "2020-06"]
    assert claim["verification_check"]["operator"] == "lower"
    assert claim["resolved_periods"] == [{"expression": "last month", "start": "2020-06-01",
                                         "end": "2020-06-30", "granularity": "month"}]


def test_low_confidence_date_selection_still_blocks_eligibility():
    request, answers, _, _ = compile_example()
    key = "extract_p1_date"
    selected = answers[key]["choice"]
    answers[key]["probabilities"] = {name: 0.0 for name in request["questions"][key]["criteria"]}
    answers[key]["probabilities"].update({selected: 0.6, "unresolved": 0.4})
    frame = decode({"answers": answers}, request)
    compiled = compile_frame(frame, request)
    policy = eligibility(compiled, frame, request)
    assert not policy["eligible"]
    assert "confidence" in {issue["kind"] for issue in policy["issues"]}


def test_month_candidate_does_not_snap_to_daily_observation():
    request, _, frame, compiled = compile_example(TEXT.replace("UNRATE", "DGS30"), sid="DGS30")
    assert compiled["status"] == "constructed"
    assert compiled["claim"]["verification_check"]["periods"] == ["2020-05", "2020-06"]
    assert not eligibility(compiled, frame, request)["eligible"]


def test_last_month_does_not_guess_unsupported_month_before_operand():
    text = "UNRATE rose last month compared with the month before."
    request = build_request(text, [{"series_id": "UNRATE"}], "2020-07-15", "UTC")
    options = request["questions"]["extract_p0_date"]["criteria"]
    offered = {key: row for key, row in options.items() if isinstance(row, dict)}
    assert len(offered) == 1
    selected, option = next(iter(offered.items()))
    assert (option["text"], option["period"]) == ("last month", "2020-06")
    answers = answer_questions(request["questions"], {
        "scope": "single", "metric0": "UNRATE", "metric1": "none",
        "period_count": "two", "calculation": "compare_level",
        "comparison_target": "p0", "relation": "higher", "definition_fit": "yes",
        "extract_p0_date": selected, "extract_p1_date": "unresolved",
        "extract_quantity": "none",
    })
    frame = decode({"answers": answers}, request)
    assert frame["extraction"]["status"] == "unresolved"
    assert frame["source_dates"] == ["2020-06"]
    assert "p1: source date absent or unresolved" in frame["extraction"]["issues"]
    compiled = compile_frame(frame, request)
    assert compiled["claim"] is None
    assert compiled["status"] == "unresolved_selection"
    policy = eligibility(compiled, frame, request)
    assert not policy["eligible"]
    assert [issue["kind"] for issue in policy["issues"]] == ["no_schema"]
