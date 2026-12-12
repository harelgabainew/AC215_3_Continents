"""Offline controls for bounded range grounding and source-specific feedback.

Synthetic choices test execution safeguards, not live language-model accuracy.
"""

from types import SimpleNamespace

import pytest

from antagonist_api.verification.compositional_verifier import verify_check
from antagonist_contracts import ClaimSpec
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import required_observations
from antagonist_ml.inference.grounding_compiler import (
    compile_frame,
    decode,
    eligibility,
)
from antagonist_ml.inference.jev_grounding import ground
from antagonist_ml.inference.jev_questions import build_request
from antagonist_ml.inference.time_resolution import time_context
from tests.argument_helpers import NOW, RECORDINGS, replay_pipeline
from tests.unit.test_compositional_verifier_edges import rows_for
from tests.unit.test_grounding_compiler_branches import build


def range_frame(kind="range_high", **kwargs):
    decisions = dict(form=kind, calculation=kind + "_level", range_bounds="inclusive",
                     range_ties="allowed")
    decisions.update(kwargs.pop("decisions", {}))
    return build(decisions=decisions, **kwargs)


def range_claim(**kwargs):
    frame, request = range_frame(**kwargs)
    compiled = compile_frame(frame, request)
    assert compiled["status"] == "constructed", compiled
    assert eligibility(compiled, frame, request)["eligible"]
    return ClaimSpec.model_validate(compiled["claim"])


@pytest.mark.parametrize("word,kind", [("highest", "range_high"), ("lowest", "range_low")])
@pytest.mark.parametrize("view,sid", [("level", "UNRATE"), ("yoy", "CPIAUCSL")])
def test_range_questions_decode_real_source_dates_and_complete_calculation(word, kind, view, sid):
    text = f"{sid} in June 2020 was {word} since March 2020, including the starting month."
    request = build_request(text, [{"series_id": sid}], "2021-01-01")
    q = request["questions"]
    dates = {value["period"]: key for key, value in q["extract_p0_date"]["criteria"].items()
             if isinstance(value, dict)}
    selected = dict(scope="single", metric0=sid, metric1="none", period_count="two",
                    calculation=kind + "_" + view, comparison_target="p0",
                    extract_p0_date=dates["2020-06"], extract_p1_date=dates["2020-03"],
                    extract_quantity="none", range_bounds="inclusive", range_ties="allowed",
                    definition_fit="yes")
    answers = {}
    for key, question in q.items():
        options = question["criteria"]
        value = selected.get(key, "none" if "none" in options else next(iter(options)))
        answers[key] = dict(type="choice", choice=value,
                            probabilities={k: float(k == value) for k in options})
    frame = decode({"answers": answers}, request)
    compiled = compile_frame(frame, request)
    assert eligibility(compiled, frame, request)["eligible"]
    check = compiled["claim"]["verification_check"]
    assert (check["kind"], check["left"]["transform"], check["periods"]) == (kind, view, ["2020-03", "2020-06"])


@pytest.mark.parametrize("target,periods", [("p0", ("2020-06", "2020-03")),
                                           ("p1", ("2020-03", "2020-06"))])
@pytest.mark.parametrize("boundary,first", [("inclusive", "2020-03-01"), ("exclusive", "2020-04-01")])
def test_range_orders_roles_and_preserves_boundary(target, periods, boundary, first):
    claim = range_claim(periods=periods, decisions=dict(comparison_target=target, range_bounds=boundary))
    days = required_observations(claim.verification_check, CATALOG["series"])
    assert days[0] == ("UNRATE", first)
    assert days[-1] == ("UNRATE", "2020-06-01")
    assert len(days) == (4 if boundary == "inclusive" else 3)


@pytest.mark.parametrize("kind,values", [("range_high", ["1", "9", "2", "5"]),
                                        ("range_low", ["9", "1", "8", "5"])])
