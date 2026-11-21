"""Generate supporting/opposing cases and an arbiter from immutable real records."""
import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import shutil
import time

from generation import generate, dump, DEFAULT_MODEL
from output_contract import validate_output, expected_factual_statuses
from record_builder import validate_record
from report_prompts import messages, generation_view, schema_for_record, PROMPT_VERSION

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_evidence(directory):
    manifest = read(directory / 'evidence-manifest.json')
    if not isinstance(manifest, dict) or not {'run.json', 'dataset-selection.json', 'source-manifest.json'} <= set(manifest):
        raise ValueError('Incomplete evidence manifest')
    for name, value in manifest.items():
        path = (directory / name).resolve()
        if directory not in path.parents or digest(path) != value:
            raise ValueError('Evidence manifest mismatch')
    records = []
    for entry in read(directory / 'run.json')['cases']:
        path = directory / entry['directory'] / 'record.json'
        if path.relative_to(directory).as_posix() not in manifest:
            raise ValueError('Record omitted from evidence manifest')
        record = read(path)
        validate_record(record)
        if record['case_id'] != entry['case_id'] or record['record_id'] != entry['record_id']:
            raise ValueError('Record identity mismatch')
        records.append((entry, record))
    return records


def freeze_sources(output):
    (output / 'sources').mkdir()
    manifest = {}
    paths = sorted(p for p in HERE.iterdir() if p.is_file() and p.suffix in {'.py','.md','.json'} and p.name != 'outside-scope-before.json')
    for index, path in enumerate(paths):
        target = output / 'sources' / f'{index:03d}-{path.name}'
        shutil.copyfile(path, target)
        manifest[path.name] = {'sha256': digest(target), 'snapshot': target.relative_to(output).as_posix()}
    dump(output / 'source-manifest.json', manifest)


def safe(text):
    text = html.escape(str(text), quote=False).replace('\n', ' ')
    for c in ('\\', '|', '[', ']', '*', '_', '`'):
        text = text.replace(c, '\\' + c)
    return text


def narrative(item):
    return safe(item['text']) + ' [' + safe(', '.join(item['citation_ids'])) + ']'


def render_relationship_context(record):
    """Show every recorded relationship, including those without bound mentions."""
    rows = []
    for source in record['sources']:
        for relationship in source['relationships']:
            values = (source['source_id'] + ' / ' + relationship['engine_link_id'],
                      relationship['binding_status'],
                      relationship['factual_gate'] if relationship['factual_gate'] is not None else 'not recorded',
                      relationship['ere_status'])
            rows.append('| ' + ' | '.join(safe(value) for value in values) + ' |')
    if not rows:
        return []
    return ['', '### Relationship context', '',
            '| Source / link | Binding | Factual gate | ERE |',
            '|---|---|---|---|'] + rows + ['']


def render_report(record, reports, outcomes):
    lines = [f"# Discussion report: {record['case_id']}", '',
        'Real local-model generation from the saved discussion record. Structural validation is separate from semantic/human review.', '',
        'Stances, check statuses and the evidence appendix are rendered directly from the immutable record. Narrative text and citation choices are generated.', '',
        '**Main target:** ' + safe(record['main_target']['text']), '',
        '**Record:** `' + record['record_id'] + '`', '']
    arbiter = reports.get('arbiter')
    if arbiter:
        lines += ['## Discussion overview', '', narrative(arbiter['overview']), '',
                  '| Source / author | Expressed stance | Generated summary | Generated assessment | Authoritative check statuses |',
                  '|---|---|---|---|---|']
        for source in record['sources']:
            item = arbiter['contributions'][source['source_id']]
            statuses = '; '.join(x['mention_id'] + ': ' + x['status'] for x in expected_factual_statuses(source)) or 'No extracted proposition; source retained'
            lines.append('| ' + ' | '.join((safe(source['source_id'] + ' / ' + source['author']), safe(source['classification']['stance']),
                        narrative(item['summary']), narrative(item['assessment']), safe(statuses))) + ' |')
    else:
        lines += ['**Final generated report unavailable:** ' + safe(outcomes['arbiter']['status']) + '.', '',
                  'The full original discussion and completed factual records remain in record.json.', '']
    for role, title in (('supporting', 'Supporting case'), ('opposing', 'Opposing case')):
        lines += ['', '## ' + title, '']
        report = reports.get(role)
        if report is None:
            lines += ['Unavailable: ' + safe(outcomes[role]['status'])]
            continue
        lines += [narrative(report['overview']), '']
        lines += ['- ' + narrative(item) for item in report['case_points']]
        lines += ['', narrative(report['assessment']['conclusion'])]
    if arbiter:
        lines += ['', '## Final assessment', '', narrative(arbiter['assessment']['conclusion']), '',
                  '**Target kind:** ' + safe(arbiter['assessment']['kind']), '', '## Key reasoning and unresolved issues', '']
        lines += ['- ' + narrative(item) for item in arbiter['case_points'] + arbiter['limitations']]
    lines += ['', '## Original contributions and evidence', '', '| Source | Original text | Source status |', '|---|---|---|']
    for source in record['sources']:
        lines.append('| ' + ' | '.join(map(safe, (source['source_id'], source['text'], source['verification_status'] + '; classifier ' + source['classification']['status']))) + ' |')
    lines += ['', '### Preserved numerical evidence', '']
    for source in record['sources']:
        for mention in source['mentions']:
            evidence = mention.get('evidence')
            if evidence:
                lines += ['', '**' + safe(mention['id']) + ': ' + safe(evidence['verdict']) + '** — ' + safe(evidence['explanation']), '']
    # Relationship identity is scoped by source, independently of claim bindings.
    lines += render_relationship_context(record)
    lines += ['', 'All contributions are retained. Source positions, numerical checks, reasoning and values are distinct. ERE, if present, is in-sample context only.', '']
    return '\n'.join(lines)


