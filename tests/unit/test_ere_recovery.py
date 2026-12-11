# After recovery, ERE refits once without replacing unchanged results.
"""Recovery fits the merged facts once, without replacing unchanged receipts."""

import json
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from antagonist_api.ere_client import EREClient
from antagonist_api.orchestration.argument_gate import assess_relationships
from antagonist_api.orchestration.ere_recovery import refresh_recovered_relationships
from antagonist_contracts import AnalysisResponse


def completed():
    return AnalysisResponse.model_validate_json(Path('tests/fixtures/ere-model-analysis.json').read_text())


@pytest.fixture
def recorded_analysis(monkeypatch):
    from tests.unit import test_claim_evidence_recovery, test_evidence_first_flow
    def analysis(partial=False):
        value = completed()
        if partial:
            value.claim_results.pop()
            value.executions[-1].status, value.executions[-1].result_id = 'needs_clarification', None
        value.relationships = assess_relationships(value.argument,value.claim_results)
        return value
    monkeypatch.setattr(test_claim_evidence_recovery,'analysis',analysis)
    monkeypatch.setattr(test_evidence_first_flow,'analysis',analysis)


def service(calls):
    def respond(request):
        calls.append(json.loads(request.content))
        return httpx.Response(503, json=dict(schema_version='ere-service-3.0',status='unavailable',code='busy',message='Controlled unavailable model.'))
    return EREClient('http://ere', model_context=True, transport=httpx.MockTransport(respond))


def test_unchanged_facts_preserve_completed_model_without_another_call():
    before = completed()
    calls = []
    current = before.model_copy(deep=True)
    current.relationships = assess_relationships(current.argument, current.claim_results)
    refreshed = refresh_recovered_relationships(before,current,client=service(calls))
    assert refreshed == before and calls == []


def test_newly_ready_gate_uses_both_retained_and_recovered_facts():
    current = completed()
    before = current.model_copy(deep=True)
    before.claim_results.pop()
    before.executions[-1].status, before.executions[-1].result_id = 'needs_clarification', None
    before.relationships = assess_relationships(before.argument,before.claim_results)
    calls = []
    refreshed = refresh_recovered_relationships(before,current,client=service(calls))
    assert calls == [dict(target='INDPRO',predictors=['PCE'])]
    assert refreshed.claim_results == current.claim_results
    assert refreshed.relationships[0].gate == 'passed'
    assert refreshed.relationships[0].ere_model.response.code == 'busy'


def test_claim_worker_persists_refreshed_context_after_merge(tmp_path,recorded_analysis):
    from antagonist_api.preparation.runtime import public
    from tests.unit.test_claim_evidence_recovery import setup
    repo, _, sid, worker, _, _ = setup(tmp_path)
    before = public(repo.get(sid,'harel')).analysis
    calls = []
    worker.ere_client = service(calls)
    repo.start_recovery(sid,'harel',0,'','recover-model')
    assert worker.run(sid,'harel') and worker.run(sid,'harel')
    result = public(repo.get(sid,'harel'))
    assert result.analysis.claim_results[0] == before.claim_results[0]
    assert len(calls) == 1
    assert result.analysis.relationships[0].ere_model.response.code == 'busy'


@pytest.mark.parametrize('missing_graph',[False, True])
def test_discussion_recovery_refreshes_partial_or_failed_analysis(monkeypatch,missing_graph,recorded_analysis):
    from antagonist_api.discussion import prepared_execution
    from antagonist_api.discussion.recovery import recover_source
    from antagonist_contracts.discussion import (
        DiscussionRequest,
        DiscussionSourceRecord,
    )
    from tests.unit.test_evidence_first_flow import analysis, source_record
    request = DiscussionRequest(schema_version='discussion-2.0',evidence_first=True,facts_only=True,
        comments=[dict(id='a',author='A',text=analysis().submitted_text)])
    old = source_record(request.sources[0],partial=True)
    new = source_record(request.sources[0])
    if missing_graph:
        old.mentions = []
        old.analysis.argument = None
        old.analysis.claim_results = []
        old.analysis.executions = []
        old.analysis.relationships = []
    monkeypatch.setattr(prepared_execution,'execute_source',lambda *args:new.model_dump(mode='json'))
    calls = []
    engine = SimpleNamespace(preparation_adapter=SimpleNamespace(prepare=lambda *args,**kwargs:SimpleNamespace(model_dump=lambda **kwargs:{})),
        pipeline=SimpleNamespace(ere_client=service(calls)))
    job = dict(request=request.model_dump(mode='json'),checkpoints={},source_context={'a':[]},
        recovery_originals={'a':old.model_dump(mode='json')},time_context=new.analysis.time_context.model_dump(mode='json'),
        deadline_at='2100-01-01T00:00:00Z',id='model-recovery',input_revision=1)
    result = DiscussionSourceRecord.model_validate(recover_source(engine,job,'a',SimpleNamespace(check=lambda:None)))
    assert len(calls) == 1
    assert result.analysis.relationships[0].ere_model.response.code == 'busy'
    assert result.analysis.claim_results == new.analysis.claim_results
