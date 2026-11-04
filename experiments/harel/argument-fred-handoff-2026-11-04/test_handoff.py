from copy import deepcopy
import json
from pathlib import Path
import pytest
from run import execute,QuantitativeVerifier,ClaimSpec,CATALOG
from antagonist_contracts import Observation
from arithmetic import audit
from antagonist_api.errors import DependencyUnavailable

CASES=json.loads((Path(__file__).with_name('smoke-fixture.json')).read_bytes())['cases']


class NeverFetch:
    def observations(self,claim):pytest.fail('Ineligible input must not fetch observations')


@pytest.mark.parametrize('status',['abstained','skipped_scope_or_type','error'])
def test_ineligible_status_never_fetches(status):
    row={'id':'A:C1','argument_id':'A','statement':{},'arms':{'targeted':{'status':status}}}
    assert execute(row,NeverFetch(),QuantitativeVerifier())['status']=='skipped'


@pytest.mark.parametrize('field,value',[('assertion_mode','hypothetical'),('assertion_mode','alternative'),('statement_type','forecast'),('negated',True)])
def test_scope_guard_independent_of_claim_eligibility(field,value):
    node=deepcopy(CASES[1]['statement']);node[field]=value
    row={'id':'A:C1','argument_id':'A','statement':node,'arms':{'targeted':{'status':'grounded'}}}
    assert execute(row,NeverFetch(),QuantitativeVerifier())['status']=='blocked_scope'


@pytest.mark.parametrize('index,verdict',[(0,'REFUTED'),(1,'SUPPORTED')])
def test_recorded_smoke_arithmetic(index,verdict):
    row=CASES[index];independent=audit(row['claim'],row['result']['observations'],CATALOG['series'])
    assert independent['verdict']==verdict
    if index==1:assert independent['readings'][0]['result_exact']=='17/10'


def test_missing_observation_stays_insufficient():
    row=CASES[0];evidence=[Observation.model_validate(o) for o in row['result']['observations'][:-1]]
    r=QuantitativeVerifier().verify(ClaimSpec.model_validate(row['claim']),evidence)
    assert r.verdict=='INSUFFICIENT_EVIDENCE' and r.reasons[0].code=='MISSING_OBSERVATIONS'


def test_disagreeing_alternatives_do_not_select_favorable_series():
    row=CASES[0];evidence=deepcopy(row['result']['observations'])
    for o in evidence:
        if o['series_id']=='CPIAUCNS' and o['date']=='2021-01-01':o['value']='400'
    r=QuantitativeVerifier().verify(ClaimSpec.model_validate(row['claim']),[Observation.model_validate(o) for o in evidence])
    assert r.verdict=='INSUFFICIENT_EVIDENCE' and r.reasons[0].code=='AMBIGUOUS_READING'
    assert audit(row['claim'],evidence,CATALOG['series'])['verdict']==r.verdict


def test_metadata_corruption_rejected():
    row=CASES[1];evidence=deepcopy(row['result']['observations']);evidence[0]['units']='Wrong unit'
    r=QuantitativeVerifier().verify(ClaimSpec.model_validate(row['claim']),[Observation.model_validate(o) for o in evidence])
    assert r.verdict=='INSUFFICIENT_EVIDENCE' and r.reasons[0].code=='SEMANTIC_MISMATCH'


def test_provider_failure_has_no_verdict_and_does_not_poison_next_claim():
    sample=CASES[1]
    row={'id':'A:C1','argument_id':'A','statement':sample['statement'],'arms':{'targeted':{
        'status':'grounded','eligibility':{'eligible':True},'construction':{'claim':sample['claim']}}}}
    class FailOnce:
        failed=False
        def observations(self,claim):
            if not self.failed:
                self.failed=True
                raise DependencyUnavailable('Simulated unavailable provider')
            return [Observation.model_validate(o) for o in sample['result']['observations']]
    client=FailOnce();first=execute(row,client,QuantitativeVerifier());second=execute(row,client,QuantitativeVerifier())
    assert first['status']=='provider_error' and 'result' not in first
    assert second['status']=='verified' and second['result']['verdict']=='SUPPORTED'
