"""Offline audit regressions using generated, mocked provider artifacts."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
import evaluate_synthesis
import generation


HERE = Path(__file__).resolve().parent
REAL_CLIENT = httpx.Client


class RawReportAuditTests(unittest.TestCase):
    def test_failed_audit_has_separate_receipt_without_overwriting_requested_result(self):
        with tempfile.TemporaryDirectory(prefix='offline-failed-audit-', dir=HERE) as directory:
            folder = Path(directory)
            run, evidence, output = folder/'run', folder/'evidence', folder/'audit.json'
            run.mkdir()
            evidence.mkdir()
            args = ['evaluate_synthesis.py','--run',str(run),'--evidence',str(evidence),'--output',str(output)]
            with patch.object(evaluate_synthesis.sys,'argv',args), self.assertRaises(FileNotFoundError):
                evaluate_synthesis.main()
            self.assertFalse(output.exists())
            failures = list(folder.glob('audit.failed-*.json'))
            self.assertEqual(len(failures),1)
            receipt = evaluate_synthesis.read(failures[0])
            self.assertFalse(receipt['passed'])
            self.assertEqual(receipt['error_type'],'FileNotFoundError')
            self.assertEqual(list(run.iterdir()),[])
            self.assertEqual(list(evidence.iterdir()),[])

    def test_frozen_module_replay_does_not_write_cache_files_into_evidence(self):
        with tempfile.TemporaryDirectory(prefix='offline-module-', dir=HERE) as directory:
            folder = Path(directory)
            source = folder/'frozen_contract.py'
            source.write_text('VERSION = "historical-contract"\n', encoding='utf-8')
            before = set(folder.rglob('*'))
            module = evaluate_synthesis.module_from('test_frozen_contract', source)
            self.assertEqual(module.VERSION, 'historical-contract')
            self.assertEqual(set(folder.rglob('*')), before)

    def test_duplicate_keys_cannot_be_normalized_away_during_audit(self):
        for content in ('{"role":"supporting","role":"arbiter"}',
                        '{"contributions":{"post":{},"post":{}}}',
                        '{"contributions":{"post":{"summary":{},"summary":{}}}}'):
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, 'Duplicate object key'):
                evaluate_synthesis.strict_report_content(content)

    def test_valid_distinct_keys_retain_their_raw_values(self):
        text = '{"contributions":{"post":{"summary":{"text":"A","citation_ids":["source:post"]}}}}'
        self.assertEqual(evaluate_synthesis.strict_report_content(text), json.loads(text))


class ContextAuditTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='offline-audit-', dir=HERE)
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name) / 'attempt'
        self.messages = [{'role': 'system', 'content': 'Return JSON.'},
                         {'role': 'user', 'content': 'A small test.'}]
        self.calls = []
        inventory = {'server': {'version': 'mock'},
                     'models': [{'name': generation.DEFAULT_MODEL, 'digest': 'audit-fixed-digest'}]}

        def handler(request):
            self.calls.append(json.loads(request.content))
            probe = len(self.calls) == 1
            return httpx.Response(200, json={
                'model': generation.DEFAULT_MODEL, 'done': True,
                'done_reason': 'length' if probe else 'stop',
                'prompt_eval_count': 100, 'eval_count': 1 if probe else 20,
                'total_duration': 1234,
                'message': {'role': 'assistant', 'content': '{' if probe else '{"result":"ok"}'}})

        def client(**options):
            return REAL_CLIENT(transport=httpx.MockTransport(handler), **options)

        with patch.object(generation, 'inventory', return_value=inventory), \
                patch.object(generation.httpx, 'Client', side_effect=client):
            parsed, self.receipt = generation.generate(
                self.messages, {'type': 'object'}, self.directory, max_tokens=100,
                measure_context=True)
        self.assertEqual(parsed, {'result': 'ok'})
        self.assertEqual(len(self.calls), 2)
        self.request = evaluate_synthesis.read(self.directory / 'request.json')

    def audit(self):
        counts, usage, row = Counter(), Counter(), {}
        evaluate_synthesis.audit_context_probe(
            self.directory, self.receipt, self.request, generation, counts, usage, row)
        return counts, usage, row

    def write(self, filename, value):
        (self.directory / filename).write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')

    def test_valid_measured_pair_is_audited_separately_from_report_generation(self):
        counts, usage, row = self.audit()
        self.assertEqual(counts['context_probe_calls'], 1)
        self.assertEqual(counts['context_probe_successes'], 1)
        self.assertEqual(counts['context_probe_length_stops'], 1)
        self.assertEqual(usage['context_probe_eval_count'], 1)
        self.assertEqual(usage['context_probe_prompt_eval_count'], 100)
        self.assertEqual(row['provider_calls'], 2)
        self.assertEqual(row['context_upper_bound'], 1224)
        self.assertTrue(row['measured_prompt_identity_verified'])

    def test_mutated_full_prompt_count_rejects_formerly_valid_receipt(self):
        raw = evaluate_synthesis.read(self.directory / 'response.json')
        raw['prompt_eval_count'] -= 1
        self.write('response.json', raw)
        with self.assertRaisesRegex(ValueError, 'Full request lost measured prompt'):
            self.audit()

    def test_equal_byte_length_probe_message_or_schema_mutations_are_rejected(self):
        # Keeping byte lengths identical bypasses the byte-count comparison, so
        # this specifically exercises exact probe/full input identity.
        original = evaluate_synthesis.read(self.directory / 'context-probe-request.json')
        for field in ('message', 'schema'):
            mutated = json.loads(json.dumps(original))
            if field == 'message':
                mutated['messages'][0]['content'] = 'Return text.'
            else:
                mutated['format']['type'] = 'string'
            self.write('context-probe-request.json', mutated)
            with self.subTest(field=field), self.assertRaisesRegex(
                    ValueError, 'Counting and generation messages, schema or options differ'):
                self.audit()


if __name__ == '__main__':
    unittest.main()
