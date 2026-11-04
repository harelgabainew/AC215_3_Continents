"""Offline native schema compilation and reference scoring. Run in locked ml env."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.with_name('jev-grounding-v4-2026-11-04')))
from layers import decode,compile_frame,eligibility
from baseline import evaluate_baseline
from dataset import canonicalize_claim,canonicalize_check
from antagonist_contracts import VerificationMetric,ClaimSpec
from antagonist_ml.inference.composition import make_check


def reference_canonical(ref):
    check=make_check(ref['kind'],VerificationMetric(series=ref['series'],transform=ref['transform']),
        VerificationMetric(series=ref['right_series']) if ref.get('right_series') else None,
        ref['periods'],ref['operator'])
    return canonicalize_check(check.model_dump(mode='json'))


def evaluate(source):
    report=json.loads(source.read_bytes());rows=[]
    for r in report['results']:
        row={'id':r['id'],'argument_id':r['argument_id'],'statement':r['statement'],'source_status':r['status'],'arms':{}}
        if r['status']!='received':
            for arm in ('frozen','targeted','baseline'):row['arms'][arm]={'status':r['status'],'canonical':None}
        else:
            for arm,data in r['arms'].items():
                try:
                    frame=decode(data['response'],data['request']);compiled=compile_frame(frame,data['request']);e=eligibility(compiled,frame,data['request'])
                    canonical=None;canonical_issue=None
                    if compiled['claim']:
                        try:canonical=canonicalize_claim(compiled['claim'])
                        except (ValueError,TypeError,KeyError) as error:canonical_issue=str(error)
                    if compiled['claim']:
                        compiled['claim']['claim_id']=r['statement']['id'];compiled['claim']['claim_text']=r['statement']['text']
                        ClaimSpec.model_validate(compiled['claim'])
                    row['arms'][arm]={'status':'grounded' if e['eligible'] else 'abstained','canonical':canonical,
                        'interpretation':frame,'construction':compiled,'eligibility':e,'canonicalization_issue':canonical_issue}
                except Exception as error:row['arms'][arm]={'status':'error','canonical':None,'reason':type(error).__name__+': '+str(error)}
            b=evaluate_baseline(r['context_resolution']['query'],r['retrieval']['candidate_context'])
            row['arms']['baseline']={'status':b['status'],'canonical':b['prediction'],'raw':b}
        rows.append(row)
    edges=json.loads((ROOT/'golden_dataset/arguments/natural-v1.json').read_bytes())['cases']
    corrections=json.loads((ROOT/'golden_dataset/arguments/edge-reference-corrections-v1.json').read_bytes())['corrections']
    available={name for name in report['protocol']['graph_sources']};edge_split='reserved' if any('reserved' in name for name in available) else 'development'
    annotated=[]
    for c in edges:
        if c['split']!=edge_split or c['expected']['expected_limit_status']=='overflow':continue
        for s in c['expected']['statements']:
            key=c['id']+':'+s['id'];ref=corrections.get(key,{}).get('reference',c['grounding_references'][s['id']])
            if ref['status']=='not_annotated':continue
            match=next((r for r in rows if r['argument_id']==c['id'] and (r['statement']['start'],r['statement']['end'])==(s['start'],s['end'])),None)
            expected=reference_canonical(ref) if ref['status']=='grounded' else None
            a={'id':key,'reference':ref,'expected_canonical':expected,'matched_prediction':match['id'] if match else None,'scores':{}}
            for arm in ('frozen','targeted','baseline'):
                actual=match['arms'][arm] if match else {'status':'missing','canonical':None}
                exact=(actual['status']=='grounded' and actual['canonical']==expected) if expected else actual['status']==ref['status']
                a['scores'][arm]={'exact':exact,'actual_status':actual['status'],'meaning_exact_before_eligibility':bool(expected and actual['canonical']==expected),
                    'incorrect_accepted':actual['status']=='grounded' and not exact}
            annotated.append(a)
    summary={'source_statements':len(rows),'annotated_statements':len(annotated),'positive_references':sum(r['reference']['status']=='grounded' for r in annotated),
        'abstention_references':sum(r['reference']['status']=='abstained' for r in annotated),'scope_skip_references':sum(r['reference']['status']=='skipped_scope_or_type' for r in annotated),'arms':{}}
    for arm in ('frozen','targeted','baseline'):
        summary['arms'][arm]={'statuses':dict(Counter(r['arms'][arm]['status'] for r in rows)),
            'annotated_exact':sum(r['scores'][arm]['exact'] for r in annotated),
            'positive_exact':sum(r['reference']['status']=='grounded' and r['scores'][arm]['exact'] for r in annotated),
            'meaning_exact_before_eligibility':sum(r['scores'][arm]['meaning_exact_before_eligibility'] for r in annotated),
            'incorrect_accepted':sum(r['scores'][arm]['incorrect_accepted'] for r in annotated),
            'failure_ids':[r['id'] for r in annotated if not r['scores'][arm]['exact']]}
    return {'summary':summary,'results':rows,'annotated':annotated,'scope':'Native-schema meanings and static eligibility; no FRED observations or truth checking.'}


def main():
    p=argparse.ArgumentParser();p.add_argument('--tag',required=True);args=p.parse_args()
    path=HERE/'runs'/args.tag/'evaluation.json'
    result=evaluate(path.with_name('results.json'))
    with path.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False);f.write('\n')
    print(json.dumps(result['summary']))


if __name__=='__main__':main()
