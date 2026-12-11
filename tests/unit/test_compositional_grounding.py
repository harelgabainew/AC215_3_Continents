# Threshold and cross-series checks need valid sources.
"""New operation boundaries and inherited evidence safeguards."""

from unittest.mock import Mock

import pytest
from test_time_grounding import candidate_for

from antagonist_api.verification.compositional_verifier import verify_check
from antagonist_contracts import Observation
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import observation_day, required_observations
from tests.reference.analysis_pipeline import AnalysisPipeline
from tests.reference.composition import CompositionalGrounder
from tests.reference.grounding import ClaimGrounder


def grounded(text):
    check = CompositionalGrounder(CATALOG["series"]).ground(text)
    candidates = [candidate_for(sid) for sid in {sid for sid, _ in required_observations(check, CATALOG["series"])}]
    return ClaimGrounder().ground(text, candidates)


def evidence_for(claim, values):
    result = []
    for (sid, day), value in zip(required_observations(claim.verification_check, CATALOG["series"]), values):
        meta = CATALOG["series"][sid]
        result.append(Observation(observation_id=sid + ":" + day, series_id=sid, date=day, value=value,
                                  source="Synthetic unit test", acquired_at="2026-10-18T12:00:00Z",
                                  realtime_start="2026-10-18", realtime_end="2026-10-18",
                                  **{k: meta[k] for k in ("units", "provider", "frequency", "seasonal_adjustment", "geography")}))
    return result


def test_exact_threshold_does_not_round_to_a_decided_answer():
    claim = grounded("The 10-year Treasury yield was above 3.5% on June 1, 2018.")
    assert claim.verification_check.quantity == "3.5"
    assert verify_check(claim, evidence_for(claim, ["3.5"])).verdict == "REFUTED"


def test_threshold_and_cross_series_need_valid_provenance():
    for text, values in [("Unemployment was above 5% in June 2018.", ["6"]),
                         ("The 2-year Treasury yield was higher than the 10-year yield on June 1, 2018.", ["2", "3"])]:
        claim = grounded(text)
        rows = evidence_for(claim, values)
        rows[0].realtime_start = None
        result = verify_check(claim, rows)
        assert result.verdict == "INSUFFICIENT_EVIDENCE"
        assert result.reasons[0].code == "INVALID_PROVENANCE"


def test_corrupt_metadata_and_duplicate_ids_never_get_verdict():
    claim = grounded("Consumer sentiment was above 50 in June 2018.")
    rows = evidence_for(claim, ["100"])
    rows[0].units = "Wrong units"
    assert verify_check(claim, rows).reasons[0].code == "SEMANTIC_MISMATCH"
    assert verify_check(claim, rows + rows).reasons[0].code == "INVALID_EVIDENCE"


def test_gdp_threshold_and_signed_deficit_do_not_drop_meaning():
    claim = grounded("Real GDP grew at an annualized rate of more than 40% in the third quarter of 2018.")
    assert verify_check(claim, evidence_for(claim, ["3"])).verdict == "REFUTED"
    claim = grounded("The federal deficit exceeded $3 trillion in fiscal year 2018.")
    assert verify_check(claim, evidence_for(claim, ["5000000"])).verdict == "REFUTED"


def test_relative_change_never_uses_absolute_negative_baseline():
    claim = grounded("WTI crude rose more than 100% between June 1, 2018 and July 2, 2018.")
    result = verify_check(claim, evidence_for(claim, ["-1", "2"]))
    assert result.verdict == "INSUFFICIENT_EVIDENCE"
    assert result.reasons[0].code == "NEGATIVE_BASELINE_UNSUPPORTED"


def test_reviewed_fiscal_calendar_is_not_inferred_from_first_catalog_date():
    import pytest
    assert observation_day("FYFSD", "2020", CATALOG["series"]) == "2020-09-30"
    with pytest.raises(ValueError):
        observation_day("FYFSD", "1970", CATALOG["series"])


def test_cross_series_conversion_reports_the_actual_result_units():
    claim = grounded("Total public debt was larger than annual GDP in the fourth quarter of 2018.")
    rows = evidence_for(claim, ["20000", "30000000"])
    # Required observations are ordered GDP (billions), GFDEBTN (millions).
    result = verify_check(claim, rows)
    assert result.verdict == "SUPPORTED"
    assert result.calculation.result == "10000000000000"
    assert result.calculation.unit == "U.S. dollars"


@pytest.mark.parametrize(
    "text,series",
    [
        ("The 2-year Treasury yield was 10 percentage points higher than the 10-year yield on June 1, 2018.", ["DGS2", "DGS10"]),
        ("Unemployment was above 5% and below 10% in June 2018.", ["UNRATE"]),
        ("Consumer sentiment was 10 points higher in June 2018 than in May 2018.", ["UMCSENT"]),
        ("The 10-year Treasury yield was positive and above 5% on June 1, 2018.", ["DGS10"]),
    ],
)
def test_unsupported_quantities_cannot_be_dropped_to_decide_a_weaker_claim(text, series):
    retriever, observations = Mock(), Mock()
    retriever.retrieve.return_value = [candidate_for(sid) for sid in series]
    observations.observations.return_value = []
    result = AnalysisPipeline(retriever, observations).analyze(text).claim_results[0]
    assert result.claim.claim_text == text
    assert result.claim.unresolved_fields == ["interpretation"]
    assert result.verdict not in {"SUPPORTED", "REFUTED"}
    observations.observations.assert_not_called()
