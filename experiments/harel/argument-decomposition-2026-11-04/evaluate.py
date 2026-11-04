"""Reference-only scoring. Inference never imports this module or golden labels."""
from collections import Counter,defaultdict
import argparse
import json
from pathlib import Path
from argument_schema import Argument

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]


def span(s):return (s['start'],s['end'])
def key(link,ids):
    return (tuple(sorted(ids.get(x,'UNMATCHED:'+x) for x in link['premise_ids'])),
        ids.get(link['conclusion_id'],'UNMATCHED:'+link['conclusion_id']),link['premise_combination'],
        link['relation'],link['inference_kind'],link['polarity'])


def score(case,result):
    gold=case['expected'];expected=gold['statements'];pred=result.get('prediction')
    row={'id':case['id'],'family':case['family'],'expected_claims':len(expected),'expected_links':len(gold['links']),
        'limit_expected':gold['expected_limit_status'],'error':result.get('error'),'graph_exact':False,'schema_valid':False}
    if pred is None:
        row.update(predicted_claims=0,matched_claims=0,predicted_links=0,matched_links=0,attributes={},limit_correct=False,
            statements_exact=False,links_exact=False,disjunction_exact=False)
        return row
    Argument.model_validate(pred);row['schema_valid']=True
    nodes=pred['statements'];mapping={};gs={span(s):s for s in expected}
    for s in nodes:
        if span(s) in gs:mapping[s['id']]=gs[span(s)]['id']
    identity={s['id']:s['id'] for s in expected}
    want={key(l,identity) for l in gold['links']};got={key(l,mapping) for l in pred['links']}
    attrs={};attribute_fields=['assertion_mode','statement_type','negated','date_context','subject_context']
    for field in attribute_fields:
        correct=0
        for s in nodes:
            if s['id'] not in mapping:continue
            v=s[field]
            if field.endswith('_context') and v.startswith('C'):v=mapping.get(v,'UNMATCHED:'+v)
            correct+=v==gs[span(s)][field]
        attrs[field]={'correct':correct,'matched_span_denominator':len(mapping),'reference_denominator':len(expected)}
    disj=sorted(mapping.get(x,'UNMATCHED:'+x) for x in pred['disjunction'])
    row.update(predicted_claims=len(nodes),matched_claims=len(mapping),predicted_links=len(got),matched_links=len(want&got),
        false_positive_links=[list(x) for x in sorted(got-want)],missing_links=[list(x) for x in sorted(want-got)],attributes=attrs,
        statements_exact=len(nodes)==len(expected)==len(mapping),links_exact=want==got,disjunction_exact=disj==sorted(gold['disjunction']),
        limit_correct=(pred['status']=='overflow')==(gold['expected_limit_status']=='overflow'),
        output_status=pred['status'],uncertainties=pred['uncertainties'])
    row['graph_exact']=row['statements_exact'] and row['links_exact'] and row['disjunction_exact'] and all(v['correct']==len(expected) for v in attrs.values())
    row['span_and_links_exact']=row['statements_exact'] and row['links_exact'] and row['disjunction_exact']
    row['missing_spans']=[s for s in expected if s['id'] not in set(mapping.values())]
    row['extra_spans']=[s for s in nodes if s['id'] not in mapping]
    return row


def summarize(rows):
    ordinary=[r for r in rows if r['limit_expected']=='within_limit']
    sums={k:sum(r[k] for r in ordinary) for k in ('expected_claims','predicted_claims','matched_claims','expected_links','predicted_links','matched_links')}
    fraction=lambda a,b:a/b if b else None
    fields={}
    for field in ('assertion_mode','statement_type','negated','date_context','subject_context'):
        fields[field]={'correct':sum(r.get('attributes',{}).get(field,{}).get('correct',0) for r in ordinary),
            'reference_denominator':sums['expected_claims'],'matched_span_denominator':sums['matched_claims']}
    return dict(cases=len(rows),within_limit_cases=len(ordinary),schema_valid=sum(r['schema_valid'] for r in rows),
        errors=sum(bool(r.get('error')) for r in rows),full_graph_exact=sum(r['graph_exact'] for r in ordinary),
        spans_and_links_exact=sum(r.get('span_and_links_exact',False) for r in ordinary),
        claim_spans_exact_cases=sum(r['statements_exact'] for r in ordinary),link_exact_cases=sum(r['links_exact'] for r in ordinary),
        limit_correct=sum(r['limit_correct'] for r in rows),
        expected_overflow_cases=sum(r['limit_expected']=='overflow' for r in rows),
        overflow_handled=sum(r['limit_expected']=='overflow' and r['limit_correct'] for r in rows),
        statement_precision=fraction(sums['matched_claims'],sums['predicted_claims']),statement_recall=fraction(sums['matched_claims'],sums['expected_claims']),
        link_precision=fraction(sums['matched_links'],sums['predicted_links']),link_recall=fraction(sums['matched_links'],sums['expected_links']),
        attributes=fields,**sums)


def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',required=True,choices=['raw','oracle']);args=p.parse_args()
    golden=json.loads((ROOT/'golden_dataset/arguments/v1.json').read_bytes())['cases']
    results=json.loads((HERE/'runs'/args.mode/'results.json').read_bytes())['results']
    assert len(golden)==len(results)==50
    rows=[]
    for case,result in zip(golden,results):
        assert case['id']==result['id'];rows.append(score(case,result))
    report={'mode':args.mode,'summary':summarize(rows),'families':{f:summarize([r for r in rows if r['family']==f]) for f in sorted({r['family'] for r in rows})},'cases':rows,
        'interpretation':'Strict exact-span alignment before link/attribute scoring. Full graph includes assertion scope, type, negation and context references. The one intentional overflow case is scored separately, not silently removed.'}
    with (HERE/'runs'/args.mode/'scored.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'mode':args.mode,**report['summary']}))


if __name__=='__main__':main()
