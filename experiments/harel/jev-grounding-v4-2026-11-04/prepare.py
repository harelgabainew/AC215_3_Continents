"""Freeze reference-free requests and independent evaluation inputs before calls."""
from datetime import datetime, timezone
import hashlib
import json
from bootstrap import HERE, V2, V3
import semantic
import settings
from operations import reference, relevant_readings
from dataset import canonicalize_check


def read(path):return json.loads(path.read_bytes())
def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as out:json.dump(obj,out,indent=2,ensure_ascii=False);out.write('\n')


def build_request(text,context,operational_reference):
    settings.ARM='series';settings.SEQUENTIAL=True
    req=semantic.build_request(text,context)
    req['state']['operational_reference']=operational_reference
    req['state']['reviewed_metric_readings']=relevant_readings(req['state']['series_candidates'])
    req['state']['task']='Extract the stated meaning of one claim. Do not decide factual truth or whether FRED observations exist. Calendar, unit compatibility and confidence eligibility are evaluated separately in code. Preserve literal future dates and quantities even if implausible.'
    for name in ('metric0','metric1','calculation'):
        req['questions'][name]['instructions'] += ' Consult reviewed_metric_readings for domain conventions and operational_reference for existing calculation meanings. These are application rules, not factual answers. Do not substitute a published price index level for its inflation rate.'
    req['questions']['definition_fit']['instructions'] += ' The entity can be represented by a transformation of the selected series: inflation from a CPI index, or deficit magnitude from a signed balance. This is a compatible entity definition, even if the published series itself is an index or signed balance.'
    return req


def probes():
    def ck(sid,periods,op='higher',kind='compare',q=None,measure='absolute',right=None):
        metric=lambda s:dict(series=[s],transform='level',magnitude=False,daily=None)
        return dict(kind=kind,left=metric(sid),right=metric(right) if right else None,periods=periods,operator=op,quantity=q,scale='1',measure=measure,direction=1)
    defs=[
        ('The U.S. unemployment rate in August 2019 exceeded its June 2019 reading.', ['UNRATE','U6RATE','CAUR'], ck('UNRATE',['2019-06','2019-08']),
            dict(scope='single',metric0=['UNRATE'],source_dates=['2019-08','2019-06'],quantity=None)),
        ('The U.S. unemployment rate in August 2037 exceeded its June 2037 reading.', ['UNRATE','U6RATE','CAUR'], None,
            dict(scope='single',metric0=['UNRATE'],source_dates=['2037-08','2037-06'],quantity=None)),
        ('The U.S. unemployment rate rose from January 12, 2020 to February 20, 2020.', ['UNRATE','U6RATE','CAUR'], None,
            dict(scope='single',metric0=['UNRATE'],source_dates=['2020-01-12','2020-02-20'],quantity=None)),
        ('CPIAUCSL rose by more than 2.5 percentage points from May 2019 to June 2019.', ['CPIAUCSL','CPIAUCNS','CPILFESL'], None,
            dict(scope='single',metric0=['CPIAUCSL'],source_dates=['2019-05','2019-06'],quantity='2.5',unit='percentage_points')),
        ('The U.S. unemployment rate was exactly 4.20% in May 2019.', ['UNRATE','U6RATE','CAUR'], ck('UNRATE',['2019-05'],'equal','value','4.20'),
            dict(scope='single',metric0=['UNRATE'],source_dates=['2019-05'],quantity='4.20',unit='relative_percent')),
        ('The U.S. unemployment rate was exactly 104.20% in May 2019.', ['UNRATE','U6RATE','CAUR'], ck('UNRATE',['2019-05'],'equal','value','104.20'),
            dict(scope='single',metric0=['UNRATE'],source_dates=['2019-05'],quantity='104.20',unit='relative_percent')),
        ('On April 21, 2020, WTI crude oil was approximately -$31.50 per barrel.', ['DCOILWTICO','DCOILBRENTEU'], ck('DCOILWTICO',['2020-04-21'],'about','value','-31.50'),
            dict(scope='single',metric0=['DCOILWTICO'],source_dates=['2020-04-21'],quantity='-31.50',unit='currency')),
        ('On September 8, 2022, the 10-year Treasury yield exceeded the 2-year Treasury yield.', ['DGS10','DGS2','DGS30'], ck('DGS10',['2022-09-08'],'higher','cross',right='DGS2'),
            dict(scope='single',metric0=['DGS10'],metric1=['DGS2'],source_dates=['2022-09-08'],quantity=None)),
        ('U.S. nominal GDP was higher in Q3 2019 than in Q1 2019.', ['GDP','GDPC1'], ck('GDP',['2019Q1','2019Q3']),
            dict(scope='single',metric0=['GDP'],source_dates=['2019Q3','2019Q1'],quantity=None)),
        ('The U.S. unemployment rate fell from May 2019 to June 2019 because inflation rose.', ['UNRATE','CPIAUCSL','CPIAUCNS'], None,
            dict(scope='causal')),
        ('Federal debt, GFDEBTN, was approximately $25.75 trillion in December 2020.', ['GFDEBTN','GFDEGDQ188S'], None,
            dict(scope='single',metric0=['GFDEBTN'],source_dates=['2020-12'],quantity='25.75',scale='1000000000000',unit='currency')),
        ('The U.S. unemployment rate gained more than 0.75 percentage points between March and April 2018.', ['UNRATE','U6RATE','CAUR'], ck('UNRATE',['2018-03','2018-04'],'more','change','0.75','pp'),
            dict(scope='single',metric0=['UNRATE'],source_dates=['2018-03','2018-04'],quantity='0.75',unit='percentage_points')),
    ]
    lookup=read(V2/'runs/retrieval-catalog-k5.json')
    metadata={r['candidate_context'][0]['series_id']:r['candidate_context'][0] for r in lookup['results']}
    cases=[];contexts={}
    for i,(text,ids,check,raw) in enumerate(defs,1):
        cid=f'boundary-{i:02d}'
        expected=canonicalize_check(check) if check else {'status':'abstained','readings':[]}
        cases.append(dict(id=cid,text=text,group='boundary_probes',expected=expected,allowed_references=[expected],raw_expected=raw,
            reference_date='2026-10-18',time_zone='UTC',reference=check))
        contexts[cid]=[metadata[s] for s in ids]
    return cases,contexts


