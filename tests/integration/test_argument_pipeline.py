# Integration: a raw argument end to end with recorded Jev and FRED.
"""Raw arguments through production extraction, compilation and recorded FRED."""

import pytest
from fastapi.testclient import TestClient

from antagonist_api.main import create_app
from tests.argument_helpers import NOW, RECORDINGS, replay_pipeline


@pytest.mark.parametrize("stop", ["deadline", "budget", "lease", "cancel"])
@pytest.mark.parametrize("claim", [False, True])
def test_late_failure_keeps_finished_facts_but_never_bypasses_ownership(monkeypatch, stop, claim):
    from antagonist_api.jobs.repository import JobError
    from antagonist_api.orchestration import argument_pipeline
    from antagonist_api.preparation.repository import PreparationError

    error_type = PreparationError if claim else JobError

    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    verify = pipeline.verifier.verify
    clock = argument_pipeline.monotonic

    def after_first(*args, **kwargs):
        result = verify(*args, **kwargs)
        if stop == "deadline":
            monkeypatch.setattr(argument_pipeline, "monotonic", lambda: clock() + 1000)
        else:
            code = {"budget": "BUDGET_EXHAUSTED", "lease": "STALE_LEASE", "cancel": "CANCELLED"}[stop]
            def fail(*args, **kwargs):
                raise error_type(code)
            monkeypatch.setattr(pipeline, "context_resolver", fail)
        return result

    monkeypatch.setattr(pipeline.verifier, "verify", after_first)
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    if stop in {"lease", "cancel"}:
        with pytest.raises(error_type, match="STALE_LEASE" if stop == "lease" else "CANCELLED"):
            pipeline.analyze(text, reference_date="2026-10-18", now=NOW)
        return
    response = pipeline.analyze(text, reference_date="2026-10-18", now=NOW)
    assert [r.verdict for r in response.claim_results] == ["REFUTED"]
    assert [e.status for e in response.executions] == ["verified", "provider_error"]
    assert response.relationships[0].gate != "passed"


@pytest.mark.parametrize("claim", [False, True])
@pytest.mark.parametrize("code", ["BUDGET_EXHAUSTED", "STALE_LEASE", "CANCELLED"])
def test_extraction_preserves_durable_control_errors(monkeypatch, claim, code):
    from antagonist_api.jobs.repository import JobError
    from antagonist_api.preparation.repository import PreparationError

    error_type = PreparationError if claim else JobError
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)

    def fail(*args, **kwargs):
        raise error_type(code)

    monkeypatch.setattr(pipeline, "extractor", fail)
    with pytest.raises(error_type, match=code):
        pipeline.analyze("A bounded live claim.", now=NOW)


@pytest.mark.parametrize("case", list(RECORDINGS["graphs"]))
def test_recorded_end_to_end(case, monkeypatch):
    if case == "EDGE-047":
        # Archival November 4 replay, not a test of current relative-date choices.
        # Its frozen source response predates the last-month candidate. Keep the
        # original question/answer bytes strict; active-path regression coverage
        # is in test_jev_relative_month.py and the November 19 live receipt.
        from antagonist_ml.inference import literal_dates, model_extraction

        monkeypatch.setattr(
            model_extraction, "date_candidates",
            lambda text, **context: literal_dates.candidates(text),
        )
    pipeline, provider = replay_pipeline(case, monkeypatch)
    expected = RECORDINGS["graphs"][case]["prediction"]
    response = pipeline.analyze(
        expected["submitted_text"], reference_date="2026-10-18", now=NOW
    )
    assert [s.model_dump() for s in response.argument.statements] == expected[
        "statements"
    ]
    assert len(response.executions) == len(expected["statements"])
    assert not provider.stages
    assert all(a.assessment_status == "not_assessed" for a in response.relationships)
    assert all(r.grounding.implementation == "jev" for r in response.claim_results)
    if case == "ARG-006":
        assert [r.verdict for r in response.claim_results] == ["REFUTED", "SUPPORTED"]
        assert response.relationships[0].gate == "failed"
    if case == "EDGE-036":
        assert [r.verdict for r in response.claim_results] == [
            "SUPPORTED",
            "REFUTED",
            "SUPPORTED",
        ]
    if case == "EDGE-047":
        assert not response.claim_results
        assert response.executions[0].status == "needs_clarification"
    if case in ("EDGE-007", "EDGE-050"):
        assert not response.claim_results and not response.executions


