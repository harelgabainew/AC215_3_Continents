"""Offline per-statement handoff using the unchanged production grounder.

All indexed candidates are supplied as a controlled metadata pool, not a live
retrieval measurement. No FRED observations are fetched. Shared references are
retained for later resolution instead of being rewritten into invented queries.
"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
V3=HERE.with_name('jev-grounding-v3-2026-11-04')
V2=HERE.with_name('jev-grounding-v2-2026-11-04')
sys.path.insert(0,str(V3))
from baseline import evaluate_baseline
from antagonist_contracts import ClaimSpec


def handoff(text,statements,candidates):
    by={s['id']:s for s in statements};rows=[]
    for s in statements:
        context_refs=sorted({s[k] for k in ('date_context','subject_context') if s[k] not in ('self','none')})
        row={'statement_id':s['id'],'grounding_input':{'text':s['text'],'source_span':{'start':s['start'],'end':s['end']},
            'argument_text':text,'context_references':[{ 'id':c,'text':by[c]['text'] if c in by else text if c=='argument' else None} for c in context_refs]},
            'claim_spec':None,'diagnostic_only':True}
        if s['assertion_mode']!='asserted':row.update(status='skipped_scope',reason=s['assertion_mode'])
        elif s['statement_type']!='historical_numeric':row.update(status='skipped_type',reason=s['statement_type'])
        elif context_refs:row.update(status='needs_context_resolution',reason='Reference retained; frozen grounder does not resolve argument-level context')
        else:
            result=evaluate_baseline(s['text'],candidates,reference_date='2026-10-18',time_zone='UTC')
            raw=result.get('raw_claim')
            if raw:
                raw=deepcopy(raw);raw['claim_id']=s['id'];row['claim_spec']=ClaimSpec.model_validate(raw).model_dump(mode='json')
            row.update(status=result['status'],reason=result.get('reason'))
        rows.append(row)
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['raw','oracle','reference'],required=True);args=p.parse_args()
    metadata_path=V2/'runs/retrieval-catalog-k5.json'
    metadata=json.loads(metadata_path.read_bytes())
    candidates=[r['candidate_context'][0] for r in metadata['results']]
    assert len({c['series_id'] for c in candidates})==len(candidates)==1000
    cases=json.loads((ROOT/'golden_dataset/arguments/v1.json').read_bytes())['cases']
    if args.mode=='reference':
        predictions={c['id']:dict(submitted_text=c['submitted_text'],statements=c['expected']['statements']) for c in cases if c['expected']['expected_limit_status']=='within_limit'}
    else:
        report=json.loads((HERE/'runs'/args.mode/'results.json').read_bytes())
        predictions={r['id']:r['prediction'] for r in report['results'] if r['prediction'] and r['prediction']['status']!='overflow'}
    results=[];counts=Counter()
    for cid,prediction in predictions.items():
        rows=handoff(prediction['submitted_text'],prediction['statements'],candidates)
        counts.update(r['status'] for r in rows);results.append({'id':cid,'statements':rows})
    output={'mode':args.mode,'metadata_mode':'Controlled full indexed catalog, not live RAG/reranker output',
        'metadata_sha256':hashlib.sha256(metadata_path.read_bytes()).hexdigest(),'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'summary':dict(counts),'results':results,'no_fred_calls':True}
    directory=HERE/'runs'/args.mode;directory.mkdir(parents=True,exist_ok=True)
    with (directory/'handoff.json').open('x',encoding='utf-8') as f:json.dump(output,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'mode':args.mode,'statements':sum(counts.values()),'summary':dict(counts)}))


if __name__=='__main__':main()
