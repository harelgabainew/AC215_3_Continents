# Range checks look at every point in the interval.
"""Full-interval checks, not endpoint shortcuts. All observations are synthetic."""

import pytest
from test_compositional_verifier_edges import claim_for, metric, rows_for

from antagonist_api.verification.compositional_verifier import (
    check_problem,
    verify_check,
)
from antagonist_contracts import VerificationCheck
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import required_observations


def claim(kind="range_high", ties="allowed", transform="level", periods=None):
    return claim_for(
        VerificationCheck(
            kind=kind,
            left=metric("CPIAUCSL", transform=transform),
            periods=periods or ["2024-01", "2024-03"],
            operator="higher" if kind == "range_high" else "lower",
            range_ties=ties,
        )
    )


@pytest.mark.parametrize(
    "kind,values,verdict",
    [
        ("range_high", ["100", "110", "105"], "REFUTED"),
        ("range_low", ["110", "100", "105"], "REFUTED"),
        ("range_high", ["100", "105", "110"], "SUPPORTED"),
        ("range_low", ["110", "105", "100"], "SUPPORTED"),
    ],
)
def test_interior_extreme_and_complete_interval(kind, values, verdict):
    c = claim(kind)
    result = verify_check(c, rows_for(c, values))
    assert result.verdict == verdict
    assert "all 3 periods" in result.explanation
    assert len(result.calculation.evidence_ids) == 3


@pytest.mark.parametrize(
    "ties,verdict", [("allowed", "SUPPORTED"), ("strict", "REFUTED")]
)
def test_exact_ties(ties, verdict):
    c = claim(ties=ties)
    assert verify_check(c, rows_for(c, ["100", "110", "110"])).verdict == verdict


def test_yoy_checks_every_baseline_and_missing_middle_abstains():
    c = claim(transform="yoy")
    assert len(required_observations(c.verification_check, CATALOG["series"])) == 6
    rows = rows_for(c, ["100", "100", "100", "102", "104", "103"])
    assert verify_check(c, rows).verdict == "REFUTED"
    assert (
        verify_check(c, rows[:1] + rows[2:]).reasons[0].code == "MISSING_OBSERVATIONS"
    )
    rows[1].value = None
    assert verify_check(c, rows).reasons[0].code == "MISSING_OBSERVATIONS"
    rows[1].value = "0"
    assert verify_check(c, rows).verdict == "INSUFFICIENT_EVIDENCE"


@pytest.mark.parametrize(
    "periods", [["2024-03", "2024-01"], ["2024-01", "2024-01"], ["2000-01", "2024-01"]]
)
def test_invalid_or_unbounded_intervals_fail_before_fetch(periods):
    assert check_problem(claim(periods=periods)) is not None
