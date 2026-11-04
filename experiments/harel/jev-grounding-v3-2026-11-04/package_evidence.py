"""Validate frozen evidence, summarize actual provider calls, and archive it.

Reporting only: this file was added after evaluation and changes no predictions.
Run after README.md exists. Never includes credentials or duplicate per-case files.
"""
import hashlib
import json
import math
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PRIOR = HERE.parent / 'jev-grounding-v2-2026-11-04'


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    return (json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n', encoding='utf-8')


def percentile(values, p):
    return sorted(values)[max(0, math.ceil(len(values) * p) - 1)] if values else None


def main():
    for folder in (HERE, PRIOR):
        for name, expected in read(folder / 'final-freeze.json')['source_lf_sha256'].items():
            assert sha((folder / name).read_bytes().replace(b'\r\n', b'\n')) == expected, name
    assert sha((HERE / 'fresh-cases.json').read_bytes()) == read(HERE / 'final-freeze.json')['fresh_cases_sha256']
    assert sha((PRIOR / 'results/evidence.zip').read_bytes()) == '36165558a9dca08459a63330f58d2f4e60e8ac1e99420c20acd0bd4ae7741221'
    summary = {'model': 'jev-1.14.0', 'runs': {}, 'verification': {
        'v2_and_v3_frozen_sources_unchanged': True, 'fresh_labels_unchanged': True,
        'v2_evidence_archive_unchanged': True}, 'pricing_assumption_usd_per_million_input_tokens': 0.042,
        'pricing_note': 'Estimate using previously recorded provider price; not a billing receipt. Output tokens assumed free.'}
    total_calls = total_tokens = total_outputs = sequential_cases = 0
    for folder in sorted((HERE / 'runs').iterdir()):
        if not folder.is_dir():
            continue
        report = read(folder / 'results.json')
        scored = read(folder / 'scored.json')
        calls = tokens = outputs = 0
        latencies = []
        for case in report['cases']:
            result = case['result']
            if report['protocol']['adapter'] == 'hybrid':
                continue
            assert result['status'] != 'error', (folder.name, case['id'])
            stages = result.get('stages')
            if stages:
                assert len(stages) == 2
                a, b = stages
                aa, bb = a['response']['answers'], b['response']['answers']
                assert not (aa.keys() & bb.keys())
                assert result['response']['answers'] == {**aa, **bb}
                resolved = {k: {'choice': v['choice'],
                    'selected_option': a['request']['questions'][k]['criteria'][v['choice']],
                    'probability': v['probabilities'][v['choice']]} for k, v in aa.items()}
                assert b['request']['state']['resolved_source_selections'] == resolved
                for stage in stages:
                    assert set(stage['response']['answers']) == set(stage['request']['questions'])
                    assert not ({'expected', 'label', 'reference_kind', 'baseline'} & stage['request']['state'].keys())
                responses = [stage['response'] for stage in stages]
                sequential_cases += 1
            else:
                responses = [result['response']]
            for response in responses:
                assert response['model'] == 'jev-1.14.0'
                calls += 1
                tokens += response['usage']['input_tokens']
                outputs += response['usage']['output_tokens']
            latencies.append(result['latency_ms'])
        metrics = dict(scored['summary'])
        metrics['incorrect_grounded_predictions'] = sum(c['model']['status'] == 'grounded' and not c['model']['exact'] for c in scored['results'])
        metrics.update(provider_calls=calls, input_tokens=tokens, output_tokens=outputs,
            estimated_input_cost_usd=tokens * .042 / 1e6,
            latency_ms_p50=percentile(latencies, .5), latency_ms_p95=percentile(latencies, .95))
        summary['runs'][folder.name] = metrics
        total_calls += calls
        total_tokens += tokens
        total_outputs += outputs
    catalog = read(HERE / 'runs/final-catalog/results.json')['cases']
    matches = [0, 0]
    for case in catalog:
        dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', case['text'])
        for i in range(2):
            selection = case['result']['stages'][0]
            answer = selection['response']['answers'][f'extract_p{i}_date']['choice']
            chosen = selection['request']['questions'][f'extract_p{i}_date']['criteria'][answer]
            matches[i] += isinstance(chosen, dict) and chosen.get('period') == dates[i]
    summary['catalog_source_date_selection'] = dict(first_correct=matches[0], second_correct=matches[1], denominator=1000)
    summary['verification']['validated_two_stage_cases'] = sequential_cases
    summary['totals'] = dict(provider_calls=total_calls, input_tokens=total_tokens, output_tokens=total_outputs,
        estimated_input_cost_usd=total_tokens * .042 / 1e6)
    output = HERE / 'results'
    output.mkdir(exist_ok=True)
    write(output / 'summary.json', summary)
    members = {}
    paths = [*HERE.glob('*.py'), *HERE.glob('*.json'), HERE / 'README.md', HERE / 'pyproject.toml', HERE / 'uv.lock',
        output / 'summary.json', HERE / 'runs/baseline-fresh.json', HERE / 'runs/fresh-contexts.json']
    for folder in (HERE / 'runs').iterdir():
        if folder.is_dir():
            paths.extend(folder.glob('*.json'))
    for path in paths:
        members[path.relative_to(HERE).as_posix()] = compact(read(path)) if path.suffix == '.json' else path.read_bytes()
    for name in ('cases-golden.json', 'cases-dev.json', 'cases-blind.json', 'cases-catalog-1000.json',
        'baseline-golden-api-explicit-k5.json', 'baseline-dev-api-explicit-k5.json',
        'baseline-blind-api-explicit-k5.json', 'baseline-catalog-1000-k5.json',
        'retrieval-golden-api-explicit-k5.json', 'retrieval-dev-api-explicit-k5.json',
        'retrieval-blind-api-explicit-k5.json', 'retrieval-catalog-k5.json'):
        members['inputs/v2/runs/' + name] = compact(read(PRIOR / 'runs' / name))
    for name in ('fred_catalog.json', 'metric_phrases.json', 'catalog.yaml', 'verifier_policy.yaml'):
        path = ROOT / 'configs' / name
        members['inputs/configs/' + name] = path.read_bytes()
    # Read only the one relevant credential in memory, never emit its value.
    match = re.search(r'^\s*JEV_API_KEY\s*=\s*(.+?)\s*$', (ROOT / '.env').read_text(), re.M)
    assert match, 'Expected local credential for secret scan'
    key = match.group(1).strip().strip('"\'').encode()
    assert key and not any(key in data for data in members.values()), 'Credential in evidence'
    manifest = {'members': {name: {'sha256': sha(data), 'bytes': len(data)} for name, data in sorted(members.items())},
        'json_storage': 'Compact JSON; original semantic contents preserved. Original request/source hashes remain inside protocols.',
        'inputs_v2_origin': str(PRIOR.relative_to(ROOT)),
        'secrets_scan': 'Exact local JEV_API_KEY absent from every archived member; .env never included.'}
    with ZipFile(output / 'evidence.zip', 'w', ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(members.items()):
            archive.writestr(name, data)
        archive.writestr('manifest.json', compact(manifest))
    with ZipFile(output / 'evidence.zip') as archive:
        assert archive.testzip() is None
        for name, entry in manifest['members'].items():
            assert sha(archive.read(name)) == entry['sha256']
    manifest['archive_sha256'] = sha((output / 'evidence.zip').read_bytes())
    manifest['archive_bytes'] = (output / 'evidence.zip').stat().st_size
    write(output / 'evidence-manifest.json', manifest)
    print(json.dumps({'totals': summary['totals'], 'dates': summary['catalog_source_date_selection'],
        'sequential_cases': sequential_cases, 'archive_bytes': manifest['archive_bytes'], 'archive_sha256': manifest['archive_sha256']}))


if __name__ == '__main__':
    main()
