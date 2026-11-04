"""Two sequential calls over frozen requests; no decoding, scoring or FRED calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
from dotenv import dotenv_values
from typesafe_sdk import TypeSafeClient, RetryPolicy

HERE=Path(__file__).resolve().parent
MODEL='jev-1.14.0'


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cohort',required=True);parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args();folder=HERE/'inputs'/args.cohort
    requests=json.loads((folder/'requests.json').read_bytes())
    cases=json.loads((folder/'cases.json').read_bytes())
    destination=HERE/'runs'/args.cohort
    destination.mkdir(parents=True,exist_ok=False)
    key=dotenv_values(HERE.parents[2]/'.env').get('JEV_API_KEY')
    if not key:raise ValueError('Missing local Jev credential')
    def one(i):
        begin=perf_counter();stages=[]
        try:
            original=requests[i]
            first_keys={'scope','metric0','metric1','period_count'}|{k for k in original['questions'] if k.startswith('extract_')}
            first={'state':original['state'],'questions':{k:v for k,v in original['questions'].items() if k in first_keys}}
            with TypeSafeClient(api_key=key,base_url='https://api.typesafe.ai',model=MODEL,timeout=30,retry=RetryPolicy(max_retries=0)) as client:
                a=client.system_one(**first).model_dump(mode='json');stages.append(dict(request=first,response=a))
                selected={k:dict(choice=v['choice'],selected_option=first['questions'][k]['criteria'][v['choice']],probability=v['probabilities'][v['choice']]) for k,v in a['answers'].items()}
                second={'state':{**original['state'],'resolved_source_selections':selected},'questions':{k:v for k,v in original['questions'].items() if k not in first_keys}}
                b=client.system_one(**second).model_dump(mode='json');stages.append(dict(request=second,response=b))
            if a['model']!=MODEL or b['model']!=MODEL:raise ValueError('Model version mismatch')
            assert not (a['answers'].keys() & b['answers'].keys())
            result=dict(id=cases[i]['id'],status='received',response={'answers':{**a['answers'],**b['answers']},'model':MODEL,
                'response_origin':'Locally merged disjoint answers; actual provider payloads are in stages'},stages=stages)
        except Exception as error:
            result=dict(id=cases[i]['id'],status='error',error=type(error).__name__,stages=stages)
        result['latency_ms']=(perf_counter()-begin)*1000
        body=json.dumps(result,ensure_ascii=False)
        assert key not in body
        (destination/f'{i:04d}.json').write_text(body+'\n',encoding='utf-8')
        return result
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=[]
        for i,result in enumerate(pool.map(one,range(len(cases))),1):
            results.append(result)
            if i%50==0 or i==len(cases):print(json.dumps({'completed':i,'total':len(cases),'cohort':args.cohort}),flush=True)
    report=dict(model=MODEL,finished_at_utc=datetime.now(timezone.utc).isoformat(),requests_sha256=hashlib.sha256((folder/'requests.json').read_bytes()).hexdigest(),results=results)
    (destination/'responses.json').write_text(json.dumps(report,ensure_ascii=False)+'\n',encoding='utf-8')
    print(json.dumps({'cohort':args.cohort,'errors':sum(r['status']=='error' for r in results)}))


if __name__=='__main__':main()
