# Percentage math and rounding; a zero or negative baseline abstains.
"""Independent arithmetic examples and evidence-boundary tests for new operations."""

from decimal import Decimal

import httpx
import pytest

from antagonist_api.observations import ObservationClient
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_ml.periods import ANNUAL_MEAN, observation_groups
from tests.reference.grounding import ClaimGrounder


def ground(text, candidate):
    result = ClaimGrounder().ground(text, [candidate])
    assert not result.unresolved_fields
    return result


@pytest.mark.parametrize(
    "text,a,b,verdict,result",
    [
        (
            "UNRATE increased by 5.13% from May 2024 to June 2024.",
            "3.9",
            "4.1",
            "SUPPORTED",
            "5.128205",
        ),
        (
            "UNRATE increased by 0.2 percent from May 2024 to June 2024.",
            "3.9",
            "4.1",
            "REFUTED",
            "5.128205",
        ),
        (
            "UNRATE decreased by 20 percent from May 2024 to June 2024.",
            "5",
            "4",
            "SUPPORTED",
            "-20",
        ),
        (
            "UNRATE increased by 0.13 percent from May 2024 to June 2024.",
            "8",
            "8.01",
            "SUPPORTED",
            "0.125",
        ),
        (
            "UNRATE decreased by 0.13 percent from May 2024 to June 2024.",
            "8",
            "7.99",
            "SUPPORTED",
            "-0.125",
        ),
        (
            "UNRATE increased by 1 percent from May 2024 to June 2024.",
            "4",
            "4",
            "REFUTED",
            "0",
        ),
    ],
)
def test_relative_percentage_and_rounding(
    candidate, observations, text, a, b, verdict, result
):
    claim = ground(text, candidate)
    for obs, value in zip(observations, (a, b)):
        obs.value = value
    answer = QuantitativeVerifier().verify(claim, observations)
    assert answer.verdict == verdict
    assert answer.calculation.result == result
    assert answer.calculation.unit == "percent change"
    assert "rounded half up" in answer.explanation


def test_zero_baseline_abstains(candidate, observations):
    claim = ground("UNRATE increased by 2% from May 2024 to June 2024.", candidate)
    observations[0].value = "0"
    answer = QuantitativeVerifier().verify(claim, observations)
    assert answer.reasons[0].code == "ZERO_BASELINE"
    assert answer.calculation is None


def test_negative_baseline_abstains(claim, observations):
    from antagonist_ml.catalog import CATALOG

    meta = CATALOG["series"]["T10Y2Y"]
    claim = claim.model_copy(
        update={
            "series_id": "T10Y2Y",
            "unit": meta["units"],
            "geography": meta["geography"],
            "transformation": "relative_percent_change",
        }
    )
    for obs, value in zip(observations, ("-1", "1")):
        obs.series_id, obs.value = "T10Y2Y", value
        for key in ("units", "frequency", "seasonal_adjustment", "geography"):
            setattr(obs, key, meta[key])
    assert (
        QuantitativeVerifier().verify(claim, observations).reasons[0].code
        == "NEGATIVE_BASELINE_UNSUPPORTED"
    )


def test_percentage_precision_limit(candidate, observations):
    claim = ground(
        "UNRATE increased by 5.1282051% from May 2024 to June 2024.", candidate
    )
    assert (
        QuantitativeVerifier().verify(claim, observations).reasons[0].code
        == "UNSUPPORTED_TRANSFORM"
    )


def test_year_over_year_is_same_month(candidate):
    claim = ground("UNRATE increased by 5% year-over-year in June 2024.", candidate)
    assert (claim.period_a, claim.period_b) == ("2023-06-01", "2024-06-01")
    assert claim.comparison_basis == "year_over_year"
    assert claim.transformation == "relative_percent_change"


def annual_rows(claim, observation):
    return [
        observation.model_copy(
            update={
                "date": period,
                "observation_id": period,
                "value": "3" if period.startswith("2023") else "6",
            }
        )
        for group in observation_groups(claim)
        for period in group
    ]


