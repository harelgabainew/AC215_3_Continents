# Integration: full pipeline with ERE; ERE never replaces facts.
"""Controlled extraction/FRED inputs through the real factual and ERE workflow.

These tests establish integration behavior, not Jev accuracy or live FRED results.
The helper is also used by the isolated browser -> Nginx -> API -> ERE suite.
"""

from contextlib import contextmanager
from datetime import UTC, datetime
from threading import Event

import httpx
import pytest
from fastapi.testclient import TestClient

from antagonist_api.catalog import CATALOG
from antagonist_api.ere_client import EREClient
from antagonist_api.main import create_app
from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline
from antagonist_contracts import ClaimSpec, Observation, SeriesCandidate
from antagonist_ml.inference.check_periods import required_observations
from tests.contracts.test_ere_contracts import result_data

NOW = datetime(2026, 11, 6, 12, tzinfo=UTC)


class ControlledProvider:
    @contextmanager
    def session(self):
        def call(*args, **kwargs):
            raise AssertionError("Controlled extraction must not call a live model")
        yield call


def ere_pipeline(
    *, ere_client, predictor_transform="level", failed=False, missing=False,
    single=False, multi_premise=False, target_decrease=False, predictor_id="CPIAUCSL",
    target_id="UNRATE", inference_kind="causal",
):
    """Build a fully supported profile-shaped argument using synthetic evidence."""
    texts = [
        f"{predictor_id} rose by more than 0.1% from May 2024 to June 2024",
        f"{target_id} rose from May 2024 to June 2024",
    ]
    if predictor_transform == "yoy":
        texts[0] = f"{predictor_id} year-over-year inflation rose from May 2024 to June 2024"
    if target_decrease:
        texts[1] = f"{target_id} fell from May 2024 to June 2024"
    if single:
        texts = texts[:1]
    elif multi_premise:
        texts.append(f"{predictor_id} increased by more than 0.1% from May 2024 to June 2024")
    text = ", therefore ".join(texts) + "."
    statements = []
    for index, statement in enumerate(texts, 1):
        start = text.index(statement)
        statements.append({
            "id": f"C{index}", "text": statement, "start": start,
            "end": start + len(statement), "assertion_mode": "asserted",
            "statement_type": "historical_numeric", "negated": False,
            "date_context": "self", "subject_context": "self",
        })
    graph = {
        "submitted_text": text, "status": "complete", "statements": statements,
        "links": [] if single else [{
            "id": "L1", "premise_ids": ["C1", "C3"] if multi_premise else ["C1"],
            "conclusion_id": "C2", "premise_combination": "all_of",
            "relation": "asserted_inference", "inference_kind": inference_kind,
            "polarity": "positive", "connective": None,
        }],
        "disjunction": [], "coverage": {"model_assessment": "complete"},
        "uncertainties": [], "provenance": {"fixture": "synthetic-ere-integration"},
    }

    class Retrieval:
        def retrieve(self, query, top_k=10):
            sid = predictor_id if query.startswith(predictor_id) else target_id
            meta = CATALOG["series"][sid]
            return [SeriesCandidate(
                series_id=sid, title=meta["title"], chunk_id=sid, score=0.1,
                score_type="synthetic fixture", embedding_revision="synthetic",
                source_url=f"https://fred.stlouisfed.org/series/{sid}",
                **{key: meta[key] for key in ("units", "frequency", "seasonal_adjustment", "provider")},
            )]

    def ground(query, candidates, context, raw, node, resolved, call):
        sid = candidates[0].series_id
        premise = sid == predictor_id
        change = premise and predictor_transform == "level"
        check = {
            "kind": "change" if change else "compare",
            "left": {"series": [sid], "transform": predictor_transform if premise else "level"},
            "periods": ["2024-05", "2024-06"],
            "operator": "more" if change else "lower" if not premise and target_decrease else "higher",
            "quantity": "0.1" if change else None,
            "measure": "percent" if change else "absolute",
            # The actual compiler records -1 for a falling level comparison,
            # although compare/lower itself determines the factual predicate.
            "direction": -1 if not premise and target_decrease else 1,
        }
        meta = CATALOG["series"][sid]
        claim = ClaimSpec(
            claim_id=node["id"], claim_text=query, series_id=sid,
            geography=meta["geography"], unit=meta["units"],
            period_a="2024-05-01", period_b="2024-06-01",
            parser_version="synthetic-ere-integration", verification_check=check,
        )
        return {"claim": claim.model_dump(mode="json")}, {"eligible": True}

    class Observations:
        def observations(self, claim):
            rows = []
            for sid, day in required_observations(claim.verification_check, CATALOG["series"]):
                meta = CATALOG["series"][sid]
                if sid == target_id:
                    value = "3.9" if day == "2024-05-01" else "4.1"
                    if target_decrease:
                        value = "4.1" if day == "2024-05-01" else "3.9"
                elif day.startswith("2023"):
                    value = "280"
                elif day == "2024-05-01":
                    value = "300"
                else:
                    value = None if missing else "299" if failed else "301"
                rows.append(Observation(
                    observation_id=f"synthetic:{sid}:{day}", series_id=sid,
                    date=day, value=value, source="Synthetic integration fixture",
                    acquired_at="2026-11-06T12:00:00Z",
                    realtime_start="2026-11-06", realtime_end="2026-11-06",
                    **{key: meta[key] for key in ("units", "provider", "frequency", "seasonal_adjustment", "geography")},
                ))
            return rows

    pipeline = ArgumentPipeline(
        provider=ControlledProvider(), retriever=Retrieval(), observations=Observations(),
        extractor=lambda text, call: graph, grounder=ground,
        context_resolver=lambda raw, node, call: {
            "status": "resolved", "query": node["text"], "source_context": {},
        },
        ere_client=ere_client,
    )
    return pipeline, text


