"""Post-hoc punctuation sensitivity only; never modifies predictions or labels.

The frozen strict score remains primary. This secondary audit trims only edge
quotes and sentence punctuation from spans; no words, numbers or negatives.
"""
from copy import deepcopy
import json
from pathlib import Path
from evaluate import score,summarize

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
TRIM=' \t\r\n.,;:\"“”‘’'


def main():
    cases=json.loads((ROOT/'golden_dataset/arguments/v1.json').read_bytes())['cases']
    results=json.loads((HERE/'runs/raw/results.json').read_bytes())['results']
    rows=[];changes=[]
    for case,result in zip(cases,results):
        adjusted=deepcopy(result)
        if adjusted['prediction']:
            text=adjusted['prediction']['submitted_text']
            for s in adjusted['prediction']['statements']:
                old=(s['start'],s['end'])
                while s['start']<s['end'] and text[s['start']] in TRIM:s['start']+=1
                while s['end']>s['start'] and text[s['end']-1] in TRIM:s['end']-=1
                s['text']=text[s['start']:s['end']]
                if old!=(s['start'],s['end']):changes.append({'case':case['id'],'statement':s['id'],'old_span':old,'new_span':[s['start'],s['end']]})
        rows.append(score(case,adjusted))
    output={'status':'Post-hoc diagnostic, not the frozen primary score or a shipped fix','trim_characters':TRIM,
        'summary':summarize(rows),'changes':changes,'remaining_nonexact_cases':[r['id'] for r in rows if not r['graph_exact'] and r['limit_expected']=='within_limit']}
    with (HERE/'runs/raw/boundary-sensitivity.json').open('x',encoding='utf-8') as f:json.dump(output,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'changed_spans':len(changes),**output['summary']}))


if __name__=='__main__':main()
