"""Score frozen interpretations before eligibility, then score executable outputs.

Only this evaluation layer reads references. No model calls or FRED requests.
"""
import argparse
from collections import Counter,defaultdict
from copy import deepcopy
import json
from bootstrap import HERE,V3
from layers import decode,compile_frame,eligibility
from dataset import canonicalize_claim,ABSTENTION
from baseline import evaluate_baseline
from score_results import score_one


def evaluate(cases,contexts,requests,responses):
    assert len(cases)==len(requests)==len(responses)
    rows=[]
    for case,request,response in zip(cases,requests,responses):
        assert case['id']==response['id'] and case['text']==request['state']['claim']
        row={'id':case['id'],'text':case['text'],'expected_status':case['expected']['status']}
        try:
            if response['status']!='received':raise ValueError('provider_error')
            frame=decode(response['response'],request);row['interpretation']=frame
            try:
                compiled=compile_frame(frame,request)
            except Exception as error:
                compiled={'status':'construction_error','claim':None,'reason':type(error).__name__+': '+str(error)}
            row['construction']=compiled
            e=eligibility(compiled,frame,request);row['eligibility']=e
            canonical=None
            if compiled['status']=='constructed':
                try:canonical=canonicalize_claim(compiled['claim'])
                except (ValueError,KeyError,TypeError,ZeroDivisionError) as error:row['canonicalization_issue']=str(error)
            row['proposed_canonical']=canonical
            row['positive_interpretation_exact']=case['expected']['status']=='grounded' and canonical in case.get('allowed_references',[case['expected']])
            if compiled['status']=='construction_error':final={'status':'error','prediction':None,'reason':compiled['reason']}
            else:final={'status':'grounded' if e['eligible'] else 'abstained','prediction':compiled['claim'] if e['eligible'] else None,'reason':json.dumps(e['issues'])}
            row['final']=score_one(case,final,candidate_ids=[c['series_id'] for c in contexts[case['id']]])
            # Score explicit source-field annotations regardless of executability.
            row['raw_fields']={k:{'expected':v,'actual':frame.get(k),'exact':frame.get(k)==v} for k,v in case.get('raw_expected',{}).items()}
        except Exception as error:
            row['error']=type(error).__name__+': '+str(error)
            row['final']={'status':'error','exact':False,'unsafe_acceptance':False}
        b=evaluate_baseline(case['text'],contexts[case['id']],reference_date=case.get('reference_date','2026-10-18'))
        row['baseline']=score_one(case,b,candidate_ids=[c['series_id'] for c in contexts[case['id']]],baseline=True)
        row['baseline_raw']=b
        rows.append(row)
    positive=[r for r in rows if r['expected_status']=='grounded']
    constructed=[r for r in rows if r.get('construction',{}).get('status')=='constructed']
    counts=Counter(r.get('construction',{}).get('status','decode_error') for r in rows)
    reasons=Counter(x['kind'] for r in rows for x in r.get('eligibility',{}).get('issues',[]))
    raw=defaultdict(lambda:{'correct':0,'total':0})
    for r in rows:
        for k,v in r.get('raw_fields',{}).items():raw[k]['correct']+=v['exact'];raw[k]['total']+=1
    summary={'cases':len(rows),'positive_cases':len(positive),'construction_statuses':dict(counts),
        'positive_predicate_exact_before_eligibility':sum(r.get('positive_interpretation_exact',False) for r in positive),
        'positive_predicate_unscorable':sum(r.get('proposed_canonical') is None for r in positive),
        'schema_constructed':len(constructed),'eligible':sum(r.get('eligibility',{}).get('eligible',False) for r in rows),
        'eligibility_issues':dict(reasons),
        'correct_positive_predictions_rejected':sum(r.get('positive_interpretation_exact',False) and not r['eligibility']['eligible'] for r in positive),
        'final_exact':sum(r['final']['exact'] for r in rows),'baseline_exact':sum(r['baseline']['exact'] for r in rows),
        'unsupported_accepted':sum(r['expected_status']=='abstained' and r['final']['status']=='grounded' for r in rows),
        'incorrect_eligible_positive':sum(r['expected_status']=='grounded' and r['final']['status']=='grounded' and not r['final']['exact'] for r in rows),
        'raw_fields':dict(raw),'raw_field_total_correct':sum(v['correct'] for v in raw.values()),'raw_field_total':sum(v['total'] for v in raw.values()),
        'raw_case_exact':sum(bool(r.get('raw_fields')) and all(v['exact'] for v in r['raw_fields'].values()) for r in rows)}
    return {'summary':summary,'results':rows}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--cohort',required=True);parser.add_argument('--replay-v3',action='store_true')
    args=parser.parse_args()
    if args.replay_v3:
        mapping={'golden':'sequential2-golden','dev':'sequential2-dev','regression40':'final-regression40','catalog':'final-catalog','fresh24':'final-fresh'}
        folder=V3/'runs'/mapping[args.cohort]
        responses=[{'id':c['id'],'status':'received','response':c['result']['response']} for c in json.loads((folder/'results.json').read_bytes())['cases']]
        out=HERE/'runs'/('replay-v3-'+args.cohort)/'evaluation.json'
    else:
        folder=HERE/'inputs'/args.cohort
        responses=json.loads((HERE/'runs'/args.cohort/'responses.json').read_bytes())['results']
        out=HERE/'runs'/args.cohort/'evaluation.json'
    read=lambda name:json.loads((folder/name).read_bytes())
    report=evaluate(read('cases.json'),read('contexts.json'),read('requests.json'),responses)
    report['mode']='offline_v3_response_replay_through_v4_layers' if args.replay_v3 else 'new_v4_provider_responses'
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'cohort':args.cohort,'mode':report['mode'],**report['summary']}))


if __name__=='__main__':main()
