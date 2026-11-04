"""Pin references and code before live model outcomes. No credentials read."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def main():
    golden=ROOT/'golden_dataset/arguments/v1.json'
    report={'frozen_at_utc':datetime.now(timezone.utc).isoformat(),'golden_path':'golden_dataset/arguments/v1.json',
        'golden_sha256':hashlib.sha256(golden.read_bytes()).hexdigest(),'model':'jev-1.14.0','sdk':'typesafe-sdk==0.7.5',
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in HERE.glob('*.py')},
        'evaluation_policy':'No label, prompt, threshold or assembly tuning after predictions. Fifty author-generated regression cases, not independently held out. Raw and oracle-span modes reported separately.',
        'diagnostic_threshold':.65,'max_statements':6,'max_tokens':240,'max_characters':8000,
        'publication':'Local experiment; not integrated into application or pushed.'}
    with (HERE/'freeze.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2);f.write('\n')
    print('Frozen 50 examples and experiment sources before provider calls.')
if __name__=='__main__':main()
