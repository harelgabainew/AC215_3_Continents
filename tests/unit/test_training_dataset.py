"""Real saved evidence and split invariants; offline and independent of artifacts."""

from fractions import Fraction
import pytest
from antagonist_ml.catalog import ROOT
from antagonist_ml.data.dataset import read_dataset, REJECT
from antagonist_ml.data.build_splits import audit_splits
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier


def dataset():
    return read_dataset(ROOT / "ml/data/training/series_selector_v1.jsonl")


def test_saved_dataset_has_real_evidence_and_independent_labels():
    rows = dataset()
    assert len(rows) == 288
    audit = audit_splits(rows)
    assert [audit[s]["count"] for s in ("train", "validation", "test")] == [192, 48, 48]
    for row in rows:
        assert row.origin == "synthetic"
        if row.expected_series == REJECT:
            assert (
                not row.observations
                and row.expected_claim is None
                and row.expected_verdict is None
            )
            continue
        values = {o.date: Fraction(o.value) for o in row.observations}
        a, b = values[row.expected_claim.period_a], values[row.expected_claim.period_b]
        holds = {"higher": b > a, "lower": b < a, "unchanged": b == a}[
            row.expected_claim.operator
        ]
        assert row.expected_verdict == ("SUPPORTED" if holds else "REFUTED")
        assert all(
            o.acquired_at
            and o.realtime_start
            and o.source == "FRED series/observations API"
            for o in row.observations
        )
        assert (
            QuantitativeVerifier().verify(row.expected_claim, row.observations).verdict
            == row.expected_verdict
        )


@pytest.mark.parametrize("kind", ["family", "wording", "evidence", "duplicate_id"])
def test_overlap_audit_detects_leakage(kind):
    rows = dataset()
    train = rows[0]
    test = next(
        r
        for r in rows
        if r.split == "test" and r.expected_series == train.expected_series
    )
    if kind == "family":
        test.family_id = train.family_id
    if kind == "wording":
        test.subject = train.subject
    if kind == "evidence":
        test.observations = train.observations
    if kind == "duplicate_id":
        test.example_id = train.example_id
    with pytest.raises(ValueError):
        audit_splits(rows)
