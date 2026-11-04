"""Verify evidence identities, assemble argument records and package the handoff."""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
PREVIOUS=HERE.with_name('argument-decomposition-v2-2026-11-04')


def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')


def main():
    report=read(HERE/'runs/full/results.json');replay=read(HERE/'runs/replay/results.json')
    assert report['summary']['arithmetic_checked']==report['summary']['arithmetic_agrees']
    assert report['summary']['statuses'].get('provider_error',0)==0
    for name,h in report['protocol']['production_source_sha256'].items():assert digest(ROOT/name)==h,name
    for name,h in report['protocol']['input_sha256'].items():assert digest(ROOT/name)==h,name
    by={r['id']:r for r in report['results']};again={r['id']:r for r in replay['results']}
    assert by.keys()==again.keys()
    for key,r in by.items():
        a=again[key];assert a['status']==r['status']
        if r['status']=='verified':
            assert a['result']['verdict']==r['result']['verdict']
            assert a['result']['calculation']==r['result']['calculation']
            assert a['arithmetic_agrees']
    assert replay['summary']['http_transport_counts'].get('live',0)==0
    out=HERE/'results';out.mkdir(exist_ok=True)
    arguments=[];input_sources=[]
    for tag in ('refined-old','refined-development','refined-reserved','natural-reserved'):
        source=PREVIOUS/'runs'/tag/'results.json';input_sources.append(source)
        for r in read(source)['results']:
            graph=r['prediction'];statements=[by[r['id']+':'+s['id']] for s in graph['statements']] if graph and graph['status']!='overflow' else []
            arguments.append({'id':r['id'],'submitted_text':graph['submitted_text'] if graph else None,
                'extraction_status':graph['status'] if graph else 'error','links':graph['links'] if graph else [],
                'statement_outcomes':[{'id':s['id'],'status':s['status'],'verdict':s.get('result',{}).get('verdict'),'reasons':s.get('result',{}).get('reasons',[])} for s in statements],
                'note':'Reasoning links retain not_assessed; no aggregate argument truth is calculated.'})
    summary={**report['summary'],'arguments':len(arguments),'argument_extraction_statuses':dict(Counter(a['extraction_status'] for a in arguments)),
        'live_started_at_utc':report['protocol']['started_at_utc'],'live_finished_at_utc':report['finished_at_utc'],
        'replay':'Identical statuses, verdicts and calculation fields with zero live requests.',
        'scope':'Saved actual Jev schemas -> current live FRED observations -> unchanged production verifier, with independent arithmetic. Not a fresh Jev run or production API integration.',
        'operations':dict(Counter(r['claim']['verification_check']['kind'] for r in report['results'] if r['status']=='verified')),
        'transforms':dict(Counter(r['claim']['verification_check']['left']['transform'] for r in report['results'] if r['status']=='verified')),
        'smoke_http':read(HERE/'runs/smoke/results.json')['summary']['http_transport_counts'],
        'realtime_intervals':sorted({(o['realtime_start'],o['realtime_end']) for r in report['results'] for o in r.get('result',{}).get('observations',[])})}
    write(out/'summary.json',summary);write(out/'arguments.json',arguments)
    for cid in ('ARG-006','EDGE-036','EDGE-045','ARG-019'):
        write(out/('example-'+cid+'.json'),{'argument':next(a for a in arguments if a['id']==cid),
            'statements':[r for r in report['results'] if r['argument_id']==cid]})
    members=list(HERE.glob('*.py'))+list(HERE.glob('*.md'))+list(HERE.glob('*fixture.json'))+list(out.glob('*.json'))
    members=[p for p in members if p.name!='evidence-manifest.json']
    for tag in ('smoke','full','replay'):members += [HERE/'runs'/tag/name for name in ('protocol.json','results.json','http.json')]
    members+=input_sources+[ROOT/name for name in report['protocol']['input_sha256']]+[ROOT/name for name in report['protocol']['production_source_sha256']]
    members+=[ROOT/'docs/milestones/ms3/JEV_INTEGRATION_PLAN.md']
    entries=[];archive=out/'evidence.zip'
    secrets=[os.getenv(k) for k in ('FRED_API_KEY','JEV_API_KEY') if os.getenv(k)]
    assert secrets,'Load local environment for actual secret scanning before packaging'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for path in sorted(set(members)):
            data=path.read_bytes()
            for secret in secrets:assert secret.encode() not in data,path.name
            name=path.relative_to(ROOT).as_posix();z.writestr(name,data);entries.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in entries:assert hashlib.sha256(z.read(item['path'])).hexdigest()==item['sha256']
    write(out/'evidence-manifest.json',{'archive':'evidence.zip','sha256':digest(archive),'members':entries,'credential_scan':'Actual local key strings excluded; request params redact api_key, and .env is never packaged.'})
    print(json.dumps(summary))


if __name__=='__main__':main()
