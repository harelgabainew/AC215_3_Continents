"""Immutable per-run source snapshots and separate development/reserved execution."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
from dotenv import dotenv_values
from typesafe_sdk import TypeSafeClient,RetryPolicy
import pipeline
from metrics import score,summarize

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]


def inputs(cohort):
    old=json.loads((ROOT/'golden_dataset/arguments/v1.json').read_bytes())['cases']
    edges=json.loads((ROOT/'golden_dataset/arguments/edge-v1.json').read_bytes())['cases']
    return old if cohort=='old' else [c for c in edges if c['split']==cohort]


def main():
    p=argparse.ArgumentParser();p.add_argument('--arm',choices=['baseline','clean','focused','sequential','refined','reviewed'],required=True);p.add_argument('--cohort',choices=['old','development','reserved'],required=True);p.add_argument('--tag',required=True);args=p.parse_args()
    cases=inputs(args.cohort);out=HERE/'runs'/args.tag;out.mkdir(parents=True,exist_ok=False)
    snapshot={}
    for file in HERE.glob('*.py'):
        data=file.read_bytes().replace(b'\r\n',b'\n');snapshot[file.name]=hashlib.sha256(data).hexdigest();(out/'source').mkdir(exist_ok=True);(out/'source'/file.name).write_bytes(data)
    protocol={'arm':args.arm,'cohort':args.cohort,'started_at_utc':datetime.now(timezone.utc).isoformat(),'source_sha256':snapshot,
        'cases_sha256':hashlib.sha256(json.dumps(cases,sort_keys=True).encode()).hexdigest(),'workers':3,'retries':0,'model':pipeline.MODEL}
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf-8')
    key=dotenv_values(ROOT/'.env').get('JEV_API_KEY');assert key
    def work(case):
        stages=[];begin=perf_counter()
        def call(request,tag):
            with TypeSafeClient(api_key=key,base_url='https://api.typesafe.ai',model=pipeline.MODEL,timeout=30,retry=RetryPolicy(max_retries=0)) as client:
                response=client.system_one(**request).model_dump(mode='json')
            stages.append(dict(stage=tag,request=request,response=response))
            if response['model']!=pipeline.MODEL:raise ValueError('Unexpected model')
            return response
        try:r={'id':case['id'],'prediction':pipeline.run(case['submitted_text'],call,args.arm),'status':'ok'}
        except Exception as e:r={'id':case['id'],'prediction':None,'status':'error','error':type(e).__name__+': '+str(e)}
        r.update(stages=stages,latency_ms=(perf_counter()-begin)*1000)
        content=json.dumps(r,ensure_ascii=False);assert key not in content
        (out/(case['id']+'.json')).write_text(content+'\n',encoding='utf-8')
        return r
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=[]
        for i,r in enumerate(pool.map(work,cases),1):
            results.append(r)
            if i%10==0:print(json.dumps({'tag':args.tag,'completed':i,'total':len(cases)}),flush=True)
    rows=[score(c,r) for c,r in zip(cases,results)]
    for c,r,row in zip(cases,results,rows):
        row['expected_count']=len(c['expected']['statements']);row['predicted_count']=len(r['prediction']['statements']) if r['prediction'] else None
        if not c['expected']['statements']:
            row['graph_exact']=row['graph_exact'] and r['prediction']['status']=='no_claims'
    report={'protocol':protocol,'results':results,'scores':rows,'summary':summarize(rows)}
    report['summary']['count_correct_within_limit']=sum(r['expected_count']==r['predicted_count'] for r in rows if r['limit_expected']=='within_limit')
    report['summary']['by_expected_count']={str(n):{'cases':sum(r['expected_count']==n for r in rows),'graph_exact':sum(r['expected_count']==n and r['graph_exact'] for r in rows)} for n in sorted({r['expected_count'] for r in rows})}
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'tag':args.tag,**report['summary']}))


if __name__=='__main__':main()
