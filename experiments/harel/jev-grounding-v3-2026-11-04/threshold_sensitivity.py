"""Offline development-only threshold sensitivity; never tunes on fresh cases."""
import argparse
import hashlib
import json
from pathlib import Path
import semantic
import settings
from score_results import score_run

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    args=parser.parse_args(); report=json.loads((args.run/'results.json').read_bytes())
    requests=json.loads((args.run/'requests.json').read_bytes());contexts=json.loads((args.run/'contexts.json').read_bytes())
    cases=json.loads((args.run/'cases.json').read_bytes())
    settings.ARM=report['protocol']['arm'];settings.SEQUENTIAL=report['protocol'].get('sequential',False)
    settings.FIELD_THRESHOLDS={}; reports={}
    variants={'default':{},'date_050':{'extract_p0_date':.50,'extract_p1_date':.50},
              'date_080':{'extract_p0_date':.80,'extract_p1_date':.80}}
    if settings.SEQUENTIAL: variants['definition_050']={'definition_fit':.50}
    for name, thresholds in variants.items():
        settings.FIELD_THRESHOLDS=thresholds
        rows=[]
        for case,request in zip(report['cases'],requests):
            result=semantic.interpret_response(case['result']['response'],request)
            result['id']=case['id']; rows.append({**case,'result':result})
        replay={**report,'cases':rows}
        scored=score_run(replay,cases,contexts=contexts)
        summary=scored['summary'];summary['wrong_grounded']=sum(r['model']['status']=='grounded' and not r['model']['exact'] for r in scored['results'])
        if name=='default':
            original=score_run(report,cases,contexts=contexts)
            assert all(a['model']['canonical']==b['model']['canonical'] and a['model']['status']==b['model']['status'] for a,b in zip(original['results'],scored['results']))
        reports[name]={'thresholds':thresholds,'summary':summary,'case_outcomes':[{'id':r['id'],'status':r['model']['status'],'exact':r['model']['exact']} for r in scored['results']]}
    path=args.run/'threshold-sensitivity.json'
    with path.open('x') as out:json.dump({'mode':'offline_replay_no_new_provider_calls','results':reports,
        'source_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [args.run/'results.json',Path(__file__),Path(semantic.__file__)]}},out,indent=2);out.write('\n')
    print(json.dumps({k:v['summary'] for k,v in reports.items()},indent=2))

if __name__=='__main__':main()