def test_real_api_accepts_multiclaim_in_single_claim_mode(monkeypatch):
    case = "ARG-006"
    pipeline, _ = replay_pipeline(case, monkeypatch)
    api = TestClient(create_app(pipeline))
    response = api.post(
        "/api/v1/analyze",
        json={
            "text": RECORDINGS["graphs"][case]["prediction"]["submitted_text"],
            "input_type": "single_claim",
            "reference_date": "2026-10-18",
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["schema_version"] == "0.10.0"
    assert len(response.json()["claim_results"]) == 2
    assert (
        api.post(
            "/api/v1/analyze", json={"text": "a discussion", "input_type": "discussion"}
        ).status_code
        == 501
    )


def test_one_provider_failure_preserves_other_claim(monkeypatch):
    from antagonist_api.errors import DependencyUnavailable

    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    fetch = pipeline.observations.observations

    def partial(claim):
        if claim.claim_id == "C1":
            raise DependencyUnavailable("FRED unavailable for this claim.")
        return fetch(claim)

    monkeypatch.setattr(pipeline.observations, "observations", partial)
    response = pipeline.analyze(
        RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"],
        reference_date="2026-10-18",
        now=NOW,
    )
    assert [e.status for e in response.executions] == ["provider_error", "verified"]
    assert response.claim_results[0].claim.claim_id == "C2"
    assert response.claim_results[0].verdict == "SUPPORTED"
    assert response.relationships[0].gate == "unresolved"


def test_all_provider_failures_return_503(monkeypatch):
    from antagonist_api.errors import DependencyUnavailable

    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)

    def unavailable(_):
        raise DependencyUnavailable("FRED unavailable.")

    monkeypatch.setattr(pipeline.observations, "observations", unavailable)
    api = TestClient(create_app(pipeline))
    response = api.post(
        "/api/v1/analyze",
        json={
            "text": RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"],
            "reference_date": "2026-10-18",
        },
    )
    assert response.status_code == 503
    assert "REFUTED" not in response.text


def test_default_application_has_no_regex_fallback(monkeypatch):
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    api = TestClient(create_app())
    response = api.post(
        "/api/v1/analyze", json={"text": "UNRATE rose from May 2024 to June 2024."}
    )
    assert response.status_code == 503
    assert "JEV_API_KEY" in response.json()["error"]["message"]


def test_cancellation_stops_before_model_calls(monkeypatch):
    from threading import Event

    from antagonist_api.errors import DependencyUnavailable

    pipeline, provider = replay_pipeline("ARG-006", monkeypatch)
    cancelled = Event()
    cancelled.set()
    with pytest.raises(DependencyUnavailable, match="cancelled"):
        pipeline.analyze(
            RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"],
            cancel_event=cancelled,
        )
    assert not provider.used


def test_disjunction_alternatives_are_not_independent_assertions(monkeypatch):
    from copy import deepcopy

    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    raw = deepcopy(RECORDINGS["graphs"]["ARG-006"]["prediction"])
    raw["schema_version"] = "argument-1.0"
    raw["disjunction"] = ["C1", "C2"]
    pipeline.extractor = lambda text, call: raw
    response = pipeline.analyze(raw["submitted_text"], now=NOW)
    assert [e.status for e in response.executions] == ["skipped", "skipped"]
    assert not response.claim_results
    assert response.relationships[0].gate == "unsupported"
