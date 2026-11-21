"""Complete source-preserving records for experimental case synthesis.

Production never imports this module. Numerical findings are copied from exact
bound handoff records; this module neither decides truth nor resolves missing
dates/referents. A content hash versions the record, not semantic correctness.
"""
from copy import deepcopy
import hashlib
import json
import re

from legacy_loader import classifier, handoff
from antagonist_contracts.models import ClaimResult
from antagonist_contracts.argument import Statement, StatementExecution, RelationshipAssessment

SCHEMA_VERSION = 'discussion-record-v1'
CLASSIFICATION_FIELDS = ('status', 'stance', 'relevance', 'content_types', 'uncertainties',
                         'inflammatory_present', 'inflammatory_reason')
SOURCE_FIELDS = {'source_id', 'author', 'text', 'reply_to', 'classification', 'mentions',
                 'relationships', 'engine_only_statements', 'verification_status', 'error'}
TOP_FIELDS = {'schema_version', 'case_id', 'record_id', 'main_target', 'time_context', 'sources', 'limitations'}
LIMITATIONS = [
    'Supplied source/author labels are not authenticated identities.',
    'Every source is retained, including reactions, opinions, rejected and unresolved claims.',
    'Stance and extraction choices are uncertain model interpretations, not truth probabilities.',
    'Only exact-bound self-asserted mentions can receive speaker factual results.',
    'Each source was submitted unchanged; cross-author referents and missing dates are not silently filled.',
    'Reference date anchors explicit relative phrases; it does not establish an omitted observation period.',
    'Original main-post text is the full target; verified subclaims do not replace a broader or normative conclusion.',
    'Repeated assertions and quotations are not independent corroboration.',
    'ERE, when present, is frozen in-sample statistical context, not causation or a policy verdict.',
    'This is a local experimental record; structural validation does not certify extraction or reasoning accuracy.',
]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


def record_digest(record):
    return hashlib.sha256(canonical({k: v for k, v in record.items() if k != 'record_id'})).hexdigest()


def _source_inputs(discussion):
    return [discussion['main_post'], *discussion['comments']]


def _classification(item):
    return {field: deepcopy(item[field]) for field in CLASSIFICATION_FIELDS}


def _unavailable_classification():
    return {'status': 'unavailable', 'stance': 'unclear', 'relevance': 'unclear',
            'content_types': [], 'uncertainties': [{'field': 'classification', 'reason': 'classifier_unavailable'}],
            'inflammatory_present': None, 'inflammatory_reason': None}


