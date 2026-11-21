"""Strict experiment-only report contract and source/evidence reference checks.

Version 2 makes source IDs authoritative for contribution identity. Generated
contributions may appear in any order, but must contain exactly one entry for
every original source. Each is validated against its owning source by ID, never
by list position. Presentation may follow original source order independently.
Raw generated outputs are never sorted or rewritten here. Version 1 outputs
remain Version 1 evidence and are not retroactively accepted by this validator.

These checks establish structure, coverage and selected literal fidelity. They do
not establish whether free-form reasoning follows from evidence or fairly
represents a contribution. Semantic review remains a separate requirement.
"""
from copy import deepcopy
from decimal import Decimal, InvalidOperation
import re

VERSION = 'discussion-report-v2'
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


def response_schema(role):
    """Return JSON Schema for a role. Context-dependent rules run after decoding."""
    if role not in ROLES:
        raise ValueError('Unknown report role')
    narrative = _object({'text': _string(),
                         'source_refs': _array(_string(80), 1, MAX_SOURCES),
                         'mention_refs': _array(_string(100), 0, MAX_SOURCES * MAX_MENTIONS_PER_SOURCE)})
    contribution = _object({
        'source_id': _string(80), 'expressed_position': {'type': 'string', 'enum': list(STANCES)},
        'summary': deepcopy(narrative), 'assessment': deepcopy(narrative),
        'factual_statuses': _array(_object({'mention_id': _string(100),
                                          'status': {'type': 'string', 'enum': list(FACTUAL_STATUSES)}}),
                                   0, MAX_MENTIONS_PER_SOURCE)})
    return _object({
        'schema_version': {'type': 'string', 'enum': [VERSION]},
        'record_id': _string(80), 'role': {'type': 'string', 'enum': [role]},
        'main_target': _string(8000), 'overview': deepcopy(narrative),
        'contributions': _array(contribution, 1, MAX_SOURCES),
        'case_points': _array(deepcopy(narrative), 0, MAX_POINTS),
        'limitations': _array(deepcopy(narrative), 1, MAX_POINTS),
        'assessment': _object({'kind': {'type': 'string', 'enum': list(KINDS)},
                               'conclusion': deepcopy(narrative)})})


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
    schema = response_schema(role)
    _shape(output, schema)
    if record.get('schema_version') != 'discussion-record-v1':
        raise ValueError('Unknown discussion record schema')
    if output['record_id'] != record.get('record_id') or output['role'] != role:
        raise ValueError('Report identity or role differs from request')
    if output['main_target'] != record['main_target']['text']:
        raise ValueError('Report replaced or changed the full main target')
    originals = record['sources']
    sources = {s['source_id']: s for s in originals}
    if not 1 <= len(sources) == len(originals) <= MAX_SOURCES:
        raise ValueError('Invalid or duplicate source identity')
    root = record['main_target']
    if root['source_id'] not in sources or sources[root['source_id']]['text'] != root['text']:
        raise ValueError('Original target does not belong to its source')
    mentions = {}
    for source in originals:
        if len(source['mentions']) > MAX_MENTIONS_PER_SOURCE:
            raise ValueError('Mention limit exceeded')
        for mention in source['mentions']:
            mid = mention['id']
            if mid in mentions or mention.get('source_id') != source['source_id']:
                raise ValueError('Duplicate or incorrectly owned mention')
            mentions[mid] = mention
            normalized_status(mention)
    contribution_ids = [c['source_id'] for c in output['contributions']]
    if (len(contribution_ids) != len(originals) or len(set(contribution_ids)) != len(contribution_ids)
        or set(contribution_ids) != set(sources)):
        raise ValueError('Every source requires exactly one contribution matched by source ID')
    count = 0

    def narrative(value, owner=None):
        nonlocal count
        count += 1
        refs, mrefs = value['source_refs'], value['mention_refs']
        if len(refs) != len(set(refs)) or len(mrefs) != len(set(mrefs)):
            raise ValueError('Duplicate narrative reference')
        if not set(refs) <= sources.keys() or not set(mrefs) <= mentions.keys():
            raise ValueError('Narrative cites an unknown source or mention')
        if owner is not None and refs != [owner]:
            raise ValueError('Contribution narrative must cite only its owning source')
        if any(mentions[mid]['source_id'] not in refs for mid in mrefs):
            raise ValueError('Mention reference does not belong to cited source')
        if URL.search(value['text']):
            raise ValueError('Generated prose must cite record IDs, not URLs or links')
        allowed = set()
        for sid in refs:
            allowed.update(_numbers(sources[sid]['text']))
        for mid in mrefs:
            for text in _evidence_literals(mentions[mid]):
                allowed.update(_numbers(text))
        if not _numbers(value['text']) <= allowed:
            raise ValueError('Narrative contains a numerical literal absent from its cited sources/evidence')

    narrative(output['overview'])
    for contribution in output['contributions']:
        source = sources[contribution['source_id']]
        expected_stance = (source.get('classification') or {}).get('stance') or 'unclear'
        if expected_stance not in STANCES:
            raise ValueError('Unknown source stance')
        if contribution['expressed_position'] != expected_stance:
            raise ValueError('Report changed a recorded expressed position')
        if contribution['factual_statuses'] != expected_factual_statuses(source):
            raise ValueError('Report changed, omitted, reordered or invented a factual status')
        narrative(contribution['summary'], source['source_id'])
        narrative(contribution['assessment'], source['source_id'])
    for value in output['case_points'] + output['limitations']:
        narrative(value)
    narrative(output['assessment']['conclusion'])
    return {
        'valid': True, 'schema_version': VERSION, 'role': role, 'record_id': record['record_id'],
        'source_coverage': {'expected': len(originals), 'represented': len(output['contributions'])},
        'mention_statuses_checked': len(mentions), 'narratives_checked': count,
        'checks': ['strict_schema', 'record_role_target_identity', 'source_id_coverage',
                   'ownership_and_reference_scope', 'factual_status_fidelity', 'numeric_literal_provenance', 'no_generated_urls'],
        'semantic_review_required': True,
        'limitations': [
            'Coverage checks prove source entries exist, not that their summaries preserve every substantive point.',
            'Allowed numerical literals can still be associated with the wrong concept or mischaracterized as established facts.',
            'Structural validation does not establish fair representation, justified reasoning, or normative/descriptive target classification.',
            'Recorded stance is preserved with uncertainty; this does not establish classifier correctness.'
        ]}
