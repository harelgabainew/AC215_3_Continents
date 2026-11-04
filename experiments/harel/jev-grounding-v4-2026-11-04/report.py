"""Post-evaluation reporting and evidence checks; changes no model policy."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
V3=HERE.with_name('jev-grounding-v3-2026-11-04')
V2=HERE.with_name('jev-grounding-v2-2026-11-04')

def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def pct(v,p):return sorted(v)[max(0,math.ceil(len(v)*p)-1)] if v else None


def main():
    freeze=read(HERE/'freeze.json')
    for base,key in ((HERE,'source_lf_sha256'),(ROOT,'production_source_lf_sha256'),(V3,'v3_source_lf_sha256')):
        for name,h in freeze[key].items():assert sha((base/name).read_bytes().replace(b'\r\n',b'\n'))==h,name
    for name,h in freeze['frozen_inputs_sha256'].items():assert sha((HERE/name.replace('\\','/')).read_bytes())==h,name
    old_archives={}
    for base in (V2,V3):
        manifest=read(base/'results/evidence-manifest.json')
        expected=manifest.get('archive_sha256')
        if expected:assert sha((base/'results/evidence.zip').read_bytes())==expected
        old_archives[str(base.relative_to(ROOT))]=sha((base/'results/evidence.zip').read_bytes())
    summary={'runs':{},'old_evidence_archive_sha256':old_archives,'validation':{
        'frozen_sources_and_inputs_unchanged':True,'stage_handoffs_checked':0,'scoring_status':'Completed with unchanged reference labels'},
        'totals':{'provider_calls':0,'input_tokens':0,'output_tokens':0},
        'cost_note':'Estimate at previously recorded $0.042/million input tokens and free outputs, not an invoice.'}
    for folder in sorted((HERE/'runs').iterdir()):
        evaluation=read(folder/'evaluation.json')
        stats=evaluation['summary'].copy()
        weak=Counter(k for r in evaluation['results'] for k in r.get('construction',{}).get('weak_fields',[]))
        stats['weak_fields']=dict(weak)
        stats['decode_or_evaluation_errors']=[r['id'] for r in evaluation['results'] if 'error' in r]
        assert not stats['decode_or_evaluation_errors'],stats['decode_or_evaluation_errors']
        assert not stats['construction_statuses'].get('construction_error',0)
        if (folder/'responses.json').exists():
            report=read(folder/'responses.json');timings=[];calls=tokens=outputs=0
            for row in report['results']:
                assert row['status']=='received'
                a,b=row['stages'];aa,bb=a['response']['answers'],b['response']['answers']
                assert not (aa.keys() & bb.keys())
                assert row['response']['answers']=={**aa,**bb}
                chosen={k:dict(choice=v['choice'],selected_option=a['request']['questions'][k]['criteria'][v['choice']],probability=v['probabilities'][v['choice']]) for k,v in aa.items()}
                assert chosen==b['request']['state']['resolved_source_selections']
                assert set(aa)==set(a['request']['questions']) and set(bb)==set(b['request']['questions'])
                for stage in (a,b):
                    assert stage['response']['model']=='jev-1.14.0'
                    assert not ({'expected','raw_expected','baseline','verification_label'} & stage['request']['state'].keys())
                    calls+=1;tokens+=stage['response']['usage']['input_tokens'];outputs+=stage['response']['usage']['output_tokens']
                timings.append(row['latency_ms']);summary['validation']['stage_handoffs_checked']+=1
            stats.update(provider_calls=calls,input_tokens=tokens,output_tokens=outputs,latency_ms_p50=pct(timings,.5),latency_ms_p95=pct(timings,.95))
            summary['totals']['provider_calls']+=calls;summary['totals']['input_tokens']+=tokens;summary['totals']['output_tokens']+=outputs
        else:stats['provider_calls']=0
        summary['runs'][folder.name]=stats
    summary['totals']['estimated_input_cost_usd']=summary['totals']['input_tokens']*.042/1e6
    out=HERE/'results';out.mkdir(exist_ok=True)
    write(out/'summary.json',summary)
    paths=[*HERE.glob('*.py'),*HERE.glob('*.json'),HERE/'README.md',out/'summary.json',*sorted((HERE/'inputs').rglob('*.json'))]
    paths += [p for folder in (HERE/'runs').iterdir() for p in (folder/'evaluation.json',folder/'responses.json') if p.exists()]
    names=[(p,str(p.relative_to(HERE)).replace('\\','/')) for p in paths]
    # Preserve actual original bytes so freeze/request digests also validate after extraction.
    names += [(V3/n,'dependencies/v3/'+n) for n in freeze['v3_source_lf_sha256']]
    names += [(ROOT/n,'dependencies/repository/'+n) for n in freeze['production_source_lf_sha256']]
    names += [(V2/'pyproject.toml','dependencies/sdk/pyproject.toml'),(V2/'uv.lock','dependencies/sdk/uv.lock')]
    match=re.search(r'^\s*JEV_API_KEY\s*=\s*(.+?)\s*$',(ROOT/'.env').read_text(),re.M)
    assert match
    key=match.group(1).strip().strip('"\'').encode()
    manifest={'members':{},'old_evidence_archive_sha256':old_archives,'secret_scan':'Local JEV_API_KEY absent; .env excluded.',
        'format':'Original file bytes preserved; numbered duplicate per-case responses excluded.'}
    with ZipFile(out/'evidence.zip','w',ZIP_DEFLATED,compresslevel=9) as archive:
        for path,name in names:
            data=path.read_bytes();assert key and key not in data
            assert name not in manifest['members']
            manifest['members'][name]={'sha256':sha(data),'bytes':len(data)}
            archive.writestr(name,data)
        archive.writestr('manifest.json',json.dumps(manifest,indent=2))
    with ZipFile(out/'evidence.zip') as archive:
        assert archive.testzip() is None
        for name,item in manifest['members'].items():assert sha(archive.read(name))==item['sha256']
    manifest['archive_sha256']=sha((out/'evidence.zip').read_bytes());manifest['archive_bytes']=(out/'evidence.zip').stat().st_size
    write(out/'evidence-manifest.json',manifest)
    print(json.dumps({'totals':summary['totals'],'validation':summary['validation'],'archive_bytes':manifest['archive_bytes']}))


if __name__=='__main__':main()
