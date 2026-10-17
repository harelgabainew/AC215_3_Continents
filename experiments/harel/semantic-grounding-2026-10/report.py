"""Recompute decision tables from saved predictions; retain failures and paired uncertainty."""
from collections import defaultdict
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
RUNS=HERE/'runs'
OUT=HERE/'results'
FILES=['development.jsonl','challenge.jsonl','golden.jsonl','official_releases.jsonl']
DISPLAY={'current_rag':'Current RAG','minilm_untuned':'Untuned MiniLM','minilm_finetuned':'B: tuned retriever',
         'finetuned_cross_current_rag_top5':'A: rerank current top 5',
         'finetuned_cross_fusion_top20':'A+B+lexical fusion'}


def read(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def write(path,obj): path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def main():
    OUT.mkdir(exist_ok=True)
    targets={}
    for file in FILES:
        rows=read(HERE/'data'/file)
        targets[file]=[r for r in rows if r['split']!='train' and r['split']!='validation' and r['status']=='answerable' and len(r['relevant_series_ids'])==1]
    all_predictions={};table=[]
    for path in sorted((RUNS/'retrieval').glob('*.predictions.jsonl')):
        system=path.name.removesuffix('.predictions.jsonl')
        predictions={r['id']:r['ranking'] for r in read(path)}
        all_predictions[system]=predictions
        reported=json.loads(path.with_name(system+'.metrics.json').read_text())
        for file,rows in targets.items():
            assert all(r['id'] in predictions for r in rows), (system,file,'missing rows')
            ranks=[]
            for row in rows:
                ids=[r['series_id'] for r in predictions[row['id']]]
                target=row['relevant_series_ids'][0]
                ranks.append(ids.index(target)+1 if target in ids else 10000)
            metrics={'system':system,'dataset':file,'n':len(rows),
                'top1':float(np.mean(np.array(ranks)==1)),
                'recall5':float(np.mean(np.array(ranks)<=5)),
                'mrr5':float(np.mean([1/r if r<=5 else 0 for r in ranks]))}
            reference=reported['groups'][f'test_file:{file}']
            assert abs(metrics['top1']-reference['top1_accuracy'])<1e-10
            assert abs(metrics['recall5']-reference['recall_at_5'])<1e-10
            table.append(metrics)
    with (OUT/'retrieval.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
    rng=np.random.default_rng(42);intervals=[];errors=[]
    for file in FILES[1:]:
        rows=targets[file]
        base=all_predictions['current_rag']
        for system in DISPLAY:
            if system=='current_rag':continue
            pred=all_predictions[system]
            groups=defaultdict(list)
            for row in rows:
                target=row['relevant_series_ids'][0]
                before=int(base[row['id']][0]['series_id']==target)
                after=int(pred[row['id']][0]['series_id']==target)
                groups[target].append(after-before)
                if before!=after:
                    errors.append({'dataset':file,'system':system,'id':row['id'],'text':row['text'],
                        'expected':target,'current_top1':base[row['id']][0]['series_id'],
                        'experimental_top1':pred[row['id']][0]['series_id'],'change':'improved' if after else 'regressed'})
            values=list(groups.values());boot=[]
            for _ in range(2000):
                chosen=rng.integers(len(values),size=len(values))
                boot.append(float(np.mean([value for i in chosen for value in values[i]])))
            intervals.append({'dataset':file,'system':system,'clusters':len(values),
                'top1_difference':float(np.mean([v for values_ in values for v in values_])),
                'paired_series_cluster_bootstrap_95pct':np.quantile(boot,[.025,.975]).tolist(),
                'note':'Descriptive convenience-sample uncertainty, clustered by target series; not population generalization or multiple-comparison corrected.'})
    write(OUT/'paired-bootstrap.json',intervals)
    write(OUT/'ranking-changes.json',errors)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    fig,axes=plt.subplots(1,3,figsize=(14,5.3),sharey=True)
    colors=['#393e46','#a6b4c5','#4c78a8','#e49c35','#62a690']
    for ax,file,title in zip(axes,FILES[1:],['Authored challenge (n=72)','Team golden claims (n=131)','Official excerpt diagnostic (n=21)']):
        vals=[next(r['top1'] for r in table if r['system']==s and r['dataset']==file)*100 for s in DISPLAY]
        bars=ax.bar(range(len(vals)),vals,color=colors)
        ax.bar_label(bars,fmt='%.1f%%',padding=4,fontsize=9)
        ax.set_title(title);ax.set_xticks(range(len(vals)),list(DISPLAY.values()),rotation=35,ha='right')
        ax.set_ylim(0,100);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Correct top-ranked series (%)')
    fig.suptitle('Retrieval gains depend on the evaluation source',fontsize=15)
    fig.text(.5,.015,'Single-target answerable examples only. Official excerpts omit source context; a separate context sensitivity test is recorded.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,.95))
    fig.savefig(OUT/'retrieval-comparison.png',dpi=170)
    fig.savefig(OUT/'retrieval-comparison.svg')
    svg=OUT/'retrieval-comparison.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text(encoding='utf-8').splitlines())+'\n',encoding='utf-8')
    plt.close(fig)
    summary={'published_baseline_commit':'ca25e86','seed':42,'retrieval':table,'paired_intervals':intervals,
        'data_manifest':json.loads((HERE/'data/manifest.json').read_text()),
        'evidence':json.loads((RUNS/'evidence/summary.json').read_text()),
        'official_vintage':json.loads((RUNS/'official-vintage/results.json').read_text()),
        'understanding':{},'downstream':{}}
    for name in ['development-test','challenge','golden','official-releases']:
        path=RUNS/'understanding'/f'{name}.json'
        if path.exists(): summary['understanding'][name]=json.loads(path.read_text())
    summary['understanding_neural']={}
    for name in ['development-test','challenge','golden','official-releases','selection']:
        path=RUNS/'understanding-neural'/f'{name}.json'
        if path.exists(): summary['understanding_neural'][name]=json.loads(path.read_text())
    for name in ['experimental-summary','neural-summary','production-summary','retrieval-adapter-summary']:
        path=RUNS/'downstream'/f'{name}.json'
        if path.exists(): summary['downstream'][name]=json.loads(path.read_text())
    summary['official_context']=json.loads((RUNS/'retrieval/official-context/summary.json').read_text())
    summary['cpu_latency']=json.loads((RUNS/'retrieval/cpu_benchmark.json').read_text())
    summary['production_audit']=json.loads((OUT/'production-audit.json').read_text())
    summary['integrity_audit']=json.loads((OUT/'audit.json').read_text())
    summary['audited_limitations']={
        'known_development_coverage_conflicts':{'train':16,'validation':4,'test':10},
        'metadata_test_series_date_pairs_seen_in_training':178,'metadata_test_unique_series_date_pairs':203,
        'no_temporal_holdout_claim':True,'official_sample_source_documents':4,
        'independent_human_annotated_user_benchmark_available':False}
    write(OUT/'summary.json',summary)
    print(f'Recomputed {len(table)} system/dataset metrics; all match saved model reports.')
    print(f'Wrote report data and plot to {OUT}')


if __name__=='__main__':main()
