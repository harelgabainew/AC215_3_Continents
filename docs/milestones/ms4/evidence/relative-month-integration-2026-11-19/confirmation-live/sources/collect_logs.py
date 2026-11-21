"""Read only this experiment run's structured Docker logs; no raw text/headers."""
import argparse
import json
from pathlib import Path
import subprocess

ALLOWED = {'asctime', 'levelname', 'severity', 'service', 'message', 'correlation_id',
           'analysis_id', 'statement_count', 'result_count', 'duration_ms', 'event',
           'model_version', 'policy_version', 'query_sha256', 'query_chars',
           'original_order', 'proposed_order', 'scores', 'outcome', 'latency_ms',
           'error_type', 'top_k', 'semantic_only', 'results', 'retrieval_ms', 'rerank_ms',
           'status_code', 'method', 'path'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.report.read_text())
    ids = {r['request_id'] for r in report['cases'] if r.get('request_id')}
    process = subprocess.run(['docker', 'compose', '--profile', 'ere', 'logs', '--no-color', '--no-log-prefix', '--since', report['started_at'], 'api', 'rag_api', 'ere'], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
    if process.returncode:
        raise SystemExit('Docker log collection failed; no logs saved')
    rows = []
    for line in process.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('correlation_id') in ids:
            rows.append({k: v for k, v in event.items() if k in ALLOWED})
    with args.output.open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(json.dumps(row) + '\n')
    print(f'Saved {len(rows)} correlated, field-filtered events')


if __name__ == '__main__':
    main()
