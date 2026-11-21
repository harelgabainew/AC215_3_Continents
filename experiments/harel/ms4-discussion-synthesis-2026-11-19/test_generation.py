"""Offline transport, prompt and orchestration boundaries. No live model calls."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
import generation
import report_prompts
import run_synthesis
from output_contract import build_citation_registry, response_schema, validate_output
from record_builder import build_record
from test_output_contract import valid_output, record as contract_fixture_record

HERE = Path(__file__).resolve().parent
REAL_CLIENT = httpx.Client


def transport_messages(text='A small synthetic test.'):
    return [{'role': 'system', 'content': 'Return the requested JSON.'}, {'role': 'user', 'content': text}]


def make_record():
    discussion = {'main_post': {'id': 'post', 'author': 'Root', 'text': 'Employment should take priority over prices.'},
                  'comments': [{'id': 'c1', 'author': 'Reply', 'text': 'I disagree but the period is unspecified.', 'reply_to': 'post'},
                               {'id': 'c2', 'author': 'Reaction', 'text': '\U0001f914', 'reply_to': 'post'}],
                  'reference_date': '2026-11-19', 'time_zone': 'UTC'}
    return build_record('TEST-001', discussion, None, [])


def valid_report(item, role='supporting'):
    result = valid_output(item, role)
    result['assessment']['kind'] = 'normative'
    result['assessment']['conclusion'] = {'text': 'The discussion expresses competing priorities and leaves factual checks unavailable.',
                                          'citation_ids': ['source:post', 'source:c1']}
    return result


def outer(content=None, **overrides):
    result = {'done': True, 'done_reason': 'stop', 'prompt_eval_count': 100,
              'eval_count': 20, 'total_duration': 1234, 'model': generation.DEFAULT_MODEL,
              'message': {'role': 'assistant', 'content': json.dumps(content or {'result': 'ok'})}}
    result.update(overrides)
    return result


class TemporaryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='offline-generation-', dir=HERE)
        self.base = Path(self.temp.name)
        self.assertEqual(self.base.parent.resolve(), HERE)
        self.addCleanup(self.temp.cleanup)


class TransportTests(TemporaryTest):
    def setUp(self):
        super().setUp()
        self.requests = []
        self.client_args = []
        self.info = {'server': {'version': 'mock'}, 'models': [{'name': generation.DEFAULT_MODEL, 'digest': 'mock-digest'}]}
        self.payload = outer()
        self.status_code = 200

    def call(self, folder=None, **options):
        def handler(request):
            self.requests.append(request)
            return httpx.Response(self.status_code, json=self.payload)

        def client(**kwargs):
            self.client_args.append(kwargs)
            return REAL_CLIENT(transport=httpx.MockTransport(handler), **kwargs)

        with patch.object(generation, 'inventory', return_value=self.info), patch.object(generation.httpx, 'Client', side_effect=client):
            return generation.generate(options.pop('messages', transport_messages()),
                                       options.pop('schema', {'type': 'object'}), folder or self.base/'attempt', **options)

    def test_bounded_nonstreaming_request_and_saved_raw_output(self):
        parsed, receipt = self.call(max_tokens=100, context=4096)
        self.assertEqual(parsed, {'result': 'ok'})
        self.assertEqual(receipt['status'], 'ok')
        self.assertEqual(receipt['automatic_retries'], 0)
        body = json.loads(self.requests[0].content)
        self.assertFalse(body['stream'])
        self.assertEqual(body['options']['num_predict'], 100)
        self.assertFalse(self.client_args[0]['trust_env'])
        self.assertTrue((self.base/'attempt/response.json').exists())
        self.assertEqual(json.loads((self.base/'attempt/parsed.json').read_text()), parsed)

    def test_existing_output_directory_is_not_overwritten(self):
        output = self.base/'existing'
        output.mkdir()
        sentinel = output/'request.json'
        sentinel.write_text('unchanged')
        with self.assertRaises(FileExistsError):
            self.call(folder=output)
        self.assertEqual(sentinel.read_text(), 'unchanged')
        self.assertEqual(self.requests, [])

    def test_absent_model_fails_without_downloading_or_generating(self):
        self.info['models'] = []
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(self.requests, [])

    def test_duplicate_model_selection_rejected(self):
        self.info['models'].append(dict(self.info['models'][0]))
        with self.assertRaises(ValueError):
            self.call()
        self.assertEqual(self.requests, [])

    def test_request_byte_limit_checked_before_chat(self):
        with patch.object(generation, 'MAX_REQUEST_BYTES', 50):
            with self.assertRaises(ValueError):
                self.call()
        self.assertEqual(self.requests, [])

    def test_response_byte_limit_returns_typed_failure(self):
        with patch.object(generation, 'MAX_RESPONSE_BYTES', 20):
            parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['status'], 'error')
        self.assertEqual(receipt['error_type'], 'ValueError')
        self.assertEqual(len(self.requests), 1)

    def test_done_false_or_length_stop_rejected_with_raw_response(self):
        for i, updates in enumerate(({'done': False}, {'done_reason': 'length'})):
            self.payload = outer(**updates)
            parsed, receipt = self.call(folder=self.base/f'attempt-{i}')
            self.assertIsNone(parsed)
            self.assertEqual(receipt['status'], 'error')
            self.assertTrue((self.base/f'attempt-{i}'/'response.json').exists())
            self.assertFalse((self.base/f'attempt-{i}'/'parsed.json').exists())

    def test_tool_call_envelope_rejected(self):
        self.payload['message']['tool_calls'] = [{'function': {'name': 'unrequested'}}]
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['status'], 'error')

    def test_invalid_or_nonobject_generated_json_is_saved_and_rejected(self):
        for i, content in enumerate(('not JSON', '[]', 'null', '"text"')):
            self.payload = outer(message={'role': 'assistant', 'content': content})
            parsed, receipt = self.call(folder=self.base/f'attempt-{i}')
            self.assertIsNone(parsed)
            self.assertEqual(receipt['status'], 'error')
            self.assertTrue((self.base/f'attempt-{i}'/'response.json').exists())

    def test_duplicate_generated_object_keys_are_preserved_raw_and_rejected_without_retry(self):
        contents = ('{"answer":"first","answer":"second"}',
                    '{"contributions":{"post":{"text":"first"},"post":{"text":"second"}}}',
                    '{"contributions":{"post":{"text":"first","text":"second"}}}')
        for i, content in enumerate(contents):
            self.payload = outer(message={'role':'assistant','content':content})
            parsed, receipt = self.call(folder=self.base/f'duplicate-{i}')
            self.assertIsNone(parsed)
            self.assertEqual(receipt['error_type'], 'ValueError')
            self.assertEqual(receipt['automatic_retries'], 0)
            raw = json.loads((self.base/f'duplicate-{i}'/'response.json').read_text())
            self.assertEqual(raw['message']['content'], content)
            self.assertFalse((self.base/f'duplicate-{i}'/'parsed.json').exists())
        self.assertEqual(len(self.requests), len(contents))

    def test_http_error_has_no_implicit_retry_or_raw_error_text(self):
        self.status_code = 503
        self.payload = {'error': 'do-not-copy-provider-error-text'}
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['error_type'], 'HTTPStatusError')
        self.assertEqual(len(self.requests), 1)
        self.assertNotIn('do-not-copy-provider-error-text', json.dumps(receipt))

    def test_transport_failure_has_one_attempt(self):
        def client(**kwargs):
            def handler(request):
                self.requests.append(request)
                raise httpx.ConnectError('private-provider-detail', request=request)
            return REAL_CLIENT(transport=httpx.MockTransport(handler), **kwargs)
        with patch.object(generation, 'inventory', return_value=self.info), patch.object(generation.httpx, 'Client', side_effect=client):
            parsed, receipt = generation.generate(transport_messages('test'), {'type': 'object'}, self.base/'attempt')
        self.assertIsNone(parsed)
        self.assertEqual(receipt['error_type'], 'ConnectError')
        self.assertEqual(len(self.requests), 1)
        self.assertNotIn('private-provider-detail', json.dumps(receipt))

    def test_strict_numeric_bounds_reject_bool_float_and_impossible_context(self):
        options = ({'max_tokens': True}, {'max_tokens': 1.5}, {'context': False},
                   {'context': 4096.0}, {'context': 10, 'max_tokens': 10},
                   {'timeout': 0}, {'timeout': -1}, {'timeout': True})
        for i, option in enumerate(options):
            with self.subTest(option=option), self.assertRaises(ValueError):
                self.call(folder=self.base/f'bad-{i}', **option)
        self.assertEqual(self.requests, [])

    def test_context_preflight_uses_a_real_upper_bound_not_bytes_divided_by_three(self):
        # Arbitrary adversarial text cannot be assumed to average three bytes per
        # token. This exceeds a UTF-8-byte upper bound before template overhead.
        with self.assertRaises(ValueError):
            self.call(messages=transport_messages('\x01' * 4000), context=4096, max_tokens=1024)
        self.assertEqual(self.requests, [])

    def test_message_count_roles_and_keys_are_strictly_bounded(self):
        invalid = ([], transport_messages()[:1], transport_messages() + [{'role': 'user', 'content': 'extra'}],
                   list(reversed(transport_messages())),
                   [{'role': 'system', 'content': 'test', 'unexpected': True}, {'role': 'user', 'content': 'test'}],
                   [{'role': 'system', 'content': True}, {'role': 'user', 'content': 'test'}],
                   [None, {'role': 'user', 'content': 'test'}])
        for i, messages in enumerate(invalid):
            with self.subTest(messages=messages), self.assertRaises(ValueError):
                self.call(folder=self.base/f'bad-messages-{i}', messages=messages)
        self.assertEqual(self.requests, [])

    def test_wire_schema_keeps_structure_enums_and_array_bounds(self):
        record = make_record()
        original = response_schema('arbiter', record)
        before = deepcopy(original)
        wire = generation.wire_schema(original)
        self.assertEqual(original, before)
        self.assertFalse(wire['additionalProperties'])
        self.assertEqual(wire['required'], original['required'])
        self.assertEqual(wire['properties']['role'], original['properties']['role'])
        self.assertEqual(wire['properties']['assessment']['properties']['kind']['enum'],
                         original['properties']['assessment']['properties']['kind']['enum'])
        contribution = wire['properties']['contributions']
        self.assertEqual(contribution['type'], 'object')
        self.assertEqual(set(contribution['required']), {'post', 'c1', 'c2'})
        self.assertFalse(contribution['additionalProperties'])
        for sid, child in contribution['properties'].items():
            self.assertFalse(child['additionalProperties'])
            refs = child['properties']['summary']['properties']['citation_ids']
            self.assertEqual(refs['minItems'], 1)
            self.assertEqual(refs['items']['enum'], ['source:' + sid])
        def walk(value):
            if isinstance(value, dict):
                self.assertNotIn('minLength', value)
                self.assertNotIn('maxLength', value)
                for child in value.values():
                    walk(child)
            elif isinstance(value, list):
                for child in value:
                    walk(child)
        walk(wire)

    def test_transport_saves_full_schema_while_sending_compatible_schema(self):
        schema = response_schema('supporting', make_record())
        parsed, receipt = self.call(schema=schema)
        self.assertEqual(receipt['status'], 'ok')
        saved = json.loads((self.base/'attempt/validation-schema.json').read_text())
        self.assertEqual(saved, schema)
        request = json.loads(self.requests[0].content)
        self.assertEqual(request['format'], generation.wire_schema(schema))
        self.assertEqual(saved['properties']['overview']['properties']['text']['maxLength'], 2400)

    def test_app_validation_still_rejects_empty_or_overlong_generated_strings(self):
        record = make_record()
        for i, text in enumerate(('', 'x' * 2401)):
            generated = valid_report(record)
            generated['overview']['text'] = text
            self.payload = outer(generated)
            parsed, receipt = self.call(folder=self.base/f'length-{i}', schema=response_schema('supporting', record))
            # Transport decoding is deliberately distinct from application acceptance.
            self.assertEqual(receipt['status'], 'ok')
            with self.assertRaises(ValueError):
                validate_output(record, parsed, 'supporting')


class MeasuredContextTests(TemporaryTest):
    def setUp(self):
        super().setUp()
        self.info = {'server': {'version': 'mock'}, 'models': [{'name': generation.DEFAULT_MODEL, 'digest': 'fixed-digest'}]}
        self.inventory_values = [deepcopy(self.info) for _ in range(3)]
        self.probe = outer(message={'role': 'assistant', 'content': '{'}, done_reason='length', eval_count=1)
        self.full = outer()
        self.calls = []
        self.fail_on = None

    def call(self, directory=None, **kwargs):
        def handler(request):
            self.calls.append(json.loads(request.content))
            if len(self.calls) == self.fail_on:
                raise httpx.ConnectError('private transport detail', request=request)
            return httpx.Response(200, json=self.probe if len(self.calls) == 1 else self.full)
        def client(**options):
            return REAL_CLIENT(transport=httpx.MockTransport(handler), **options)
        with patch.object(generation, 'inventory', side_effect=self.inventory_values), patch.object(generation.httpx, 'Client', side_effect=client):
            return generation.generate(transport_messages(), {'type': 'object'}, directory or self.base/'attempt',
                                       max_tokens=100, measure_context=kwargs.pop('measure_context', True), **kwargs)

    def test_probe_and_full_share_exact_input_with_digest_and_token_proof(self):
        parsed, receipt = self.call()
        self.assertEqual(parsed, {'result': 'ok'})
        self.assertEqual(receipt['status'], 'ok')
        self.assertEqual((receipt['context_probe_calls'], receipt['generation_calls'], receipt['provider_calls']), (1, 1, 2))
        self.assertEqual(receipt['automatic_retries'], 0)
        self.assertEqual(len(self.calls), 2)
        for field in ('model', 'messages', 'format', 'stream'):
            self.assertEqual(self.calls[0][field], self.calls[1][field])
        self.assertEqual(self.calls[0]['options']['num_predict'], 1)
        self.assertEqual(self.calls[0]['options']['num_ctx'], 32768)
        self.assertEqual(self.calls[1]['options']['num_predict'], 100)
        self.assertEqual(self.calls[1]['options']['num_ctx'], 4096)
        proof = json.loads((self.base/'attempt/context-verification.json').read_text())
        self.assertTrue(proof['passed'])
        self.assertTrue(proof['probe_output_is_not_a_report'])
        self.assertEqual(proof['probe_prompt_eval_count'], proof['full_prompt_eval_count'])
        self.assertEqual(proof['model_digest'], 'fixed-digest')
        probe_receipt = json.loads((self.base/'attempt/context-probe-receipt.json').read_text())
        self.assertTrue(probe_receipt['not_a_report'])
        self.assertEqual(probe_receipt['purpose'], 'prompt_token_measurement_only')

    def test_probe_transport_error_stops_without_full_generation_or_retry(self):
        self.fail_on = 1
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'context_probe')
        self.assertEqual(receipt['generation_calls'], 0)
        self.assertEqual(len(self.calls), 1)
        self.assertFalse((self.base/'attempt/request.json').exists())
        self.assertNotIn('private transport detail', json.dumps(receipt))

    def test_probe_cannot_generate_more_than_one_token(self):
        self.probe['eval_count'] = 2
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'context_probe')
        self.assertEqual(len(self.calls), 1)

    def test_invalid_probe_token_count_is_rejected(self):
        for index, count in enumerate((True, 0, 100.0, 32769)):
            with self.subTest(count=count):
                self.calls = []
                self.probe['prompt_eval_count'] = count
                parsed, receipt = self.call(directory=self.base/f'probe-{index}')
                self.assertIsNone(parsed)
                self.assertEqual(receipt['phase'], 'context_probe')
                self.assertEqual(len(self.calls), 1)

    def test_insufficient_caller_context_preserves_probe_without_full_call(self):
        self.probe['prompt_eval_count'] = 4000
        parsed, receipt = self.call(context=4096)
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'context_selection')
        self.assertEqual(receipt['required_context'], 5124)
        self.assertEqual(len(self.calls), 1)
        self.assertTrue((self.base/'attempt/context-probe-response.json').exists())
        self.assertFalse((self.base/'attempt/request.json').exists())

    def test_full_prompt_token_mismatch_is_not_silently_accepted(self):
        self.full['prompt_eval_count'] = 99
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'full_generation')
        self.assertEqual(receipt['status'], 'error')
        self.assertEqual(len(self.calls), 2)
        self.assertTrue((self.base/'attempt/response.json').exists())
        self.assertFalse((self.base/'attempt/parsed.json').exists())
        self.assertFalse((self.base/'attempt/context-verification.json').exists())

    def test_full_generation_output_cap_is_checked_after_measuring(self):
        self.full['eval_count'] = 101
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'full_generation')
        self.assertFalse((self.base/'attempt/parsed.json').exists())

    def test_model_digest_change_after_probe_prevents_full_generation(self):
        self.inventory_values[1]['models'][0]['digest'] = 'changed'
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'context_probe')
        self.assertEqual(len(self.calls), 1)
        self.assertTrue((self.base/'attempt/provider-after-probe.json').exists())

    def test_model_digest_change_after_full_generation_rejects_report(self):
        self.inventory_values[2]['models'][0]['digest'] = 'changed'
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'full_generation')
        self.assertEqual(len(self.calls), 2)
        self.assertFalse((self.base/'attempt/parsed.json').exists())

    def test_response_model_identity_must_match_pinned_model(self):
        self.probe['model'] = 'some-other-model'
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'context_probe')
        self.assertEqual(len(self.calls), 1)

    def test_full_transport_failure_is_not_a_repair_or_retry(self):
        self.fail_on = 2
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'full_generation')
        self.assertEqual(receipt['automatic_retries'], 0)
        self.assertEqual(len(self.calls), 2)

    def test_measured_full_output_rejects_duplicate_source_keys_after_context_proof(self):
        content = '{"contributions":{"post":{},"post":{}}}'
        self.full['message']['content'] = content
        parsed, receipt = self.call()
        self.assertIsNone(parsed)
        self.assertEqual(receipt['phase'], 'full_generation')
        self.assertEqual(receipt['error_type'], 'ValueError')
        self.assertEqual(len(self.calls), 2)
        self.assertTrue((self.base/'attempt/context-verification.json').exists())
        self.assertFalse((self.base/'attempt/parsed.json').exists())
        self.assertEqual(json.loads((self.base/'attempt/response.json').read_text())['message']['content'], content)

    def test_measure_context_flag_rejects_nonboolean_values_before_transport(self):
        for value in (0, 1, 'true', None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.call(measure_context=value)
        self.assertEqual(self.calls, [])


class PromptTests(unittest.TestCase):
    def test_record_schema_pins_identity_target_and_complete_source_count(self):
        record = make_record()
        original = deepcopy(record)
        schema = report_prompts.schema_for_record(record, 'opposing')
        props = schema['properties']
        self.assertEqual(props['record_id']['enum'], [record['record_id']])
        self.assertEqual(props['main_target']['enum'], [record['main_target']['text']])
        self.assertEqual(props['role']['enum'], ['opposing'])
        self.assertEqual(set(props['contributions']['required']), {'post', 'c1', 'c2'})
        self.assertEqual(set(props['contributions']['properties']), {'post', 'c1', 'c2'})
        self.assertFalse(props['contributions']['additionalProperties'])
        self.assertEqual(record, original)

    def test_record_schema_restricts_nested_source_and_mention_references(self):
        record = contract_fixture_record()
        schema = report_prompts.schema_for_record(record, 'arbiter')
        all_ids = set(build_citation_registry(record))
        props = schema['properties']
        for child in (props['overview'], props['case_points']['items'], props['limitations']['items'],
                      props['assessment']['properties']['conclusion']):
            self.assertEqual(set(child['properties']['citation_ids']['items']['enum']), all_ids)
        for source in record['sources']:
            sid = source['source_id']
            owned = {'source:' + sid} | {'mention:' + m['id'] for m in source['mentions']}
            for field in ('summary', 'assessment'):
                child = props['contributions']['properties'][sid]['properties'][field]
                self.assertEqual(set(child['properties']['citation_ids']['items']['enum']), owned)
        self.assertNotIn('source_refs', json.dumps(schema))
        self.assertNotIn('mention_refs', json.dumps(schema))
        self.assertEqual(schema['properties']['overview']['properties']['text']['maxLength'], 2400)

    def test_empty_mention_record_forbids_generated_mention_references(self):
        record = make_record()
        schema = report_prompts.schema_for_record(record, 'supporting')
        self.assertEqual(set(schema['properties']['overview']['properties']['citation_ids']['items']['enum']),
                         {'source:post', 'source:c1', 'source:c2'})
        result = valid_report(record)
        result['contributions']['post']['summary']['citation_ids'] = ['mention:post:C1']
        with self.assertRaises(ValueError):
            validate_output(record, result, 'supporting')

    def test_dynamic_schema_preserves_ownership_and_unique_coverage_with_any_order(self):
        record = contract_fixture_record()
        schema = report_prompts.schema_for_record(record, 'arbiter')
        # Existing citation IDs do not authorize cross-author references. Exact
        # keys preserve coverage independently of object insertion order.
        result = valid_output(record)
        sid = record['sources'][1]['source_id']
        result['contributions'][sid]['summary']['citation_ids'] = ['source:post']
        self.assertNotIn('source:post', schema['properties']['contributions']['properties'][sid]['properties']['summary']['properties']['citation_ids']['items']['enum'])
        with self.assertRaises(ValueError):
            validate_output(record, result, 'arbiter')
        result = valid_output(record)
        result['contributions'] = dict(reversed(list(result['contributions'].items())))
        self.assertTrue(validate_output(record, result, 'arbiter')['valid'])
        result['contributions'][sid] = deepcopy(result['contributions']['post'])
        with self.assertRaises(ValueError):
            validate_output(record, result, 'arbiter')
        result = valid_output(record)
        result['contributions'].pop(sid)
        with self.assertRaises(ValueError):
            validate_output(record, result, 'arbiter')

    def test_source_view_preserves_target_sources_and_uncertainty(self):
        record = make_record()
        original = deepcopy(record)
        view = report_prompts.generation_view(record)
        self.assertEqual(view['main_target'], record['main_target'])
        self.assertEqual([(s['source_id'], s['author'], s['text']) for s in view['sources']],
                         [(s['source_id'], s['author'], s['text']) for s in record['sources']])
        self.assertEqual([s['classification'] for s in view['sources']], [s['classification'] for s in record['sources']])
        self.assertEqual(record, original)

    def test_case_roles_receive_identical_serialized_evidence_and_ledgers(self):
        record = make_record()
        support = json.loads(report_prompts.messages(record, 'supporting')[1]['content'])
        oppose = json.loads(report_prompts.messages(record, 'opposing')[1]['content'])
        serialize = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
        self.assertEqual(serialize(support['discussion_record']), serialize(oppose['discussion_record']))
        self.assertEqual(support['required_source_ledger'], oppose['required_source_ledger'])
        self.assertNotEqual(support['task'], oppose['task'])

    def test_arbiter_receives_full_record_and_both_case_outcomes(self):
        record = make_record()
        cases = {'supporting': valid_report(record, 'supporting'), 'opposing': None}
        payload = json.loads(report_prompts.messages(record, 'arbiter', cases)[1]['content'])
        supporting = payload['case_outputs']['supporting']
        self.assertEqual(supporting['status'], 'accepted_structurally')
        for field in ('record_id', 'role', 'overview', 'case_points', 'limitations', 'assessment'):
            self.assertEqual(supporting[field], cases['supporting'][field])
        self.assertEqual(supporting['contributions'], cases['supporting']['contributions'])
        self.assertEqual(payload['case_outputs']['opposing']['status'], 'unavailable')
        self.assertEqual(payload['discussion_record']['main_target'], record['main_target'])
        self.assertEqual(len(payload['discussion_record']['sources']), 3)

    def test_no_authored_labels_or_expected_prose_in_generation_payload(self):
        record = make_record()
        payload = json.loads(report_prompts.messages(record, 'supporting')[1]['content'])
        self.assertEqual(set(payload), {'prompt_version', 'role', 'task', 'discussion_record', 'required_source_ledger',
                                       'authoritative_numerical_results', 'citation_registry'})
        self.assertEqual(payload['citation_registry'], report_prompts.citation_ledger(record))
        self.assertEqual(set(payload['citation_registry']), set(build_citation_registry(record)))
        self.assertNotIn('evaluation_only', json.dumps(payload))
        self.assertNotIn('expected_report_text', json.dumps(payload))

    def test_authoritative_numeric_ledger_comes_only_from_attached_record_evidence(self):
        record = contract_fixture_record()
        evidence = record['sources'][0]['mentions'][0]['evidence']
        evidence.update(claim={}, eligibility='in_scope', reasons=[], explanation='The observed figure declined.')
        record['sources'][1]['text'] = 'I assert that the rate is 99%.'
        # Narrative numbers and unrelated authored metadata are not evidence.
        record['evaluation_only'] = {'expected_verdict': 'SUPPORTED', 'pretend_observation': '777'}
        payload = json.loads(report_prompts.messages(record, 'supporting')[1]['content'])
        checked = payload['authoritative_numerical_results']
        self.assertEqual(len(checked), 1)
        self.assertEqual(checked[0]['source_id'], 'post')
        self.assertEqual(checked[0]['mention_id'], 'post:C1')
        self.assertEqual(checked[0]['citation_id'], 'mention:post:C1')
        self.assertEqual(checked[0]['verdict'], 'REFUTED')
        self.assertEqual([o['value'] for o in checked[0]['observations']], ['13.2', '11'])
        self.assertNotIn('777', json.dumps(payload))
        self.assertNotIn('evaluation_only', json.dumps(payload))

    def test_illustrative_case_ids_never_create_expected_numerical_results(self):
        for case_id in ('SYNTH-002', 'SYNTH-003'):
            item = make_record()
            item['case_id'] = case_id
            item['sources'][0]['text'] = 'The rate was 13.2% and then 11%.'
            item['main_target']['text'] = item['sources'][0]['text']
            item['evaluation_only'] = {'expected_verdict': 'SUPPORTED'}
            payload = json.loads(report_prompts.messages(item, 'arbiter')[1]['content'])
            self.assertEqual(payload['authoritative_numerical_results'], [])
            self.assertNotIn('evaluation_only', payload)

    def test_repair_changes_instructions_without_changing_evidence(self):
        record = make_record()
        first = json.loads(report_prompts.messages(record, 'supporting')[1]['content'])
        second = json.loads(report_prompts.messages(record, 'supporting', repair='Missing source')[1]['content'])
        self.assertEqual(first['discussion_record'], second['discussion_record'])
        self.assertEqual(second['validation_repair']['error'], 'Missing source')


class OrchestrationTests(TemporaryTest):
    def mock_generate(self, results):
        self.calls = []
        def generate(messages, schema, folder, **options):
            self.calls.append((deepcopy(messages), deepcopy(schema), Path(folder)))
            Path(folder).mkdir()
            result = deepcopy(results[len(self.calls)-1])
            if isinstance(result, Exception):
                raise result
            parsed, receipt = result
            (Path(folder)/'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
            return parsed, receipt
        return generate

    def test_one_repair_preserves_first_rejection_and_uses_same_evidence(self):
        record = make_record()
        invalid, valid = valid_report(record), valid_report(record)
        invalid['contributions'].pop('c2')
        fake = self.mock_generate([(invalid, {'status': 'ok'}), (valid, {'status': 'ok'})])
        with patch.object(run_synthesis, 'generate', side_effect=fake):
            accepted, outcome = run_synthesis.run_role(record, 'supporting', self.base, {}, True, 'mock')
        self.assertEqual(accepted, valid)
        self.assertEqual(outcome['status'], 'accepted_structurally')
        self.assertEqual(len(self.calls), 2)
        first = json.loads((self.base/'supporting-1/validation.json').read_text())
        self.assertFalse(first['passed'])
        first_payload, second_payload = (json.loads(call[0][1]['content']) for call in self.calls)
        self.assertEqual(first_payload['discussion_record'], second_payload['discussion_record'])
        self.assertIn('validation_repair', second_payload)

    def test_second_invalid_output_stops_after_one_repair(self):
        record = make_record()
        invalid = valid_report(record)
        invalid['main_target'] = 'Altered target'
        fake = self.mock_generate([(invalid, {'status': 'ok'}), (invalid, {'status': 'ok'})])
        with patch.object(run_synthesis, 'generate', side_effect=fake):
            accepted, outcome = run_synthesis.run_role(record, 'supporting', self.base, {}, True, 'mock')
        self.assertIsNone(accepted)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(outcome['status'], 'validation_rejected')
        self.assertEqual(len(outcome['attempts']), 2)

    def test_disabled_repair_keeps_one_invalid_attempt(self):
        record = make_record()
        invalid = valid_report(record)
        invalid['main_target'] = 'Altered target'
        fake = self.mock_generate([(invalid, {'status': 'ok'})])
        with patch.object(run_synthesis, 'generate', side_effect=fake):
            accepted, outcome = run_synthesis.run_role(record, 'supporting', self.base, {}, False, 'mock')
        self.assertIsNone(accepted)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(outcome['status'], 'validation_rejected')

    def test_transport_failure_is_never_retried_even_with_repair_enabled(self):
        fake = self.mock_generate([(None, {'status': 'error', 'error_type': 'ConnectError'})])
        with patch.object(run_synthesis, 'generate', side_effect=fake):
            accepted, outcome = run_synthesis.run_role(make_record(), 'supporting', self.base, {}, True, 'mock')
        self.assertIsNone(accepted)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(outcome['status'], 'generation_failed')

    def test_preflight_failure_is_retained_without_retry(self):
        with patch.object(run_synthesis, 'generate', side_effect=ValueError('Input too large')) as mocked:
            accepted, outcome = run_synthesis.run_role(make_record(), 'supporting', self.base, {}, True, 'mock')
        self.assertIsNone(accepted)
        self.assertEqual(mocked.call_count, 1)
        receipt = json.loads((self.base/'supporting-1/receipt.json').read_text())
        self.assertEqual(receipt['phase'], 'preflight')
        self.assertEqual(outcome['status'], 'generation_failed')

    def test_existing_role_attempt_is_rejected_before_provider_call(self):
        folder = self.base/'supporting-1'
        folder.mkdir()
        (folder/'receipt.json').write_text('{"status":"old"}')
        with patch.object(run_synthesis, 'generate') as mocked:
            with self.assertRaises(ValueError):
                run_synthesis.run_role(make_record(), 'supporting', self.base, {}, True, 'mock')
        mocked.assert_not_called()
        self.assertEqual((folder/'receipt.json').read_text(), '{"status":"old"}')

    def test_renderer_maps_shuffled_contributions_by_id_and_restores_original_display_order(self):
        record = make_record()
        result = valid_report(record, 'arbiter')
        for sid, item in result['contributions'].items():
            item['summary']['text'] = 'Distinct summary for ' + sid
        result['contributions'] = dict(reversed(list(result['contributions'].items())))
        validate_output(record, result, 'arbiter')
        before = deepcopy(result)
        reports = {'supporting': None, 'opposing': None, 'arbiter': result}
        outcomes = {'supporting': {'status': 'unavailable'}, 'opposing': {'status': 'unavailable'},
                    'arbiter': {'status': 'accepted_structurally'}}
        rendered = run_synthesis.render_report(record, reports, outcomes)
        rows = [line for line in rendered.splitlines() if line.startswith('| ') and 'Distinct summary' in line]
        self.assertEqual(len(rows), 3)
        for row, source in zip(rows, record['sources']):
            self.assertIn(source['source_id'] + ' / ' + source['author'], row)
            self.assertIn('Distinct summary for ' + source['source_id'], row)
        self.assertEqual(result, before)

    def test_renderer_keeps_unbound_relationships_and_scopes_reused_link_ids(self):
        record = make_record()
        for source in record['sources']:
            source['relationships'] = [{
                'engine_link_id': 'L1',
                'binding_status': 'bound' if source['mentions'] else 'held_unbound_required_statement',
                'mention_ids': [m['id'] for m in source['mentions']],
                'factual_gate': 'unsupported' if source['mentions'] else None,
                'ere_status': 'unsupported' if source['mentions'] else 'withheld',
            }]
        before = deepcopy(record)
        reports = {role: None for role in ('supporting', 'opposing', 'arbiter')}
        outcomes = {role: {'status': 'unavailable'} for role in reports}
        rendered = run_synthesis.render_report(record, reports, outcomes)
        for source_id in ('post', 'c1', 'c2'):
            self.assertEqual(rendered.count('| ' + source_id + ' / L1 |'), 1)
        self.assertIn('| c2 / L1 | held\\_unbound\\_required\\_statement | not recorded | withheld |', rendered)
        self.assertEqual(record, before)


class EvidenceIntegrityTests(TemporaryTest):
    def setUp(self):
        super().setUp()
        self.folder = self.base/'evidence'
        self.folder.mkdir()
        (self.folder/'c01').mkdir()
        self.record = make_record()
        self.run = {'cases': [{'case_id': self.record['case_id'], 'record_id': self.record['record_id'], 'directory': 'c01'}]}
        (self.folder/'run.json').write_text(json.dumps(self.run), encoding='utf-8')
        (self.folder/'c01/record.json').write_text(json.dumps(self.record), encoding='utf-8')
        (self.folder/'dataset-selection.json').write_text('{}', encoding='utf-8')
        (self.folder/'source-manifest.json').write_text('{}', encoding='utf-8')
        self.manifest = {name: hashlib.sha256((self.folder/name).read_bytes()).hexdigest()
                         for name in ('run.json', 'c01/record.json', 'dataset-selection.json', 'source-manifest.json')}
        self.write_manifest()

    def write_manifest(self):
        (self.folder/'evidence-manifest.json').write_text(json.dumps(self.manifest), encoding='utf-8')

    def test_valid_manifest_and_record_are_accepted(self):
        records = run_synthesis.verify_evidence(self.folder)
        self.assertEqual(records[0][1], self.record)

    def test_mutated_record_or_manifest_digest_rejected(self):
        self.record['sources'][0]['classification']['stance'] = 'supports'
        (self.folder/'c01/record.json').write_text(json.dumps(self.record), encoding='utf-8')
        with self.assertRaises(ValueError):
            run_synthesis.verify_evidence(self.folder)

    def test_rehashed_manifest_cannot_hide_invalid_record_hash(self):
        self.record['sources'][0]['classification']['stance'] = 'supports'
        (self.folder/'c01/record.json').write_text(json.dumps(self.record), encoding='utf-8')
        self.manifest['c01/record.json'] = hashlib.sha256((self.folder/'c01/record.json').read_bytes()).hexdigest()
        self.write_manifest()
        with self.assertRaises(ValueError):
            run_synthesis.verify_evidence(self.folder)

    def test_empty_or_incomplete_manifest_cannot_unpin_required_records(self):
        for manifest in ({}, {'run.json': self.manifest['run.json']}, {'c01/record.json': self.manifest['c01/record.json']}):
            with self.subTest(manifest=manifest):
                (self.folder/'evidence-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
                with self.assertRaises(ValueError):
                    run_synthesis.verify_evidence(self.folder)

    def test_manifest_path_cannot_escape_evidence_directory(self):
        external = self.base/'outside.json'
        external.write_text('{}')
        self.manifest['../outside.json'] = hashlib.sha256(external.read_bytes()).hexdigest()
        self.write_manifest()
        with self.assertRaises(ValueError):
            run_synthesis.verify_evidence(self.folder)


if __name__ == '__main__':
    unittest.main()
