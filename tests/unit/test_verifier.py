# Verifier verdicts and evidence links on synthetic numbers.
from decimal import Decimal

import pytest

from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier


@pytest.mark.parametrize(
    "operator,values,verdict",
    [
        ("higher", ("3.9", "4.1"), "SUPPORTED"),
        ("lower", ("3.9", "4.1"), "REFUTED"),
        ("unchanged", ("4.0", "4.00"), "SUPPORTED"),
        ("higher", ("4.0", "4.00"), "REFUTED"),
        ("lower", ("4.1", "3.9"), "SUPPORTED"),
        ("unchanged", ("3.9", "4.1"), "REFUTED"),
    ],
)
def test_exact_predicates_and_evidence_links(
    claim, observations, operator, values, verdict
):
    claim.operator = operator
    for o, value in zip(observations, values):
        o.value = value
    result = QuantitativeVerifier().verify(claim, list(reversed(observations)))
    assert result.verdict == verdict
    assert Decimal(result.calculation.result) == Decimal(values[1]) - Decimal(values[0])
    assert result.calculation.unit == "percentage points"
    assert result.calculation.evidence_ids == [o.observation_id for o in observations]
    assert result.observations == observations


@pytest.mark.parametrize(
    "field,value",
    [
        ("series_id", "CPIAUCSL"),
        ("units", "Index"),
        ("frequency", "Annual"),
        ("seasonal_adjustment", "Not Seasonally Adjusted"),
        ("geography", "California"),
        ("value", None),
        ("value", "101"),
        ("value", "-1"),
        ("date", "2024-07-01"),
        ("realtime_start", None),
        ("realtime_start", "not-a-date"),
        ("realtime_end", "2020-01-01"),
        ("acquired_at", "2026-10-16T00:00:00Z"),
    ],
)
def test_ineligible_evidence_never_gets_a_verdict(claim, observations, field, value):
    observations[1] = observations[1].model_copy(update={field: value})
    result = QuantitativeVerifier().verify(claim, observations)
    assert result.verdict == "INSUFFICIENT_EVIDENCE"
    assert result.calculation is None
    assert result.reasons


@pytest.mark.parametrize(
    "update",
    [
        {"period_a": "2024-06-01", "period_b": "2024-05-01"},
        {"period_a": "2024-06-01", "period_b": "2024-06-01"},
        {"period_a": "2024-05-02"},
        {"period_a": "1947-01-01"},
        {"period_b": None},
        {"operator": "relative_percent_change"},
        {"claimed_quantity": "2"},
        {"aggregation": "Annual average"},
        {"geography": "Canada"},
        {"unit": "Index"},
        {"unresolved_fields": ["period_a"]},
    ],
)
def test_invalid_interpretation_never_executes(claim, observations, update):
    result = QuantitativeVerifier().verify(
        claim.model_copy(update=update), observations
    )
    assert result.verdict not in ("SUPPORTED", "REFUTED")
    assert result.calculation is None


def test_missing_and_duplicate_evidence(claim, observations):
    for evidence in ([], observations[:1], observations + [observations[0]]):
        assert QuantitativeVerifier().verify(claim, evidence).calculation is None
    observations[1].observation_id = observations[0].observation_id
    assert QuantitativeVerifier().verify(claim, observations).calculation is None