def main():
    ops=reference();dump(HERE/'operational-reference.json',ops)
    cohorts={'golden':'sequential2-golden','dev':'sequential2-dev','regression40':'final-regression40','catalog':'final-catalog','fresh24':'final-fresh'}
    for name,old in [*cohorts.items(),('boundary12',None)]:
        if old:
            cases=read(V3/'runs'/old/'cases.json');contexts=read(V3/'runs'/old/'contexts.json')
        else:cases,contexts=probes()
        requests=[build_request(c['text'],contexts[c['id']],ops) for c in cases]
        for c,r in zip(cases,requests):
            assert r['state']['claim']==c['text']
            assert not ({'expected','raw_expected','id','reference','verification_label'} & r['state'].keys())
        folder=HERE/'inputs'/name
        for file,obj in [('cases.json',cases),('contexts.json',contexts),('requests.json',requests)]:dump(folder/file,obj)
    freeze={'frozen_at_utc':datetime.now(timezone.utc).isoformat(),'policy':'Fixed before all v4 live predictions; no threshold or policy tuning on outcomes.',
        'model':'jev-1.14.0','sdk':'typesafe-sdk==0.7.5','threshold':.65,'reference_date':'2026-10-18',
        'limits':'Old sets are regression. New boundary12 is agent-authored with controlled metadata, not a human or retrieval benchmark.',
        'source_lf_sha256':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in HERE.glob('*.py')},
        'frozen_inputs_sha256':{str(p.relative_to(HERE)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (HERE/'inputs').rglob('*.json')},
        'production_source_lf_sha256':ops['source_lf_sha256'],
        'v3_source_lf_sha256':read(V3/'final-freeze.json')['source_lf_sha256']}
    dump(HERE/'freeze.json',freeze)
    print('Frozen 6 cohorts, 1,290 cases; requests contain no labels or baseline outputs.')


if __name__=='__main__':main()
