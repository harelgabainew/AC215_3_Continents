"""Strict experiment-only report contract and source/evidence reference checks.

Version 3 uses an exact-key contribution object and a single citation registry.
Generated prose cannot supply or change stance, authorship or factual-status
ledgers; presentation derives those directly from the immutable source record.
Citation ownership comes from explicit record mappings, never ID string parsing.
Raw generated outputs are never sorted or rewritten here. Earlier versions
remain dated evidence and are not retroactively accepted by this validator.

These checks establish structure, coverage and selected literal fidelity. They do
not establish whether free-form reasoning follows from evidence or fairly
represents a contribution. Semantic review remains a separate requirement.
"""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import re

VERSION = 'discussion-report-v3'
ROLES = ('supporting', 'opposing', 'arbiter')
STANCES = ('supports', 'refutes', 'mixed', 'neutral', 'unclear')
FACTUAL_STATUSES = ('supported', 'refuted', 'insufficient_evidence', 'unresolved', 'not_checked')
KINDS = ('descriptive', 'mixed', 'normative', 'unclear')
MAX_TEXT = 2400
MAX_SOURCES = 5
MAX_MENTIONS_PER_SOURCE = 6
MAX_POINTS = 12
# A digit embedded in a citation/series/claim ID is not a numerical assertion.
NUMBER = re.compile(r'(?<![\w])[-+]?\d+(?:,\d{3})*(?:\.\d+)?(?:[eE][-+]?\d+)?(?![\w])')
URL = re.compile(r'(?i)(?:\b[a-z][a-z0-9+.-]*://|\bwww\.|\bmailto:|\[[^\]]*\]\([^)]*\)|\b(?:[a-z0-9-]+\.)+[a-z]{2,63}\b)')


def _object(properties):
    return {'type': 'object', 'additionalProperties': False,
            'properties': properties, 'required': list(properties)}


def _string(maximum=MAX_TEXT):
    return {'type': 'string', 'minLength': 1, 'maxLength': maximum}


def _array(items, minimum=0, maximum=MAX_POINTS):
    return {'type': 'array', 'items': items, 'minItems': minimum, 'maxItems': maximum}


def response_schema(role, record):
    """Return the full, record-specific schema; the app also checks citation scope."""
    if role not in ROLES:
        raise ValueError('Unknown report role')
    registry = build_citation_registry(record)

    def narrative(ids):
        citations = _array({'type': 'string', 'enum': list(ids)}, 1, len(ids))
        citations['uniqueItems'] = True
        return _object({'text': _string(), 'citation_ids': citations})

    global_narrative = narrative(registry)
    contributions = {}
    for source in record['sources']:
        sid = source['source_id']
        own_ids = [key for key, entry in registry.items() if entry['source_id'] == sid]
        contributions[sid] = _object({'summary': narrative(own_ids), 'assessment': narrative(own_ids)})
    return _object({
        'schema_version': {'type': 'string', 'enum': [VERSION]},
        'record_id': {'type': 'string', 'enum': [record['record_id']]},
        'role': {'type': 'string', 'enum': [role]},
        'main_target': {**_string(8000), 'enum': [record['main_target']['text']]},
        'overview': global_narrative,
        'contributions': _object(contributions),
        'case_points': _array(deepcopy(global_narrative), 0, MAX_POINTS),
        'limitations': _array(deepcopy(global_narrative), 1, MAX_POINTS),
        'assessment': _object({'kind': {'type': 'string', 'enum': list(KINDS)},
                               'conclusion': deepcopy(global_narrative)})})


def _shape(value, schema, path='output'):
    """Minimal strict validator for exactly the JSON Schema subset emitted above."""
    kind = schema['type']
    if kind == 'object':
        if type(value) is not dict or set(value) != set(schema['properties']):
            raise ValueError(path + ': object fields differ from contract')
        for name, child in schema['properties'].items():
            _shape(value[name], child, path + '.' + name)
    elif kind == 'array':
        if type(value) is not list or not schema['minItems'] <= len(value) <= schema['maxItems']:
            raise ValueError(path + ': invalid list or size')
        for index, item in enumerate(value):
            _shape(item, schema['items'], path + f'[{index}]')
    elif kind == 'string':
        if type(value) is not str or not value.strip():
            raise ValueError(path + ': nonempty string required')
        if len(value) < schema.get('minLength', 0) or len(value) > schema.get('maxLength', MAX_TEXT):
            raise ValueError(path + ': text exceeds bound')
        if 'enum' in schema and value not in schema['enum']:
            raise ValueError(path + ': unsupported enum value')
    else:
        raise ValueError('Unsupported internal schema type')


