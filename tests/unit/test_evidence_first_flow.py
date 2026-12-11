# Evidence first, then one recovery; completed facts are never replaced.
"""Real job transactions with controlled providers: evidence precedes one recovery."""
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import NAMESPACE_URL, uuid5

import pytest

from antagonist_api.discussion.engine import assemble_records, effective_request
from antagonist_api.discussion.recovery import needs_recovery, recover_source
from antagonist_api.jobs.repository import JobError, JobRepository, public
from antagonist_api.jobs.runtime import StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.orchestration.argument_gate import assess_relationships
from antagonist_contracts import AnalysisResponse
from antagonist_contracts.discussion import (
    DiscussionRequest,
    DiscussionRole,
    DiscussionSourceRecord,
)


def analysis(partial=False):
    value = json.loads(Path('tests/fixtures/jev/responses.json').read_text(encoding='utf-8'))['ARG-006']
    a = AnalysisResponse.model_validate(value)
    a.schema_version = '0.10.0'
    a.execution_mode = 'live'
    if partial:
        removed = a.claim_results.pop()
        for e in a.executions:
            if e.result_id == removed.claim.claim_id:
                e.status, e.result_id, e.reason = 'needs_clarification', None, 'Measure is unresolved.'
    a.relationships = assess_relationships(a.argument, a.claim_results)
    return a


def source_record(source, partial=False):
    a = analysis(partial)
    a.analysis_id = str(uuid5(NAMESPACE_URL, source.id))
    return DiscussionSourceRecord(source=source, analysis=a, status='partial' if partial else 'completed',
        classification={'status':'complete','stance':'neutral','relevance':'relevant','content_types':['factual_assertion'], 'inflammatory_present':False},
        mentions=[dict(id=source.id+'m'+s.id,source_id=source.id,text=s.text,start=s.start,end=s.end,
            attribution='self',attributed_source_id=source.id,endorsement='asserted',binding_status='bound',statement_id=s.id) for s in a.argument.statements])


class Engine:
    def __init__(self, partial=True, recovery_fails=False):
        self.partial, self.recovery_fails, self.called = partial, recovery_fails, []

    def run_stage(self, job, stage, control):
        self.called.append(stage)
        request = effective_request(job)
        if stage == 'focus':
            return dict(text='What changed in these economic indicators?', source_id=None, kind='unclear')
        if stage.startswith('classify:'):
            return dict(classification={'status':'complete'}, mentions=[])
        if stage.startswith('verify:'):
            sid = stage.split(':')[1]
            if job.get('recovery_attempted') and self.recovery_fails:
                raise RuntimeError('controlled provider failure')
            return source_record(next(s for s in request.sources if s.id == sid), self.partial).model_dump(mode='json')
        if stage == 'assemble':
            return assemble_records(request,job['checkpoints']).model_dump(mode='json')
        return DiscussionRole(role=stage,status='unavailable',error_code='controlled-no-generation').model_dump(mode='json')


def create(tmp_path, *, partial=True, recovery_fails=False, inferred=False, facts_only=False):
    settings = DiscussionSettings(enabled=True, preparation_enabled=True, synthesis_enabled=True, development_uid='dev', sqlite_path=str(tmp_path/'jobs.db'))
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    text = analysis().submitted_text
    req = DiscussionRequest(schema_version='discussion-2.0', evidence_first=True,
        comments=[dict(id='a',author='A',text=text),dict(id='b',author='B',text=text)],
        suggest_focus=inferred, facts_only=facts_only,
        focus=None if inferred or facts_only else dict(text='Economic changes',source_id=None))
    job = repo.create('dev',req,'evidence-first-001')
    engine = Engine(partial, recovery_fails)
    runner = StageRunner(repo,engine)
    return repo,job.job_id,engine,runner


def drain(repo,jid,runner):
    for _ in range(25):
        if not runner.run(jid):
            return public(repo.get(jid))
    raise AssertionError('did not terminate')


def test_initial_verification_precedes_review_and_continue_is_idempotent(tmp_path):
    repo,jid,engine,runner=create(tmp_path,inferred=True)
    waiting=drain(repo,jid,runner)
    assert waiting.status=='waiting' and waiting.recovery_review
    assert waiting.suggested_focus and waiting.result.target.text==waiting.suggested_focus.text
    assert not any(s.startswith('prepare:') or s in {'support','oppose','arbiter'} for s in engine.called)
    assert all(s.analysis for s in waiting.result.sources)
    action=dict(kind='continue',expected_revision=0)
    repo.preparation_action(jid,'dev',action,'continue-001')
    repo.preparation_action(jid,'dev',action,'continue-001')
    finished=drain(repo,jid,runner)
    assert finished.status=='partial' and not finished.recovery_review
    assert engine.called[-3:]==['support','oppose','arbiter']


