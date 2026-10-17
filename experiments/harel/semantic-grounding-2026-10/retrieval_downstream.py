"""Stress-test a ranking-to-parser adapter in memory; never install it in the app.

Unknown subjects in an otherwise supported grammar take the top-ranked series.
Reviewed exact aliases keep precedence. No confidence threshold is claimed safe.
This isolates the effect of adding learned selection while retaining date/math rules.
"""
import json
from pathlib import Path
from antagonist_contracts import SeriesCandidate
from antagonist_ml.inference.grounding import ClaimGrounder,normalize_subject,parse_form
from antagonist_ml.inference.time_resolution import time_context
from antagonist_ml.periods import ANNUAL_MEAN
from downstream import HERE,CATALOG,CORE,read,verify_spec,write_jsonl


def main():
    rows=[r for p in ['golden.jsonl','challenge.jsonl'] for r in read(HERE/'data'/p) if r.get('spec') and r['status']=='answerable']
    systems=['current_rag','minilm_finetuned','finetuned_cross_current_rag_top5','finetuned_cross_fusion_top20']
    all_results=[];summary={}
    for system in systems:
        predictions={r['id']:r['ranking'] for r in read(HERE/'runs/retrieval'/f'{system}.predictions.jsonl')}
        results=[]
        for row in rows:
            if row['id'] not in predictions: continue
            ranking=predictions[row['id']][:5]
            grounder=ClaimGrounder()
            _,match=parse_form(row['text'])
            if match:
                subject=normalize_subject(match['subject'])
                if subject not in grounder.subjects:
                    grounder.subjects[subject]=ranking[0]['series_id']
            candidates=[]
            for candidate in ranking:
                m=CATALOG['series'][candidate['series_id']]
                candidates.append(SeriesCandidate(series_id=candidate['series_id'],title=m['title'],units=m['units'],
                    frequency=m['frequency'],seasonal_adjustment=m['seasonal_adjustment'],provider=m['provider'],
                    chunk_id=candidate['series_id'],score=0,score_type='experimental frozen ranking',embedding_revision='experiment'))
            claim=grounder.ground(row['text'],candidates,context=time_context(row['reference_date'],row['time_zone']))
            expected=verify_spec(row,row['spec'],gold=True)
            spec=None
            if not claim.unresolved_fields and claim.claimed_quantity is None and claim.series_id:
                m=CATALOG['series'][claim.series_id]
                spec={key:getattr(claim,key) for key in ['series_id','period_a','period_b','operator','transformation','comparison_basis','geography','unit']}
                spec.update(aggregation='annual_mean' if claim.aggregation==ANNUAL_MEAN else 'point',frequency=m['frequency'],seasonal_adjustment=m['seasonal_adjustment'])
            actual=verify_spec(row,spec)
            same=bool(spec) and all(spec.get(k,'point' if k=='comparison_basis' else None)==row['spec'].get(k,'point' if k=='comparison_basis' else None) for k in CORE)
            numeric=actual['verdict'] in ['SUPPORTED','REFUTED']
            results.append({'id':row['id'],'system':system,'source':row['source']['kind'],'text':row['text'],
                'grammar_matched':bool(match),'interpretation':spec,'expected':expected,'actual':actual,'same_spec':same,
                'numeric':numeric,'strict_success':bool(numeric and same and actual['verdict']==expected['verdict'])})
        all_results.extend(results)
        summary[system]={}
        for source in sorted({r['source'] for r in results}):
            sub=[r for r in results if r['source']==source]
            summary[system][source]={'n':len(sub),'grammar_matched':sum(r['grammar_matched'] for r in sub),
                'numeric_verdicts':sum(r['numeric'] for r in sub),'strict_success':sum(r['strict_success'] for r in sub),
                'wrong_interpretation_numeric':sum(r['numeric'] and not r['same_spec'] for r in sub)}
    out=HERE/'runs/downstream'
    write_jsonl(out/'retrieval-adapter.jsonl',all_results)
    (out/'retrieval-adapter-summary.json').write_text(json.dumps({'systems':summary,'note':__doc__},indent=2)+'\n')
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__': main()