def build_record(case_id, discussion, classified, handoffs):
    """Compile all sources, including no-claim sources and whole-classifier failure."""
    classifier.validate_input(discussion)
    if not isinstance(case_id, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', case_id):
        raise ValueError('Invalid case ID')
    if classified is not None:
        classifier.validate_output(discussion, classified)
        expected_plans = handoff.prepare(discussion, classified)
        by_source = {item['id']: item for item in classified['items']}
        if not isinstance(handoffs, list) or len(handoffs) != len(expected_plans):
            raise ValueError('Exactly one handoff required for every classified source')
        for plan, joined in zip(expected_plans, handoffs):
            # All planned fields must be preserved, except mentions gain result fields.
            for key in set(plan) - {'mentions'}:
                if joined.get(key) != plan[key]:
                    raise ValueError('Handoff changed source, classification or request')
            if len(joined.get('mentions', [])) != len(plan['mentions']):
                raise ValueError('Handoff removed or added a classified mention')
            for before, after in zip(plan['mentions'], joined['mentions']):
                if any(after.get(key) != value for key, value in before.items()):
                    raise ValueError('Handoff changed classified mention')
    else:
        if handoffs not in (None, []):
            raise ValueError('Unavailable classifier cannot supply accepted handoffs')
        by_source = {}
    sources = []
    for index, source in enumerate(_source_inputs(discussion)):
        item = by_source.get(source['id'])
        joined = handoffs[index] if item is not None else None
        status = ('classification_unavailable' if joined is None else
                  'error' if joined['error'] else
                  'completed' if joined['analysis_id'] else 'not_attempted')
        sources.append({'source_id': source['id'], 'author': source['author'], 'text': source['text'],
                        'reply_to': None if index == 0 else source.get('reply_to', discussion['main_post']['id']),
                        'classification': _classification(item) if item else _unavailable_classification(),
                        'mentions': deepcopy(joined['mentions']) if joined else [],
                        'relationships': deepcopy(joined['relationships']) if joined else [],
                        'engine_only_statements': deepcopy(joined['engine_only_statements']) if joined else [],
                        'verification_status': status,
                        'error': deepcopy(joined['error']) if joined else 'classifier_unavailable'})
    root = discussion['main_post']
    record = {'schema_version': SCHEMA_VERSION, 'case_id': case_id,
              'main_target': {'source_id': root['id'], 'author': root['author'], 'text': root['text']},
              'time_context': {k: discussion[k] for k in ('reference_date', 'time_zone')},
              'sources': sources, 'limitations': list(LIMITATIONS)}
    record['record_id'] = record_digest(record)
    validate_record(record)
    return record


def validate_record(record, discussion=None, classified=None, handoffs=None):
    """Validate identity, coverage, ownership and fact references, not semantics."""
    if not isinstance(record, dict) or set(record) != TOP_FIELDS or record.get('schema_version') != SCHEMA_VERSION:
        raise ValueError('Malformed discussion record')
    if not isinstance(record['case_id'], str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', record['case_id']):
        raise ValueError('Invalid case ID')
    if record['record_id'] != record_digest(record):
        raise ValueError('Discussion record hash mismatch')
    if record['limitations'] != LIMITATIONS:
        raise ValueError('Record limitations changed')
    sources = record['sources']
    if not isinstance(sources, list) or not sources:
        raise ValueError('Record must retain its original source list')
    if any(not isinstance(source, dict) or set(source) != SOURCE_FIELDS for source in sources):
        raise ValueError('Malformed source record')
    reconstruct = {'main_post': {k: sources[0][{'id':'source_id'}.get(k, k)] for k in ('id','author','text')},
                   'comments': [{'id': s['source_id'], 'author': s['author'], 'text': s['text'], 'reply_to': s['reply_to']}
                                for s in sources[1:]], **record['time_context']}
    classifier.validate_input(reconstruct)
    if sources[0]['reply_to'] is not None or record['main_target'] != {k: sources[0][k] for k in ('source_id','author','text')}:
        raise ValueError('Complete original target must match root source')
    allowed_ids = {s['source_id'] for s in sources}
    for source in sources:
        classification = source['classification']
        if not isinstance(classification, dict) or set(classification) != set(CLASSIFICATION_FIELDS):
            raise ValueError('Malformed source classification')
        if classification['status'] not in ('complete','partial','unavailable') or classification['stance'] not in classifier.STANCES or classification['relevance'] not in classifier.RELEVANCE:
            raise ValueError('Invalid classification status or labels')
        if not isinstance(classification['content_types'], list) or len(set(classification['content_types'])) != len(classification['content_types']) or not set(classification['content_types']) <= set(classifier.CONTENT_TYPES):
            raise ValueError('Invalid content labels')
        if not isinstance(classification['uncertainties'], list):
            raise ValueError('Missing uncertainty record')
        if source['verification_status'] not in ('classification_unavailable','completed','error','not_attempted'):
            raise ValueError('Invalid verification status')
        if source['verification_status'] == 'classification_unavailable':
            if classification != _unavailable_classification() or source['mentions'] or source['relationships'] or source['engine_only_statements'] or source['error'] != 'classifier_unavailable':
                raise ValueError('Classification failure must remain an explicit empty unavailable interpretation')
        elif classification['status'] == 'unavailable':
            raise ValueError('Unavailable classification cannot have engine interpretation')
        if source['verification_status'] == 'error' and not source['error']:
            raise ValueError('Engine error requires explicit error')
        if source['verification_status'] in ('completed','not_attempted') and source['error'] is not None:
            raise ValueError('Completed/unattempted source cannot have unlabelled engine error')
        mentions = source['mentions']
        if not isinstance(mentions, list):
            raise ValueError('Malformed mention list')
        mention_ids, engine_ids = set(), set()
        previous_end = 0
        for mention in mentions:
            if not isinstance(mention, dict) or mention.get('source_id') != source['source_id'] or not re.fullmatch(re.escape(source['source_id']) + r':C[1-6]', mention.get('id','')) or mention['id'] in mention_ids:
                raise ValueError('Invalid or duplicate source-owned mention')
            mention_ids.add(mention['id'])
            start, end = mention.get('start'), mention.get('end')
            if type(start) is not int or type(end) is not int or start < previous_end or end <= start or end > len(source['text']) or source['text'][start:end] != mention.get('text'):
                raise ValueError('Mention is not an exact ordered source span')
            previous_end = end
            if mention.get('attribution') not in classifier.ATTRIBUTIONS or mention.get('endorsement') not in classifier.ENDORSEMENTS or mention.get('stance') not in classifier.STANCES:
                raise ValueError('Invalid mention interpretation')
            if mention.get('attributed_source_id') not in allowed_ids | {'external','unknown'}:
                raise ValueError('Attribution points outside supplied discussion')
            evidence, execution, reference = mention.get('evidence'), mention.get('execution'), mention.get('evidence_ref')
            if mention.get('binding_status') != 'bound':
                if any(v is not None for v in (evidence, execution, reference, mention.get('factual_verdict'), mention.get('engine_statement_id'))):
                    raise ValueError('Unbound or held mention cannot receive speaker facts')
                continue
            if source['verification_status'] != 'completed' or mention.get('routing_status') != 'candidate_for_engine' or mention['attribution'] != 'self' or mention['attributed_source_id'] != source['source_id'] or mention['endorsement'] != 'asserted':
                raise ValueError('Accepted facts need an eligible completed self-owned assertion')
            StatementExecution.model_validate(execution)
            eid = mention.get('engine_statement_id')
            if eid in engine_ids or execution['statement_id'] != eid:
                raise ValueError('Duplicate or wrong engine statement reference')
            engine_ids.add(eid)
            if not isinstance(reference, dict) or set(reference) != {'source_id','analysis_id','statement_id','result_id'} or reference['source_id'] != source['source_id'] or reference['statement_id'] != eid or not reference['analysis_id'] or reference['result_id'] != execution['result_id']:
                raise ValueError('Evidence reference changed ownership')
            if evidence is None:
                if mention.get('factual_verdict') is not None or execution['result_id'] is not None or execution['status'] == 'verified':
                    raise ValueError('No-result execution cannot have factual verdict')
            else:
                ClaimResult.model_validate(evidence)
                if execution['status'] != 'verified' or evidence['claim']['claim_id'] != eid or execution['result_id'] != eid or evidence['claim']['claim_text'] != execution['resolved_text'] or evidence['verdict'] != mention['factual_verdict']:
                    raise ValueError('Factual result disagrees with execution or displayed verdict')
        for statement in source['engine_only_statements']:
            Statement.model_validate(statement)
            if source['verification_status'] != 'completed' or statement['id'] in engine_ids or source['text'][statement['start']:statement['end']] != statement['text']:
                raise ValueError('Invalid engine-only statement')
        for relationship in source['relationships']:
            if relationship.get('source_id') != source['source_id'] or not set(relationship.get('mention_ids',[])) <= mention_ids:
                raise ValueError('Relationship crosses source ownership')
            assessment = relationship.get('assessment')
            if relationship['binding_status'] != 'bound':
                if assessment is not None or relationship['factual_gate'] is not None or relationship['ere_status'] != 'withheld':
                    raise ValueError('Unbound relationship cannot retain accepted ERE assessment')
                continue
            RelationshipAssessment.model_validate(assessment)
            required = [m for m in mentions if m['id'] in relationship['mention_ids']]
            if any(m['binding_status'] != 'bound' for m in required) or {m['engine_statement_id'] for m in required} != set(assessment['required_statement_ids']):
                raise ValueError('Relationship prerequisites do not match bound mentions')
            if assessment['gate'] != relationship['factual_gate'] or assessment['ere_status'] != relationship['ere_status'] or assessment['link_id'] != relationship['engine_link_id']:
                raise ValueError('Relationship status differs from accepted assessment')
            if assessment['gate'] == 'passed' and any(m['factual_verdict'] != 'SUPPORTED' for m in required):
                raise ValueError('Passed relationship requires supported factual prerequisites')
    if discussion is not None:
        classifier.validate_input(discussion)
        original_sources = _source_inputs(discussion)
        expected_sources = _source_inputs(reconstruct)
        # Normalize only missing reply_to default; never text, authors or clocks.
        for index, (original, current) in enumerate(zip(original_sources, expected_sources)):
            if any(original[k] != current[k] for k in ('id','author','text')):
                raise ValueError('Record differs from supplied source')
            if index and original.get('reply_to', discussion['main_post']['id']) != current['reply_to']:
                raise ValueError('Record changed reply target')
        if len(original_sources) != len(expected_sources) or record['time_context'] != {k: discussion[k] for k in ('reference_date','time_zone')}:
            raise ValueError('Record dropped source or changed time context')
        if classified is not None:
            expected = build_record(record['case_id'], discussion, classified, handoffs)
            if record != expected:
                raise ValueError('Record differs from accepted classification/handoff inputs')
    return record
