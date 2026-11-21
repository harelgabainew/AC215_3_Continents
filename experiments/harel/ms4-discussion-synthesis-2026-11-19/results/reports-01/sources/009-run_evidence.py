"""Build complete records from three frozen discussions; live calls are opt-in."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import shutil
import subprocess
import time
from urllib.request import urlopen

from legacy_loader import HERE, ROOT, PREVIOUS, handoff, classifier, runner
from record_builder import build_record, validate_record
from antagonist_api.extraction.jev_client import JevClient

LIMITS = {'cases': 3, 'sources': 15, 'api_calls': 15, 'classifier_calls': 45,
          'classifier_seconds_per_discussion': 180, 'classifier_request_bytes': 2_100_000,
          'classifier_reported_tokens': 450_000, 'api_response_bytes': 4_000_000,
          'api_timeout_seconds': 330, 'automatic_retries': 0}
dump, read, digest = runner.dump, runner.read, runner.digest


def load_dataset(dataset_dir=None):
    directory = Path(dataset_dir).resolve() if dataset_dir else (HERE / 'inputs-v2' if (HERE / 'inputs-v2').is_dir() else HERE)
    if directory != HERE and HERE not in directory.parents:
        raise ValueError('Dataset must be inside this experiment')
    manifest_path = directory / 'dataset-manifest.json'
    manifest = read(manifest_path)
    version = manifest.get('schema_version')
    allowed_files = {'cases.json','PLAN.md'} if version == 'discussion-synthesis-freeze-v1' else {'cases.json'}
    if version not in ('discussion-synthesis-freeze-v1','discussion-synthesis-freeze-v2') or manifest.get('frozen_before_model_calls') is not True or set(manifest.get('files',{})) != allowed_files:
        raise ValueError('Invalid frozen synthesis dataset manifest')
    for name, meta in manifest['files'].items():
        if digest(directory / name) != meta['sha256'] or (directory / name).stat().st_size != meta['bytes']:
            raise ValueError('Frozen dataset bytes changed: ' + name)
    if version == 'discussion-synthesis-freeze-v2':
        parent = manifest.get('parent',{})
        if parent.get('manifest') != '../dataset-manifest.json' or directory.parent != HERE:
            raise ValueError('Unexpected v2 dataset parent')
        if digest(HERE / 'dataset-manifest.json') != parent.get('manifest_sha256') or digest(HERE / 'cases.json') != parent.get('cases_sha256'):
            raise ValueError('Original frozen dataset changed')
    document = read(directory / 'cases.json')
    # Deliberate input-only extraction; titles and evaluation_only never leave here.
    inputs = [{'id': c['id'], 'input': c['input']} for c in document['cases']]
    if len(inputs) != LIMITS['cases'] or len({c['id'] for c in inputs}) != len(inputs):
        raise ValueError('Expected exactly three unique frozen discussion cases')
    sources = 0
    for case in inputs:
        classifier.validate_input(case['input'])
        for source in classifier.sources(case['input']):
            if source['text'] != source['text'].strip():
                raise ValueError('Source padding changes API offsets')
            sources += 1
    if sources > LIMITS['sources']:
        raise ValueError('Shared source budget exceeded')
    return inputs, {'directory': directory.relative_to(HERE).as_posix(),
                    'manifest': manifest_path.relative_to(HERE).as_posix(), 'manifest_sha256': digest(manifest_path),
                    'cases': (directory / 'cases.json').relative_to(HERE).as_posix(),
                    'cases_sha256': digest(directory / 'cases.json'), 'case_count': len(inputs), 'source_count': sources,
                    'schema_version': version, 'corrections': manifest.get('corrections', [])}


class SharedRecorder:
    """Bound actual paid classification requests over the complete three-case run."""
    def __init__(self, session, output, budget):
        self.inner = runner.Recorder(session, output)
        self.session, self.budget = session, budget

    def __call__(self, request, stage):
        size = len(json.dumps(request).encode())
        if self.budget['classifier_calls'] >= LIMITS['classifier_calls'] or self.budget['classifier_request_bytes'] + size > LIMITS['classifier_request_bytes'] or self.budget['classifier_reported_tokens'] >= LIMITS['classifier_reported_tokens']:
            raise RuntimeError('Shared discussion classification budget exhausted')
        self.budget['classifier_calls'] += 1
        self.budget['classifier_request_bytes'] += size
        before = self.session.input_tokens + self.session.output_tokens
        try:
            result = self.inner(request, stage)
        finally:
            self.budget['classifier_reported_tokens'] += self.session.input_tokens + self.session.output_tokens - before
        if self.budget['classifier_reported_tokens'] > LIMITS['classifier_reported_tokens']:
            raise RuntimeError('Shared reported-token budget crossed; no further calls')
        return result


def freeze_sources(output, selection):
    # Compact names avoid Windows MAX_PATH while preserving the reversible map.
    paths = sorted(p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.py','.md','.json'} and p.name not in {'outside-scope-before.json'})
    paths += [HERE / selection['cases'], HERE / selection['manifest']]
    paths += [PREVIOUS / name for name in ('bootstrap.py','handoff.py','run_experiment.py')]
    paths += [handoff.V3 / name for name in ('adapter_v3b.py','bootstrap.py')]
    paths += [ROOT / name for name in (
        'services/api/src/antagonist_api/extraction/jev_client.py',
        'services/api/src/antagonist_api/orchestration/argument_pipeline.py',
        'services/api/src/antagonist_api/orchestration/argument_gate.py',
        'services/api/src/antagonist_api/orchestration/ere_adapter.py',
        'ml/src/antagonist_ml/inference/argument_prompts.py',
        'ml/src/antagonist_ml/inference/literal_dates.py',
        'ml/src/antagonist_ml/inference/model_extraction.py',
        'ml/src/antagonist_ml/inference/grounding_compiler.py',
        'tests/argument_arithmetic.py', 'configs/fred_catalog.json',
        'services/api/uv.lock', 'compose.yaml')]
    paths += sorted((ROOT / 'packages/contracts/src/antagonist_contracts').glob('*.py'))
    paths = sorted(set(paths))
    (output / 'sources').mkdir()
    manifest = {}
    for i, path in enumerate(paths):
        destination = output / 'sources' / f'{i:03d}-{path.name}'
        shutil.copyfile(path, destination)
        manifest[path.relative_to(ROOT).as_posix()] = {'sha256': digest(destination), 'snapshot': destination.relative_to(output).as_posix()}
    dump(output / 'source-manifest.json', manifest)
    dump(output / 'dataset-selection.json', selection)
    dump(output / 'limits.json', LIMITS)
    dump(output / 'environment.json', {
        'git_head': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
        'tracked_diff_sha256': hashlib.sha256(subprocess.check_output(['git','diff','--binary'], cwd=ROOT)).hexdigest(),
        'evidence_class': 'Local runner; hosted Jev classification; local Compose API/RAG/ERE; live FRED when eligible',
        'not_claimed': ['cloud execution','production discussion endpoint','new model training','independent acceptance accuracy']})
    try:
        ps = subprocess.run(['docker','compose','ps','--format','json'], cwd=ROOT, capture_output=True, text=True, timeout=20)
        containers = [json.loads(line) for line in ps.stdout.splitlines() if line.strip()] if ps.returncode == 0 else []
        dump(output / 'containers.json', [{k: c.get(k) for k in ('Service','ID','Image','State','Health','CreatedAt')} for c in containers])
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        dump(output / 'containers.json', {'error_type': type(exc).__name__})


def run_case(case, case_dir, client, budget, receipts, api_url='http://127.0.0.1:8002'):
    case_dir.mkdir()
    dump(case_dir / 'input.json', case)
    provider = case_dir / 'jev'
    provider.mkdir()
    started = time.monotonic()
    classified, session, recorder = None, None, None
    print('Classifying ' + case['id'] + ' with real Jev...', flush=True)
    try:
        with client.session() as session:
            recorder = SharedRecorder(session, provider, budget)
            classified = classifier.classify(case['input'], recorder)
            classifier.validate_output(case['input'], classified)
            dump(case_dir / 'classification.json', classified)
        plans = handoff.prepare(case['input'], classified)
    except Exception as exc:
        dump(case_dir / 'classification-error.json', {'error_type': type(exc).__name__})
        record = build_record(case['id'], case['input'], None, [])
        dump(case_dir / 'record.json', record)
        dump(case_dir / 'usage.json', {'calls': session.calls if session else 0,
             'input_tokens': session.input_tokens if session else 0, 'output_tokens': session.output_tokens if session else 0,
             'duration_seconds': round(time.monotonic() - started, 3)})
        return {'case_id': case['id'], 'directory': case_dir.name, 'status': 'classification_error',
                'record_id': record['record_id'], 'all_sources_preserved': True}
    dump(case_dir / 'usage.json', {'calls': session.calls, 'input_tokens': session.input_tokens,
                                 'output_tokens': session.output_tokens, 'duration_seconds': round(time.monotonic() - started, 3)})
    dump(case_dir / 'routing-plan.json', plans)
    joined = []
    errors = 0
    for index, plan in enumerate(plans):
        if not plan['route']:
            joined.append(handoff.bind(plan))
            print('  ' + plan['source_id'] + ': retained without factual request', flush=True)
            continue
        source_dir = case_dir / f's{index:02d}'
        source_dir.mkdir()
        if budget['api_calls'] >= LIMITS['api_calls']:
            joined.append(handoff.bind(plan, error='shared_api_budget_exhausted'))
            dump(source_dir / 'budget-error.json', {'error': 'shared_api_budget_exhausted'})
            errors += 1
            continue
        budget['api_calls'] += 1
        print('  ' + plan['source_id'] + ': existing single-person API', flush=True)
        receipt = runner.http_call(plan, api_url, source_dir, 'engine')
        receipts.append(receipt)
        if receipt['status'] == 'ok':
            joined.append(handoff.bind(plan, receipt['response']))
        else:
            joined.append(handoff.bind(plan, error=receipt.get('error_type','api_error')))
            errors += 1
    dump(case_dir / 'handoff.json', joined)
    record = build_record(case['id'], case['input'], classified, joined)
    validate_record(record, case['input'], classified, joined)
    dump(case_dir / 'record.json', record)
    (case_dir / 'VERIFICATION.md').write_text(handoff.render_report(case['id'], joined), encoding='utf-8')
    return {'case_id': case['id'], 'directory': case_dir.name, 'status': 'completed_with_errors' if errors else 'completed',
            'record_id': record['record_id'], 'all_sources_preserved': True, 'api_errors': errors,
            'record_sources': len(record['sources'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--dataset-dir', type=Path)
    args = parser.parse_args()
    inputs, selection = load_dataset(args.dataset_dir)
    if not args.live:
        print(f"Preflight passed: {len(inputs)} frozen discussions, {selection['source_count']} sources; selected {selection['directory']}. No network calls.")
        return
    if args.output is None:
        parser.error('--live requires --output NEW_DIRECTORY')
    output = args.output.resolve()
    if HERE not in output.parents or output.exists():
        parser.error('Output must be new and inside this experiment')
    key = runner.load_key()
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    freeze_sources(output, selection)
    logging.disable(logging.CRITICAL)
    api_url = 'http://127.0.0.1:8002'
    try:
        with urlopen(api_url + '/api/v1/health', timeout=10) as response:
            dump(output / 'health.json', json.load(response))
    except Exception as exc:
        dump(output / 'health.json', {'error_type': type(exc).__name__})
    budget = {'classifier_calls':0, 'classifier_request_bytes':0, 'classifier_reported_tokens':0, 'api_calls':0}
    client = JevClient(api_key=key, budget_seconds=LIMITS['classifier_seconds_per_discussion'])
    receipts, cases = [], []
    for index, case in enumerate(inputs, 1):
        cases.append(run_case(case, output / f'c{index:02d}', client, budget, receipts, api_url))
        print('Saved complete source record for ' + case['id'], flush=True)
    dump(output / 'run.json', {'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(),
                              'dataset': selection, 'cases': cases, 'usage': budget,
                              'api_successes': sum(r['status'] == 'ok' for r in receipts),
                              'api_errors': sum(r['status'] != 'ok' for r in receipts),
                              'automatic_retries':0, 'generation_calls':0})
    runner.collect_logs(output, started, receipts)
    dump(output / 'evidence-manifest.json', {p.relative_to(output).as_posix(): digest(p)
                                           for p in sorted(output.rglob('*')) if p.is_file()})
    print('Evidence records saved: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