def normalized_status(mention):
    """Derive status only from attached, exact-bound evidence and execution."""
    evidence = mention.get('evidence')
    verdict = mention.get('factual_verdict')
    binding = mention.get('binding_status')
    execution = mention.get('execution') or {}
    if evidence is not None:
        if not isinstance(evidence, dict) or binding != 'bound':
            raise ValueError('Numerical evidence must belong to an exact-bound mention')
        if evidence.get('verdict') != verdict:
            raise ValueError('Mention and evidence verdict differ')
        mapping = {'SUPPORTED': 'supported', 'REFUTED': 'refuted',
                   'INSUFFICIENT_EVIDENCE': 'insufficient_evidence'}
        if verdict in mapping:
            return mapping[verdict]
        if verdict is not None:
            raise ValueError('Unknown factual verdict')
    elif verdict is not None:
        raise ValueError('Factual verdict has no attached numerical evidence')
    if binding in ('engine_error', 'unresolved_exact_span_mismatch') or str(binding).startswith('held_'):
        return 'unresolved'
    if execution.get('status') in ('needs_clarification', 'provider_error', 'error', 'unresolved', 'dependency_error'):
        return 'unresolved'
    if execution.get('status') == 'verified':
        # Contract-valid results can abstain, but must not become a successful fact.
        return 'unresolved'
    return 'not_checked'


def expected_factual_statuses(source):
    return [{'mention_id': m['id'], 'status': normalized_status(m)} for m in source['mentions']]


def _record_index(record):
    if type(record) is not dict or record.get('schema_version') != 'discussion-record-v1':
        raise ValueError('Unknown discussion record schema')
    originals = record.get('sources')
    if type(originals) is not list or not 1 <= len(originals) <= MAX_SOURCES:
        raise ValueError('Invalid source count')
    _shape(record.get('record_id'), _string(80), 'record.record_id')
    sources, mentions = {}, {}
    for source in originals:
        sid = source.get('source_id')
        _shape(sid, _string(80), 'source.source_id')
        _shape(source.get('text'), _string(8000), 'source.text')
        if sid in sources:
            raise ValueError('Invalid or duplicate source identity')
        sources[sid] = source
        stance = (source.get('classification') or {}).get('stance') or 'unclear'
        if stance not in STANCES:
            raise ValueError('Unknown source stance')
        items = source.get('mentions')
        if type(items) is not list or len(items) > MAX_MENTIONS_PER_SOURCE:
            raise ValueError('Invalid mention list or limit exceeded')
        for mention in items:
            mid = mention.get('id')
            _shape(mid, _string(100), 'mention.id')
            _shape(mention.get('text'), _string(8000), 'mention.text')
            if mid in mentions or mention.get('source_id') != sid:
                raise ValueError('Duplicate or incorrectly owned mention')
            mentions[mid] = mention
            normalized_status(mention)
    root = record.get('main_target') or {}
    if root.get('source_id') not in sources or sources[root['source_id']]['text'] != root.get('text'):
        raise ValueError('Original target does not belong to its source')
    return sources, mentions


def build_citation_registry(record):
    """Build fresh exact-key citations with explicit source ownership and evidence.

    Mention IDs are opaque: even an ID that resembles another source's ID keeps
    the owner stated in the record. A source citation alone never unlocks the
    numerical evidence attached to one of its mentions.
    """
    sources, _ = _record_index(record)
    registry = {}
    for sid, source in sources.items():
        registry['source:' + sid] = {'kind': 'source', 'source_id': sid, 'text': source['text']}
        for mention in source['mentions']:
            mid = mention['id']
            registry['mention:' + mid] = {
                'kind': 'mention', 'source_id': sid, 'mention_id': mid,
                'text': mention['text'], 'factual_status': normalized_status(mention),
                'evidence': deepcopy(mention.get('evidence'))}
    return registry


