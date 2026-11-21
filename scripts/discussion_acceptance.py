"""Offline acceptance-set integrity, overlap audit, input export and provisional scoring.

No provider calls, training, prompt changes, automatic label updates or semantic judge.
Use Python 3.10+ for these standard-library commands. Contract checks use the API env.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'golden_dataset/discussions/acceptance-v1'
STANCE = {'supports', 'refutes', 'mixed', 'neutral', 'unclear'}
KINDS = {'descriptive', 'normative', 'mixed', 'unclear'}
TYPES = {'argument', 'factual_assertion', 'opinion', 'question', 'reaction'}
VERSION = 'discussion-acceptance-audit-v1'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def object_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def write_new(path, value):
    """Never overwrite an earlier evaluation or export."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sources(payload):
    return [payload['main_post'], *payload['comments']]


def validate_input(payload):
    require(set(payload) == {'schema_version', 'main_post', 'comments', 'reference_date', 'time_zone'},
            'Inputs must contain request fields only; labels/unknown fields forbidden')
    require(payload['schema_version'] == 'discussion-1.0', 'Unsupported input version')
    date.fromisoformat(payload['reference_date'])
    require(isinstance(payload['time_zone'], str) and bool(payload['time_zone']), 'Missing zone')
    require(isinstance(payload['comments'], list) and len(payload['comments']) <= 4, 'Comment bound')
    seen = set()
    for index, source in enumerate(sources(payload)):
        require(set(source) == {'id', 'author', 'text', 'reply_to'}, 'Unknown source fields')
        require(isinstance(source['id'], str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', source['id'])
                and source['id'] not in seen | {'external', 'unknown'}, 'Invalid/duplicate source ID')
        require(isinstance(source['text'], str) and 1 <= len(source['text']) <= 8000
                and source['text'] == source['text'].strip(), 'Invalid source text')
        require(isinstance(source['author'], str) and 1 <= len(source['author'].strip()) <= 100, 'Invalid author')
        require(source['reply_to'] is None or (index > 0 and source['reply_to'] in seen), 'Invalid reply')
        seen.add(source['id'])
    require(sum(len(s['text']) for s in sources(payload)) <= 16000, 'Total text bound')


def check_reviews(reviews, ids, manifest):
    rows = reviews['cases']
    require(len(rows) == len(ids) and {r['id'] for r in rows} == set(ids), 'Review IDs mismatch')
    accepted = []
    for row in rows:
        require(row['status'] in {'pending', 'accepted', 'disputed'}, 'Invalid review status')
        if row['status'] != 'accepted':
            continue
        people = []
        for key in ('reviewer_a', 'reviewer_b', 'adjudication'):
            record = row.get(key)
            require(isinstance(record, dict), 'Accepted label needs two reviews and adjudication')
            require(record.get('decision') == 'accept', 'Unresolved review disagreement')
            person = record.get('reviewer_id', '').strip()
            require(person and person.casefold() not in {'codex', 'assistant', 'unknown', 'pending'},
                    'Named human reviewer required')
            require(record.get('inputs_sha256') == manifest['files']['inputs.json'] and
                    record.get('annotations_sha256') == manifest['files']['annotations.json'],
                    'Review does not bind current frozen labels/inputs')
            datetime.fromisoformat(record['reviewed_at'].replace('Z', '+00:00'))
            require(bool(record.get('notes', '').strip()), 'Review notes required')
            people.append(person.casefold())
        require(people[0] != people[1], 'Reviewers must differ')
        accepted.append(row['id'])
    return accepted


def validate_bundle(directory=DEFAULT, contract_check=False):
    directory = Path(directory)
    manifest = read(directory / 'manifest.json')
    require(manifest['schema_version'] == 1 and manifest['dataset_version'] == 'discussion-acceptance-v1',
            'Unsupported manifest')
    require(set(manifest['files']) == {'inputs.json', 'annotations.json', 'PROTOCOL.md', 'LABEL_GUIDE.md'},
            'Frozen file list changed')
    for name, expected in manifest['files'].items():
        require(digest(directory / name) == expected, f'Frozen hash changed: {name}; create a new version')
    inputs, labels, reviews = (read(directory / name) for name in ('inputs.json', 'annotations.json', 'reviews.json'))
    require(all(d['dataset_version'] == manifest['dataset_version'] for d in (inputs, labels, reviews)),
            'Dataset versions differ')
    ids = [c['id'] for c in inputs['cases']]
    require(len(ids) == len(set(ids)) == manifest['case_count'] == 40, 'Expected 40 unique cases')
    require([r['id'] for r in labels['cases']] == ids, 'Annotation order/IDs differ')
    families = Counter()
    for case, annotation in zip(inputs['cases'], labels['cases']):
        require(set(case) == {'id', 'input'}, 'Labels must not be stored in input cases')
        validate_input(case['input'])
        if contract_check:
            from antagonist_contracts.discussion import DiscussionRequest
            DiscussionRequest.model_validate(case['input'])
        source_map = {s['id']: s for s in sources(case['input'])}
        expectations = annotation['source_expectations']
        require(len(expectations) == len(source_map) and {e['source_id'] for e in expectations} == set(source_map),
                'Exactly one annotation per source required')
        require(set(annotation['target_kind']) <= KINDS and bool(annotation['target_kind']), 'Target labels')
        for expectation in expectations:
            require(bool(expectation['stance']) and set(expectation['stance']) <= STANCE, 'Stance labels')
            require(bool(expectation['relevance']) and set(expectation['relevance']) <= {'relevant', 'irrelevant', 'unclear'}, 'Relevance labels')
            require(set(expectation['required_content_types']) <= TYPES, 'Content types')
            require(type(expectation['inflammatory_present']) is bool, 'Inflammatory label')
        for mention in annotation['mention_checks']:
            require(mention['source_id'] in source_map, 'Mention owner missing')
            text = source_map[mention['source_id']]['text']
            require(0 <= mention['start'] < mention['end'] <= len(text) and
                    text[mention['start']:mention['end']] == mention['text'], 'Mention span mismatch')
            require(mention['attribution'] in {'self', 'quoted_other', 'unclear'} and
                    mention['endorsement'] in {'asserted', 'rejected', 'reported', 'unclear'}, 'Mention labels')
            require(mention['attributed_source_id'] in set(source_map) | {'external', 'unknown', None}, 'Mention target')
        for fact in annotation['factual_checks']:
            require(fact['source_id'] in source_map, 'Fact owner missing')
            require(fact['oracle_status'] in {'observations_required', 'analytic', 'must_abstain_or_clarify'}, 'Oracle status')
            require('verdict' not in fact, 'No empirical truth label without frozen observations')
        require(bool(annotation['report_requirements']), 'Missing semantic review requirements')
        families[annotation['family']] += 1
    require(len(families) == 10 and set(families.values()) == {4}, 'Expected ten four-case strata')
    accepted = check_reviews(reviews, ids, manifest)
    summary = dict(dataset_version=manifest['dataset_version'], cases=len(ids),
        sources=sum(len(sources(c['input'])) for c in inputs['cases']), families=dict(families),
        reviewed_cases=len(accepted), label_review_complete=len(accepted)==len(ids), acceptance_ready=False,
        model_execution='not_performed_by_this_command', contract_checked=contract_check,
        limitations=['Synthetically authored by the implementation assistant, not independent human labels.',
                     'Review identities are recorded attestations, not authenticated by this tool.',
                     'Passing integrity checks does not establish model quality.'])
    return inputs, labels, summary


def tokens(text):
    return re.findall(r'\w+', unicodedata.normalize('NFKC', text).casefold())


def shingles(words):
    return {tuple(words[i:i+4]) for i in range(len(words)-3)}


def text_values(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if key in {'text', 'query', 'claim', 'sentence', 'submitted_text', 'main_claim'} and isinstance(child, str):
                yield child
            else:
                yield from text_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from text_values(child)


def similarity(left, right):
    """Literal/near-duplicate screen, not a semantic independence test."""
    a, b = tokens(left), tokens(right)
    if min(len(a), len(b)) < 8:
        return None
    if a == b:
        return 'exact'
    sa, sb = shingles(a), shingles(b)
    if len(sa & sb) / max(1, len(sa | sb)) >= 0.65:
        return 'near'
    return None


def corpus_paths(root, excluded_prefix='golden_dataset/discussions/acceptance-v1/'):
    raw = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root)
    for path in sorted(set(raw.decode('utf-8').split('\0'))):
        if path.startswith(excluded_prefix):
            continue
        if path.endswith(('.json', '.jsonl')) and path.startswith(
                ('golden_dataset/', 'ml/data/', 'tests/fixtures/', 'experiments/', 'docs/milestones/')):
            yield path


def audit_overlap(directory=DEFAULT, root=ROOT):
    inputs, _, summary = validate_bundle(directory)
    candidates = [(c['id'], s['id'], s['text']) for c in inputs['cases'] for s in sources(c['input'])]
    inverted = {}
    for index, (_, _, text) in enumerate(candidates):
        words = tokens(text)
        if len(words) >= 8:
            for gram in shingles(words):
                inverted.setdefault(gram, set()).add(index)
    hits, source_hashes, scanned_strings = [], [], 0
    seen_texts = set()
    excluded = Path(directory).resolve().relative_to(Path(root).resolve()).as_posix() + '/'
    for rel in corpus_paths(root, excluded):
        path = Path(root) / rel
        source_hashes.append([rel, digest(path)])
        data = path.read_bytes()
        try:
            raw = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
            documents = [json.loads(line) for line in raw.splitlines() if line.strip()] if path.suffix == '.jsonl' else [json.loads(raw)]
        except (UnicodeError, ValueError) as exc:
            raise ValueError(f'Cannot audit corpus file {rel}: {exc}') from exc
        for document in documents:
            for text in text_values(document):
                words = tokens(text)
                if not 8 <= len(words) <= 300:
                    continue
                normalized = ' '.join(words)
                if normalized in seen_texts:
                    continue
                seen_texts.add(normalized)
                scanned_strings += 1
                possible = set()
                for gram in shingles(words):
                    possible.update(inverted.get(gram, set()))
                for index in sorted(possible):
                    cid, sid, candidate = candidates[index]
                    match = similarity(candidate, text)
                    if match:
                        hits.append(dict(case_id=cid, source_id=sid, corpus_path=rel, match=match,
                                         corpus_text_sha256=object_digest(normalized)))
    within = []
    for i, (cid, sid, text) in enumerate(candidates):
        for other, osid, other_text in candidates[:i]:
            if cid != other and similarity(text, other_text):
                within.append(dict(case_id=cid, source_id=sid, other_case_id=other, other_source_id=osid))
    return dict(tool_version=VERSION, inputs_sha256=digest(Path(directory)/'inputs.json'),
        corpus_git_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
        corpus_files=len(source_hashes), corpus_manifest_sha256=object_digest(source_hashes),
        unique_strings_screened=scanned_strings,
        short_sources_excluded=sum(len(tokens(t)) < 8 for _, _, t in candidates),
        matches=hits, within_set_matches=within, lexical_screen_passed=not hits and not within,
        reviewed_cases=summary['reviewed_cases'],
        limitations=['Screened declared text/query/claim/sentence/submitted_text/main_claim JSON fields only, 8-300 words.',
                     'Four-word shingle Jaccard >=0.65; short reactions and semantic paraphrases need human review.',
                     'Shared economic topics are intentionally covered; strata are not unseen topic families.',
                     'No visibility into hosted-model pretraining or private/untracked training corpora.',
                     'An empty match list does not establish independent authorship or zero contamination.'])


def request_cases(inputs):
    """Whitelist payloads again at the boundary; no annotations or review data."""
    result=[]
    for case in inputs['cases']:
        validate_input(case['input'])
        result.append({'id': case['id'], 'input': case['input']})
    return {'dataset_version': inputs['dataset_version'], 'cases': result}


def score(inputs, labels, predictions, review_summary):
    require(predictions.get('dataset_version') == inputs['dataset_version'], 'Prediction version mismatch')
    require(predictions.get('inputs_object_sha256') == object_digest(inputs), 'Prediction input identity mismatch')
    ids = {c['id'] for c in inputs['cases']}
    rows = predictions['cases']
    require(len({r['id'] for r in rows}) == len(rows) and {r['id'] for r in rows} <= ids,
            'Duplicate or unknown prediction IDs')
    by_id = {r['id']: r for r in rows}
    totals = Counter()
    correct = Counter()
    failures = []
    statuses = Counter()
    for case, annotation in zip(inputs['cases'], labels['cases']):
        cid = case['id']
        prediction = by_id.get(cid)
        if prediction:
            require(prediction.get('input_sha256') == object_digest(case['input']), 'Case input identity mismatch')
        job = prediction.get('job', {}) if prediction else {}
        statuses[job.get('status', 'missing')] += 1
        result = job.get('result') or {}
        records = result.get('sources', [])
        source_ids = [r['source']['id'] for r in records]
        require(len(source_ids) == len(set(source_ids)), 'Duplicate prediction source')
        source_map = {r['source']['id']: r for r in records}
        expected_sources = {s['id']: s for s in sources(case['input'])}
        require(set(source_map) <= set(expected_sources), 'Unknown prediction source')
        for sid, record in source_map.items():
            require(record['source'] == expected_sources[sid], 'Prediction source/input mismatch')
        totals['target_kind'] += 1
        correct['target_kind'] += result.get('target', {}).get('kind') in annotation['target_kind']
        for expected in annotation['source_expectations']:
            sid = expected['source_id']
            classification = source_map.get(sid, {}).get('classification', {})
            available = classification.get('status') in {'complete', 'partial'}
            checks = {
                'source_retention': sid in source_map,
                'stance': available and classification.get('stance') in expected['stance'],
                'relevance': available and classification.get('relevance') in expected['relevance'],
                'inflammatory': available and classification.get('inflammatory_present') is expected['inflammatory_present'],
            }
            for label in expected['required_content_types']:
                totals['required_content_type_recall'] += 1
                correct['required_content_type_recall'] += available and label in classification.get('content_types', [])
            for key, passed in checks.items():
                totals[key] += 1
                correct[key] += passed
                if not passed:
                    failures.append(dict(case_id=cid, source_id=sid, dimension=key))
        for mention in annotation['mention_checks']:
            totals['selected_mention_checks'] += 1
            matches = [m for m in source_map.get(mention['source_id'], {}).get('mentions', [])
                       if all(m.get(k) == v for k, v in mention.items())]
            correct['selected_mention_checks'] += bool(matches)
    metrics = {key: {'correct': correct[key], 'total': value, 'rate': correct[key]/value}
               for key, value in totals.items() if value}
    return dict(tool_version=VERSION, evaluation_status='provisional_label_agreement_only',
        acceptance_passed=False, cases_expected=len(ids), cases_supplied=len(rows),
        job_statuses=dict(statuses), metrics=metrics, failures=failures,
        independent_reviewed_cases=review_summary['reviewed_cases'],
        not_scored=['Full extraction precision/recall', 'Empirical factual correctness and retrieval relevance',
                    'ERE eligibility/results', 'Narrative entailment, completeness and causal faithfulness',
                    'Independent acceptance thresholds and uncertainty intervals'],
        limitations=['All expected cases/sources remain in denominators, including failed/missing jobs.',
                     'Content metric is required-label recall, not exact match or precision.',
                     'Accepted alternative labels are adjudication aids, not proof of a unique gold answer.',
                     'This tool never awards overall acceptance; independent semantic review remains necessary.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['validate', 'audit-overlap', 'export-inputs', 'score'])
    parser.add_argument('--dataset', type=Path, default=DEFAULT)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--predictions', type=Path)
    parser.add_argument('--contract-check', action='store_true')
    args = parser.parse_args()
    try:
        inputs, labels, summary = validate_bundle(args.dataset, args.contract_check)
        if args.command == 'validate':
            result = summary
        elif args.command == 'audit-overlap':
            result = audit_overlap(args.dataset)
        elif args.command == 'export-inputs':
            require(args.output is not None, '--output required for export')
            result = request_cases(inputs)
        else:
            require(args.predictions is not None and args.output is not None, '--predictions and --output required')
            result = score(inputs, labels, read(args.predictions), summary)
        if args.output:
            write_new(args.output, result)
        print(json.dumps(result if args.command == 'validate' or (args.command == 'audit-overlap' and not args.output) else
                         {'command': args.command, 'output': str(args.output),
                          'lexical_screen_passed': result.get('lexical_screen_passed'),
                          'acceptance_passed': result.get('acceptance_passed', False)}, indent=2))
        return 1 if args.command == 'audit-overlap' and not result['lexical_screen_passed'] else 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f'Acceptance tooling stopped: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