@pytest.mark.parametrize(
    "suffix,result,unit",
    [
        ("", "3", "percentage points"),
        (" by 100%", "100", "percent change"),
        (" by 3 percentage points", "3", "percentage points"),
    ],
)
def test_complete_annual_means(candidate, observations, suffix, result, unit):
    claim = ground(
        f"UNRATE annual average increased{suffix} from 2023 to 2024.", candidate
    )
    assert claim.aggregation == ANNUAL_MEAN
    answer = QuantitativeVerifier().verify(
        claim, list(reversed(annual_rows(claim, observations[0])))
    )
    assert answer.verdict == "SUPPORTED"
    assert answer.calculation.result == result and answer.calculation.unit == unit
    assert len(answer.calculation.evidence_ids) == 24
    assert "/ 12" in answer.calculation.expression


def test_repeating_means_compare_exactly(candidate, observations):
    claim = ground("UNRATE annual average increased from 2023 to 2024.", candidate)
    rows = annual_rows(claim, observations[0])
    for obs in rows:
        obs.value = "1"
    rows[-1].value = "1.0000001"
    answer = QuantitativeVerifier().verify(claim, rows)
    assert (
        answer.verdict == "SUPPORTED"
    )  # Difference is real, even when rounded display is zero.
    assert Decimal(answer.calculation.result) == 0
    assert "(12.0000001 / 12) > (12 / 12)" in answer.calculation.operation


@pytest.mark.parametrize(
    "corruption", ["missing", "duplicate", "null", "wrong_month", "mixed_vintage"]
)
def test_annual_incomplete_or_inconsistent_evidence(
    candidate, observations, corruption
):
    claim = ground("UNRATE annual average increased from 2023 to 2024.", candidate)
    rows = annual_rows(claim, observations[0])
    if corruption == "missing":
        rows.pop()
    if corruption == "duplicate":
        rows[-1] = rows[-2]
    if corruption == "null":
        rows[-1].value = None
    if corruption == "wrong_month":
        rows[-1].date = "2025-01-01"
    if corruption == "mixed_vintage":
        rows[-1].realtime_start = "2020-01-01"
    answer = QuantitativeVerifier().verify(claim, rows)
    assert answer.verdict == "INSUFFICIENT_EVIDENCE" and answer.calculation is None


def test_annual_fetch_uses_two_bounded_windows(monkeypatch, candidate):
    claim = ground("UNRATE annual average increased from 2023 to 2024.", candidate)
    calls = []

    def get(url, **kwargs):
        params = kwargs["params"]
        calls.append(params)
        year = params["observation_start"][:4]
        rows = [
            {
                "date": f"{year}-{month:02d}-01",
                "value": "4",
                "realtime_start": "2026-10-15",
                "realtime_end": "2026-10-15",
            }
            for month in range(1, 13)
        ]
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={
                "units": "lin",
                "count": 12,
                "observations": rows,
                "realtime_start": "2026-10-15",
                "realtime_end": "2026-10-15",
            },
        )

    monkeypatch.setattr("antagonist_api.observations.observation_get", get)
    assert len(ObservationClient("test").observations(claim)) == 24
    assert [(p["observation_start"], p["observation_end"]) for p in calls] == [
        ("2023-01-01", "2023-12-01"),
        ("2024-01-01", "2024-12-01"),
    ]
    assert all("frequency" not in p and p["units"] == "lin" for p in calls)
    assert calls[1]["realtime_start"] == "2026-10-15"


@pytest.mark.parametrize(
    "text",
    [
        "UNRATE annual average increased from 2023 to 2024 because of policy.",
        "UNRATE increased year over year in June 2024 and July 2024.",
        "UNRATE increased year over year in 2024-06-02.",
        "UNRATE annual total increased from 2023 to 2024.",
    ],
)
def test_no_silent_changes_to_claim_meaning(text, candidate):
    assert ClaimGrounder().ground(text, [candidate]).unresolved_fields
