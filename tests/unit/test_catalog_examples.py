# Every generated catalog example runs (the one parametrized test behind ~3,000 cases).
"""Every generated example must ground and execute, with synthetic numbers only."""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_contracts import Observation, SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.examples import labeled_examples
from tests.reference.grounding import ClaimGrounder


def candidate_for(series_id):
    meta = CATALOG["series"][series_id]
    return SeriesCandidate(
        series_id=series_id,
        chunk_id=series_id,
        score=0,
        score_type="synthetic test score",
        embedding_revision=CATALOG["embedding_revision"],
        **{
            key: meta[key]
            for key in (
                "title",
                "units",
                "frequency",
                "seasonal_adjustment",
                "provider",
            )
        },
    )


def synthetic_evidence(claim, values=("1", "2")):
    meta = CATALOG["series"][claim.series_id]
    return [
        Observation(
            observation_id=f"test:{period}",
            series_id=claim.series_id,
            date=period,
            value=value,
            source="Synthetic test fixture",
            acquired_at="2026-10-15T00:00:00Z",
            realtime_start="2026-10-15",
            realtime_end="2026-10-15",
            **{
                key: meta[key]
                for key in (
                    "units",
                    "provider",
                    "frequency",
                    "seasonal_adjustment",
                    "geography",
                )
            },
        )
        for period, value in zip((claim.period_a, claim.period_b), values)
    ]


EXAMPLES = list(labeled_examples())
GROUNDER = ClaimGrounder()


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["example_id"])
def test_every_catalog_example_executes_with_synthetic_evidence(example):
    expected = example["expected"]
    claim = GROUNDER.ground(example["text"], [candidate_for(expected["series_id"])])
    assert not claim.unresolved_fields
    for key, value in expected.items():
        assert getattr(claim, key) == value
    result = QuantitativeVerifier().verify(claim, synthetic_evidence(claim))
    assert result.verdict == (
        "SUPPORTED" if expected["operator"] == "higher" else "REFUTED"
    )
    assert result.calculation.result == "1"
    assert example["verdict"] is None and example["observations_fetched"] is False


def test_generated_file_matches_metadata_and_has_no_truth_labels():
    path = (
        Path(__file__).resolve().parents[2] / "ml/data/examples/fred_popular_1000.jsonl"
    )
    stored = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
    ]
    assert stored == EXAMPLES and len(stored) == 3000
    assert len({row["family_id"] for row in stored}) == 1000


@pytest.mark.parametrize(
    "series_id,text,values,verdict,unit",
    [
        (
            "UNRATE",
            "The U.S. unemployment rate increased by 0.2 percentage points from May 2024 to June 2024.",
            ("3.9", "4.1"),
            "SUPPORTED",
            "percentage points",
        ),
        (
            "UNRATE",
            "UNRATE increased by 0.3 percentage points from May 2024 to June 2024.",
            ("3.9", "4.1"),
            "REFUTED",
            "percentage points",
        ),
        (
            "PAYEMS",
            "The U.S. total nonfarm payroll employment increased by 200000 jobs from May 2024 to June 2024.",
            ("150000", "150200"),
            "SUPPORTED",
            "Thousands of Persons",
        ),
        (
            "PAYEMS",
            "PAYEMS decreased by 200 thousand persons from May 2024 to June 2024.",
            ("150200", "150000"),
            "SUPPORTED",
            "Thousands of Persons",
        ),
        (
            "CPIAUCSL",
            "The U.S. consumer price index increased by 0.2 index points from May 2024 to June 2024.",
            ("300", "300.2"),
            "SUPPORTED",
            "index points",
        ),
    ],
)
def test_unit_aware_amount_claims(series_id, text, values, verdict, unit):
    claim = GROUNDER.ground(text, [candidate_for(series_id)])
    assert not claim.unresolved_fields
    result = QuantitativeVerifier().verify(claim, synthetic_evidence(claim, values))
    assert result.verdict == verdict and result.calculation.unit == unit
    assert Decimal(result.calculation.result) == Decimal(values[1]) - Decimal(values[0])


@pytest.mark.parametrize(
    "text",
    [
        "The U.S. inflation rate increased from May 2024 to June 2024.",
        "U.S. employment increased from May 2024 to June 2024.",
        "CPIAUCSL increased by 2 percentage points from May 2024 to June 2024.",
        "PAYEMS increased by 0.2 index points from May 2024 to June 2024.",
        "GDP increased from May 2024 to June 2024.",
    ],
)
def test_semantic_traps_abstain(text):
    assert GROUNDER.ground(
        text, [candidate_for(key) for key in ("UNRATE", "PAYEMS", "CPIAUCSL", "GDP")]
    ).unresolved_fields
