"""Live raw-text and oracle-span diagnostic; frozen inputs kept outside requests."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
from dotenv import dotenv_values
from typesafe_sdk import TypeSafeClient,RetryPolicy
import extractor as ex

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def execute(text,call,mode='raw',oracle_spans=None):
    text=text.strip();uncertainties=[]
    if len(text)>8000:raise ValueError('Input exceeds transport character limit')
    if len(ex.tokens(text))>ex.MAX_TOKENS:return ex.limited(text,'More than 240 source tokens',mode)
    def ask(request,tag):
        d=ex.picked(call(request,tag),request)
        uncertainties.extend(tag+':'+k for k,v in d.items() if v['probability']<.65)
        return d
    if mode=='oracle':
        if oracle_spans is None:raise ValueError('Oracle spans required only for diagnostic')
        statements=[{k:s[k] for k in ('id','text','start','end')} for s in oracle_spans]
        if len(statements)>ex.MAX_CLAIMS:return ex.limited(text,'Oracle count exceeds six',mode)
    else:
        count=ask(ex.count_request(text),'count')['count']['choice']
        if count=='overflow':return ex.limited(text,'Model reported more than six propositions',mode)
        count=int(count)
        if count==0:
            return ex.limited(text,'No propositions selected; original text remains unhandled',mode)
        decisions=ask(ex.span_request(text,count),'spans')
        statements=ex.statements_from_spans(text,count,decisions)
    attrs=ask(ex.attribute_request(text,statements),'attributes')
    link_answers={s['id']:ask(ex.link_request(text,statements,s),'link_'+s['id']) for s in statements}
    return ex.envelope(text,statements,attrs,link_answers,uncertainties,mode)


def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['raw','oracle'],required=True);p.add_argument('--workers',type=int,default=3)
    args=p.parse_args();source=ROOT/'golden_dataset/arguments/v1.json';cases=json.loads(source.read_bytes())['cases']
    freeze=json.loads((HERE/'freeze.json').read_bytes())
    assert hashlib.sha256(source.read_bytes()).hexdigest()==freeze['golden_sha256']
    for name,h in freeze['source_sha256'].items():assert hashlib.sha256((HERE/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,name
    destination=HERE/'runs'/args.mode;destination.mkdir(parents=True,exist_ok=False)
    key=dotenv_values(ROOT/'.env').get('JEV_API_KEY')
    if not key:raise ValueError('Missing Jev credential')
    def work(case):
        stages=[];begin=perf_counter()
        def call(request,tag):
            with TypeSafeClient(api_key=key,base_url='https://api.typesafe.ai',model=ex.MODEL,timeout=30,retry=RetryPolicy(max_retries=0)) as client:
                response=client.system_one(**request).model_dump(mode='json')
            stages.append(dict(stage=tag,request=request,response=response))
            if response['model']!=ex.MODEL:raise ValueError('Unexpected returned model')
            return response
        try:
            prediction=execute(case['submitted_text'],call,args.mode,case['expected']['statements'] if args.mode=='oracle' else None)
            result=dict(id=case['id'],status='ok',prediction=prediction)
        except Exception as error:
            result=dict(id=case['id'],status='error',prediction=None,error=type(error).__name__+': '+str(error))
        result.update(stages=stages,latency_ms=(perf_counter()-begin)*1000)
        content=json.dumps(result,ensure_ascii=False)
        if key in content:raise ValueError('Secret detected; refusing persistence')
        (destination/(case['id']+'.json')).write_text(content+'\n',encoding='utf-8')
        return result
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=[]
        for i,r in enumerate(pool.map(work,cases),1):
            results.append(r)
            if i%10==0:print(json.dumps({'mode':args.mode,'completed':i,'total':len(cases),'errors_so_far':sum(x['status']=='error' for x in results)}),flush=True)
    report=dict(mode=args.mode,golden_sha256=freeze['golden_sha256'],finished_at_utc=datetime.now(timezone.utc).isoformat(),results=results)
    (destination/'results.json').write_text(json.dumps(report,ensure_ascii=False)+'\n',encoding='utf-8')


if __name__=='__main__':main()
