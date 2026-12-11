# One recovery pass keeps good facts and does not refetch FRED.
"""Real Claim routes, storage and workers with controlled initial/recovery providers."""
from types import SimpleNamespace

import pytest

from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.preparation.repository import (
    PreparationError,
    PreparationRepository,
    digest,
)
from antagonist_api.preparation.runtime import PreparationWorker, public
from antagonist_contracts.preparation import PreparationRequest, PreparationResult
from tests.unit.test_evidence_first_flow import analysis
from tests.unit.test_preparation_runtime import client


def prepared(request):
    a = analysis()
    req = PreparationRequest.model_validate(request)
    predicates = []
    for node, fact in zip(a.argument.statements, a.claim_results, strict=True):
        fact = fact.model_copy(deep=True)
        fact.claim.verification_check.left.series = [fact.claim.series_id]
        check = fact.claim.verification_check
        predicates.append(dict(id=node.id, source_id='claim', evidence=dict(start=node.start,end=node.end,text=node.text),
            context_ids=[c.id for c in req.context],
            field_sources={f: [c.id for c in req.context] if f=='context' else ['claim'] for f in ('metric','periods','quantity','operation','ownership','context')},
            interpretation=dict(description=node.text,ownership='asserted',metric=fact.claim.series_id,operation=check.kind,
                quantity_quote='10' if check.quantity is not None else None,
                transform=check.left.transform, **{k:getattr(check,k) for k in ('periods','operator','quantity','measure','scale','direction','range_ties')}),
            status='ready',claim=fact.claim))
    graph = a.argument.model_dump(mode='json')
    graph['schema_version']='argument-1.1'
    for node in graph['statements']:
        node['interpretation_key']=digest(node['id'])
    return PreparationResult(id='candidate',revision=0,request=req,status='ready',predicates=predicates,
        argument=graph,attempts=1,implementation='controlled')


def setup(tmp_path, *, failed=False, complete=False):
    repo=PreparationRepository(SQLiteDocuments(str(tmp_path/'claim.db')))
    api=client(repo)
    req=dict(source=dict(id='claim',text=analysis().submitted_text),reference_date='2026-11-30',time_zone='UTC',evidence_first=True)
    created=api.post('/api/v1/preparations',json=req,headers={'Idempotency-Key':'initial-evidence'})
    assert created.status_code==202
    sid=created.json()['id']
    calls=[]
    def initial(text,**kwargs):
        calls.append('initial')
        assert text==req['source']['text'] and kwargs['execution_context']
        if failed:
            raise RuntimeError('controlled initial failure')
        return analysis(partial=not complete)
    def prepare(request):
        calls.append('recover')
        return prepared(request)
    def observations(claim):
        calls.append('fred:'+claim.claim_id)
        return next(f.observations for f in analysis().claim_results if f.claim.claim_id==claim.claim_id)
    engine=SimpleNamespace(prepare=prepare)
    worker=PreparationWorker(repo,pipeline=SimpleNamespace(analyze=initial),engine_factory=lambda _:engine,
        observations_factory=lambda *_:SimpleNamespace(observations=observations))
    assert worker.run(sid,'harel')
    return repo,api,sid,worker,engine,calls


def test_claim_initial_then_one_recovery_preserves_good_fact_and_reuses_no_fred(tmp_path):
    repo,api,sid,worker,engine,calls=setup(tmp_path)
    baseline=public(repo.get(sid,'harel'))
    assert baseline.status=='partial_evidence' and calls==['initial']
    path=f'/api/v1/preparations/{sid}/recover'
    payload=dict(expected_revision=0,context='Use the dates in the unresolved statement.')
    headers={'Idempotency-Key':'one-recovery'}
    assert api.post(path,json=payload,headers=headers).status_code==202
    assert api.post(path,json=payload,headers=headers).status_code==202
    assert worker.run(sid,'harel') and engine.max_attempts==1
    assert public(repo.get(sid,'harel')).status=='queued'  # execution queues automatically
    assert worker.run(sid,'harel')
    result=public(repo.get(sid,'harel'))
    assert result.analysis.claim_results[0]==baseline.analysis.claim_results[0]
    assert len(result.analysis.claim_results)==2
    assert calls==['initial','recover','fred:C2']
    assert result.recovery_attempted and result.request.context[0].origin=='user_answer'
    assert api.post(path,json={**payload,'expected_revision':1},headers={'Idempotency-Key':'second-recovery'}).status_code==409
    assert api.post(f'/api/v1/preparations/{sid}/retry',json={'expected_revision':1},headers={'Idempotency-Key':'bypass-recovery'}).status_code==409
    assert api.post(f'/api/v1/preparations/{sid}/execute',json={'expected_revision':1}).status_code==409
    assert client(PreparationRepository(repo.documents)).get(f'/api/v1/preparations/{sid}').json()==result.model_dump(mode='json')


