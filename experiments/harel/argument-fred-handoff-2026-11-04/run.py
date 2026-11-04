"""Pass frozen actual Jev schemas to unchanged production FRED client/verifier."""
import argparse
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
import json
import logging
import os
from pathlib import Path
import sys
from time import monotonic,sleep
import httpx

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
for path in ('services/api/src','ml/src','packages/contracts/src'):sys.path.insert(0,str(ROOT/path))
from antagonist_contracts import ClaimSpec
from antagonist_api.observations import ObservationClient
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier,claim_problem
from antagonist_api.catalog import CATALOG
from antagonist_api.errors import DependencyUnavailable
from antagonist_ml.inference.check_periods import required_observations
from arithmetic import audit

PREVIOUS=HERE.with_name('argument-decomposition-v2-2026-11-04')
SOURCES=['services/api/src/antagonist_api/observations.py','services/api/src/antagonist_api/verification/quantitative_verifier.py',
    'services/api/src/antagonist_api/verification/compositional_verifier.py','ml/src/antagonist_ml/inference/check_periods.py',
    'packages/contracts/src/antagonist_contracts/models.py','configs/catalog.yaml','configs/fred_catalog.json','services/api/uv.lock']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def safe_write(path,data):
    body=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
    for name in ('FRED_API_KEY','JEV_API_KEY'):
        secret=os.getenv(name)
        if secret and secret in body:raise ValueError('Credential detected; refusing persistence')
    path.write_text(body,encoding='utf-8',newline='\n')


class Capture:
    """Rate-limited real transport, with exact-response cache inside this run only."""
    def __init__(self,folder,replay=None):
        self.folder=folder;self.original=httpx.get;self.calls=[];self.cache={};self.last=0;self.replay=replay;self.fatal=False
        if replay:
            for r in json.loads(replay.read_bytes())['calls']:
                if r.get('body') is not None and r.get('status_code')==200:self.cache.setdefault(self.key(r['params']),r)
    @staticmethod
    def key(params):return json.dumps({k:v for k,v in params.items() if k not in ('api_key','realtime_start','realtime_end')},sort_keys=True)
    def get(self,url,*,params,timeout):
        if url!='https://api.stlouisfed.org/fred/series/observations':raise ValueError('Unexpected HTTP destination')
        clean={k:v for k,v in params.items() if k!='api_key'};key=self.key(clean);cached=self.cache.get(key)
        pinned={k:clean[k] for k in ('realtime_start','realtime_end') if k in clean}
        if cached and all(cached['body'].get(k)==v for k,v in pinned.items()):
            row={'params':clean,'status_code':200,'body':cached['body'],'transport':'recorded_replay' if self.replay else 'same_run_cache',
                'original_fetched_at_utc':cached.get('fetched_at_utc',cached.get('original_fetched_at_utc'))}
            self.calls.append(row)
            return httpx.Response(200,json=row['body'],request=httpx.Request('GET',url))
        if self.replay:raise RuntimeError('Recorded request not available for replay')
        if self.fatal:raise httpx.RequestError('Stopped after provider authentication/rate-limit failure')
        sleep(max(0,.65-(monotonic()-self.last)));self.last=monotonic()
        row={'params':clean,'transport':'live','fetched_at_utc':datetime.now(timezone.utc).isoformat()}
        try:
            response=self.original(url,params=params,timeout=timeout);row['status_code']=response.status_code
            try:row['body']=response.json()
            except ValueError:row['body']=None
            self.calls.append(row)
            if response.status_code in (401,403,429):self.fatal=True
            if response.status_code==200:self.cache[key]=row
            return response
        except httpx.HTTPError as error:
            row['error_type']=type(error).__name__;self.calls.append(row);raise


