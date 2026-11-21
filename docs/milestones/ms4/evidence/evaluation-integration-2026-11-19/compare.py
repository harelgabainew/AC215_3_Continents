"""Offline before/after evidence; run from root with --output NEW_JSON_PATH."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_arguments as evaluator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    receipt_path = ROOT / 'docs/milestones/ms4/evidence/jev-baseline-2026-11-19/report.json'
    report = evaluator.read(receipt_path)
    cases, _ = evaluator.load_cases()
    by_id = {c['id']: c for c in cases}
    catalog = {s['id']: s for s in evaluator.read(ROOT / 'configs/fred_catalog.json')['series']}
    rows = [{'id': row['id'], 'scores': evaluator.score(by_id[row['id']], row['response'], catalog)} for row in report['cases']]
    original = next(r['response'] for r in report['cases'] if r['id'] == 'ERE-RECEIPT-001')
    case = by_id['ERE-RECEIPT-001']
    mutations = {}
    for name in ('wrong_percentage', 'nondecisive_verdict', 'duplicate_relationship', 'missing_required_premise', 'broken_result_reference', 'wrong_resolved_text'):
        response = deepcopy(original)
        if name == 'wrong_percentage':
            response['claim_results'][0]['calculation']['result'] = '999'
        elif name == 'nondecisive_verdict':
            response['claim_results'][0]['verdict'] = 'INSUFFICIENT_EVIDENCE'
            response['claim_results'][0]['calculation'] = None
            # Legitimate abstention routing: do not let the factual gate catch
            # this test accidentally; isolate missing numerical coverage.
            response['relationships'][0].update(gate='unresolved', ere_status='blocked')
        elif name == 'duplicate_relationship':
            response['relationships'].append(deepcopy(response['relationships'][0]))
        elif name == 'missing_required_premise':
            response['relationships'][0]['required_statement_ids'] = ['C2']
        elif name == 'broken_result_reference':
            response['executions'][0]['result_id'] = 'MISSING'
        else:
            response['executions'][0]['resolved_text'] = 'Different statement'
        reference = deepcopy(case)
        reference.pop('expected_ere', None)  # Isolate structural/coverage checks.
        scored = evaluator.score(reference, response, catalog)
        mutations[name] = {'accepted': scored['all_scored_checks_passed'], 'scores': scored}
    result = {'mode': 'offline_same_saved_responses_no_provider_calls',
              'receipt_sha256': hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
              'source_hashes': {p: evaluator.digest(ROOT / p) for p in ('scripts/evaluate_arguments.py', 'tests/argument_arithmetic.py')},
              'baseline': evaluator.summarize(rows), 'baseline_cases': rows,
              'synthetic_mutations': mutations}
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'baseline': result['baseline'], 'mutation_acceptance': {k: v['accepted'] for k, v in mutations.items()}}, indent=2))


if __name__ == '__main__':
    main()
