"""Opt-in real Jev plus local API experiment; default preflight has no network."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from uuid import uuid4

from bootstrap import HERE, ROOT
from handoff import classifier, prepare, bind, compare, render_report, validate_response, V3
from antagonist_api.extraction.jev_client import JevClient


def dump(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write('\n')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_inputs():
    manifest = read(HERE / 'dataset-manifest.json')
    if (manifest.get('frozen_before_model_calls') is not True or
        manifest.get('schema_version') != 'discussion-dev-freeze-v1' or
        set(manifest.get('files', {})) != {'cases.json', 'ANNOTATION_GUIDE.md'}):
        raise ValueError('Dataset not frozen')
    for name, value in manifest['files'].items():
        if digest(HERE / name) != value['sha256']:
            raise ValueError('Dataset hash mismatch: ' + name)
    # Discard expected labels before returning data to inference.
    inputs = [{'id': c['id'], 'input': c['input']} for c in read(HERE / 'cases.json')['cases']]
    for case in inputs:
        classifier.validate_input(case['input'])
        if any(s['text'] != s['text'].strip() for s in classifier.sources(case['input'])):
            raise ValueError('Source padding changes API offsets')
    return inputs


def load_key():
    key = os.getenv('JEV_API_KEY', '').strip()
    if not key and (ROOT / '.env').is_file():
        for line in (ROOT / '.env').read_text(encoding='utf-8-sig').splitlines():
            name, sep, value = line.removeprefix('export ').partition('=')
            if sep and name.strip() == 'JEV_API_KEY':
                key = value.strip().strip('"\'')
                break
    if not key:
        raise ValueError('JEV_API_KEY missing from backend environment')
    return key


class Recorder:
    def __init__(self, session, output):
        self.session, self.output, self.count, self.request_bytes = session, output, 0, 0

    def __call__(self, request, stage):
        size = len(json.dumps(request).encode())
        if self.count >= 20 or self.request_bytes + size > 700_000 or self.session.input_tokens + self.session.output_tokens > 150_000:
            raise RuntimeError('Discussion request budget exhausted')
        self.count += 1
        self.request_bytes += size
        prefix = self.output / f'call-{self.count:02d}'
        dump(prefix.with_suffix('.request.json'), {'stage': stage, 'request': request})
        started = time.monotonic()
        try:
            response = self.session(request, stage)
        except Exception as exc:
            dump(prefix.with_suffix('.error.json'), {'stage': stage, 'error_type': type(exc).__name__})
            raise
        dump(prefix.with_suffix('.response.json'), response)
        dump(prefix.with_suffix('.timing.json'), {'duration_seconds': round(time.monotonic() - started, 3)})
        if self.session.input_tokens + self.session.output_tokens > 150_000:
            raise RuntimeError('Reported discussion token cap exceeded; no further calls')
        return response


def http_call(plan, url, output, arm):
    request_id = 'dh-' + uuid4().hex
    record = {'arm': arm, 'source_id': plan['source_id'], 'request_id': request_id,
              'started_at': datetime.now(timezone.utc).isoformat(), 'status': 'error', 'response': None}
    dump(output / (arm + '-request.json'), plan['request'])
    started = time.monotonic()
    request = Request(url + '/api/v1/analyze', data=json.dumps(plan['request']).encode(),
                      headers={'Content-Type': 'application/json', 'X-Request-ID': request_id})
    try:
        with urlopen(request, timeout=330) as result:
            record.update(http_status=result.status, echoed_request_id=result.headers.get('X-Request-ID'))
            content = result.read(4_000_001)
            if len(content) > 4_000_000:
                raise ValueError('API response exceeded four megabytes')
            response = json.loads(content)
        record['response'] = response
        validate_response(plan, response)
        if record['echoed_request_id'] != request_id:
            raise ValueError('Request correlation mismatch')
        record['status'] = 'ok'
    except HTTPError as exc:
        record.update(http_status=exc.code, error_type='HTTPError')
        try:
            content = exc.read(4_000_001)
            record['error_body'] = json.loads(content) if len(content) <= 4_000_000 else {'error': 'oversized_http_error'}
        except ValueError:
            record['error_body'] = {'error': 'non_json_http_error'}
    except Exception as exc:
        record['error_type'] = type(exc).__name__
    record['duration_seconds'] = round(time.monotonic() - started, 3)
    dump(output / (arm + '-receipt.json'), record)
    return record


def freeze(output):
    paths = sorted(p for p in HERE.iterdir() if p.suffix in {'.py', '.json', '.md'} and p.name != 'outside-scope-before.json')
    paths += [V3 / 'adapter_v3b.py', V3 / 'bootstrap.py']
    paths += [ROOT / p for p in ('services/api/src/antagonist_api/extraction/jev_client.py',
              'services/api/src/antagonist_api/orchestration/argument_pipeline.py',
              'services/api/src/antagonist_api/orchestration/argument_gate.py',
              'services/api/src/antagonist_api/orchestration/ere_adapter.py',
              'ml/src/antagonist_ml/inference/argument_prompts.py',
              'ml/src/antagonist_ml/inference/literal_dates.py',
              'ml/src/antagonist_ml/inference/model_extraction.py',
              'ml/src/antagonist_ml/inference/grounding_compiler.py',
              'tests/argument_arithmetic.py', 'configs/fred_catalog.json', 'services/api/uv.lock', 'compose.yaml')]
    paths += sorted((ROOT / 'packages/contracts/src/antagonist_contracts').glob('*.py'))
    (output / 'sources').mkdir()
    manifest = {}
    for i, path in enumerate(paths):
        dest = output / 'sources' / f'{i:03d}-{path.name}'
        shutil.copyfile(path, dest)
        manifest[path.relative_to(ROOT).as_posix()] = {'sha256': digest(dest), 'snapshot': dest.relative_to(output).as_posix()}
    dump(output / 'source-manifest.json', manifest)
    dump(output / 'environment.json', {'git_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
         'tracked_diff_sha256': hashlib.sha256(subprocess.check_output(['git', 'diff', '--binary'], cwd=ROOT)).hexdigest(),
         'scope': 'Local runner, hosted Jev, local Compose API/RAG/ERE, live FRED; no cloud execution'})
    ps = subprocess.run(['docker', 'compose', 'ps', '--format', 'json'], cwd=ROOT, capture_output=True, text=True, timeout=20)
    if ps.returncode == 0:
        dump(output / 'containers.json', [{k: c.get(k) for k in ('Service', 'ID', 'Image', 'State', 'Health', 'CreatedAt')}
                                       for c in (json.loads(line) for line in ps.stdout.splitlines() if line.strip())])


def collect_logs(output, started, receipts):
    ids = {r['request_id'] for r in receipts}
    ids.update(r['response']['analysis_id'] for r in receipts if isinstance(r.get('response'), dict) and r['response'].get('analysis_id'))
    events, errors = [], []
    for service in ('api', 'rag_api', 'ere'):
        try:
            result = subprocess.run(['docker', 'compose', 'logs', '--no-color', '--no-log-prefix', '--since', started, service],
                                    cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30)
        except (subprocess.TimeoutExpired, OSError) as exc:
            errors.append({'service': service, 'error': type(exc).__name__})
            continue
        if result.returncode:
            errors.append({'service': service, 'error': 'docker_logs_failed'})
            continue
        for line in result.stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get('request_id') in ids or event.get('analysis_id') in ids or event.get('correlation_id') in ids:
                events.append({'service': service, 'event': event})
    dump(output / 'correlated-logs.json', {'events': events, 'errors': errors})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    inputs = load_inputs()
    if not args.live:
        print(f'Preflight passed: {len(inputs)} frozen discussion inputs. No network calls. Use --live --output NEW_DIRECTORY.')
        return
    if args.output is None:
        parser.error('--live requires a new --output directory inside this experiment')
    output = args.output.resolve()
    if HERE not in output.parents or output.exists():
        parser.error('Output must be new and inside this experiment')
    key = load_key()
    output.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    freeze(output)
    logging.disable(logging.CRITICAL)
    client = JevClient(api_key=key, budget_seconds=180)
    url = 'http://127.0.0.1:8002'
    with urlopen(url + '/api/v1/health', timeout=10) as health:
        dump(output / 'health.json', json.load(health))
    receipts, case_records = [], []
    for number, case in enumerate(inputs, 1):
        case_dir = output / f'c{number:02d}'
        case_dir.mkdir()
        dump(case_dir / 'input.json', case)
        provider = case_dir / 'jev'
        provider.mkdir()
        print(f"Classifying {case['id']} with real Jev...", flush=True)
        try:
            with client.session() as session:
                recorder = Recorder(session, provider)
                classified = classifier.classify(case['input'], recorder)
                dump(case_dir / 'classification.json', classified)
                dump(case_dir / 'usage.json', {'calls': session.calls, 'input_tokens': session.input_tokens,
                                             'output_tokens': session.output_tokens, 'request_bytes': recorder.request_bytes})
            plans = prepare(case['input'], classified)
        except Exception as exc:
            dump(case_dir / 'error.json', {'error_type': type(exc).__name__})
            case_records.append({'case_id': case['id'], 'directory': case_dir.name, 'status': 'classification_error'})
            continue
        dump(case_dir / 'routing-plan.json', plans)
        outputs, comparisons = [], []
        for index, plan in enumerate(plans):
            if not plan['route']:
                outputs.append(bind(plan))
                print(f"  {plan['source_id']}: ownership/endorsement held or no extracted assertion", flush=True)
                continue
            source_dir = case_dir / f's{index:02d}'
            source_dir.mkdir()
            arms = {}
            # Alternate order to expose ordinary repeated-run variability.
            for arm in (('handoff', 'standalone') if index % 2 == 0 else ('standalone', 'handoff')):
                print(f"  {plan['source_id']}: {arm} -> existing single-person API", flush=True)
                arms[arm] = http_call(plan, url, source_dir, arm)
                receipts.append(arms[arm])
            first, second = arms['handoff'], arms['standalone']
            outputs.append(bind(plan, first['response']) if first['status'] == 'ok'
                           else bind(plan, error=first.get('error_type', 'api_error')))
            if first['status'] == second['status'] == 'ok':
                comparisons.append(compare(plan, first['response'], second['response']))
            else:
                comparisons.append({'source_id': plan['source_id'], 'facts_equal': None,
                                    'status': 'unscored_dependency_or_response_error'})
        dump(case_dir / 'handoff.json', outputs)
        dump(case_dir / 'comparison.json', comparisons)
        (case_dir / 'REPORT.md').write_text(render_report(case['id'], outputs), encoding='utf-8')
        case_records.append({'case_id': case['id'], 'directory': case_dir.name, 'status': 'completed'})
        print(f"Completed {case['id']}: inspect {case_dir.name}/REPORT.md", flush=True)
    dump(output / 'run.json', {'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(),
                              'cases': case_records, 'api_calls': len(receipts), 'automatic_retries': 0})
    collect_logs(output, started, receipts)
    # Evaluation imports are intentionally after inference and receive saved outputs.
    from evaluate_run import evaluate
    dump(output / 'evaluation.json', evaluate(output))
    dump(output / 'evidence-manifest.json', {p.relative_to(output).as_posix(): digest(p)
         for p in sorted(output.rglob('*')) if p.is_file()})
    print('Run saved: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