def test_one_recovery_failure_preserves_every_original_receipt_then_runs_roles(tmp_path):
    repo,jid,engine,runner=create(tmp_path,recovery_fails=True)
    before=drain(repo,jid,runner)
    correction=dict(id='context_a',source_id='a',origin='user_answer',text='Use the original monthly observation dates.')
    action=dict(kind='recover',expected_revision=0,corrections=[correction])
    with pytest.raises(JobError,match='STALE_REVISION'):
        repo.preparation_action(jid,'dev',{**action,'expected_revision':1},'stale-001')
    with pytest.raises(JobError,match='NOT_FOUND'):
        repo.preparation_action(jid,'someone-else',action,'wrong-owner')
    repo.preparation_action(jid,'dev',action,'recovery-001')
    repo.preparation_action(jid,'dev',action,'recovery-001')
    finished=drain(repo,jid,runner)
    assert finished.recovery_attempted and not finished.recovery_review
    assert finished.result.sources[0].analysis==before.result.sources[0].analysis
    assert finished.result.sources[1]==before.result.sources[1]
    assert engine.called.count('verify:a')==2 and engine.called.count('verify:b')==1
    assert engine.called[-3:]==['support','oppose','arbiter']
    with pytest.raises(JobError,match='NOT_AWAITING_RECOVERY'):
        repo.preparation_action(jid,'dev',{**action,'expected_revision':1},'recovery-002')


@pytest.mark.parametrize('facts_only',[False,True])
def test_completed_supported_or_refuted_facts_do_not_trigger_recovery(tmp_path,facts_only):
    repo,jid,engine,runner=create(tmp_path,partial=False,facts_only=facts_only)
    finished=drain(repo,jid,runner)
    assert not finished.recovery_review
    assert all(not needs_recovery(s) for s in finished.result.sources)
    assert ('support' in engine.called) != facts_only


def test_recovery_merge_cannot_replace_completed_facts(monkeypatch):
    from antagonist_api.discussion import prepared_execution
    text=analysis().submitted_text
    request=DiscussionRequest(schema_version='discussion-2.0',evidence_first=True,facts_only=True,comments=[dict(id='a',author='A',text=text)])
    original=source_record(request.sources[0],partial=True)
    recovered=source_record(request.sources[0])
    kept=original.analysis.claim_results[0].model_dump()
    # A changed candidate must not overwrite a previously completed fact.
    recovered.analysis.claim_results[0].explanation='A replacement which must not be accepted.'
    monkeypatch.setattr(prepared_execution,'execute_source',lambda *args:recovered.model_dump(mode='json'))
    adapter=SimpleNamespace(prepare=lambda *args,**kwargs:SimpleNamespace(model_dump=lambda **kwargs:{}))
    engine=SimpleNamespace(preparation_adapter=adapter,pipeline=SimpleNamespace(ere_client=None))
    job=dict(request=request.model_dump(mode='json'),checkpoints={},source_context={'a':[]},recovery_originals={'a':original.model_dump(mode='json')},
        time_context=original.analysis.time_context.model_dump(mode='json'),deadline_at='2100-01-01T00:00:00Z',id='recovery',input_revision=1)
    result=DiscussionSourceRecord.model_validate(recover_source(engine,job,'a',SimpleNamespace(check=lambda:None)))
    assert result.analysis.claim_results[0].model_dump()==kept
    assert len(result.analysis.claim_results)==2
    assert result.source==original.source


def test_recovery_reserves_role_output_budget_without_resetting_usage(tmp_path):
    repo,jid,_,runner=create(tmp_path)
    drain(repo,jid,runner)
    repo.preparation_action(jid,'dev',dict(kind='recover',expected_revision=0,
        corrections=[dict(id='retry_a',source_id='a',origin='user_answer',text='Retry this check.')]),'recover-budget')
    leased=repo.claim(jid)
    attempt=leased['lease']['attempt_id']
    cap=int(leased['runtime_manifest']['configuration']['DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS'])
    available=leased['budget_limits']['output_tokens']-3*cap
    repo.account(jid,attempt,{'output_tokens':available})
    with pytest.raises(JobError,match='RECOVERY_REPORT_BUDGET_RESERVED'):
        repo.account(jid,attempt,{'output_tokens':1})
    assert repo.get(jid)['usage']['output_tokens']==available
    assert not repo.get(jid).get('budget_exhausted')