def completed_response(request):
    result = result_data()
    result.update(data_vintage="2026-11-05", sample={
        "start": "2000-01-01", "end": "2025-12-01", "nobs": 312,
    })
    for step in result["selection_history"]:
        step["nobs"] = 312
    return {
        **{key: getattr(request, key) for key in (
            "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id",
        )},
        "status": "completed", "code": "diagnostic_completed",
        "message": "Synthetic diagnostic; no causal conclusion.", "result": result,
    }


def test_full_api_attaches_http_context_without_replacing_facts():
    seen = []

    def serve(incoming):
        from antagonist_contracts import ERERequest
        request = ERERequest.model_validate_json(incoming.content)
        seen.append(request)
        return httpx.Response(200, json=completed_response(request))

    pipeline, text = ere_pipeline(ere_client=EREClient("http://ere", transport=httpx.MockTransport(serve)))
    response = TestClient(create_app(pipeline)).post("/api/v1/analyze", json={"text": text, "input_type": "single_claim"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert [result["verdict"] for result in body["claim_results"]] == ["SUPPORTED", "SUPPORTED"]
    relation = body["relationships"][0]
    assert relation["gate"] == "passed" and relation["ere_status"] == "completed"
    assert relation["assessment_status"] == "not_assessed"
    assert relation["ere_response"]["result"]["causal_status"] == "not_established"
    assert relation["ere_response"]["result"]["predictor_retained"] is False
    assert relation["ere_request"]["predictor"]["transform"] == "monthly_percentage_change"
    assert len(seen) == 1 and seen[0].analysis_id == body["analysis_id"]
    assert [result["calculation"]["result"] for result in body["claim_results"]] == ["0.333333", "0.2"]


def test_live_forecast_link_does_not_route_even_when_facts_pass():
    def forbidden(_):
        pytest.fail("Predictive links must not invoke a historical fit")

    pipeline, text = ere_pipeline(
        ere_client=EREClient("http://ere", transport=httpx.MockTransport(forbidden), on_demand=True),
        predictor_id="RSAFS", inference_kind="predictive",
    )
    response = pipeline.analyze(text, now=NOW)
    assert [row.verdict for row in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    relationship = response.relationships[0]
    assert (relationship.gate, relationship.ere_status, relationship.ere_live) == ("passed", "unsupported", None)


def test_falling_unemployment_maps_the_compilers_negative_direction_to_level_context():
    from antagonist_contracts import ERERequest

    seen = []

    def serve(incoming):
        request = ERERequest.model_validate_json(incoming.content)
        seen.append(request)
        return httpx.Response(200, json=completed_response(request))

    pipeline, text = ere_pipeline(
        ere_client=EREClient("http://ere", transport=httpx.MockTransport(serve)),
        target_decrease=True,
    )
    response = pipeline.analyze(text, now=NOW)
    assert [result.verdict for result in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    target = response.claim_results[1]
    assert target.claim.verification_check.operator == "lower"
    assert target.claim.verification_check.direction == -1
    assert target.calculation.result == "-0.2"
    assert response.relationships[0].gate == "passed"
    assert response.relationships[0].ere_status == "completed"
    assert len(seen) == 1
    assert seen[0].target.series_id == "UNRATE" and seen[0].target.transform == "level"
    assert response.relationships[0].ere_response.result.direction_status == "not_assessed"


@pytest.mark.parametrize(("options", "gate", "status", "code"), [
    ({"predictor_transform": "yoy"}, "passed", "unsupported", "metric_mismatch"),
    ({"failed": True}, "failed", "blocked", None),
    ({"missing": True}, "unresolved", "blocked", None),
    ({"multi_premise": True}, "passed", "unsupported", "unsupported_structure"),
])
def test_ineligible_context_never_contacts_service(options, gate, status, code):
    def forbidden(_):
        pytest.fail("Ineligible relationship must not call the service")
    pipeline, text = ere_pipeline(
        ere_client=EREClient("http://ere", transport=httpx.MockTransport(forbidden)), **options,
    )
    response = pipeline.analyze(text, now=NOW)
    relationship = response.relationships[0]
    assert (relationship.gate, relationship.ere_status, relationship.ere_code) == (gate, status, code)
    assert relationship.ere_request is None and relationship.ere_response is None
    assert response.claim_results[1].verdict == "SUPPORTED"


def test_single_claim_has_no_relationship_or_ere_request():
    def forbidden(_):
        pytest.fail("A single claim must not call ERE")
    pipeline, text = ere_pipeline(ere_client=EREClient("http://ere", transport=httpx.MockTransport(forbidden)), single=True)
    response = pipeline.analyze(text, now=NOW)
    assert response.claim_results[0].verdict == "SUPPORTED"
    assert response.relationships == []


@pytest.mark.parametrize("kind", ["missing", "timeout", "invalid", "unexpected"])
def test_service_failures_preserve_completed_factual_evidence(kind):
    def serve(request):
        if kind == "timeout":
            raise httpx.ReadTimeout("private-url?api_key=secret", request=request)
        if kind == "unexpected":
            raise RuntimeError("private-url?api_key=secret")
        return httpx.Response(200, json={"private": "secret"})
    client = EREClient(None if kind == "missing" else "http://ere", transport=httpx.MockTransport(serve))
    pipeline, text = ere_pipeline(ere_client=client)
    response = pipeline.analyze(text, now=NOW)
    relationship = response.relationships[0]
    assert [result.verdict for result in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    assert all(result.observations and result.calculation for result in response.claim_results)
    assert relationship.gate == "passed"
    assert relationship.ere_code == {"missing": "not_configured", "timeout": "timeout", "invalid": "invalid_response", "unexpected": "service_failure"}[kind]
    assert relationship.ere_response is not None
    assert "secret" not in response.model_dump_json()


def test_cancellation_during_optional_stage_keeps_factual_results():
    cancelled = Event()

    def serve(incoming):
        from antagonist_contracts import ERERequest
        request = ERERequest.model_validate_json(incoming.content)
        cancelled.set()
        return httpx.Response(200, json=completed_response(request))

    pipeline, text = ere_pipeline(ere_client=EREClient("http://ere", transport=httpx.MockTransport(serve)))
    response = pipeline.analyze(text, now=NOW, cancel_event=cancelled)
    assert [result.verdict for result in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    assert response.relationships[0].ere_code == "cancelled"
