"""Post-run aggregation and lossless packaging. Never makes inference calls."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import statistics
import zipfile
from dotenv import dotenv_values

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]


def read(p):return json.loads(p.read_bytes())
def write(p,value):p.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out=HERE/'results';out.mkdir(exist_ok=True)
    for name in ('selection-freeze.json','schema-selection-freeze.json'):
        freeze=read(HERE/name)
        for file,h in freeze['source_sha256'].items():
            # Evaluation instrumentation was refined to retain calendar diagnostics;
            # frozen inference files themselves must match exactly.
            if file=='evaluate_grounding.py' and name=='selection-freeze.json':continue
            assert hashlib.sha256((HERE/file).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,(name,file)
        for file,h in freeze.get('dataset_sha256',{}).items():assert digest(ROOT/file)==h,file
    natural=read(HERE/'natural-freeze.json')
    assert digest(ROOT/'golden_dataset/arguments/natural-v1.json')==natural['golden_sha256']
    for file,h in natural['source_sha256'].items():assert hashlib.sha256((HERE/file).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h,file
    runs={p.parent.name:read(p) for p in sorted((HERE/'runs').glob('*/results.json'))}
    summary={'graph_runs':{},'schema_runs':{},'usage':{},'selected_graph':'refined','selected_schema':'schema-resolved / frozen prompt arm',
        'price_assumption_usd_per_million_input_tokens':.042,'output_price_assumption':0,
        'benchmark_limit':'Agent-authored related synthetic examples; reserved outcomes not used to tune the selected stage. Not independent human validation.'}
    total=Counter();usage_by_run={};members=[]
    for tag,report in runs.items():
        if 'summary' in report:summary['graph_runs'][tag]=report['summary']
        evaluation=HERE/'runs'/tag/'evaluation.json'
        if evaluation.exists():summary['schema_runs'][tag]=read(evaluation)['summary']
        usage=Counter();latencies=[]
        for r in report['results']:
            latencies.append(r['latency_ms'])
            for stage in r['stages']:
                response=stage['response'];request=stage['request']
                assert response['model']=='jev-1.14.0'
                assert response['answers'].keys()==request['questions'].keys()
                for k,a in response['answers'].items():assert a['choice'] in request['questions'][k]['criteria']
                usage['calls']+=1
                usage.update(response['usage'])
        total.update(usage)
        usage_by_run[tag]={**usage,'median_item_latency_ms':statistics.median(latencies),
            'latency_unit':'statement including local RAG' if tag.startswith('schema-') else 'argument',
            'estimated_cost_usd':usage['input_tokens']*.042/1_000_000}
        members += list((HERE/'runs'/tag).glob('source/*.py'))
        members += [p for p in (HERE/'runs'/tag).glob('*.json') if p.name in ('protocol.json','results.json','evaluation.json')]
    summary['usage']={'total':{**total,'estimated_cost_usd':total['input_tokens']*.042/1_000_000},'by_run':usage_by_run}
    selected=[runs['refined-'+cohort] for cohort in ('old','development','reserved')]
    scores=[s for r in selected for s in r['scores']]
    summary['selected_graph_combined']={'all_cases':len(scores),'within_limit':sum(s['limit_expected']=='within_limit' for s in scores),
        'full_graph_exact':sum(s['graph_exact'] for s in scores),'overflow_correct':sum(s['limit_expected']=='overflow' and s['limit_correct'] for s in scores),
        'count_correct_within_limit':sum(s['expected_count']==s['predicted_count'] for s in scores if s['limit_expected']=='within_limit'),
        'by_expected_count':{str(n):{'cases':sum(s['expected_count']==n for s in scores),'full_graph_exact':sum(s['expected_count']==n and s['graph_exact'] for s in scores)} for n in sorted({s['expected_count'] for s in scores})}}
    evaluations=[read(HERE/'runs'/('schema-resolved-'+c)/'evaluation.json') for c in ('development','reserved')]
    annotated=[r for e in evaluations for r in e['annotated']]
    summary['selected_schema_combined']={'annotated_statements':len(annotated),'supported':sum(r['reference']['status']=='grounded' for r in annotated),'arms':{
        arm:{'all_exact':sum(r['scores'][arm]['exact'] for r in annotated),
            'supported_exact':sum(r['reference']['status']=='grounded' and r['scores'][arm]['exact'] for r in annotated),
            'incorrect_accepted_among_aligned_references':sum(r['scores'][arm]['incorrect_accepted'] for r in annotated)} for arm in ('frozen','targeted','baseline')}}
    # Full-argument success requires both its graph and every annotated statement outcome.
    end_to_end={}
    for cohort in ('development','reserved'):
        graph=runs['refined-'+cohort];evaluation=read(HERE/'runs'/('schema-resolved-'+cohort)/'evaluation.json')
        per={r['id']:[] for r in graph['scores']}
        for a in evaluation['annotated']:per[a['id'].split(':')[0]].append(a['scores']['frozen']['exact'])
        ordinary=[r for r in graph['scores'] if r['limit_expected']=='within_limit']
        end_to_end[cohort]={'ordinary_cases':len(ordinary),'graph_and_all_schema_outcomes_exact':sum(r['graph_exact'] and all(per[r['id']]) for r in ordinary),
            'zero_claim_cases':sum(r['expected_count']==0 for r in ordinary),'overflow_correct':sum(r['limit_expected']=='overflow' and r['limit_correct'] for r in graph['scores'])}
    summary['full_argument_end_to_end']=end_to_end
    if (HERE/'runs/schema-natural-edges/evaluation.json').exists():
        latest=[read(HERE/'runs'/tag/'evaluation.json') for tag in ('schema-natural-edges','schema-natural-reserved')]
        annotations=[r for e in latest for r in e['annotated']]
        summary['latest_reviewed_metric_candidate']={'selection':'targeted prompt arm, selected after observing this regression; no new untouched final holdout',
            'annotated_statements':len(annotations),'supported':sum(r['reference']['status']=='grounded' for r in annotations),
            'arms':{arm:{'all_exact':sum(r['scores'][arm]['exact'] for r in annotations),
                'supported_exact':sum(r['reference']['status']=='grounded' and r['scores'][arm]['exact'] for r in annotations),
                'incorrect_accepted_among_aligned_references':sum(r['scores'][arm]['incorrect_accepted'] for r in annotations)} for arm in ('frozen','targeted','baseline')}}
    write(out/'summary.json',summary)
    for cid in ('ARG-006','EDGE-026','EDGE-044','EDGE-045','EDGE-040','EDGE-020','EDGE-047'):
        graph=next(r for run in selected for r in run['results'] if r['id']==cid)
        native=[r for e in evaluations for r in e['results'] if r['argument_id']==cid]
        source=[r for tag in ('schema-resolved-development','schema-resolved-reserved') for r in runs[tag]['results'] if r['argument_id']==cid]
        write(out/('example-'+cid+'.json'),{'graph':graph['prediction'],'native_schema_results':native,
            'source_resolution_and_retrieval':[{'id':r['id'],'context':r.get('context_resolution'),'candidate_ids':[c['series_id'] for c in r.get('retrieval',{}).get('candidate_context',[])]} for r in source],
            'note':'Actual predictions; unresolved cases preserved. No FRED fetch or factual verdict.'})
    members+=list(HERE.glob('*.py'))+list(HERE.glob('*.md'))+list(HERE.glob('*freeze.json'))+list(out.glob('summary.json'))+list(out.glob('example-*.json'))
    members += [p for p in (HERE/'runtime.json',) if p.exists()]
    members+=list((ROOT/'golden_dataset/arguments').glob('*'))
    for folder in ('argument-decomposition-2026-11-04','jev-grounding-v3-2026-11-04','jev-grounding-v4-2026-11-04'):
        members+=list(HERE.with_name(folder).glob('*.py'))
    members += [HERE.with_name('jev-grounding-v2-2026-11-04')/name for name in ('retrieval.py','pyproject.toml','uv.lock')]
    members += [ROOT/'ml/uv.lock',ROOT/'packages/contracts/src/antagonist_contracts/models.py']
    # Preserve the pre-diagnostic evaluator matching earlier per-run source hashes.
    current=(HERE/'evaluate_grounding.py').read_text(encoding='utf-8')
    old=current.replace("                    canonical=None;canonical_issue=None\n                    if compiled['claim']:\n                        try:canonical=canonicalize_claim(compiled['claim'])\n                        except (ValueError,TypeError,KeyError) as error:canonical_issue=str(error)","                    canonical=canonicalize_claim(compiled['claim']) if compiled['claim'] else None")
    old=old.replace(",'canonicalization_issue':canonical_issue",'')
    key=dotenv_values(ROOT/'.env').get('JEV_API_KEY');assert key
    entries=[];archive=out/'evidence.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path in sorted(set(p for p in members if p.is_file())):
            data=path.read_bytes();assert key.encode() not in data,path.name
            name=path.relative_to(ROOT).as_posix();z.writestr(name,data)
            entries.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
        expected=runs['schema-repaired-development']['protocol']['source_sha256']['evaluate_grounding.py']
        assert hashlib.sha256(old.encode()).hexdigest()==expected
        name=HERE.relative_to(ROOT).as_posix()+'/historical/evaluate_grounding-before-calendar-diagnostics.py'
        z.writestr(name,old.encode());entries.append({'path':name,'bytes':len(old.encode()),'sha256':expected})
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for e in entries:assert hashlib.sha256(z.read(e['path'])).hexdigest()==e['sha256']
    write(out/'evidence-manifest.json',{'archive_sha256':digest(archive),'members':entries,'credential_scan':'Actual local API key excluded; environment file not packaged.'})
    print(json.dumps({'graph':summary['selected_graph_combined'],'schema':summary['selected_schema_combined'],'end_to_end':end_to_end,'usage':summary['usage']['total'],'zip_bytes':archive.stat().st_size}))


if __name__=='__main__':main()
