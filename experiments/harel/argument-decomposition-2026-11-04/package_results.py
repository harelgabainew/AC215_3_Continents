"""Post-run reporting and lossless evidence packaging; no inference or label edits."""
import hashlib
import json
from pathlib import Path
import statistics
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')


def main():
    freeze = read(HERE / 'freeze.json')
    golden_path = ROOT / freeze['golden_path']
    assert hashlib.sha256(golden_path.read_bytes()).hexdigest() == freeze['golden_sha256']
    for name, digest in freeze['source_sha256'].items():
        assert hashlib.sha256((HERE / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() == digest, name
    golden = read(golden_path)
    destination = HERE / 'results'
    destination.mkdir(exist_ok=True)
    summary = {'golden_sha256': freeze['golden_sha256'], 'model': freeze['model'],
               'dataset_status': golden['review_status'], 'modes': {},
               'price_assumption_usd_per_million_input_tokens': .042,
               'price_assumption_output_tokens_free': True}
    total = {'calls': 0, 'input_tokens': 0, 'output_tokens': 0}
    members = [golden_path, HERE / 'freeze.json', HERE / 'schema.json']
    members += [golden_path.parent / name for name in ('README.md', 'CASES.md', '.gitattributes')]
    members += sorted(HERE.glob('*.py'))
    members += sorted(HERE.glob('*.md'))
    members += [HERE.with_name('jev-grounding-v2-2026-11-04') / name for name in ('pyproject.toml', 'uv.lock')]
    for mode in ('raw', 'oracle'):
        report = read(HERE / 'runs' / mode / 'results.json')
        assert report['golden_sha256'] == freeze['golden_sha256']
        assert [r['id'] for r in report['results']] == [c['id'] for c in golden['cases']]
        usage = {'calls': 0, 'input_tokens': 0, 'output_tokens': 0}
        for result in report['results']:
            assert result['status'] == 'ok'
            for stage in result['stages']:
                response, request = stage['response'], stage['request']
                assert response['model'] == freeze['model']
                assert response['answers'].keys() == request['questions'].keys()
                for name, answer in response['answers'].items():
                    assert answer['choice'] in request['questions'][name]['criteria']
                usage['calls'] += 1
                for key in ('input_tokens', 'output_tokens'):
                    usage[key] += response['usage'][key]
        for key in total:
            total[key] += usage[key]
        usage['estimated_cost_usd'] = usage['input_tokens'] * .042 / 1_000_000
        latencies = sorted(r['latency_ms'] for r in report['results'])
        scored = read(HERE / 'runs' / mode / 'scored.json')
        summary['modes'][mode] = {'score': scored['summary'], 'families': scored['families'],
            'usage': usage, 'latency_ms': {'median': statistics.median(latencies), 'p95_nearest_rank': latencies[47]},
            'handoff': read(HERE / 'runs' / mode / 'handoff.json')['summary'],
            'nonexact_within_limit_cases': [r['id'] for r in scored['cases'] if r['limit_expected'] == 'within_limit' and not r['graph_exact']]}
        members += [HERE / 'runs' / mode / name for name in ('results.json', 'scored.json', 'handoff.json')]
    total['estimated_cost_usd'] = total['input_tokens'] * .042 / 1_000_000
    summary['total_usage'] = total
    sensitivity = HERE / 'runs/raw/boundary-sensitivity.json'
    summary['post_hoc_boundary_diagnostic'] = read(sensitivity)
    summary['reference_handoff'] = read(HERE / 'runs/reference/handoff.json')['summary']
    write(destination / 'summary.json', summary)
    raw = read(HERE / 'runs/raw/results.json')['results']
    handoff = read(HERE / 'runs/raw/handoff.json')['results']
    for cid in ('ARG-006', 'ARG-016', 'ARG-026'):
        write(destination / ('example-' + cid + '.json'), {
            'case_id': cid, 'actual_prediction': next(r['prediction'] for r in raw if r['id'] == cid),
            'actual_offline_handoff': next(r for r in handoff if r['id'] == cid),
            'note': 'Native grounder with controlled full catalog; no FRED fetch or truth assessment.'})
    members += [sensitivity, HERE / 'runs/reference/handoff.json', destination / 'summary.json']
    members += sorted(destination.glob('example-*.json'))
    # Scan the actual local key without printing it or packaging the environment file.
    from dotenv import dotenv_values
    secret = dotenv_values(ROOT / '.env').get('JEV_API_KEY')
    assert secret, 'Local key required for evidence secret scan'
    entries = []
    archive = destination / 'evidence.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(set(members)):
            data = path.read_bytes()
            assert secret.encode() not in data, 'Secret detected; refusing package'
            name = path.relative_to(ROOT).as_posix()
            z.writestr(name, data)
            entries.append({'path': name, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for item in entries:
            assert hashlib.sha256(z.read(item['path'])).hexdigest() == item['sha256']
    write(destination / 'evidence-manifest.json', {'archive': 'evidence.zip',
        'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(), 'members': entries,
        'verification': 'Frozen inputs verified, provider answers checked, local secret excluded, archive members hashed.'})
    print(json.dumps({'total_usage': total, 'archive_bytes': archive.stat().st_size, 'members': len(entries)}))


if __name__ == '__main__':
    main()