def run_role(record, role, destination, reports, repair_enabled, model):
    valid = None
    outcome = {'status': 'unavailable', 'attempts': [], 'role': role}
    repair = None
    for attempt in range(1, 3 if repair_enabled else 2):
        payload = messages(record, role, reports if role == 'arbiter' else None, repair=repair)
        folder = destination / f'{role}-{attempt}'
        if folder.exists():
            raise ValueError('Generation attempt output already exists')
        print(f"  {role} attempt {attempt}: local model generation", flush=True)
        try:
            parsed, receipt = generate(payload, schema_for_record(record, role), folder,
                                       model=model, max_tokens=1800, measure_context=True)
        except Exception as exc:
            # Preflight failures still get a visible record; no provider retry.
            folder.mkdir(exist_ok=True)
            receipt = {'status': 'error', 'error_type': type(exc).__name__, 'phase': 'preflight'}
            if not (folder / 'receipt.json').exists():
                dump(folder / 'receipt.json', receipt)
            parsed = None
        item = {'attempt': attempt, 'transport': receipt['status']}
        if parsed is None:
            item['error_type'] = receipt.get('error_type')
            outcome['attempts'].append(item)
            outcome['status'] = 'generation_failed'
            break
        try:
            validation = validate_output(record, parsed, role)
            dump(folder / 'validation.json', {'passed': True, 'checks': validation})
            item['validation'] = 'passed'
            valid = parsed
            outcome['status'] = 'accepted_structurally'
        except ValueError as exc:
            repair = str(exc)
            dump(folder / 'validation.json', {'passed': False, 'error': repair})
            item.update(validation='failed', error=repair)
            outcome['status'] = 'validation_rejected'
        outcome['attempts'].append(item)
        if valid is not None:
            break
    return valid, outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--repair-once', action='store_true')
    parser.add_argument('--model', default=DEFAULT_MODEL)
    args = parser.parse_args()
    evidence, output = args.evidence.resolve(), args.output.resolve()
    if HERE not in evidence.parents or HERE not in output.parents or output.exists():
        parser.error('Evidence and new output must be within this experiment')
    records = verify_evidence(evidence)
    if not args.live:
        print(f'Validated {len(records)} immutable records. No generation calls; use --live.')
        return
    output.mkdir(parents=True)
    started = time.monotonic()
    freeze_sources(output)
    dump(output / 'run-config.json', {'started_at': datetime.now(timezone.utc).isoformat(),
         'evidence': evidence.relative_to(HERE).as_posix(), 'evidence_manifest_sha256': digest(evidence / 'evidence-manifest.json'),
         'model': args.model, 'prompt_version': PROMPT_VERSION, 'repair_once': args.repair_once,
         'max_output_tokens_per_report': 1800,
         'generation_attempt_limit': len(records) * 3 * (2 if args.repair_once else 1), 'provider_retries': 0})
    summaries = []
    for entry, record in records:
        directory = output / entry['directory']
        directory.mkdir()
        dump(directory / 'record.json', record)
        dump(directory / 'generation-view.json', generation_view(record))
        print('Generating cases and final report for ' + record['case_id'], flush=True)
        reports, outcomes = {}, {}
        for role in ('supporting', 'opposing', 'arbiter'):
            valid, outcome = run_role(record, role, directory, reports, args.repair_once, args.model)
            outcomes[role] = outcome
            reports[role] = valid
        dump(directory / 'accepted-reports.json', reports)
        dump(directory / 'outcomes.json', outcomes)
        (directory / 'REPORT.md').write_text(render_report(record, reports, outcomes), encoding='utf-8')
        summaries.append({'case_id': record['case_id'], 'directory': directory.name, 'record_id': record['record_id'],
                          'statuses': {role: item['status'] for role, item in outcomes.items()}})
    dump(output / 'run.json', {'finished_at': datetime.now(timezone.utc).isoformat(),
                             'elapsed_seconds': round(time.monotonic() - started, 3), 'cases': summaries})
    dump(output / 'evidence-manifest.json', {p.relative_to(output).as_posix(): digest(p) for p in sorted(output.rglob('*')) if p.is_file()})
    print('Saved generated reports: ' + str(output), flush=True)


if __name__ == '__main__':
    main()
