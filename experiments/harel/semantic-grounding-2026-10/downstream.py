"""Separate live production checks from experimental interpretations on real FRED snapshots."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import sys
import time
import httpx

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'services/api/src'),str(HERE)]
from antagonist_contracts import ClaimSpec,Observation
from antagonist_ml.catalog import CATALOG
from antagonist_ml.periods import ANNUAL_MEAN,observation_groups
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from live_evidence import read, observation_snapshot
from dataset import write_jsonl

CORE=['series_id','period_a','period_b','operator','transformation','aggregation','comparison_basis']


def verify_spec(row,spec,*,gold=False):
    if not spec or spec.get('series_id') not in CATALOG['series']:
        return {'verdict':None,'reason':'no_complete_spec'}
    spec=dict(spec);meta=CATALOG['series'][spec['series_id']]
    if gold:
        # The challenge labels use human-readable geographic names; production
        # metadata for most IDs instead says "As defined by the FRED series".
        spec.update(geography=meta['geography'],unit=meta['units'])
    if spec.get('frequency')!=meta['frequency'] or spec.get('seasonal_adjustment')!=meta['seasonal_adjustment']:
        return {'verdict':None,'reason':'frequency_or_adjustment_mismatch'}
    try:
        if any(date.fromisoformat(spec[key])>date(2026,10,17) for key in ['period_a','period_b']):
            return {'verdict':None,'reason':'future_period'}
        claim=ClaimSpec(claim_text=row['text'],parser_version='experiment-only-trained-extraction',
            series_id=spec['series_id'],metric=meta['title'],period_a=spec['period_a'],period_b=spec['period_b'],
            operator=spec['operator'],transformation=spec.get('transformation','absolute_change'),
            comparison_basis=spec.get('comparison_basis','point'),
            aggregation=ANNUAL_MEAN if spec.get('aggregation')=='annual_mean' else meta['aggregation'],
            geography=spec.get('geography'),unit=spec.get('unit'))
    except (ValueError,TypeError,KeyError):
        return {'verdict':None,'reason':'invalid_spec'}
    record=observation_snapshot(spec['series_id'])
    values={o['date']:o['value'] for o in record['observations']}
    observations=[]
    for group in observation_groups(claim):
        for day in group:
            if day not in values: continue
            observations.append(Observation(observation_id=f'{claim.series_id}:{day}',series_id=claim.series_id,
                date=day,value=values[day],units=meta['units'],source='Frozen live FRED API response (experiment)',
                provider=meta['provider'],acquired_at=record['retrieved_at'],realtime_start=record['realtime_start'],
                realtime_end=record['realtime_end'],frequency=meta['frequency'],seasonal_adjustment=meta['seasonal_adjustment'],
                geography=meta['geography'],source_url=meta['source_url']))
    result=QuantitativeVerifier().verify(claim,observations)
    return {'verdict':result.verdict,'reason':';'.join(r.code for r in result.reasons),'explanation':result.explanation,
        'observation_count':len(observations),'series_id':claim.series_id}


def experimental(understanding_run='understanding', experiment_name='experimental'):
    rows=read(HERE/'data/challenge.jsonl')
    predictions={r['id']:r for r in read(HERE/'runs'/understanding_run/'challenge-predictions.jsonl')}
    results=[]
    for row in rows:
        pred=predictions[row['id']]
        expected=verify_spec(row,row.get('spec'),gold=True) if row.get('spec') else None
        accepted=bool(pred['constrained_accept'])
        actual=verify_spec(row,pred['learned_spec']) if accepted else {'verdict':None,'reason':'eligibility_gate'}
        same_spec=bool(row.get('spec')) and all(pred['learned_spec'].get(k,'point' if k=='comparison_basis' else None)==row['spec'].get(k,'point' if k=='comparison_basis' else None) for k in CORE)
        issued=actual['verdict'] in ['SUPPORTED','REFUTED']
        results.append({'id':row['id'],'text':row['text'],'expected_status':row['status'],'expected':expected,
            'eligibility_accepted':accepted,'actual':actual,'same_core_spec':same_spec,
            'issued_numeric_verdict':issued,'correct_interpretation_and_verdict':issued and row['status']=='answerable' and same_spec and expected and expected['verdict']==actual['verdict'],
            'opposite_numeric_verdict':issued and expected and expected['verdict'] in ['SUPPORTED','REFUTED'] and expected['verdict']!=actual['verdict']})
    summary={'understanding_run':understanding_run,'n':len(results),'answerable':sum(r['expected_status']=='answerable' for r in results),
        'eligible':sum(r['eligibility_accepted'] for r in results),
        'numeric_verdicts':sum(r['issued_numeric_verdict'] for r in results),
        'correct_interpretation_and_verdict':sum(bool(r['correct_interpretation_and_verdict']) for r in results),
        'opposite_numeric_verdicts':sum(bool(r['opposite_numeric_verdict']) for r in results),
        'numeric_verdicts_on_nonanswerable':sum(r['issued_numeric_verdict'] and r['expected_status']!='answerable' for r in results),
        'numeric_verdicts_with_wrong_interpretation':sum(r['issued_numeric_verdict'] and not r['same_core_spec'] for r in results),
        'note':'Experimental C+D interpretation followed by existing deterministic verifier over dated real FRED snapshots. Not deployed. No invented observations; correct numerical arithmetic cannot repair a wrong claim interpretation.'}
    out=HERE/'runs/downstream';out.mkdir(parents=True,exist_ok=True)
    write_jsonl(out/f'{experiment_name}-challenge.jsonl',results)
    (out/f'{experiment_name}-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2),flush=True)


def production():
    out=HERE/'runs/downstream';out.mkdir(parents=True,exist_ok=True)
    result_path=out/'production-http.jsonl'
    results=read(result_path) if result_path.exists() else []
    complete={r['id'] for r in results}
    rows=read(HERE/'data/golden.jsonl')+read(HERE/'data/challenge.jsonl')
    with httpx.Client(base_url='http://127.0.0.1:5175',timeout=180) as client:
        for i,row in enumerate(rows):
            if row['id'] in complete: continue
            started=time.perf_counter()
            response=client.post('/api/v1/analyze',json={'text':row['text'],'reference_date':row['reference_date'],'time_zone':row['time_zone']})
            item={'id':row['id'],'source':row['source']['kind'],'http_status':response.status_code,
                'latency_ms':(time.perf_counter()-started)*1000,'response':response.json()}
            results.append(item)
            with result_path.open('a',encoding='utf-8') as stream: stream.write(json.dumps(item)+'\n')
            if (i+1)%20==0: print(f'Actual production HTTP {i+1}/{len(rows)}',flush=True)
            time.sleep(.8)
    summary={}
    for dataset in ['team_authored_golden','agent_authored_independent_challenge']:
        subset=[r for r in results if r['source']==dataset]
        verdicts=Counter(r['response']['claim_results'][0]['verdict'] or 'NEEDS_CLARIFICATION' for r in subset if r['http_status']==200)
        summary[dataset]={'n':len(subset),'http_errors':sum(r['http_status']!=200 for r in subset),'verdict_counts':dict(verdicts)}
    summary['note']='Actual local production browser proxy/API, real semantic index and FRED calls; experimental models are not installed.'
    (out/'production-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('stage',choices=['experimental','production'])
    parser.add_argument('--understanding-run', default='understanding')
    parser.add_argument('--experiment-name', default='experimental')
    args=parser.parse_args()
    experimental(args.understanding_run, args.experiment_name) if args.stage=='experimental' else production()