def _numbers(text):
    numbers = set()
    for match in NUMBER.finditer(text):
        try:
            number = Decimal(match.group(0).replace(',', ''))
        except InvalidOperation:
            raise ValueError('Invalid numeric token') from None
        if not number.is_finite():
            raise ValueError('Nonfinite numeric token')
        numbers.add(number)
    return numbers


def _literal_values(value):
    """Traverse evidence values only; keys and internal IDs provide no numbers."""
    if value is None or type(value) is bool:
        return []
    if type(value) is str:
        return [value]
    if type(value) in (int, float):
        return [str(value)]
    if isinstance(value, list):
        return [text for item in value for text in _literal_values(item)]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _literal_values(item)]
    return []


def _evidence_literals(mention):
    evidence = mention.get('evidence')
    if evidence is None:
        return []
    normalized_status(mention)
    texts = []
    # Do not admit request IDs, relevance scores, token counts, or ordinal IDs as
    # provenance for a numerical statement. Units/dates/observations/calculation
    # provide relevant numeric literals; source text covers a speaker's claim.
    for observation in evidence.get('observations', []):
        texts.extend(_literal_values({k: observation.get(k) for k in ('date', 'value', 'units')}))
    calculation = evidence.get('calculation') or {}
    texts.extend(_literal_values({k: calculation.get(k) for k in ('result', 'unit')}))
    return texts


def validate_output(record, output, role):
    """Validate generated output without modifying it or its authoritative record."""
    schema = response_schema(role, record)
    _shape(output, schema)
    originals = record['sources']
    sources, mentions = _record_index(record)
    registry = build_citation_registry(record)
    count = 0

    def narrative(value, owner=None):
        nonlocal count
        count += 1
        refs = value['citation_ids']
        if len(refs) != len(set(refs)):
            raise ValueError('Duplicate narrative reference')
        if not set(refs) <= registry.keys():
            raise ValueError('Narrative cites an unknown registry ID')
        if owner is not None and any(registry[key]['source_id'] != owner for key in refs):
            raise ValueError('Contribution narrative must cite only its owning source')
        if URL.search(value['text']):
            raise ValueError('Generated prose must cite record IDs, not URLs or links')
        allowed = set()
        for key in refs:
            entry = registry[key]
            allowed.update(_numbers(sources[entry['source_id']]['text']))
            if entry['kind'] == 'mention':
                for text in _evidence_literals(mentions[entry['mention_id']]):
                    allowed.update(_numbers(text))
        if not _numbers(value['text']) <= allowed:
            raise ValueError('Narrative contains a numerical literal absent from its cited sources/evidence')

    narrative(output['overview'])
    for sid, contribution in output['contributions'].items():
        narrative(contribution['summary'], sid)
        narrative(contribution['assessment'], sid)
    for value in output['case_points'] + output['limitations']:
        narrative(value)
    narrative(output['assessment']['conclusion'])
    return {
        'valid': True, 'schema_version': VERSION, 'role': role, 'record_id': record['record_id'],
        'source_coverage': {'expected': len(originals), 'represented': len(output['contributions'])},
        'mention_statuses_checked': len(mentions), 'narratives_checked': count,
        'checks': ['strict_schema', 'record_role_target_identity', 'source_id_coverage',
                   'ownership_and_reference_scope', 'authoritative_ledger_not_generated', 'numeric_literal_provenance', 'no_generated_urls'],
        'semantic_review_required': True,
        'limitations': [
            'Coverage checks prove source entries exist, not that their summaries preserve every substantive point.',
            'Allowed numerical literals can still be associated with the wrong concept or mischaracterized as established facts.',
            'Structural validation does not establish fair representation, justified reasoning, or normative/descriptive target classification.',
            'Stance and factual-status ledgers must be rendered from the record; generated prose can still mischaracterize them.',
            'Recorded stance carries classifier uncertainty; this does not establish classifier correctness.'
        ]}