@pytest.mark.parametrize('cancel',[False,True])
def test_recovery_failure_or_cancellation_keeps_original_evidence(tmp_path,cancel):
    repo,api,sid,worker,engine,_=setup(tmp_path)
    before=public(repo.get(sid,'harel')).analysis
    repo.start_recovery(sid,'harel',0,'','recover-once')
    if cancel:
        repo.cancel(sid,'harel',1)
        assert not worker.run(sid,'harel')
    else:
        def fail(_):
            raise RuntimeError('controlled provider outage')
        engine.prepare=fail
        worker.run(sid,'harel')
    assert public(repo.get(sid,'harel')).analysis==before
    with pytest.raises(PreparationError):
        repo.start_recovery(sid,'harel',1,'','recover-again')


def test_owner_stale_revision_and_completed_claim_cannot_start_recovery(tmp_path):
    repo,_,sid,_,_,_=setup(tmp_path,complete=True)
    with pytest.raises(PreparationError,match='NOT_FOUND'):
        repo.start_recovery(sid,'another-owner',0,'','recover-once')
    with pytest.raises(PreparationError,match='STALE_REVISION'):
        repo.start_recovery(sid,'harel',1,'','recover-once')
    with pytest.raises(PreparationError,match='RECOVERY_NOT_AVAILABLE'):
        repo.start_recovery(sid,'harel',0,'','recover-once')


def test_no_initial_evidence_can_still_recover_and_check_all_ready_predicates(tmp_path):
    repo,_,sid,worker,_,calls=setup(tmp_path,failed=True)
    assert public(repo.get(sid,'harel')).status=='failed'
    repo.start_recovery(sid,'harel',0,'','recover-once')
    worker.run(sid,'harel')
    worker.run(sid,'harel')
    result=public(repo.get(sid,'harel'))
    assert len(result.evidence)==2 and result.analysis is None
    assert calls==['initial','recover','fred:C1','fred:C2']


def test_no_completed_facts_uses_reviewed_breakdown_as_primary_evidence():
    from antagonist_api.orchestration.argument_gate import assess_relationships
    from antagonist_api.preparation.evidence_first import merge_recovery
    from antagonist_contracts import AnalysisResponse
    original=analysis()
    facts=original.claim_results
    original.claim_results=[]
    for e in original.executions:
        e.status,e.result_id='needs_clarification',None
    original.relationships=assess_relationships(original.argument,[])
    result=prepared(dict(source=dict(id='claim',text=original.submitted_text),reference_date='2026-11-30',evidence_first=True))
    value=dict(initial_analysis=original.model_dump(mode='json'),result=result.model_dump(mode='json'),
        usable_receipts={p.id:p.id for p in result.predicates},
        receipts={f.claim.claim_id:dict(result=f.model_dump(mode='json')) for f in facts})
    merged=AnalysisResponse.model_validate(merge_recovery(value))
    assert merged.argument.schema_version=='argument-1.1'
    assert len(merged.claim_results)==2 and all(e.status=='verified' for e in merged.executions)


def test_historical_request_without_new_flag_keeps_idempotency_and_can_publish(tmp_path):
    from tests.unit.test_preparation import request
    from tests.unit.test_preparation_repository import publish
    repo=PreparationRepository(SQLiteDocuments(str(tmp_path/'old.db')))
    old=repo.create('harel',request(),'historical-request')
    key=repo.key(old['id'])
    def strip(values):
        value=values[key]
        value['request'].pop('evidence_first')
        value['original_request'].pop('evidence_first',None)
        return {key:value},None
    repo.documents.transact([key],strip)
    assert repo.create('harel',request(),'historical-request')['id']==old['id']
    publish(repo,old['id'])
    assert public(repo.get(old['id'],'harel')).status=='partial_ready'
