"""Post-inference authored development scoring and independent numeric audit."""
import json
import hashlib
from decimal import Decimal
from bootstrap import HERE, ROOT
from handoff import span_key
from tests.argument_arithmetic import audit, UnsupportedAudit


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def evaluate(output):
    manifest = read(output / 'source-manifest.json')
    def frozen(path):
        entry = manifest[path.relative_to(ROOT).as_posix()]
        snapshot = output / entry['snapshot']
        if hashlib.sha256(snapshot.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError('Frozen evaluation source changed')
        return read(snapshot)
    cases = {case['id']: case for case in frozen(HERE / 'cases.json')['cases']}
    catalog = {row['id']: row for row in frozen(ROOT / 'configs/fred_catalog.json')['series']}
    report = {'evidence_class': 'Local real-provider development experiment, not independent acceptance accuracy',
              'cases': [], 'arithmetic': [], 'comparisons': [], 'api_errors': []}
    totals = {'expected_mentions': 0, 'recovered_exact_mentions': 0, 'extra_mentions': 0,
              'expected_numeric_mentions': 0, 'bound_expected_numeric_verdict_matches': 0,
              'expected_sources': 0, 'comment_stance_matches': 0, 'held_quote_has_no_speaker_verdict': 0}
    for entry in read(output / 'run.json')['cases']:
        case = cases[entry['case_id']]
        directory = output / entry['directory']
        expected_items = case['expected']['items']
        totals['expected_sources'] += len(expected_items)
        totals['expected_mentions'] += sum(len(i['claims']) for i in expected_items.values())
        totals['expected_numeric_mentions'] += sum(c['factual_verdict'] in ('SUPPORTED', 'REFUTED')
                                                    for i in expected_items.values() for c in i['claims'])
        if entry['status'] != 'completed':
            report['cases'].append({**entry, 'all_expected_retained_in_denominator': True})
            continue
        outputs = {s['source_id']: s for s in read(directory / 'handoff.json')}
        details = []
        for sid, expected in expected_items.items():
            actual = outputs[sid]
            totals['comment_stance_matches'] += actual['comment_stance'] == expected['stance']
            by_span = {span_key(m): m for m in actual['mentions']}
            expected_spans = {span_key(c) for c in expected['claims']}
            totals['extra_mentions'] += sum(s not in expected_spans for s in by_span)
            for claim in expected['claims']:
                mention = by_span.get(span_key(claim))
                totals['recovered_exact_mentions'] += mention is not None
                match = bool(mention and mention['factual_verdict'] == claim['factual_verdict'])
                if claim['factual_verdict'] in ('SUPPORTED', 'REFUTED'):
                    totals['bound_expected_numeric_verdict_matches'] += match
                if claim['attribution'] == 'quoted_other' and mention:
                    totals['held_quote_has_no_speaker_verdict'] += mention['factual_verdict'] is None
                details.append({'source_id': sid, 'text': claim['text'], 'found_exact': mention is not None,
                                'expected_verdict': claim['factual_verdict'],
                                'actual_verdict': mention['factual_verdict'] if mention else None,
                                'binding_status': mention['binding_status'] if mention else 'not_extracted'})
        report['cases'].append({'case_id': case['id'], 'mentions': details,
                                'relationships': [{'source_id': s['source_id'], 'expected_goal': expected_items[s['source_id']]['ere_goal'],
                                                   'actual': s['relationships']} for s in outputs.values()]})
        report['comparisons'].extend({'case_id': case['id'], **c} for c in read(directory / 'comparison.json'))
        for path in directory.glob('s*/*-receipt.json'):
            receipt = read(path)
            if receipt['status'] != 'ok':
                report['api_errors'].append({'case_id': case['id'], 'source_id': receipt['source_id'],
                                             'arm': receipt['arm'], 'error_type': receipt.get('error_type')})
                continue
            for result in receipt['response']['claim_results']:
                row = {'case_id': case['id'], 'source_id': receipt['source_id'], 'arm': receipt['arm'],
                       'statement_id': result['claim']['claim_id'], 'api_verdict': result['verdict']}
                if result['verdict'] not in ('SUPPORTED', 'REFUTED'):
                    row.update(status='unscored_non_decisive')
                else:
                    try:
                        checked = audit(result['claim'], result['observations'], catalog)
                        row.update(status='audited', independent=checked,
                                   verdict_matches=checked['verdict'] == result['verdict'],
                                   displayed_calculation_matches=checked.get('displayed_result') is not None and
                                   result.get('calculation') is not None and
                                   Decimal(str(checked['displayed_result'])) == Decimal(result['calculation']['result']))
                    except (UnsupportedAudit, KeyError, ValueError) as exc:
                        row.update(status='unscored', error_type=type(exc).__name__)
                report['arithmetic'].append(row)
    report['totals'] = totals
    report['comparison_totals'] = {'scored_source_pairs': sum(c['facts_equal'] is not None for c in report['comparisons']),
         'equal_source_pairs': sum(c['facts_equal'] is True for c in report['comparisons']),
         'decisive_source_pairs': sum(c.get('comparison_kind') == 'decisive_facts' for c in report['comparisons']),
         'equal_decisive_source_pairs': sum(c.get('comparison_kind') == 'decisive_facts' and c['facts_equal'] for c in report['comparisons']),
         'unscored_pairs': sum(c['facts_equal'] is None for c in report['comparisons'])}
    return report
