"""Acquire dated real FRED evidence and re-evaluate golden labels without editing them."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT))
from golden_dataset import verify_claims as golden
from services.rag_api.fred import get_data, get_series_metadata
from antagonist_ml.catalog import CATALOG
from dataset import family, write_jsonl, SUBJECTS


def read(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def saved_json(path, fetch):
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    for attempt in range(4):
        try:
            time.sleep(.75)
            result=fetch()
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(result,ensure_ascii=False)+'\n',encoding='utf-8')
            return result
        except Exception as error:
            if attempt==3:
                # Some HTTP errors contain the credential-bearing request URL.
                raise RuntimeError(f'Provider request failed ({type(error).__name__}); credential omitted.') from None
            time.sleep(2**attempt)


def observation_snapshot(sid):
    return saved_json(HERE/'cache/fred'/f'{sid}.json',lambda:get_data(sid,date(1947,1,1),date(2026,10,17)))


def point_date(period, sid):
    if len(period)==4:
        return period+('-09-30' if sid=='FYFSD' else '-01-01')
    if 'Q' in period:
        year,q=period.split('Q'); return f'{year}-{3*int(q)-2:02d}-01'
    return period+'-01' if len(period)==7 else period


def golden_rows():
    claims=read(ROOT/'golden_dataset/golden_claims.jsonl')
    checks={r['id']:r for r in read(ROOT/'golden_dataset/checks.jsonl')}
    rows=[]
    for claim in claims:
        check=checks[claim['id']]
        targets=sorted({v[0] for reading in check.get('readings',[]) for k,v in reading.items() if k in ('a','b','at')})
        spec=None
        readings=check.get('readings',[])
        if check['kind']=='compare' and len(readings)==1:
            r=readings[0]
            if r.get('transform','level')=='level' and r['a'][0]==r['b'][0]:
                sid=r['a'][0]; m=CATALOG['series'][sid]
                spec={'series_id':sid,'period_a':point_date(r['a'][1],sid),'period_b':point_date(r['b'][1],sid),
                    'operator':{'same':'unchanged'}.get(check['op'],check['op']),'aggregation':'point',
                    'comparison_basis':'point','transformation':'absolute_change','geography':m['geography'],
                    'frequency':m['frequency'],'seasonal_adjustment':m['seasonal_adjustment'],'unit':m['units']}
        status='out_of_coverage' if check['kind']=='outside_catalog' else 'ambiguous' if len(readings)>1 else 'answerable'
        rows.append({'id':'golden-'+claim['id'],'text':claim['claim'],'split':'golden',
            'family':family(CATALOG['series'][targets[0]]) if targets else 'outside_catalog',
            'tags':[check['kind'],check.get('expect','decided')],
            'source':{'kind':'team_authored_golden','files':['golden_dataset/golden_claims.jsonl','golden_dataset/checks.jsonl']},
            'reference_date':'2026-10-17','time_zone':'UTC','relevant_series_ids':targets,
            'status':status,'spec':spec,'original_label':claim['label'],'check':check,
            'reason':'Frozen team-authored check. Multi-reading claims retain ambiguity; unsupported extraction operations have no directional spec.'})
    write_jsonl(HERE/'data/golden.jsonl',rows)
    return rows


def acquire(rows):
    challenge=read(HERE/'data/challenge.jsonl')
    ids=sorted({sid for row in rows+challenge for sid in row['relevant_series_ids'] if sid in CATALOG['series']})
    for i,sid in enumerate(ids):
        record=observation_snapshot(sid)
        print(f'FRED evidence {i+1}/{len(ids)}: {sid} ({len(record["observations"])} observations)',flush=True)
    # Recheck the selected manual training definitions against live provider metadata.
    metadata=[]
    for sid in SUBJECTS:
        live=saved_json(HERE/'cache/metadata'/f'{sid}.json',lambda s=sid:get_series_metadata(s))
        metadata.append({'id':sid,'mismatches':{key:{'pinned':CATALOG['series'][sid].get(key),'live':live.get(key)}
            for key in ['title','units','frequency','seasonal_adjustment'] if CATALOG['series'][sid].get(key)!=live.get(key)},
            'last_updated':live.get('last_updated')})
    evidence=golden.Evidence(golden.load_catalog(),fetch=lambda sid:observation_snapshot(sid))
    results=[]
    for row in rows:
        check=golden.prepare(row['check'])
        try:
            if check['kind']=='outside_catalog':
                # Preserve the original check logic but cache metadata requests too.
                for sid in check['absent']:
                    assert sid not in evidence.catalog
                    saved_json(HERE/'cache/metadata'/f'{sid}.json',lambda s=sid:get_series_metadata(s))
                for group in check['absent_titles']:
                    import re
                    assert not [s for s,m in evidence.catalog.items() if all(re.search(p,m.get('title',''),re.I) for p in group)]
                label='OUT_OF_SCOPE'
            else:
                label=golden.label(check,evidence)
            results.append({'id':row['id'],'original_label':row['original_label'],'live_label':label,'matches':label==row['original_label']})
        except (SystemExit,AssertionError) as error:
            results.append({'id':row['id'],'original_label':row['original_label'],'error':str(error)})
    out=HERE/'runs/evidence';out.mkdir(parents=True,exist_ok=True)
    write_jsonl(out/'golden-live.jsonl',results)
    summary={'date':'2026-10-17','series_fetched':len(ids),'golden_n':len(rows),
        'golden_labels':dict(Counter(r.get('live_label','ERROR') for r in results)),
        'changed_labels':[r for r in results if r.get('matches') is False],
        'errors':[r for r in results if 'error'in r], 'metadata_checks':metadata,
        'golden_file_unchanged_sha256':hashlib.sha256((ROOT/'golden_dataset/golden_claims.jsonl').read_bytes()).hexdigest(),
        'observation_policy':'Current published data fetched on recorded retrieval dates; no vintage reconstruction.',
        'data_provenance':'FRED API responses saved with retrieved_at and realtime interval; never synthetic numeric fallback.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ['metadata_checks']},indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only',action='store_true')
    args=parser.parse_args()
    rows=golden_rows()
    print(f'Prepared {len(rows)} frozen golden evaluation rows',flush=True)
    if not args.prepare_only: acquire(rows)
