# v3 model route keeps facts; a failed fact blocks the model.
"""Shared factual pipeline contract, multiple premises and optional failure isolation."""
import json

import httpx
import pytest

from antagonist_api.ere_client import EREClient
from tests.integration.test_argument_ere import NOW, ere_pipeline


@pytest.mark.parametrize("multi",[False,True])
def test_model_route_preserves_premise_ownership_and_facts(multi):
    seen=[]
    def service(request):
        seen.append(request)
        return httpx.Response(503,json={"schema_version":"ere-service-3.0","status":"unavailable",
            "code":"busy","message":"Model capacity is busy."})
    pipeline,text=ere_pipeline(ere_client=EREClient("http://ere",on_demand=True,model_context=True,
        transport=httpx.MockTransport(service)),multi_premise=multi,predictor_id="PCE",target_id="INDPRO")
    response=pipeline.analyze(text,now=NOW)
    assert all(x.verdict=="SUPPORTED" for x in response.claim_results)
    assert len(seen)==1 and seen[0].url.path=="/api/v3/relationships/analyze"
    assert json.loads(seen[0].content)=={"target":"INDPRO","predictors":["PCE"]}
    model=response.relationships[0].ere_model
    assert model.request.premise_statement_ids==(["C1","C3"] if multi else ["C1"])
    assert model.response.code=="busy"
    assert response.relationships[0].ere_live is None
    assert type(response).model_validate_json(response.model_dump_json())==response


def test_model_mapping_explains_ambiguous_premise_without_guessing_a_series():
    from antagonist_contracts import ClaimSpec
    from antagonist_contracts.ere_mapping import EREMappingUnsupported
    from antagonist_contracts.ere_model_mapping import map_model_request

    pipeline, text = ere_pipeline(ere_client=EREClient(None), multi_premise=True)
    response = pipeline.analyze(text, now=NOW)
    claims = {result.claim.claim_id: result.claim for result in response.claim_results}
    cpi = claims["C3"].model_dump(mode="json")
    cpi["verification_check"]["left"]["series"] = ["CPIAUCSL", "CPIAUCNS"]
    claims["C3"] = ClaimSpec.model_validate(cpi)
    result = map_model_request(
        analysis_id=response.analysis_id, link=response.argument.links[0], claims=claims,
    )
    assert isinstance(result, EREMappingUnsupported)
    assert result.code == "ambiguous_series"
    assert "C3 (CPIAUCSL or CPIAUCNS)" in result.message


def test_failed_fact_blocks_model_and_keeps_independent_facts():
    def unexpected(_):pytest.fail("A failed gate must never invoke ERE")
    pipeline,text=ere_pipeline(ere_client=EREClient("http://ere",model_context=True,
        transport=httpx.MockTransport(unexpected)),failed=True)
    response=pipeline.analyze(text,now=NOW)
    assert response.relationships[0].ere_model is None
    assert response.relationships[0].ere_status=="blocked"
    assert any(x.verdict=="SUPPORTED" for x in response.claim_results)


def test_agent_projection_retains_model_scope_but_omits_full_log():
    from pathlib import Path

    from antagonist_api.ere_context import MODEL_INSTRUCTIONS, agent_context
    value=json.loads((Path(__file__).parents[1]/"fixtures/ere-model-analysis.json").read_text(encoding="utf-8"))
    original=json.dumps(value,sort_keys=True)
    projected=agent_context(value)
    fit=projected["relationships"][0]["ere_model"]["response"]["result"]
    assert "report_json" not in fit["diagnostics"]
    assert len(fit["diagnostics"]["report_sha256"])==64
    assert fit["variables"] and fit["evaluation_mode"]=="in_sample" and fit["uncertainty_status"]=="not_evaluated"
    assert fit["explanatory"][0]["direction"]=="negative"
    assert json.dumps(value,sort_keys=True)==original
    assert "not measured correlation" in MODEL_INSTRUCTIONS


def test_five_source_packet_fits_bounded_context_and_keeps_ownership():
    from pathlib import Path

    from antagonist_api.discussion.generation import (
        GenerationClient,
        messages_for,
        output_schema,
    )
    from antagonist_contracts.discussion import DiscussionResult
    record = DiscussionResult.model_validate_json((Path(__file__).parents[1]/"fixtures/phase6-discussion-record.json").read_text())
    before = record.model_dump_json()
    client = GenerationClient()
    for role in ("support", "oppose", "arbiter"):
        messages = messages_for(record, role)
        payload = json.loads(messages[1]["content"])
        assert len(json.dumps(messages).encode()) + len(json.dumps(output_schema(record)).encode()) + 1024 + client.max_output_tokens < client.context_tokens
        assert len(payload["evidence"]["sources"]) == 5
        for metric, original in zip(payload["computed_coverage"], record.case_coverage.metrics, strict=True):
            assert metric == original.model_dump(mode="json", exclude={"member_ids", "population_ids"})
        false_source = next(s for s in payload["evidence"]["sources"] if s["source"]["id"] == "c")
        assert false_source["relationships"][0]["gate"] == "failed"
        assert false_source["relationships"][0]["statistical_context"] is None
        checked = payload["evidence"]["sources"][0]["relationships"][0]
        assert checked["source_id"] == "post" and checked["binding_status"] == "bound"
        assert checked["statistical_context"]["response"]["result"]["variables"]
        assert "report_json" not in json.dumps(payload)
    assert record.model_dump_json() == before
