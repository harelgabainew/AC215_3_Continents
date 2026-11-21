"""Experiment-only source binding. No provider calls and no truth inference here."""
from copy import deepcopy
import hashlib
import importlib.util
from bootstrap import HERE
from antagonist_contracts.models import AnalysisResponse, AnalyzeRequest

V3 = HERE.with_name('ms4-discussion-classification-v3-2026-11-19')
spec = importlib.util.spec_from_file_location('handoff_discussion_v3b', V3 / 'adapter_v3b.py')
classifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(classifier)


def source_hash(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def request_payload(discussion, item):
    body = {'text': item['text'], 'input_type': 'single_claim',
            'reference_date': discussion['reference_date'], 'time_zone': discussion['time_zone']}
    if AnalyzeRequest.model_validate(body).text != item['text']:
        raise ValueError('Padded source would change span offsets')
    return body


def policy(item, claim):
    """Allow an engine attempt, not certification. Stance never decides truth."""
    if claim['attribution'] != 'self' or claim['attributed_source_id'] != item['id']:
        return 'held_attribution'
    if claim['endorsement'] != 'asserted':
        return 'held_endorsement'
    number = item['claims'].index(claim) + 1
    attrs = item['decisions'].get('attributes', {})
    for key in (f'owner_{number}', f'endorsement_{number}'):
        if attrs.get(key, {}).get('probability', 0) < classifier.THRESHOLD:
            return 'held_low_ownership_confidence'
    return 'candidate_for_engine'


def prepare(discussion, classified):
    classifier.validate_output(discussion, classified)
    planned = []
    for item in classified['items']:
        body = request_payload(discussion, item)
        mentions = [{**deepcopy(claim), 'routing_status': policy(item, claim)} for claim in item['claims']]
        planned.append({'source_id': item['id'], 'author': item['author'], 'reply_to': item['reply_to'],
                        'text': item['text'], 'source_sha256': source_hash(item['text']),
                        'comment_stance': item['stance'], 'relevance': item['relevance'],
                        'content_types': item['content_types'], 'classifier_status': item['status'],
                        'uncertainties': deepcopy(item['uncertainties']), 'mentions': mentions,
                        'route': any(m['routing_status'] == 'candidate_for_engine' for m in mentions),
                        'request': body})
    return planned


def validate_response(plan, response):
    if response.get('schema_version') != '0.10.0':
        raise ValueError('This experiment requires the current 0.10.0 response contract')
    response = AnalysisResponse.model_validate(response).model_dump(mode='json')
    if response['submitted_text'] != plan['text'] or response['execution_mode'] != 'live':
        raise ValueError('Response source or execution mode mismatch')
    if response.get('argument') is None:
        raise ValueError('No argument graph in response')
    time = response.get('time_context') or {}
    if any(time.get(k) != plan['request'][k] for k in ('reference_date', 'time_zone')):
        raise ValueError('Response time context mismatch')
    return response


def span_key(s):
    return s['start'], s['end'], s['text']


def bind(plan, response=None, error=None):
    """Exact joins only; API-local IDs stay under their source and analysis ID."""
    output = deepcopy(plan)
    output.update(analysis_id=None, relationships=[], engine_only_statements=[], error=error)
    graph, executions, results = {}, {}, {}
    if response is not None:
        response = validate_response(plan, response)
        output['analysis_id'] = response['analysis_id']
        graph = {span_key(s): s for s in response['argument']['statements']}
        executions = {e['statement_id']: e for e in response['executions']}
        results = {r['claim']['claim_id']: r for r in response['claim_results']}
    bound = {}
    for mention in output['mentions']:
        mention.update(binding_status='not_submitted', factual_verdict=None, execution=None, evidence=None,
                       engine_statement_id=None, evidence_ref=None)
        if mention['routing_status'] != 'candidate_for_engine':
            mention['binding_status'] = mention['routing_status']
        elif response is None:
            mention['binding_status'] = 'engine_error' if error else 'not_submitted'
        elif span_key(mention) not in graph:
            mention['binding_status'] = 'unresolved_exact_span_mismatch'
        else:
            statement = graph[span_key(mention)]
            execution = executions[statement['id']]
            result = results.get(execution['result_id'])
            # The engine still owns numeric eligibility, context, and any abstention.
            mention.update(binding_status='bound', engine_statement_id=statement['id'],
                           execution=deepcopy(execution), evidence=deepcopy(result),
                           factual_verdict=result['verdict'] if result else None,
                           evidence_ref={'source_id': plan['source_id'], 'analysis_id': response['analysis_id'],
                                         'statement_id': statement['id'], 'result_id': execution['result_id']})
            bound[statement['id']] = mention['id']
    if response is not None:
        output['engine_only_statements'] = [deepcopy(s) for s in graph.values() if s['id'] not in bound]
        for relationship in response['relationships']:
            linked = all(s in bound for s in relationship['required_statement_ids'])
            record = {'source_id': plan['source_id'], 'analysis_id': response['analysis_id'],
                      'engine_link_id': relationship['link_id'],
                      'binding_status': 'bound' if linked else 'held_unbound_required_statement',
                      'mention_ids': [bound[s] for s in relationship['required_statement_ids'] if s in bound],
                      'factual_gate': relationship['gate'] if linked else None,
                      'ere_status': relationship['ere_status'] if linked else 'withheld',
                      'assessment': deepcopy(relationship) if linked else None}
            output['relationships'].append(record)
    return output


def factual_signature(response):
    """Compare semantics and numerical evidence, excluding transport identities."""
    statements = {s['id']: s for s in response['argument']['statements']}
    results = {r['claim']['claim_id']: r for r in response['claim_results']}
    facts = []
    for execution in response['executions']:
        statement = statements[execution['statement_id']]
        result = results.get(execution['result_id'])
        facts.append({'span': span_key(statement), 'assertion_mode': statement['assertion_mode'],
                      'statement_type': statement['statement_type'], 'negated': statement['negated'],
                      'execution_status': execution['status'], 'resolved_text': execution['resolved_text'],
                      'check': result['claim']['verification_check'] if result else None,
                      'eligibility': result['eligibility'] if result else None,
                      'verdict': result['verdict'] if result else None,
                      'observations': sorted((o['series_id'], o['date'], o['value'], o['units'],
                                              o.get('vintage_date'), o.get('realtime_start'), o.get('realtime_end'))
                                             for o in result['observations']) if result else [],
                      'calculation': {k: result['calculation'][k] for k in ('result', 'unit')}
                      if result and result.get('calculation') else None})
    return sorted(facts, key=lambda row: row['span'])


def relationship_signature(response):
    statements = {s['id']: s for s in response['argument']['statements']}
    links = {link['id']: link for link in response['argument']['links']}
    rows = []
    for result in response['relationships']:
        link = links[result['link_id']]
        request = result.get('ere_request') or {}
        report = ((result.get('ere_response') or {}).get('result') or {})
        rows.append({'premises': sorted(span_key(statements[s]) for s in link['premise_ids']),
                     'conclusion': span_key(statements[link['conclusion_id']]),
                     'relation': link['relation'], 'combination': link['premise_combination'],
                     'polarity': link['polarity'], 'inference_kind': link['inference_kind'],
                     'connective': link['connective'], 'gate': result['gate'],
                     'ere_status': result['ere_status'], 'ere_code': result['ere_code'],
                     'ere_mapping': {k: request.get(k) for k in ('profile_id', 'target', 'predictor', 'claim_window')},
                     'report_identity': {k: report.get(k) for k in ('run_id', 'snapshot_id', 'report_sha256')}})
    return sorted(rows, key=lambda row: (row['conclusion'], row['premises']))


def compare(plan, routed, standalone):
    routed = validate_response(plan, routed)
    standalone = validate_response(plan, standalone)
    if routed['analysis_id'] == standalone['analysis_id']:
        raise ValueError('Comparison requires two distinct API analyses')
    before, after = factual_signature(routed), factual_signature(standalone)
    numeric = sum(row['check'] is not None for row in before)
    decisive = sum(row['verdict'] in ('SUPPORTED', 'REFUTED') for row in before)
    before_links, after_links = relationship_signature(routed), relationship_signature(standalone)
    return {'source_id': plan['source_id'], 'distinct_analysis_ids': True,
            'handoff_analysis_id': routed['analysis_id'], 'standalone_analysis_id': standalone['analysis_id'],
            'facts_equal': before == after, 'handoff_facts': before, 'standalone_facts': after,
            'numerical_result_count': numeric, 'decisive_result_count': decisive,
            'comparison_kind': 'decisive_facts' if decisive else 'abstention_or_no_result',
            'extraction_equal': routed['argument']['statements'] == standalone['argument']['statements'],
            'relationship_states_equal': before_links == after_links,
            'handoff_relationships': before_links, 'standalone_relationships': after_links}


def render_report(discussion_id, outputs):
    def cell(value):
        return str(value if value is not None else 'none').replace('|', '\\|').replace('\n', ' ')
    rows = [f'# Discussion verification: {discussion_id}', '',
            'Experimental local composition of single-person API requests. Stance is about the post; factual truth is about the individual claim.', '',
            '| Source / author | Comment stance | Mention / content stance | Factual verdict | Status |',
            '|---|---|---|---|---|']
    for source in outputs:
        for mention in source['mentions'] or [None]:
            content = f"{mention['id']}: {mention['text']} ({mention['stance']})" if mention else 'No extracted proposition'
            state = mention['binding_status'] if mention else 'No assertion routed'
            if mention and mention['execution']:
                state += ': ' + mention['execution']['status'] + ' — ' + mention['execution']['reason']
            if source['classifier_status'] == 'partial':
                state += '; classifier partial — review flags retained'
            rows.append('| ' + ' | '.join(map(cell, [source['source_id'] + ' / ' + source['author'],
                        source['comment_stance'], content, mention['factual_verdict'] if mention else None, state])) + ' |')
    rows += ['', '## Separate relationship context', '', '| Source | Link | Binding | Factual gate | ERE |', '|---|---|---|---|---|']
    for source in outputs:
        for rel in source['relationships']:
            rows.append('| ' + ' | '.join(map(cell, [source['source_id'], rel['engine_link_id'], rel['binding_status'],
                                                   rel['factual_gate'], rel['ere_status']])) + ' |')
    rows += ['', 'ERE is frozen in-sample predictor-selection context. It does not prove causation or change any factual verdict.',
             'Author labels are supplied metadata. Exact span mismatches, reported quotes and uncertain ownership receive no speaker verdict.',
             'Full source responses may include additional statements; see engine_only_statements in the JSON. Repeated claims are not independent corroboration.', '']
    return '\n'.join(rows)