def test_new_job_source_envelope_preserves_report_input_and_existing_usage(tmp_path):
    repo, jid, _, _ = create(tmp_path)
    job = repo.claim(jid)
    attempt = job['lease']['attempt_id']
    cap = int(job['runtime_manifest']['configuration']['DISCUSSION_GENERATION_CONTEXT_TOKENS'])
    assert job['budget_limits']['input_tokens'] == 350000 + 3 * cap
    # The observed five-source failure at 250k is no longer the per-job limit.
    # Even at the non-report cap, no provider can consume a report's reservation.
    repo.account(jid, attempt, {'input_tokens': 350000})
    with pytest.raises(JobError, match='REPORT_BUDGET_RESERVED'):
        repo.account(jid, attempt, {'input_tokens': 1})
    assert repo.get(jid)['usage']['input_tokens'] == 350000
    assert repo.documents.read('admission')['usage']['input_tokens'] == 350000
    repo.complete(jid, attempt, {'classification': {'status': 'complete'}, 'mentions': []})
    assert repo.get(jid)['usage']['input_tokens'] == 350000


def test_source_envelope_does_not_rewrite_old_jobs_or_bypass_daily_limits(tmp_path):
    from antagonist_api.jobs.repository import DAILY_BUDGETS
    repo, jid, _, _ = create(tmp_path)
    stored = repo.get(jid)
    old_limits = dict(stored['budget_limits'])
    # Existing persisted jobs are read as recorded; policy changes apply at admission.
    stored.pop('budget_policy_version')
    stored['budget_limits']['input_tokens'] = 250000
    repo.documents.transact([repo.key(jid)], lambda _: ({repo.key(jid): stored}, None))
    assert repo.get(jid)['budget_limits']['input_tokens'] == 250000
    assert old_limits['input_tokens'] > 250000
    job = repo.claim(jid)
    ledger = repo.documents.read('admission')
    ledger['usage']['input_tokens'] = DAILY_BUDGETS['input_tokens']
    repo.documents.transact(['admission'], lambda _: ({'admission': ledger}, None))
    with pytest.raises(JobError, match='BUDGET_EXHAUSTED'):
        repo.account(jid, job['lease']['attempt_id'], {'input_tokens': 1})
    assert repo.documents.read('admission')['usage']['input_tokens'] == DAILY_BUDGETS['input_tokens']


def test_initial_engine_uses_original_argument_pipeline_without_preparation(tmp_path):
    from antagonist_api.discussion.engine import DiscussionEngine
    repo,jid,_,_=create(tmp_path)
    job=repo.get(jid)
    record=source_record(DiscussionRequest.model_validate(job['request']).sources[0])
    mentions=[m.model_dump(mode='json') for m in record.mentions]
    for m in mentions:
        m.update(binding_status='not_attempted',statement_id=None)
    job['checkpoints']['classify:a']=dict(classification=record.classification.model_dump(mode='json'),mentions=mentions)
    calls=[]
    def analyze(text,**kwargs):
        calls.append(text)
        return record.analysis
    def forbidden(*args,**kwargs):
        raise AssertionError('Preparation ran during the initial pass')
    engine=DiscussionEngine(classifier_provider=object(),pipeline=SimpleNamespace(analyze=analyze),
        preparation_adapter=SimpleNamespace(prepare=forbidden))
    result=DiscussionSourceRecord.model_validate(engine.run_stage(job,'verify:a',SimpleNamespace(check=lambda:None)))
    assert calls==[record.source.text]
    assert result.analysis==record.analysis
    assert all(m.binding_status=='bound' for m in result.mentions)


def test_recovery_preparation_does_not_start_a_hidden_second_proposal():
    from tests.unit.test_preparation import Generator, engine, request
    generator=Generator([{'bad':'shape'},{'bad':'shape'}])
    service=engine(generator)
    service.max_attempts=1
    result=service.prepare(request())
    assert result.status=='failed' and result.attempts==generator.calls==1
