"""Offline integrity audit of real synthesis runs; semantic judgment is separate.

Usage: python evaluate_synthesis.py --run results/reports-02
       --evidence results/evidence-01 --output audit-reports-02.json
All paths resolve within this experiment. No network or generation calls occur.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROLES = ('supporting', 'opposing', 'arbiter')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_path(directory, name):
    path = (directory / name).resolve()
    require(directory in path.parents and path.is_file(), 'Manifest path missing or outside its directory: ' + str(name))
    return path


def verify_manifest(directory):
    manifest = read(directory / 'evidence-manifest.json')
    require(isinstance(manifest, dict) and manifest, 'Empty evidence manifest')
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    require(actual == set(manifest) | {'evidence-manifest.json'}, 'Manifest omits a file or lists an absent file')
    for name, sha in manifest.items():
        require(digest(safe_path(directory, name)) == sha, 'Evidence hash changed: ' + name)
    source_manifest = read(directory / 'source-manifest.json')
    for name, entry in source_manifest.items():
        snapshot = safe_path(directory, entry['snapshot'])
        require(entry['snapshot'] in manifest and digest(snapshot) == entry['sha256'], 'Source snapshot mismatch: ' + name)
    return manifest, source_manifest


def module_from(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frozen_modules(run, sources):
    """Replay frozen schema/prompts/renderer, not a later edited implementation."""
    modules = {}
    aliases = ('output_contract', 'report_prompts', 'record_builder', 'generation')
    sentinel = object()
    previous = {name: sys.modules.get(name, sentinel) for name in aliases}
    try:
        for name in aliases:
            path = safe_path(run, sources[name + '.py']['snapshot'])
            modules[name] = module_from('audit_frozen_' + name, path)
            sys.modules[name] = modules[name]
        modules['run_synthesis'] = module_from('audit_frozen_run_synthesis', safe_path(run, sources['run_synthesis.py']['snapshot']))
    finally:
        for name, value in previous.items():
            if value is sentinel:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = value
    return modules


def forbidden_keys(value):
    banned = {'expected', 'evaluation_only', 'review_criteria', 'expected_report_text', 'golden_answer', 'reference_answer'}
    if isinstance(value, dict):
        return any(key in banned or forbidden_keys(item) for key, item in value.items())
    if isinstance(value, list):
        return any(forbidden_keys(item) for item in value)
    return False


def audit(run, evidence):
    run_manifest, run_sources = verify_manifest(run)
    evidence_manifest, evidence_sources = verify_manifest(evidence)
    require({'run.json', 'run-config.json', 'source-manifest.json'} <= set(run_manifest), 'Incomplete finished generation run')
    require({'run.json', 'dataset-selection.json', 'source-manifest.json'} <= set(evidence_manifest), 'Incomplete evidence run')
    modules = frozen_modules(run, run_sources)
    contract, prompts, generation, records_module, renderer = (modules[k] for k in
        ('output_contract', 'report_prompts', 'generation', 'record_builder', 'run_synthesis'))
    config, result, evidence_run = read(run / 'run-config.json'), read(run / 'run.json'), read(evidence / 'run.json')
    require(config['evidence'] == evidence.relative_to(HERE).as_posix(), 'Run points to different evidence')
    require(config['evidence_manifest_sha256'] == digest(evidence / 'evidence-manifest.json'), 'Pinned evidence manifest differs')
    require(config['provider_retries'] == 0 and type(config['repair_once']) is bool, 'Unspecified retry configuration')
    require(config['prompt_version'] == prompts.PROMPT_VERSION, 'Prompt version changed')
    require(config['generation_attempt_limit'] == len(evidence_run['cases']) * 3 * (2 if config['repair_once'] else 1), 'Generation attempt limit differs')
    evidence_cases = {entry['case_id']: entry for entry in evidence_run['cases']}
    require(len(evidence_cases) == len(evidence_run['cases']), 'Duplicate evidence case')
    require([c['case_id'] for c in result['cases']] == list(evidence_cases), 'Generation case coverage/order differs from evidence')

    # The frozen record validator imports the historical handoff and shared types.
    # Verify these currently loaded runtime dependencies against their evidence pins.
    dependency_differences = []
    for name, entry in evidence_sources.items():
        path = ROOT / name
        if name.startswith(('packages/contracts/', 'ml/src/', 'services/api/src/')) or (
            name.startswith('experiments/harel/ms4-discussion-') and
            '/ms4-discussion-synthesis-' not in name and path.suffix == '.py'):
            if not path.is_file() or digest(path) != entry['sha256']:
                dependency_differences.append(name)
    require(not dependency_differences, 'Record validation dependencies changed: ' + ', '.join(dependency_differences))

    rows, attempts, provider_identities = [], [], set()
    counts = Counter()
    usage = Counter()
    source_statuses = Counter()
    planned_sources = sum(len(read(evidence / c['directory'] / 'record.json')['sources']) for c in evidence_run['cases'])
    for case in result['cases']:
        original = evidence_cases[case['case_id']]
        require(case['directory'] == original['directory'], 'Case directory changed')
        directory = run / case['directory']
        evidence_dir = evidence / original['directory']
        record = read(directory / 'record.json')
        require(canonical(record) == canonical(read(evidence_dir / 'record.json')), 'Report changed original evidence record')
        input_case = read(evidence_dir / 'input.json')
        require(set(input_case) == {'id', 'input'} and not forbidden_keys(input_case), 'Reference labels entered evidence input')
        require(input_case['id'] == case['case_id'], 'Input case ID differs')
        classified = read(evidence_dir / 'classification.json') if (evidence_dir / 'classification.json').exists() else None
        joined = read(evidence_dir / 'handoff.json') if (evidence_dir / 'handoff.json').exists() else []
        records_module.validate_record(record, input_case['input'], classified, joined)
        require(case['record_id'] == original['record_id'] == record['record_id'], 'Case record identity differs')
        view = prompts.generation_view(record)
        require(canonical(read(directory / 'generation-view.json')) == canonical(view), 'Saved generation view changed')
        outcomes, accepted = read(directory / 'outcomes.json'), read(directory / 'accepted-reports.json')
        require(set(outcomes) == set(accepted) == set(ROLES), 'Missing or unexpected role result')
        require(case['statuses'] == {role: outcomes[role]['status'] for role in ROLES}, 'Run summary swallowed role outcomes')
        expected_directories = set()
        cases_so_far, shared_views = {}, {}
        case_rows = []
        for role in ROLES:
            outcome = outcomes[role]
            require(outcome['role'] == role, 'Outcome role mismatch')
            maximum = 2 if config['repair_once'] else 1
            require(1 <= len(outcome['attempts']) <= maximum, 'Missing attempt or exceeded repair bound')
            accepted_attempt = None
            previous_error = None
            expected_attempts = []
            expected_outcome_status = None
            for index, saved_attempt in enumerate(outcome['attempts'], 1):
                require(saved_attempt['attempt'] == index, 'Attempt order changed')
                folder = directory / f'{role}-{index}'
                expected_directories.add(folder.name)
                receipt = read(folder / 'receipt.json')
                item = {'attempt': index, 'transport': receipt['status']}
                counts['attempts'] += 1
                counts['repair_attempts'] += index > 1
                if index > 1:
                    require(previous_error is not None and accepted_attempt is None, 'Repair did not follow a validation rejection')
                request_path = folder / 'request.json'
                request = read(request_path) if request_path.exists() else None
                raw = read(folder / 'response.json') if (folder / 'response.json').exists() else None
                parsed = read(folder / 'parsed.json') if (folder / 'parsed.json').exists() else None
                row = {'case_id': case['case_id'], 'role': role, 'attempt': index,
                       'directory': folder.relative_to(run).as_posix(), 'transport': receipt['status'],
                       'error_type': receipt.get('error_type'), 'validation': None}
                if request is not None:
                    require(set(request) == {'model','messages','format','stream','options','keep_alive'}, 'Unexpected generation request field')
                    require(request['model'] == config['model'] == receipt['model'], 'Generation model differs from configured model')
                    expected_messages = prompts.messages(record, role, cases_so_far if role == 'arbiter' else None, repair=previous_error)
                    require(request['messages'] == expected_messages, 'Saved prompt differs from input-only frozen prompt construction')
                    request_data = json.loads(request['messages'][1]['content'])
                    require(not forbidden_keys(request_data), 'Evaluation/reference label key found in inference data')
                    require(canonical(request_data['discussion_record']) == canonical(view), 'Prompt altered discussion record')
                    require(request_data['required_source_ledger'] == prompts.source_ledger(record), 'Prompt altered authoritative statuses')
                    shared_views[role] = json.dumps(request_data['discussion_record'], ensure_ascii=False, separators=(',', ':'))
                    if role == 'arbiter':
                        require(request_data['case_outputs'] == {name: prompts.case_view(cases_so_far.get(name)) for name in ('supporting','opposing')}, 'Arbiter cases differ from actual accepted cases or missing state')
                    expected_schema = (prompts.schema_for_record(record, role) if hasattr(prompts, 'schema_for_record')
                                       else contract.response_schema(role))
                    require(read(folder / 'validation-schema.json') == expected_schema, 'Full output validation schema changed')
                    require(request['format'] == generation.wire_schema(expected_schema), 'Wire schema dropped unsupported constraints beyond its frozen transform')
                    require(request['stream'] is False, 'Unexpected streaming generation')
                    options = request['options']
                    require(set(options) == {'temperature','seed','num_ctx','num_predict'}, 'Unexpected generation option')
                    require(options['temperature'] == 0 and type(options['seed']) is int, 'Generation reproducibility options differ')
                    require(type(options['num_predict']) is int and type(options['num_ctx']) is int and 1 <= options['num_predict'] <= 5000 and options['num_predict'] < options['num_ctx'] <= 32768, 'Token/context bound exceeded')
                    request_bytes = len(json.dumps(request, ensure_ascii=False).encode('utf-8'))
                    require(request_bytes <= generation.MAX_REQUEST_BYTES, 'Request bytes exceeded cap')
                    preflight = read(folder / 'context-preflight.json')
                    message_bytes = sum(len(m['content'].encode('utf-8')) for m in request['messages'])
                    schema_bytes = len(json.dumps(request['format'], ensure_ascii=False, separators=(',', ':')).encode('utf-8'))
                    expected_preflight = {'message_bytes':message_bytes,'schema_bytes':schema_bytes,'max_output_tokens':options['num_predict'],
                                          'template_reserve':1024,'token_upper_bound':message_bytes+schema_bytes+options['num_predict']+1024,'context':options['num_ctx']}
                    require(preflight == expected_preflight and preflight['token_upper_bound'] <= preflight['context'], 'Conservative context preflight mismatch')
                    provider = read(folder / 'provider.json')
                    require(provider['base_url'] == generation.BASE_URL and provider['generation_scope'] == 'local inference', 'Provider scope changed')
                    require(provider['model']['name'] == request['model'] and provider['model']['digest'] == receipt['digest'], 'Model digest provenance differs')
                    provider_identities.add((provider['server']['version'], provider['model']['name'], provider['model']['digest']))
                    counts['requests_saved'] += 1
                    usage['request_bytes'] += request_bytes
                    row['context_upper_bound'] = preflight['token_upper_bound']
                else:
                    require(receipt['status'] == 'error' and receipt.get('phase') == 'preflight', 'Missing request without explicit preflight failure')
                    counts['preflight_failures'] += 1
                if raw is not None:
                    for key in ('prompt_eval_count','eval_count','total_duration','load_duration','prompt_eval_duration','eval_duration'):
                        value = raw.get(key)
                        require(type(value) is int and value >= 0, 'Missing or invalid provider usage field: ' + key)
                        require(receipt.get(key) == value, 'Receipt/provider usage mismatch')
                        usage[key] += value
                    require(raw.get('model') == config['model'], 'Raw provider returned a different model')
                    require(receipt.get('done_reason') == raw.get('done_reason'), 'Stop reason differs from raw output')
                    counts['truncated_outputs'] += raw.get('done_reason') == 'length'
                    if parsed is not None:
                        require(canonical(json.loads(raw['message']['content'])) == canonical(parsed), 'Parsed output does not match actual generated message')
                    # Original raw wire bytes were bounded by transport; the saved
                    # pretty-printed JSON length is not the original byte count.
                    row['raw_response_present'] = True
                if receipt['status'] == 'ok':
                    require(request is not None and raw is not None and parsed is not None, 'Successful attempt missing request/raw/parsed evidence')
                    require(raw.get('done') is True and raw.get('done_reason') == 'stop' and not raw.get('message',{}).get('tool_calls'), 'Incomplete/truncated/tool output accepted')
                    require(raw['eval_count'] <= request['options']['num_predict'], 'Provider output exceeds token budget')
                    require(raw['prompt_eval_count'] + raw['eval_count'] <= request['options']['num_ctx'], 'Observed token count exceeds context')
                    require(receipt['automatic_retries'] == 0, 'Hidden transport retry')
                    validation = read(folder / 'validation.json')
                    try:
                        checked = contract.validate_output(record, parsed, role)
                    except ValueError as exc:
                        previous_error = str(exc)
                        require(validation == {'passed':False, 'error':previous_error}, 'Failed validation receipt differs from frozen validator')
                        item.update(validation='failed', error=previous_error)
                        row['validation'] = 'rejected'
                        counts['validation_rejections'] += 1
                        expected_outcome_status = 'validation_rejected'
                    else:
                        require(validation == {'passed':True, 'checks':checked}, 'Successful validation receipt differs from frozen validator')
                        require(index == len(outcome['attempts']), 'Generator continued after accepted attempt')
                        accepted_attempt = parsed
                        item['validation'] = 'passed'
                        row['validation'] = 'accepted'
                        counts['accepted_roles'] += 1
                        counts['accepted_source_entries'] += checked['source_coverage']['represented']
                        counts['accepted_mention_statuses_checked'] += checked['mention_statuses_checked']
                        counts['accepted_narratives_checked'] += checked['narratives_checked']
                        expected_outcome_status = 'accepted_structurally'
                    counts['generation_successes'] += 1
                else:
                    require(receipt['status'] == 'error' and receipt.get('error_type'), 'Unknown or unexplained generation failure')
                    require(parsed is None and not (folder / 'validation.json').exists(), 'Failed transport supplied accepted/validated output')
                    require(index == len(outcome['attempts']), 'Transport failure silently retried')
                    item['error_type'] = receipt['error_type']
                    counts['generation_failures'] += 1
                    expected_outcome_status = 'generation_failed'
                if 'elapsed_seconds' in receipt:
                    require(type(receipt['elapsed_seconds']) in (int,float) and receipt['elapsed_seconds'] >= 0, 'Invalid elapsed time')
                    usage['elapsed_seconds'] += receipt['elapsed_seconds']
                    row['elapsed_seconds'] = receipt['elapsed_seconds']
                expected_attempts.append(item)
                attempts.append(row)
            require(outcome == {'status':expected_outcome_status,'attempts':expected_attempts,'role':role}, 'Recorded outcome omits or changes attempt failure')
            require(canonical(accepted[role]) == canonical(accepted_attempt), 'Accepted report does not originate from its actual passed attempt')
            cases_so_far[role] = accepted_attempt
            case_rows.append({'role':role,'status':outcome['status'],'attempts':len(outcome['attempts']),
                              'source_entries':len(accepted_attempt['contributions']) if accepted_attempt else 0,
                              'semantic_review':'pending'})
        require({p.name for p in directory.iterdir() if p.is_dir()} == expected_directories, 'Unreported generation attempt directory')
        if 'supporting' in shared_views and 'opposing' in shared_views:
            require(shared_views['supporting'] == shared_views['opposing'], 'Case builders received different discussion evidence')
        require((directory / 'REPORT.md').read_text(encoding='utf-8') == renderer.render_report(record, accepted, outcomes), 'Rendered report differs from actual accepted outputs and preserved evidence')
        for source in record['sources']:
            source_statuses[source['verification_status']] += 1
        rows.append({'case_id':case['case_id'],'record_id':record['record_id'],'sources':len(record['sources']),
                     'roles':case_rows,'original_target_preserved':True,'both_cases_same_record':True,
                     'verbatim_report_renderer_replay':True,'semantic_review':'pending'})
    require(counts['attempts'] <= config['generation_attempt_limit'], 'Whole-run attempt budget exceeded')

    # Load review criteria only AFTER all inference-input and output audits.
    selection = read(evidence / 'dataset-selection.json')
    selected_relative = (HERE / selection['cases']).relative_to(ROOT).as_posix()
    selected_entry = evidence_sources[selected_relative]
    frozen_dataset = read(safe_path(evidence, selected_entry['snapshot']))
    require(selected_entry['sha256'] == selection['cases_sha256'], 'Evaluation dataset differs from selected frozen cases')
    selected_freeze_relative = (HERE / selection['manifest']).relative_to(ROOT).as_posix()
    selected_freeze_entry = evidence_sources[selected_freeze_relative]
    frozen_freeze = read(safe_path(evidence, selected_freeze_entry['snapshot']))
    require(selected_freeze_entry['sha256'] == selection['manifest_sha256'], 'Evaluation freeze differs from selected manifest')
    require(frozen_freeze.get('frozen_before_model_calls') is True, 'Selected dataset was not frozen before model calls')
    reviews = [{'case_id':c['id'], 'review_criteria':c['evaluation_only']['review_criteria'],
                'label_provenance':c['evaluation_only']['labels_status'], 'assistant_semantic_review':'pending',
                'human_review':'pending', 'automatic_semantic_score':None} for c in frozen_dataset['cases']]
    require([r['case_id'] for r in reviews] == list(evidence_cases), 'Evaluation criteria case coverage mismatch')
    working_differences = [name for name,item in run_sources.items() if (HERE/name).is_file() and digest(HERE/name) != item['sha256']]
    return {'audit_version':'synthesis-integrity-v1','audited_at':datetime.now(timezone.utc).isoformat(),
            'audit_script_sha256':digest(Path(__file__)), 'passed':True,
            'evidence_class':'Offline replay of saved real local generation and real-provider discussion evidence; not a new provider run',
            'run':run.relative_to(HERE).as_posix(),'evidence':evidence.relative_to(HERE).as_posix(),
            'run_evidence_files_verified':len(run_manifest),'run_source_snapshots_verified':len(run_sources),
            'upstream_evidence_files_verified':len(evidence_manifest),'upstream_source_snapshots_verified':len(evidence_sources),
            'working_source_differences':working_differences,'loaded_record_dependency_differences':dependency_differences,
            'model_identities':[{'server_version':v,'model':m,'digest':d} for v,m,d in sorted(provider_identities)],
            'counts':dict(counts),'source_coverage':{'expected_unique_sources':planned_sources,
                'expected_across_three_roles':planned_sources*3,'accepted_entries_across_roles':counts['accepted_source_entries']},
            'source_verification_statuses':dict(source_statuses),'usage':dict(usage),'cases':rows,'attempts':attempts,
            'semantic_review_rubric':reviews,
            'limitations':[
                'An integrity pass is not a semantic pass or human approval. Fair representation, concept-to-number association and reasoning require review.',
                'Coverage counts source entries; they do not certify every substantive point was represented faithfully.',
                'Raw wire response bytes were not saved separately; their byte cap is enforced by the frozen transport and cannot be independently reconstructed from pretty-printed JSON.',
                'Provider elapsed/token metrics are recorded observations, not calibrated cost estimates or guarantees of production performance.',
                'Interrupted or separate generation runs are not merged into this run denominator; audit their preserved records separately.',
                'The evidence set and semantic expectations are authored development material, not an independent acceptance set.'
            ]}


def resolve_local(value):
    path = Path(value)
    candidate = path.resolve()
    if not path.is_absolute() and HERE not in candidate.parents:
        candidate = (HERE / path).resolve()
    path = candidate
    require(HERE in path.parents, 'Path must be inside this experiment')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', required=True)
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    run, evidence, output = (resolve_local(value) for value in (args.run,args.evidence,args.output))
    require(output.parent.is_dir() and not output.exists(), 'Use a new audit output path with an existing parent')
    require(run not in output.parents and evidence not in output.parents, 'Audit output must not mutate a frozen run directory')
    result = audit(run, evidence)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
        stream.write('\n')
    print(json.dumps({'passed':result['passed'],'counts':result['counts'],'source_coverage':result['source_coverage'],
                      'output':output.relative_to(HERE).as_posix()},ensure_ascii=True,indent=2))


if __name__ == '__main__':
    main()
