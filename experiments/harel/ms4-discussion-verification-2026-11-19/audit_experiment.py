"""Offline integrity/replay audit; never calls providers or changes run evidence."""
import argparse
import ast
from collections import Counter
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path

from bootstrap import HERE, ROOT
from handoff import classifier, prepare, bind, compare, render_report, validate_response
from evaluate_run import evaluate
from scope_guard import snapshot


class AuditFailure(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise AuditFailure(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def contained(base, name):
    path = (base / name).resolve()
    require(base.resolve() in path.parents, 'Manifest path escapes its evidence directory')
    return path


def no_answer_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            require(not (key == 'expected' or key.startswith('expected_') or
                         key in {'factual_verdict', 'ere_goal', 'grounding_references'}),
                    'Answer annotation key appeared in provider request')
            no_answer_keys(child)
    elif isinstance(value, list):
        for child in value:
            no_answer_keys(child)


def provider_request(request, discussion, stage):
    """Allow only source input and model-selected spans/counts, never answer labels."""
    require(set(request) == {'state', 'questions'}, 'Unexpected provider request envelope')
    source_id, kind = stage.split(':', 1)
    items = classifier.sources(discussion)
    index = next((i for i, item in enumerate(items) if item['id'] == source_id), None)
    require(index is not None, 'Provider stage refers to an unknown source')
    base_keys = {'task', 'main_target', 'prior_sources', 'focus_source', 'reply_to',
                 'reference_date', 'time_zone'}
    additions = {'classification': set(), 'spans': {'count', 'source_tokens'},
                 'attributes': {'selected_source_propositions'}}
    require(kind in additions, 'Unknown provider request stage')
    state = request['state']
    require(set(state) == base_keys | additions[kind], 'Unexpected provider state keys')
    expected_context = {'main_target': items[0], 'prior_sources': items[:index],
                        'focus_source': items[index],
                        'reply_to': None if index == 0 else items[index].get('reply_to', items[0]['id']),
                        'reference_date': discussion['reference_date'], 'time_zone': discussion['time_zone']}
    for key, value in expected_context.items():
        require(state[key] == value, 'Provider source/context differs from frozen input')
    if kind == 'attributes':
        for span in state['selected_source_propositions']:
            require(set(span) == {'text', 'start', 'end'}, 'Unexpected selected proposition fields')
            require(items[index]['text'][span['start']:span['end']] == span['text'],
                    'Provider selected proposition is not a literal source span')
    no_answer_keys(request)


def replay_classification(directory, discussion, *, recorded_request_bytes=True):
    """Replay raw recorded answers through unchanged prompt construction/decoder."""
    paths = sorted((directory / 'jev').glob('*.request.json'))
    cursor = 0
    usage = Counter()
    request_bytes = 0

    def recorded_call(request, stage):
        nonlocal cursor, request_bytes
        require(cursor < len(paths), 'Replay requested an unrecorded provider call')
        path = paths[cursor]
        cursor += 1
        saved = read(path)
        require(set(saved) == {'stage', 'request'}, 'Malformed recorded provider envelope')
        provider_request(saved['request'], discussion, saved['stage'])
        require(saved['stage'] == stage and canonical(saved['request']) == canonical(request),
                'Actual provider request differs from decoder replay request')
        response_path = path.with_name(path.name.replace('.request.json', '.response.json'))
        require(response_path.is_file(), 'Provider response missing; completed replay unavailable')
        response = read(response_path)
        for key in ('input_tokens', 'output_tokens'):
            usage[key] += response.get('usage', {}).get(key, 0)
        request_bytes += len(json.dumps(request).encode())
        return response

    replay = classifier.classify(discussion, recorded_call)
    require(cursor == len(paths), 'Unused provider requests remain after replay')
    require(canonical(replay) == canonical(read(directory / 'classification.json')),
            'Classification differs from exact raw-response decoder replay')
    recorded_usage = read(directory / 'usage.json')
    expected_usage = {'calls': cursor, 'input_tokens': usage['input_tokens'], 'output_tokens': usage['output_tokens']}
    if recorded_request_bytes:
        expected_usage['request_bytes'] = request_bytes
    require(recorded_usage == expected_usage,
            'Saved provider usage differs from raw response usage/request bytes')
    require(len(list((directory / 'jev').glob('*.response.json'))) == cursor,
            'Unexpected provider response files')
    return replay, cursor


def secret_scan():
    """Scan actual credential values without recording or printing those values."""
    secrets = set()
    env_path = ROOT / '.env'
    if env_path.is_file():
        for line in env_path.read_text(encoding='utf-8-sig').splitlines():
            name, separator, value = line.removeprefix('export ').partition('=')
            if separator and name.strip() in {'JEV_API_KEY', 'FRED_API_KEY'}:
                value = value.strip().strip('\"\'')
                if value:
                    secrets.add(value.encode())
    for name in ('JEV_API_KEY', 'FRED_API_KEY'):
        value = os.getenv(name, '').strip()
        if value:
            secrets.add(value.encode())
    files = [path for path in HERE.rglob('*') if path.is_file() and '__pycache__' not in path.parts]
    found = False
    for path in files:
        content = path.read_bytes()
        found = found or any(value in content for value in secrets)
    return {'credentials_available_for_scan': bool(secrets), 'files_scanned': len(files),
            'actual_credential_occurrence_found': found}


def audit_run(run):
    result = {'evidence_class': 'Offline integrity and deterministic replay of saved local live-provider receipts; no new live execution',
              'audit_script_sha256': digest(__file__), 'run_directory': run.relative_to(HERE).as_posix()}
    require((run / 'run.json').is_file() and (run / 'evidence-manifest.json').is_file(),
            'Run is unfinished; wait for run.json and evidence-manifest.json')
    evidence = read(run / 'evidence-manifest.json')
    actual_files = {p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file()}
    require(actual_files == set(evidence) | {'evidence-manifest.json'},
            'Run evidence file inventory differs from its manifest')
    for name, sha256 in evidence.items():
        require(digest(contained(run, name)) == sha256, 'Evidence manifest hash mismatch: ' + name)
    source_manifest = read(run / 'source-manifest.json')
    source_paths = {}
    working_source_differences = []
    for original, entry in source_manifest.items():
        frozen = contained(run, entry['snapshot'])
        require(digest(frozen) == entry['sha256'], 'Source snapshot hash mismatch: ' + original)
        source_paths[original] = frozen
        current = contained(ROOT, original)
        if not current.is_file() or digest(current) != entry['sha256']:
            working_source_differences.append(original)
            require(current.suffix != '.py', 'Executable source changed since run freeze: ' + original)
    def frozen(name):
        key = (HERE / name).relative_to(ROOT).as_posix()
        require(key in source_paths, 'Missing frozen experimental source: ' + name)
        return source_paths[key]
    freeze = read(frozen('dataset-manifest.json'))
    require(freeze['schema_version'] == 'discussion-dev-freeze-v1' and freeze['frozen_before_model_calls'] is True,
            'Dataset freeze declaration missing')
    require(set(freeze['files']) == {'cases.json', 'ANNOTATION_GUIDE.md'}, 'Unexpected dataset freeze inventory')
    for name, entry in freeze['files'].items():
        require(digest(frozen(name)) == entry['sha256'] and frozen(name).stat().st_size == entry['bytes'],
                'Frozen dataset file hash/size mismatch')
        require(digest(HERE / name) == entry['sha256'], 'Current frozen dataset file changed')
    metadata = read(run / 'run.json')
    require(datetime.fromisoformat(freeze['frozen_at_utc']) <= datetime.fromisoformat(metadata['started_at']),
            'Recorded dataset freeze occurred after run start')
    require(datetime.fromisoformat(metadata['started_at']) <= datetime.fromisoformat(metadata['finished_at']),
            'Run timestamps are unordered')
    require(metadata['automatic_retries'] == 0, 'Unexpected automatic retry declaration')
    cases = read(frozen('cases.json'))['cases']
    require([c['id'] for c in cases] == [entry['case_id'] for entry in metadata['cases']],
            'Frozen case order or denominator differs from run')
    require(len(cases) == freeze['case_count'], 'Frozen case count differs')
    counts = Counter()
    receipt_paths_seen, request_ids, analysis_ids = set(), set(), set()
    source_statuses, relationship_statuses, case_results = Counter(), Counter(), []
    for case, entry in zip(cases, metadata['cases']):
        directory = contained(run, entry['directory'])
        require(read(directory / 'input.json') == {'id': case['id'], 'input': case['input']},
                'Saved inference input differs from frozen label-free input')
        require(entry['status'] == 'completed', 'Classification failure requires a partial-run audit')
        classified, calls = replay_classification(directory, case['input'])
        counts['provider_calls'] += calls
        plans = prepare(case['input'], classified)
        require(canonical(plans) == canonical(read(directory / 'routing-plan.json')),
                'Routing plan differs from recomputed classifier handoff')
        outputs, comparisons = [], []
        counts['sources'] += len(plans)
        for index, plan in enumerate(plans):
            if not plan['route']:
                outputs.append(bind(plan))
                counts['unrouted_sources'] += 1
                require(not (directory / f's{index:02d}').exists(), 'Unrouted source has API receipts')
                continue
            counts['routed_sources'] += 1
            source_dir = directory / f's{index:02d}'
            arms = {}
            for arm in ('handoff', 'standalone'):
                require(read(source_dir / (arm + '-request.json')) == plan['request'],
                        'API arm request differs from exact source/time payload')
                path = source_dir / (arm + '-receipt.json')
                receipt_paths_seen.add(path.resolve())
                receipt = read(path)
                require(receipt['arm'] == arm and receipt['source_id'] == plan['source_id'],
                        'Receipt arm/source identity mismatch')
                require(receipt['request_id'] not in request_ids, 'Repeated API request ID')
                request_ids.add(receipt['request_id'])
                counts['api_calls'] += 1
                if receipt.get('response') is not None:
                    # A malformed recorded response remains a visible audit failure.
                    response = validate_response(plan, receipt['response'])
                    require(response['analysis_id'] not in analysis_ids, 'Repeated API analysis ID')
                    analysis_ids.add(response['analysis_id'])
                    counts['validated_api_responses'] += 1
                if receipt['status'] == 'ok':
                    require(receipt.get('response') is not None and receipt.get('http_status') == 200,
                            'Successful receipt lacks an HTTP 200 response')
                    require(receipt.get('echoed_request_id') == receipt['request_id'], 'Correlation echo mismatch')
                    counts['api_ok'] += 1
                else:
                    require(receipt['status'] == 'error' and bool(receipt.get('error_type')),
                            'Failed receipt lacks explicit operational status')
                    counts['api_errors'] += 1
                arms[arm] = receipt
            first, second = arms['handoff'], arms['standalone']
            outputs.append(bind(plan, first['response']) if first['status'] == 'ok'
                           else bind(plan, error=first.get('error_type', 'api_error')))
            if first['status'] == second['status'] == 'ok':
                comparison = compare(plan, first['response'], second['response'])
                comparisons.append(comparison)
                counts['scored_pairs'] += 1
                counts['equal_pairs'] += comparison['facts_equal'] is True
                if comparison['comparison_kind'] == 'decisive_facts':
                    counts['decisive_pairs'] += 1
                    counts['equal_decisive_pairs'] += comparison['facts_equal'] is True
                else:
                    counts['abstention_or_no_result_pairs'] += 1
            else:
                comparisons.append({'source_id': plan['source_id'], 'facts_equal': None,
                                    'status': 'unscored_dependency_or_response_error'})
                counts['unscored_pairs'] += 1
        require(canonical(outputs) == canonical(read(directory / 'handoff.json')),
                'Saved handoff differs from raw response recomputation')
        require(canonical(comparisons) == canonical(read(directory / 'comparison.json')),
                'Saved pair comparison differs from raw response recomputation')
        require((directory / 'REPORT.md').read_text(encoding='utf-8') == render_report(case['id'], outputs),
                'Rendered report differs from recomputed bound evidence')
        for source in outputs:
            for mention in source['mentions']:
                source_statuses[mention['binding_status']] += 1
                counts['bound_decisive_mentions'] += mention['factual_verdict'] in ('SUPPORTED', 'REFUTED')
                if mention['routing_status'] != 'candidate_for_engine':
                    require(mention['factual_verdict'] is None and mention['evidence'] is None,
                            'Held ownership received speaker factual evidence')
            for relationship in source['relationships']:
                relationship_statuses[relationship['ere_status']] += 1
                if relationship['binding_status'] != 'bound':
                    require(relationship['assessment'] is None and relationship['ere_status'] == 'withheld',
                            'Unbound relationship received accepted ERE context')
        case_results.append({'case_id': case['id'], 'raw_provider_replay_equal': True,
                             'routing_handoff_comparison_and_report_equal': True})
    actual_receipts = {p.resolve() for p in run.glob('c*/s*/*-receipt.json')}
    require(receipt_paths_seen == actual_receipts, 'Unexpected or missing source receipt inventory')
    require(counts['api_calls'] == metadata['api_calls'], 'Run API call count differs from receipts')
    evaluation = read(run / 'evaluation.json')
    require(canonical(evaluation) == canonical(evaluate(run)), 'Saved evaluation differs from offline recomputation')
    expected_comparison_totals = {'scored_source_pairs': counts['scored_pairs'], 'equal_source_pairs': counts['equal_pairs'],
        'decisive_source_pairs': counts['decisive_pairs'], 'equal_decisive_source_pairs': counts['equal_decisive_pairs'],
        'unscored_pairs': counts['unscored_pairs']}
    require(evaluation['comparison_totals'] == expected_comparison_totals,
            'Evaluation comparison totals differ from independent receipt counts')
    require(len(evaluation['api_errors']) == counts['api_errors'], 'Evaluation omitted API error receipts')
    arithmetic_statuses = Counter(row['status'] for row in evaluation['arithmetic'])
    checked = [row for row in evaluation['arithmetic'] if row['status'] == 'audited']
    arithmetic = {'statuses': dict(arithmetic_statuses),
                  'verdict_mismatches': sum(not row['verdict_matches'] for row in checked),
                  'displayed_calculation_mismatches': sum(not row['displayed_calculation_matches'] for row in checked)}
    logs = read(run / 'correlated-logs.json')
    for event in logs['events']:
        body = event['event']
        require(any(body.get(key) in request_ids | analysis_ids for key in ('request_id', 'analysis_id', 'correlation_id')),
                'Exported log event is unrelated to recorded analyses')
    before, after = read(HERE / 'outside-scope-before.json'), snapshot()
    changed = sorted(name for name in before['files'].keys() | after['files'].keys()
                     if before['files'].get(name) != after['files'].get(name))
    scope = {'files_checked': len(after['files']), 'changed_files': changed,
             'tracked_diff_unchanged': before['tracked_diff_sha256'] == after['tracked_diff_sha256']}
    require(not changed and scope['tracked_diff_unchanged'], 'Files outside the experiment changed')
    secrets = secret_scan()
    require(secrets['credentials_available_for_scan'], 'No actual credentials available for requested leakage scan')
    require(not secrets['actual_credential_occurrence_found'], 'Actual credential occurrence detected in exported artifacts')
    result.update(passed=True, evidence_files_checked=len(evidence), source_snapshots_checked=len(source_manifest),
                  working_source_differences=working_source_differences, dataset_freeze_verified=True,
                  cases=case_results, independent_counts=dict(counts), binding_statuses=dict(source_statuses),
                  relationship_statuses=dict(relationship_statuses), arithmetic=arithmetic,
                  correlated_log_events=len(logs['events']), log_collection_errors=logs['errors'],
                  outside_scope=scope, credential_scan=secrets,
                  limitations=['Integrity/replay is not independent model accuracy or new provider execution.',
                               'Local live receipts do not prove cloud execution; ERE serves a frozen in-sample report.',
                               'Recorded dataset timestamps and manifests establish the saved protocol, not external attestation.'])
    return result


def audit_diagnostic(run):
    """Audit the separately frozen retry/control without changing original totals."""
    from tests.argument_arithmetic import audit as arithmetic_audit, UnsupportedAudit

    require((run / 'summary.json').is_file() and (run / 'evidence-manifest.json').is_file(),
            'Diagnostic is unfinished; wait for summary and evidence manifest')
    evidence = read(run / 'evidence-manifest.json')
    actual_files = {p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file()}
    require(actual_files == set(evidence) | {'evidence-manifest.json'}, 'Diagnostic evidence inventory differs')
    for name, sha256 in evidence.items():
        require(digest(contained(run, name)) == sha256, 'Diagnostic evidence hash mismatch: ' + name)
    sources = read(run / 'source-manifest.json')
    working_differences = []
    for name, entry in sources.items():
        require(digest(contained(run, entry['snapshot'])) == entry['sha256'], 'Diagnostic source hash mismatch: ' + name)
        current = contained(ROOT, name)
        if not current.is_file() or digest(current) != entry['sha256']:
            working_differences.append(name)
            # Audit machinery can evolve; inference and comparison code must not.
            require(current.suffix != '.py' or current.name == 'audit_experiment.py',
                    'Diagnostic executable changed since freeze: ' + name)
    def frozen(path):
        name = path.relative_to(ROOT).as_posix()
        require(name in sources, 'Required diagnostic source snapshot missing')
        return contained(run, sources[name]['snapshot'])
    protocol = read(run / 'protocol-and-inputs.json')
    summary = read(run / 'summary.json')
    require(protocol['frozen_before_calls'] is True and protocol['frozen_at'] == summary['started_at'],
            'Diagnostic pre-call protocol declaration/timestamp mismatch')
    started = datetime.fromisoformat(protocol['frozen_at'])
    finished = datetime.fromisoformat(summary['finished_at'])
    require(started <= finished, 'Diagnostic timestamps unordered')
    syntax = ast.parse(frozen(HERE / 'run_diagnostics.py').read_text(encoding='utf-8'))
    controls = [ast.literal_eval(node.value) for node in syntax.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == 'CONTROL' for target in node.targets)]
    require(controls == [protocol['new_control']], 'New control differs from frozen executable literal')
    original = contained(HERE, protocol['retry']['original_routing_plan'])
    require(digest(original) == protocol['retry']['sha256'], 'Original retry plan hash differs')
    original_run = original.parent.parent
    original_manifest = read(original_run / 'evidence-manifest.json')
    for path in (original, original.parent / 'input.json', original.parent / 'classification.json'):
        require(digest(path) == original_manifest[path.relative_to(original_run).as_posix()],
                'Referenced main-run evidence changed')
    original_input = read(original.parent / 'input.json')['input']
    original_classification, original_replay_calls = replay_classification(original.parent, original_input)
    original_plan = prepare(original_input, original_classification)[0]
    require(canonical(original_plan) == canonical(read(original)[0]) == canonical(protocol['retry']['plan']),
            'Retry plan differs from original frozen classification/plan')
    require(not (run / 'retry' / 'jev').exists(), 'Retry unexpectedly includes a replacement classification')
    new_classification, new_calls = replay_classification(run / 'control', protocol['new_control'],
                                                        recorded_request_bytes=False)
    control_plans = prepare(protocol['new_control'], new_classification)
    require(len(control_plans) == 1 and control_plans[0]['route'], 'Diagnostic control did not route exactly one source')
    plans = {'retry': original_plan, 'control': control_plans[0]}
    labels = {'retry': 'separate-failed-post-retry', 'control': 'new-unsupported-profile-control'}
    catalog = {row['id']: row for row in read(frozen(ROOT / 'configs/fred_catalog.json'))['series']}
    receipts_seen, request_ids, analysis_ids = set(), set(), set()
    counts, arithmetic, rows, outcomes = Counter(), [], [], []
    for name, plan in plans.items():
        directory = run / name
        require(canonical(read(directory / 'routing-plan.json')) == canonical(plan), 'Diagnostic routing plan differs')
        arms = {}
        for arm in ('handoff', 'standalone'):
            require(read(directory / (arm + '-request.json')) == plan['request'], 'Diagnostic API payload mismatch')
            receipt_path = directory / (arm + '-receipt.json')
            receipts_seen.add(receipt_path.resolve())
            receipt = read(receipt_path)
            require(receipt['arm'] == arm and receipt['source_id'] == plan['source_id'], 'Diagnostic receipt identity mismatch')
            require(started <= datetime.fromisoformat(receipt['started_at']) <= finished, 'API call predates protocol or follows finish')
            require(receipt['request_id'] not in request_ids, 'Duplicate diagnostic request ID')
            request_ids.add(receipt['request_id'])
            counts['api_calls'] += 1
            if receipt.get('response') is not None:
                response = validate_response(plan, receipt['response'])
                require(response['analysis_id'] not in analysis_ids, 'Duplicate diagnostic analysis ID')
                analysis_ids.add(response['analysis_id'])
                counts['validated_api_responses'] += 1
            if receipt['status'] == 'ok':
                require(receipt.get('response') is not None and receipt.get('http_status') == 200 and
                        receipt.get('echoed_request_id') == receipt['request_id'], 'Diagnostic success/correlation mismatch')
                counts['api_ok'] += 1
                for result in receipt['response']['claim_results']:
                    row = {'case': name, 'arm': arm, 'statement_id': result['claim']['claim_id'],
                           'api_verdict': result['verdict']}
                    if result['verdict'] not in ('SUPPORTED', 'REFUTED'):
                        row['status'] = 'unscored_non_decisive'
                    else:
                        try:
                            checked = arithmetic_audit(result['claim'], result['observations'], catalog)
                            row.update(status='audited', independent=checked,
                                       verdict_matches=checked['verdict'] == result['verdict'],
                                       displayed_calculation_matches=checked.get('displayed_result') is not None and
                                       result.get('calculation') is not None and
                                       Decimal(str(checked['displayed_result'])) == Decimal(result['calculation']['result']))
                        except (UnsupportedAudit, KeyError, ValueError) as exc:
                            row.update(status='unscored', error_type=type(exc).__name__)
                    arithmetic.append(row)
            else:
                require(receipt['status'] == 'error' and receipt.get('error_type'), 'Diagnostic failure lacks explicit status')
                counts['api_errors'] += 1
            arms[arm] = receipt
        first, second = arms['handoff'], arms['standalone']
        joined = bind(plan, first['response']) if first['status'] == 'ok' else bind(plan, error=first.get('error_type'))
        comparison = compare(plan, first['response'], second['response']) if first['status'] == second['status'] == 'ok' else {'facts_equal': None}
        require(canonical(joined) == canonical(read(directory / 'handoff.json')), 'Diagnostic handoff replay mismatch')
        require(canonical(comparison) == canonical(read(directory / 'comparison.json')), 'Diagnostic comparison replay mismatch')
        require((directory / 'REPORT.md').read_text(encoding='utf-8') == render_report(labels[name], [joined]),
                'Diagnostic rendered report differs')
        rows.append({'label': labels[name], 'handoff_status': first['status'], 'standalone_status': second['status'],
                     'facts_equal': comparison['facts_equal'], 'relationships': joined['relationships']})
        counts['scored_pairs'] += comparison['facts_equal'] is not None
        counts['equal_pairs'] += comparison['facts_equal'] is True
        counts['decisive_pairs'] += comparison.get('comparison_kind') == 'decisive_facts'
        outcomes.append({'case': name, 'speaker_verdicts': [m['factual_verdict'] for m in joined['mentions']],
                         'relationships': [{'gate': r['factual_gate'], 'ere_status': r['ere_status'],
                                            'binding_status': r['binding_status']} for r in joined['relationships']]})
    require(canonical(rows) == canonical(summary['results']), 'Diagnostic summary differs from recomputed outcomes')
    require(counts['api_calls'] == summary['api_calls'], 'Diagnostic API call count differs')
    require(receipts_seen == {p.resolve() for p in run.glob('*/*-receipt.json')}, 'Diagnostic receipt inventory differs')
    logs = read(run / 'correlated-logs.json')
    for event in logs['events']:
        require(any(event['event'].get(key) in request_ids | analysis_ids for key in ('request_id', 'analysis_id', 'correlation_id')),
                'Unrelated diagnostic log event')
    before, after = read(HERE / 'outside-scope-before.json'), snapshot()
    changed = sorted(name for name in before['files'].keys() | after['files'].keys()
                     if before['files'].get(name) != after['files'].get(name))
    scope = {'files_checked': len(after['files']), 'changed_files': changed,
             'tracked_diff_unchanged': before['tracked_diff_sha256'] == after['tracked_diff_sha256']}
    require(not changed and scope['tracked_diff_unchanged'], 'Outside-scope files changed during diagnostic')
    secrets = secret_scan()
    require(secrets['credentials_available_for_scan'] and not secrets['actual_credential_occurrence_found'],
            'Diagnostic credential leakage scan unavailable or detected a credential occurrence')
    checked = [row for row in arithmetic if row['status'] == 'audited']
    return {'passed': True,
            'evidence_class': 'Offline audit of separate saved local diagnostic provider receipts; no new provider execution',
            'run_directory': run.relative_to(HERE).as_posix(), 'audit_script_sha256': digest(__file__),
            'evidence_files_checked': len(evidence), 'source_snapshots_checked': len(sources),
            'working_source_differences': working_differences,
            'original_plan_hash_and_replay_verified': True, 'original_classification_calls_replayed': original_replay_calls,
            'new_control_provider_calls_replayed': new_calls, 'protocol_frozen_before_recorded_calls': True,
            'independent_counts': dict(counts), 'outcomes': outcomes, 'arithmetic': arithmetic,
            'arithmetic_totals': {'audited': len(checked), 'unscored': len(arithmetic) - len(checked),
                                  'verdict_mismatches': sum(not row['verdict_matches'] for row in checked),
                                  'displayed_calculation_mismatches': sum(not row['displayed_calculation_matches'] for row in checked)},
            'correlated_log_events': len(logs['events']), 'log_collection_errors': logs['errors'],
            'outside_scope': scope, 'credential_scan': secrets,
            'limitations': ['Separate diagnostic denominators do not replace main-run failures or uncertainty.',
                           'Original classification is replayed; only the control has fresh classifier receipts.',
                           'Integrity/replay is not independent acceptance accuracy or cloud execution.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    run, output = args.run.resolve(), args.output.resolve()
    if HERE not in run.parents or HERE not in output.parents or output.exists() or run in output.parents:
        parser.error('Run must be inside this experiment; output must be new and outside the immutable run directory')
    try:
        result = audit_diagnostic(run) if (run / 'protocol-and-inputs.json').is_file() else audit_run(run)
    except AuditFailure as exc:
        result = {'passed': False, 'error_type': type(exc).__name__, 'reason': str(exc)}
    except Exception as exc:
        # No raw provider payloads, URLs or exception text in failure output.
        result = {'passed': False, 'error_type': type(exc).__name__, 'reason': 'Unexpected audit failure; inspect the named type locally'}
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({'passed': result['passed'], 'output': output.name,
                      'reason': result.get('reason'), 'counts': result.get('independent_counts')}, indent=2))
    raise SystemExit(0 if result['passed'] else 1)


if __name__ == '__main__':
    main()