def execute(row,client,verifier):
    selected=row['arms']['targeted'];node=row['statement'];out={'id':row['id'],'argument_id':row['argument_id'],'statement':node,'input_status':selected['status']}
    if selected['status']!='grounded':return {**out,'status':'skipped','reason':'Input is not eligible: '+selected['status']}
    if node['assertion_mode']!='asserted' or node['statement_type']!='historical_numeric' or node['negated']:
        return {**out,'status':'blocked_scope','reason':'Only affirmative asserted historical statements are tested'}
    if not selected['eligibility']['eligible']:return {**out,'status':'blocked_eligibility'}
    claim=ClaimSpec.model_validate(selected['construction']['claim']);out['claim']=claim.model_dump(mode='json')
    problem=claim_problem(claim)
    if problem:return {**out,'status':'blocked_contract','reason':problem.model_dump(mode='json')}
    out['required_observations']=[{'series_id':s,'date':d} for s,d in required_observations(claim.verification_check,CATALOG['series'])]
    try:
        evidence=client.observations(claim)
        result=verifier.verify(claim,evidence)
        out.update(status='verified',result=result.model_dump(mode='json'))
        independent=audit(out['claim'],[o.model_dump(mode='json') for o in evidence],CATALOG['series'])
        out['independent_arithmetic']=independent
        verdict_match=result.verdict==independent['verdict']
        numeric_match=(Decimal(result.calculation.result)==Decimal(independent['displayed_result'])) if result.calculation and independent.get('displayed_result') is not None else result.calculation is None and independent.get('displayed_result') is None
        out['arithmetic_agrees']=verdict_match and numeric_match
    except DependencyUnavailable:out.update(status='provider_error',error_type='DependencyUnavailable')
    except Exception as error:out.update(status='audit_or_runtime_error',error_type=type(error).__name__)
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('--tag',required=True);p.add_argument('--argument');p.add_argument('--replay',type=Path);args=p.parse_args()
    folder=HERE/'runs'/args.tag;folder.mkdir(parents=True,exist_ok=False)
    for name in ('httpx','httpcore','antagonist_api'):logging.getLogger(name).setLevel(logging.CRITICAL)
    inputs=[];hashes={}
    for tag in ('schema-natural-reserved','schema-natural-edges'):
        path=PREVIOUS/'runs'/tag/'evaluation.json';hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(path)
        inputs+=json.loads(path.read_bytes())['results']
    if args.argument:inputs=[r for r in inputs if r['argument_id']==args.argument]
    assert len({r['id'] for r in inputs})==len(inputs)
    if not args.replay and not os.getenv('FRED_API_KEY'):raise ValueError('FRED_API_KEY is required in local environment')
    protocol={'started_at_utc':datetime.now(timezone.utc).isoformat(),'mode':'recorded_http_replay' if args.replay else 'live_fred_with_same_run_exact_response_cache',
        'input_sha256':hashes,'production_source_sha256':{name:sha(ROOT/name) for name in SOURCES},
        'harness_source_sha256':{p.name:sha(p) for p in HERE.glob('*.py')},'statements':len(inputs),'eligible':sum(r['arms']['targeted']['status']=='grounded' for r in inputs),
        'model_calls':0,'provider_cache_note':'Cache only reuses identical series/date queries with matching requested realtime interval. Each record retains original wire timestamp. Observation acquired_at is the unchanged client batch-construction timestamp.',
        'arithmetic_note':'Independent Fraction calculations over actual observations; no golden economic truth labels.'}
    safe_write(folder/'protocol.json',protocol)
    capture=Capture(folder,args.replay);httpx.get=capture.get;client=ObservationClient(api_key='offline-replay' if args.replay else None);verifier=QuantitativeVerifier();rows=[]
    try:
        for i,row in enumerate(inputs,1):
            before=len(capture.calls);out=execute(row,client,verifier);out['request_indices']=list(range(before,len(capture.calls)));rows.append(out)
            if out['status']=='skipped':assert len(capture.calls)==before
            safe_write(folder/(row['id'].replace(':','-')+'.json'),out)
            if i%10==0 or i==len(inputs):
                safe_write(folder/'http.json',{'calls':capture.calls})
                print(json.dumps({'completed':i,'total':len(inputs),'live_http':sum(c['transport']=='live' for c in capture.calls),'statuses':dict(Counter(r['status'] for r in rows))}),flush=True)
    finally:httpx.get=capture.original;safe_write(folder/'http.json',{'calls':capture.calls})
    summary={'statements':len(rows),'statuses':dict(Counter(r['status'] for r in rows)),
        'verdicts':dict(Counter(r['result']['verdict'] for r in rows if r['status']=='verified')),
        'reasons':dict(Counter(reason['code'] for r in rows if r['status']=='verified' for reason in r['result']['reasons'])),
        'arithmetic_checked':sum(r['status']=='verified' for r in rows),'arithmetic_agrees':sum(r.get('arithmetic_agrees',False) for r in rows),
        'http_transport_counts':dict(Counter(r['transport'] for r in capture.calls)),
        'required_series':len({x['series_id'] for r in rows for x in r.get('required_observations',[])}),
        'distinct_required_points':len({(x['series_id'],x['date']) for r in rows for x in r.get('required_observations',[])})}
    safe_write(folder/'results.json',{'protocol':protocol,'finished_at_utc':datetime.now(timezone.utc).isoformat(),'summary':summary,'results':rows})
    print(json.dumps(summary))


if __name__=='__main__':main()
