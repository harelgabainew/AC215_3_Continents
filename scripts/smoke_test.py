"""Live browser-proxy/API argument smoke. No model or observation fallback."""
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

EXAMPLE = "UNRATE increased from May 2024 to June 2024."
CASES = [
    (EXAMPLE, 1),
    ("Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.", 2),
    ("UNRATE rose from May 2024 to June 2024. PAYEMS rose from May 2024 to June 2024. CPIAUCSL rose from May 2024 to June 2024.", 3),
]

def request(base_url, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    with urlopen(Request(base_url.rstrip('/')+path, data=data,
                 headers={'Content-Type':'application/json'}), timeout=330) as response:
        return json.load(response)

def run(base_url='http://127.0.0.1:5175'):
    assert request(base_url,'/api/v1/health')['status']=='ok'
    ready=request(base_url,'/api/v1/ready')
    assert ready['ready'] and ready['mode']=='live'
    responses=[]
    for text,count in CASES:
        body=request(base_url,'/api/v1/analyze',{'text':text,'input_type':'single_claim'})
        assert body['schema_version']=='0.10.0' and body['submitted_text']==text
        assert len(body['argument']['statements'])==count
        assert len(body['executions'])==count and len(body['claim_results'])==count
        assert all(e['status']=='verified' for e in body['executions'])
        for result in body['claim_results']:
            assert result['grounding']['implementation']=='jev'
            assert result['calculation'] is not None and result['observations']
            assert result['verdict'] in ('SUPPORTED','REFUTED')
            assert set(result['calculation']['evidence_ids']) <= {o['observation_id'] for o in result['observations']}
        assert all(a['assessment_status']=='not_assessed' for a in body['relationships'])
        responses.append(body)
    return {'checked_at':datetime.now(UTC).isoformat(),'base_url':base_url,'readiness':ready,'arguments':responses}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url',default='http://127.0.0.1:5175')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=run(args.base_url)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        with args.output.open('x',encoding='utf-8') as stream:
            json.dump(result,stream,indent=2)
    print('Live argument proxy/API smoke passed.')

if __name__=='__main__':
    main()