def test_intermediate_extreme_refutes_even_when_endpoint_comparison_passes(kind, values):
    claim = range_claim(kind=kind, periods=("2020-03", "2020-06"))
    assert verify_check(claim, rows_for(claim, values)).verdict == "REFUTED"


@pytest.mark.parametrize("kind,values", [("range_high", ["1", "5", "5"]),
                                        ("range_low", ["9", "5", "5"])])
@pytest.mark.parametrize("ties,verdict", [("allowed", "SUPPORTED"), ("strict", "REFUTED")])
def test_range_tie_semantics_reach_the_existing_verifier(kind, values, ties, verdict):
    claim = range_claim(kind=kind, periods=("2020-03", "2020-05"), decisions=dict(range_ties=ties))
    assert verify_check(claim, rows_for(claim, values)).verdict == verdict


def test_missing_intervening_observation_cannot_be_ignored():
    claim = range_claim(periods=("2020-03", "2020-06"))
    rows = rows_for(claim, ["1", "9", "2", "5"])
    assert verify_check(claim, [rows[0], rows[2], rows[3]]).verdict == "INSUFFICIENT_EVIDENCE"


def test_year_over_year_range_uses_each_months_year_earlier_baseline():
    claim = range_claim(metric0=("CPIAUCSL",), periods=("2020-03", "2020-05"),
                        decisions=dict(view0="yoy", calculation="range_high_yoy"))
    days = required_observations(claim.verification_check, CATALOG["series"])
    assert [d for _, d in days] == ["2019-03-01", "2019-04-01", "2019-05-01", "2020-03-01", "2020-04-01", "2020-05-01"]
    assert verify_check(claim, rows_for(claim, ["100", "100", "100", "102", "109", "105"])).verdict == "REFUTED"


def test_exclusive_quarter_boundary_rolls_into_next_year():
    claim = range_claim(metric0=("GDP",), periods=("2019Q4", "2020Q2"), decisions=dict(range_bounds="exclusive"))
    assert claim.verification_check.periods == ["2020Q1", "2020Q2"]


@pytest.mark.parametrize("kwargs,reason", [
    ({"periods": ("2020-05",)}, "range periods"),
    ({"decisions": {"period_count": "more"}}, "range periods"),
    ({"decisions": {"comparison_target": "none"}}, "range periods"),
    ({"decisions": {"range_bounds": "unresolved"}}, "range boundary"),
    ({"decisions": {"range_ties": "unresolved"}}, "range ties"),
    ({"quantity": "3.8", "unit": "relative_percent"}, "range measure or amount"),
    ({"metric0": ("UNRATE", "UNRATENSA")}, "range measure or amount"),
    ({"extraction": {"scale": "1000"}}, "range measure or amount"),
    ({"decisions": {"view0": "magnitude"}}, "range measure or amount"),
    ({"periods": ("2020-06", "2020-05")}, "range calendar"),
    ({"periods": ("2020-05", "2020-05")}, "range calendar"),
    ({"periods": ("2010-01", "2020-01")}, "range calendar"),
    ({"metric0": ("DGS10",), "periods": ("2020-05-01", "2020-05-04")}, "range calendar"),
    ({"decisions": {"range_bounds": "exclusive"}}, "range calendar"),
])
def test_unsafe_range_shapes_never_become_factual_checks(kwargs, reason):
    frame, request = range_frame(**kwargs)
    compiled = compile_frame(frame, request)
    assert compiled["claim"] is None
    assert compiled["reason"] == reason
    assert not eligibility(compiled, frame, request)["eligible"]


@pytest.mark.parametrize("field", ["range_bounds", "range_ties", "comparison_target", "calculation"])
def test_existing_confidence_threshold_applies_to_required_range_choices(field):
    frame, request = range_frame(weak={field: 0.64})
    compiled = compile_frame(frame, request)
    assert compiled["status"] == "constructed"
    assert field in compiled["weak_fields"]
    assert not eligibility(compiled, frame, request)["eligible"]


