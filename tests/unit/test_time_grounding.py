# Date handling: time zones, leap days, daylight saving.
"""Fixed-clock date semantics and conservative interpretation boundaries."""

from datetime import UTC, datetime
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from antagonist_contracts import AnalyzeRequest, SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.time_resolution import resolve_period, time_context
from tests.reference.analysis_pipeline import AnalysisPipeline
from tests.reference.grounding import ClaimGrounder


@pytest.fixture
def context():
    return time_context(now=datetime(2026, 10, 17, 12, tzinfo=UTC))


def candidate_for(series):
    meta = CATALOG["series"][series]
    return SeriesCandidate(
        series_id=series,
        title=meta["title"],
        units=meta["units"],
        frequency=meta["frequency"],
        seasonal_adjustment=meta["seasonal_adjustment"],
        provider="Test metadata",
        chunk_id=series + "#0",
        score=0,
        score_type="test",
        embedding_revision=CATALOG["embedding_revision"],
    )


@pytest.mark.parametrize(
    "text,start,end,kind",
    [
        ("today", "2026-10-17", "2026-10-17", "day"),
        ("yesterday", "2026-10-16", "2026-10-16", "day"),
        ("seven days ago", "2026-10-10", "2026-10-10", "day"),
        ("last week", "2026-10-05", "2026-10-11", "week"),
        ("last seven days", "2026-10-10", "2026-10-16", "rolling_days"),
        ("last month", "2026-09-01", "2026-09-30", "month"),
        ("last year", "2025-01-01", "2025-12-31", "year"),
        ("October 19, 2023", "2023-10-19", "2023-10-19", "day"),
        ("19 Oct. 2023", "2023-10-19", "2023-10-19", "day"),
        ("Sept 2024", "2024-09-01", "2024-09-30", "month"),
    ],
)
def test_date_resolution(context, text, start, end, kind):
    result = resolve_period(text, context)
    assert (str(result.start), str(result.end), result.granularity) == (
        start,
        end,
        kind,
    )


def test_clock_timezone_leap_day_and_year_boundaries():
    instant = datetime(2024, 3, 1, 0, 30, tzinfo=UTC)
    west = time_context(time_zone="America/Los_Angeles", now=instant)
    east = time_context(time_zone="Asia/Jerusalem", now=instant)
    assert str(west.reference_date) == "2024-02-29"
    assert str(east.reference_date) == "2024-03-01"
    assert str(resolve_period("last month", east).end) == "2024-02-29"
    new_year = time_context("2025-01-01", now=instant)
    assert str(resolve_period("last month", new_year).start) == "2024-12-01"
    assert new_year.reference_source == "user_supplied"


def test_dst_uses_local_calendar_days():
    context = time_context(
        time_zone="America/New_York",
        now=datetime(2026, 3, 9, 4, 30, tzinfo=UTC),
    )
    assert str(resolve_period("yesterday", context).start) == "2026-03-08"


@pytest.mark.parametrize(
    "options",
    [
        {"reference_date": "2024-02-30"},
        {"reference_date": "10/17/2026"},
        {"reference_date": 20261017},
        {"time_zone": "Mars/Olympus"},
        {"time_zone": "../UTC"},
    ],
)
def test_invalid_context_rejected(options):
    with pytest.raises(ValidationError):
        AnalyzeRequest(text="UNRATE rose yesterday.", **options)


@pytest.mark.parametrize("verb", ["rose", "fell", "went up", "went down"])
def test_synonyms_and_written_daily_dates(context, verb):
    claim = ClaimGrounder().ground(
        f"The 30-year Treasury yield {verb} from 19 Oct 2022 to October 19, 2023.",
        [candidate_for("DGS30")],
        context=context,
    )
    assert claim.series_id == "DGS30" and not claim.unresolved_fields
    assert (claim.period_a, claim.period_b) == ("2022-10-19", "2023-10-19")
    assert claim.operator == ("higher" if verb in ("rose", "went up") else "lower")


def test_original_treasury_dataset_wording(context):
    claim = ClaimGrounder().ground(
        "The 30-year Treasury yield was lower on October 19, 2023 than on October 19, 2022.",
        [candidate_for("DGS30")],
        context=context,
    )
    assert not claim.unresolved_fields
    assert claim.series_id == "DGS30" and claim.operator == "lower"


def test_relative_month_and_annual_resolution(context):
    grounder = ClaimGrounder()
    claim = grounder.ground(
        "UNRATE rose from August 2026 to last month.",
        [candidate_for("UNRATE")],
        context=context,
    )
    assert (claim.period_a, claim.period_b) == ("2026-08-01", "2026-09-01")
    annual = grounder.ground(
        "UNRATE annual average rose from 2024 to last year.",
        [candidate_for("UNRATE")],
        context=context,
    )
    assert (annual.period_a, annual.period_b) == ("2024-01-01", "2025-01-01")


@pytest.mark.parametrize(
    "text,series,message",
    [
        ("UNRATE is higher today than last month.", "UNRATE", "monthly, not daily"),
        ("DGS30 rose last week.", "DGS30", "comparison is ambiguous"),
        ("DGS30 rose over the last seven days.", "DGS30", "comparison is ambiguous"),
        ("DGS30 rose from last week to today.", "DGS30", "date range"),
        ("UNRATE rose from last month to this month.", "UNRATE", "has not finished"),
        (
            "UNRATE annual average rose from last year to this year.",
            "UNRATE",
            "has not finished",
        ),
    ],
)
def test_ambiguous_or_unfinished_period_never_fetches_numbers(
    context, text, series, message
):
    retriever, client = Mock(), Mock()
    retriever.retrieve.return_value = [candidate_for(series)]
    result = AnalysisPipeline(retriever, client).analyze(text, now=context.analyzed_at)
    assert message in result.claim_results[0].explanation
    assert result.claim_results[0].verdict is None
    assert result.claim_results[0].claim.resolved_periods
    client.observations.assert_not_called()


def test_today_never_substitutes_a_previous_observation(context):
    retriever, client = Mock(), Mock()
    retriever.retrieve.return_value = [candidate_for("DGS30")]
    client.observations.return_value = []
    result = AnalysisPipeline(retriever, client).analyze(
        "DGS30 is higher today than yesterday.", now=context.analyzed_at
    )
    claim = client.observations.call_args.args[0]
    assert (claim.period_a, claim.period_b) == ("2026-10-16", "2026-10-17")
    assert result.claim_results[0].verdict == "INSUFFICIENT_EVIDENCE"
    assert result.time_context.analyzed_at == context.analyzed_at


@pytest.mark.parametrize(
    "text",
    [
        "The U.S. youth unemployment rate rose from May 2024 to June 2024.",
        "The U.S. unemployment rate rose from May 2024 to June 2024 because of the president.",
        "The U.S. not seasonally adjusted unemployment rate fell from May 2024 to June 2024.",
        "UNRATE did not rise from May 2024 to June 2024.",
    ],
)
def test_new_forms_do_not_discard_qualifiers(context, text):
    assert (
        ClaimGrounder()
        .ground(text, [candidate_for("UNRATE")], context=context)
        .unresolved_fields
    )
