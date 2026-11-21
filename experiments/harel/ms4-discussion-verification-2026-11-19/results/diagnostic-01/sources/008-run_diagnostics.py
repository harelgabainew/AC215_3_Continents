"""Separate bounded follow-up; never overwrites or repairs main-run measurements."""
import argparse
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from bootstrap import HERE
from handoff import classifier, prepare, bind, compare, render_report
from run_experiment import read, dump, digest, freeze, load_key, Recorder, http_call, collect_logs
from antagonist_api.extraction.jev_client import JevClient

CONTROL = {
    'main_post': {'id': 'post', 'author': 'Control author',
                  'text': 'UNRATE fell from May 2020 to June 2020; therefore, UNRATE was below 12 percent in June 2020.'},
    'comments': [], 'reference_date': '2026-11-19', 'time_zone': 'UTC'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if HERE not in output.parents or output.exists():
        parser.error('Output must be new and within this experiment')
    classifier.validate_input(CONTROL)
    if not args.live:
        print('Preflight passed. No network calls.')
        return
    key = load_key()
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    original = HERE / 'results/live-01/c01/routing-plan.json'
    root_plan = read(original)[0]
    dump(output / 'protocol-and-inputs.json', {
        'frozen_at': started, 'frozen_before_calls': True,
        'reason': 'Main run retained two FRED ConnectErrors; intended unsupported control was blocked by extraction uncertainty.',
        'retry': {'original_routing_plan': original.relative_to(HERE).as_posix(), 'sha256': digest(original),
                  'plan': root_plan, 'classification': 'Reuse original frozen V3b classification; two NEW single-person API calls'},
        'new_control': CONTROL,
        'hypothesis': 'Removing only the agreement wrapper can expose a passed factual gate then unsupported ERE profile. Outcome is not guaranteed.',
        'expected_boundary': {'retry_verdict': 'REFUTED', 'control_fact_verdicts': ['SUPPORTED', 'SUPPORTED'],
                              'control_ere': 'unsupported only if extraction gate passes'},
        'limits': 'Two retry API calls plus two new-control API calls; up to three new classifier calls. No automatic retries.',
        'interpretation': 'Separate targeted follow-up; do not merge denominators or replace main-run failures. Not independent acceptance data.'})
    freeze(output)
    logging.disable(logging.CRITICAL)
    receipts, summary = [], []

    def execute(label, plan, directory):
        directory.mkdir(exist_ok=True)
        dump(directory / 'routing-plan.json', plan)
        arms = {}
        for arm in ('handoff', 'standalone'):
            print(label + ': ' + arm, flush=True)
            arms[arm] = http_call(plan, 'http://127.0.0.1:8002', directory, arm)
            receipts.append(arms[arm])
        first, second = arms['handoff'], arms['standalone']
        joined = bind(plan, first['response']) if first['status'] == 'ok' else bind(plan, error=first.get('error_type'))
        dump(directory / 'handoff.json', joined)
        (directory / 'REPORT.md').write_text(render_report(label, [joined]), encoding='utf-8')
        comparison = compare(plan, first['response'], second['response']) if first['status'] == second['status'] == 'ok' else {'facts_equal': None}
        dump(directory / 'comparison.json', comparison)
        summary.append({'label': label, 'handoff_status': first['status'], 'standalone_status': second['status'],
                        'facts_equal': comparison['facts_equal'], 'relationships': joined['relationships']})

    execute('separate-failed-post-retry', root_plan, output / 'retry')
    control_dir = output / 'control'
    control_dir.mkdir()
    provider = control_dir / 'jev'
    provider.mkdir()
    print('Classifying new unsupported-profile control', flush=True)
    with JevClient(api_key=key, budget_seconds=180).session() as session:
        classified = classifier.classify(CONTROL, Recorder(session, provider))
        dump(control_dir / 'classification.json', classified)
        dump(control_dir / 'usage.json', {'calls': session.calls, 'input_tokens': session.input_tokens, 'output_tokens': session.output_tokens})
    plan = prepare(CONTROL, classified)[0]
    if plan['route']:
        execute('new-unsupported-profile-control', plan, control_dir)
    else:
        dump(control_dir / 'routing-held.json', plan)
        summary.append({'label': 'new-unsupported-profile-control', 'status': 'held_by_classifier'})
    dump(output / 'summary.json', {'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(),
                                 'api_calls': len(receipts), 'results': summary})
    collect_logs(output, started, receipts)
    dump(output / 'evidence-manifest.json', {p.relative_to(output).as_posix(): digest(p) for p in sorted(output.rglob('*')) if p.is_file()})
    print('Saved separate diagnostics: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