def test_highest_cannot_silently_fall_back_to_endpoint_comparison():
    frame, request = range_frame(decisions=dict(form="compare", calculation="compare_level"))
    compiled = compile_frame(frame, request)
    assert compiled["status"] == "unsupported_calculation"
    assert compiled["reason"] == "range_calculation_required"


def test_bounded_role_retry_keeps_range_target_meaning():
    text = "UNRATE in June 2020 was highest since March 2020, including the starting month."
    stages = []
    def call(request, stage):
        stages.append(stage)
        if stage == "role_check":
            assert "highest/lowest" in request["questions"]["comparison_target"]["instructions"]
        choices = dict(scope="single", metric0="UNRATE", metric1="none", period_count="two",
                       calculation="range_high_level", comparison_target="p0", range_bounds="inclusive",
                       range_ties="allowed", definition_fit="yes", extract_quantity="none")
        answers = {}
        for key, q in request["questions"].items():
            options = q["criteria"]
            if key in {"extract_p0_date", "extract_p1_date"}:
                period = "2020-06" if key == "extract_p0_date" else "2020-03"
                choices[key] = next(k for k, v in options.items() if isinstance(v, dict) and v["period"] == period)
            value = choices.get(key, "none" if "none" in options else next(iter(options)))
            probabilities = {k: float(k == value) for k in options}
            if key == "comparison_target" and stage == "calculation":
                probabilities.update(p0=.6, none=.4)
            answers[key] = dict(type="choice", choice=value, probabilities=probabilities)
        return {"answers": answers}
    compiled, policy = ground(text, [SimpleNamespace(model_dump=lambda **_: {"series_id": "UNRATE"})],
                              time_context("2021-01-01"), {"submitted_text": text}, {"text": text},
                              {"source_context": {}}, call)
    assert stages == ["source", "calculation", "role_check"]
    assert policy["eligible"]
    assert compiled["claim"]["verification_check"]["periods"] == ["2020-03", "2020-06"]


@pytest.mark.parametrize("detail,expected", [
    ("period", "observation month or quarter and year"),
    ("p0: source date absent or unresolved; p1: source date absent or unresolved", "observation month or quarter and year"),
    ("range boundary", "starting month or quarter is included"),
    ("metric", "economic measure"),
    ("quantity", "numerical amount and its unit"),
    ("unrecognized private provider payload", "Clarify its measure, dates or calculation"),
])
def test_pipeline_preserves_specific_recorded_reason_without_echoing_provider_text(monkeypatch, detail, expected):
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    pipeline.grounder = lambda *args: ({"claim": None}, {"eligible": False,
        "issues": [{"kind": "no_schema", "detail": detail}]})
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    result = pipeline.analyze(text, reference_date="2026-10-18", now=NOW)
    reason = result.executions[0].reason
    assert expected in reason
    assert reason.count(expected) == 1
    assert "private provider payload" not in reason


@pytest.mark.parametrize("kind,detail,expected", [
    ("unsupported_scope", "continuous", "continuously increasing or decreasing"),
    ("unsupported_scope", "vintage", "historical-vintage"),
    ("unsupported_calculation", "range calendar", "2 to 120"),
    ("confidence", ["range_bounds"], "starting month or quarter is included"),
    ("confidence", ["extract_p0_date"], "observation month or quarter and year"),
    ("definition", {}, "qualifiers"),
    ("retrieval", "", "absent from the retrieved candidates"),
    ("future", "", "after the reference date"),
])
def test_feedback_explains_known_blockers(monkeypatch, kind, detail, expected):
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    pipeline.grounder = lambda *args: ({"claim": None}, {"eligible": False,
        "issues": [{"kind": kind, "detail": detail}]})
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    result = pipeline.analyze(text, reference_date="2026-10-18", now=NOW)
    assert expected in result.executions[0].reason
