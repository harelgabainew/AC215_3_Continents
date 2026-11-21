"""Re-score saved live receipts without making any model or provider calls."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from run_evaluation import HERE, ROOT, baseline, score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    report = baseline.read(args.report)
    cases, _ = baseline.load_cases()
    cases += baseline.read(HERE / 'challenge_cases.json')['cases']
    by_id = {c['id']: c for c in cases}
    catalog = {s['id']: s for s in baseline.read(ROOT / 'configs/fred_catalog.json')['series']}
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'sources').mkdir()
    report['rescore'] = {'mode': 'offline_receipt_rescore_no_new_provider_calls', 'at': datetime.now(timezone.utc).isoformat(), 'original_report_sha256': baseline.digest(args.report), 'source_hashes': {}}
    for path in HERE.glob('*.py'):
        report['rescore']['source_hashes'][path.name] = baseline.digest(path)
        (args.output / 'sources' / path.name).write_bytes(path.read_bytes())
    for row in report['cases']:
        if row.get('http_status') == 200:
            row['scores'] = score(by_id[row['id']], row['response'], catalog)
    report['summary'] = baseline.summarize(report['cases'])
    report['summary']['evaluation_incomplete_cases'] = sum(not r.get('scores', {}).get('evaluation_complete', False) for r in report['cases'])
    # Original runtime identities, timings, input hashes and errors stay tied to original live execution.
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report['summary'], indent=2))


if __name__ == '__main__':
    main()
