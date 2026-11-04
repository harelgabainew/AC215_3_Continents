"""Freeze new source-ID controls before inspecting their model outcomes.

Authored by this agent, NOT independent human evidence. Candidate records come
from earlier real exact-ID index lookups, selected by literal source identifiers.
This cohort tests interpretation with controlled retrieval, not new RAG recall.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from dataset import canonicalize_check, load_catalog
from explicit_ids import explicit_series_ids

HERE=Path(__file__).resolve().parent
OLD=HERE.with_name('jev-grounding-v2-2026-11-04')

def check(sid, periods, operator='higher', kind='compare', quantity=None, scale='1', measure='absolute', right=None, direction=1):
    metric=lambda s:dict(series=[s],transform='level',magnitude=False,daily=None)
    return dict(kind=kind,left=metric(sid),right=metric(right) if right else None,periods=periods,
                operator=operator,quantity=quantity,scale=scale,measure=measure,direction=direction)

def main():
    definitions=[
        ('Using `UNRATE`, compare 1952-01-01 with 2022-06-01: the second reading was larger.',check('UNRATE',['1952-01','2022-06'])),
        ('For `GDP`, Q3 2018 exceeded Q1 2018.',check('GDP',['2018Q1','2018Q3'])),
        ('The 2023-09-12 reading of `DGS10` was smaller than its 2023-08-09 reading.',check('DGS10',['2023-08-09','2023-09-12'],'lower')),
        ('In `UNRATE`, February 2017 and March 2017 had equal readings.',check('UNRATE',['2017-02','2017-03'],'same')),
        ('`DCOILWTICO` was approximately -$37.00 on April 20, 2020.',check('DCOILWTICO',['2020-04-20'],'about','value','-37.00')),
        ('On April 20, 2020, `DCOILWTICO` was about $-37.0.',check('DCOILWTICO',['2020-04-20'],'about','value','-37.0')),
        ('At May 2022, `UNRATE` stood at 4.20%.',check('UNRATE',['2022-05'],'about','value','4.20')),
        ('The `UNRATE` observation for May 2022 was exactly 4.20%.',check('UNRATE',['2022-05'],'equal','value','4.20')),
        ('By December 2021, `GFDEBTN` was approximately $29.50 trillion.',check('GFDEBTN',['2021Q4'],'about','value','29.50',scale='1000000000000')),
        ('Between June 2018 and July 2018, `PAYEMS` gained more than 250000 jobs.',check('PAYEMS',['2018-06','2018-07'],'more','change','250000')),
        ('For `UNRATE`, a decline of more than 1.25 percentage points occurred from June 2018 to July 2018.',check('UNRATE',['2018-06','2018-07'],'more','change','1.25',measure='pp',direction=-1)),
        ('From June 2018 to July 2018, `CPIAUCSL` increased by more than 1.25 percent.',check('CPIAUCSL',['2018-06','2018-07'],'more','change','1.25',measure='percent')),
        ('Relative to `DGS2`, `DGS10` was higher on 2023-09-12.',check('DGS10',['2023-09-12'],'higher','cross',right='DGS2')),
        ('`ICSA` on 2022-02-12 was below its 2022-01-08 reading.',check('ICSA',['2022-01-08','2022-02-12'],'lower')),
        ('The `A191RL1Q225SBEA` reading for Q2 2021 was above 5.0%.',check('A191RL1Q225SBEA',['2021Q2'],'above','value','5.0')),
        ('`UNRATE` was lower in October 2016 than in September 2016.',check('UNRATE',['2016-09','2016-10'],'lower')),
        ('`UNRATE` rose between May and June 2020 because `CPIAUCSL` increased.',None),
        ('Every day between 2023-09-01 and 2023-09-12, `DGS10` kept rising.',None),
        ('The initial unrevised release of `PAYEMS` showed 100000 extra jobs in June 2022.',None),
        ('`CPIAUCSL` gained 2 percentage points between May and June 2020.',None),
        ('The California unemployment rate, identified here as `UNRATE`, rose from May 2020 to June 2020.',None),
        ('`UNRATE` rose from May 2035 to June 2035.',None),
        ('`UNRATE` did not exceed its June 2020 reading in July 2020.',None),
        ('`UNRATE` went up 1 percentage point and `CPIAUCSL` fell 2 percent from May 2020 to June 2020.',None),
    ]
    cases=[]; contexts=[]
    lookup=json.loads((OLD/'runs/retrieval-catalog-k5.json').read_bytes())
    available={row['candidate_context'][0]['series_id']:row['candidate_context'][0] for row in lookup['results']}
    for i,(text,ref) in enumerate(definitions,1):
        cid=f'fresh-{i:02d}'
        expected=canonicalize_check(ref) if ref else {'status':'abstained','readings':[]}
        cases.append(dict(id=cid,text=text,expected=expected,allowed_references=[expected],group='fresh_source_id',split='reserved',
                          reference_kind=ref['kind'] if ref else 'abstention',reference_date='2026-10-18',time_zone='UTC',reference=ref))
        ids=explicit_series_ids(text,load_catalog())
        if not ids:raise ValueError('Source ID missing')
        contexts.append(dict(id=cid,query=text,status='ok',candidate_context=[available[s] for s in ids]))
    HERE.joinpath('runs').mkdir(exist_ok=True)
    files={'fresh-cases.json':{'frozen_at_utc':datetime.now(timezone.utc).isoformat(),'limitations':__doc__,'cases':cases},
           'runs/fresh-contexts.json':{'mode':'frozen-index-candidates-by-literal-source-id','source_sha256':hashlib.sha256((OLD/'runs/retrieval-catalog-k5.json').read_bytes()).hexdigest(),'results':contexts}}
    for name,value in files.items():
        with (HERE/name).open('x',encoding='utf-8') as out:json.dump(value,out,indent=2);out.write('\n')
    print('Frozen24 newly authored cases:16 positive,8 required abstentions; not human-reviewed')

if __name__=='__main__':main()
