"""Offline runner failure boundaries. Transport and Docker are always mocked."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from bootstrap import HERE
import evaluate_run
import run_experiment as runner
from test_handoff import receipt, plan_for


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_dataset(directory):
    case = {'id': 'OFFLINE-001', 'input': {
        'main_post': {'id': 'post', 'author': 'Supplied author', 'text': 'UNRATE fell from May 2020 to June 2020.'},
        'comments': [], 'reference_date': '2026-11-19', 'time_zone': 'UTC'},
        'expected': {'private_label': 'ANSWER_SENTINEL'}}
    write(directory / 'cases.json', {'cases': [case]})
    (directory / 'ANNOTATION_GUIDE.md').write_text('Authored development annotation guide.', encoding='utf-8')
    manifest = {'schema_version': 'discussion-dev-freeze-v1', 'frozen_before_model_calls': True,
                'files': {name: {'sha256': sha(directory / name)}
                          for name in ('cases.json', 'ANNOTATION_GUIDE.md')}}
    write(directory / 'dataset-manifest.json', manifest)
    return case, manifest


class TempTest(unittest.TestCase):
    def setUp(self):
        # Even temporary fixtures remain inside the authorized experiment folder.
        self.temp = tempfile.TemporaryDirectory(prefix='t-', dir=HERE)
        self.directory = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)


class DatasetFreezeTests(TempTest):
    def test_valid_inputs_drop_expected_annotations(self):
        case, _ = frozen_dataset(self.directory)
        with patch.object(runner, 'HERE', self.directory):
            inputs = runner.load_inputs()
        self.assertEqual(inputs, [{'id': case['id'], 'input': case['input']}])
        self.assertNotIn('ANSWER_SENTINEL', json.dumps(inputs))
        self.assertEqual(set(inputs[0]), {'id', 'input'})

    def test_empty_missing_or_extra_manifest_file_entries_rejected(self):
        _, original = frozen_dataset(self.directory)
        variants = ({}, {'cases.json': original['files']['cases.json']},
                    {**original['files'], 'unlisted.json': {'sha256': 'fake'}})
        for files in variants:
            with self.subTest(keys=list(files)):
                manifest = {**original, 'files': files}
                write(self.directory / 'dataset-manifest.json', manifest)
                with patch.object(runner, 'HERE', self.directory), self.assertRaisesRegex(ValueError, 'not frozen'):
                    runner.load_inputs()

    def test_manifest_version_and_pre_inference_assertion_required(self):
        _, original = frozen_dataset(self.directory)
        for change in ({'schema_version': 'unknown'}, {'frozen_before_model_calls': False},
                       {'frozen_before_model_calls': 'true'}):
            with self.subTest(change=change):
                write(self.directory / 'dataset-manifest.json', {**original, **change})
                with patch.object(runner, 'HERE', self.directory), self.assertRaises(ValueError):
                    runner.load_inputs()

    def test_both_data_and_annotation_hashes_enforced(self):
        for name in ('cases.json', 'ANNOTATION_GUIDE.md'):
            with self.subTest(name=name):
                frozen_dataset(self.directory)
                with (self.directory / name).open('a', encoding='utf-8') as stream:
                    stream.write(' ')
                with patch.object(runner, 'HERE', self.directory), self.assertRaisesRegex(ValueError, 'hash mismatch'):
                    runner.load_inputs()

    def test_hash_valid_but_padded_source_rejected(self):
        case, manifest = frozen_dataset(self.directory)
        case['input']['main_post']['text'] += ' '
        write(self.directory / 'cases.json', {'cases': [case]})
        manifest['files']['cases.json']['sha256'] = sha(self.directory / 'cases.json')
        write(self.directory / 'dataset-manifest.json', manifest)
        with patch.object(runner, 'HERE', self.directory), self.assertRaisesRegex(ValueError, 'padding'):
            runner.load_inputs()


class FakeSession:
    def __init__(self, input_tokens=0, output_tokens=0, token_increment=0, failure=None):
        self.input_tokens, self.output_tokens = input_tokens, output_tokens
        self.token_increment, self.failure, self.calls = token_increment, failure, 0

    def __call__(self, request, stage):
        self.calls += 1
        if self.failure:
            raise self.failure
        self.input_tokens += self.token_increment
        return {'structured': 'offline-response'}


class RecorderBoundsTests(TempTest):
    def test_call_cap_prevents_transport(self):
        session = FakeSession()
        recorder = runner.Recorder(session, self.directory)
        recorder.count = 20
        with self.assertRaisesRegex(RuntimeError, 'budget exhausted'):
            recorder({}, 'offline')
        self.assertEqual(session.calls, 0)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_request_byte_cap_prevents_transport(self):
        session = FakeSession()
        recorder = runner.Recorder(session, self.directory)
        recorder.request_bytes = 700_000
        with self.assertRaises(RuntimeError):
            recorder({'data': 'x'}, 'offline')
        self.assertEqual(session.calls, 0)

    def test_previous_reported_token_cap_prevents_transport(self):
        session = FakeSession(input_tokens=150_001)
        recorder = runner.Recorder(session, self.directory)
        with self.assertRaises(RuntimeError):
            recorder({}, 'offline')
        self.assertEqual(session.calls, 0)

    def test_crossing_token_cap_preserves_response_and_stops_next_call(self):
        session = FakeSession(input_tokens=149_999, token_increment=2)
        recorder = runner.Recorder(session, self.directory)
        with self.assertRaisesRegex(RuntimeError, 'cap exceeded'):
            recorder({}, 'offline')
        self.assertEqual(session.calls, 1)
        self.assertTrue((self.directory / 'call-01.response.json').is_file())
        self.assertTrue((self.directory / 'call-01.timing.json').is_file())
        with self.assertRaisesRegex(RuntimeError, 'budget exhausted'):
            recorder({}, 'offline-next')
        self.assertEqual(session.calls, 1)
        self.assertFalse((self.directory / 'call-02.request.json').exists())

    def test_provider_error_message_is_not_recorded_or_printed(self):
        sentinel = 'SECRET_ERROR_SENTINEL'
        session = FakeSession(failure=ValueError(sentinel))
        recorder = runner.Recorder(session, self.directory)
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(ValueError):
            recorder({}, 'offline')
        saved = (self.directory / 'call-01.error.json').read_text(encoding='utf-8')
        self.assertIn('ValueError', saved)
        self.assertNotIn(sentinel, saved + stdout.getvalue() + stderr.getvalue())


class FakeResponse:
    status = 200

    def __init__(self, content, request_id=None):
        self.content = content
        self.headers = {'X-Request-ID': request_id}
        self.read_sizes = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        self.read_sizes.append(size)
        return self.content[:size] if size >= 0 else self.content


class HttpBoundsTests(TempTest):
    def test_oversized_success_response_is_bounded_and_saved_as_error(self):
        fake = FakeResponse(b'x' * 4_000_002)
        with patch.object(runner, 'urlopen', return_value=fake):
            result = runner.http_call(plan_for(receipt()), 'http://offline.invalid', self.directory, 'handoff')
        self.assertEqual(fake.read_sizes, [4_000_001])
        self.assertEqual(result['status'], 'error')
        self.assertEqual(result['error_type'], 'ValueError')
        self.assertIsNone(result['response'])
        self.assertTrue((self.directory / 'handoff-receipt.json').is_file())

    def test_non_json_http_error_does_not_save_raw_error_text(self):
        sentinel = 'SECRET_ERROR_SENTINEL'
        error = HTTPError('http://offline.invalid', 503, sentinel, {}, io.BytesIO(sentinel.encode()))
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(runner, 'urlopen', side_effect=error), redirect_stdout(stdout), redirect_stderr(stderr):
            result = runner.http_call(plan_for(receipt()), 'http://offline.invalid', self.directory, 'handoff')
        self.assertEqual(result['error_body'], {'error': 'non_json_http_error'})
        saved = (self.directory / 'handoff-receipt.json').read_text(encoding='utf-8')
        self.assertNotIn(sentinel, saved + stdout.getvalue() + stderr.getvalue())

    def test_oversized_http_error_is_bounded(self):
        error = HTTPError('http://offline.invalid', 503, 'failed', {}, io.BytesIO(b'x' * 4_000_002))
        with patch.object(runner, 'urlopen', side_effect=error):
            result = runner.http_call(plan_for(receipt()), 'http://offline.invalid', self.directory, 'handoff')
        self.assertEqual(result['error_body'], {'error': 'oversized_http_error'})

    def test_transport_exception_does_not_expose_message(self):
        sentinel = 'SECRET_TRANSPORT_SENTINEL'
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(runner, 'urlopen', side_effect=OSError(sentinel)), redirect_stdout(stdout), redirect_stderr(stderr):
            result = runner.http_call(plan_for(receipt()), 'http://offline.invalid', self.directory, 'handoff')
        self.assertEqual(result['error_type'], 'OSError')
        self.assertNotIn(sentinel, json.dumps(result) + stdout.getvalue() + stderr.getvalue())


class LogCollectionTests(TempTest):
    def test_timeout_and_command_failure_are_saved_and_other_service_continues(self):
        responses = [subprocess.TimeoutExpired('docker SECRET_SENTINEL', 30),
                     SimpleNamespace(returncode=1, stdout='', stderr='SECRET_SENTINEL'),
                     SimpleNamespace(returncode=0, stdout='not JSON\n' + json.dumps({'request_id': 'mine', 'message': 'done'}) + '\n' +
                                     json.dumps({'request_id': 'other', 'message': 'excluded'}))]
        receipts = [{'request_id': 'mine', 'response': {'error': 'no analysis ID'}}]
        with patch.object(runner.subprocess, 'run', side_effect=responses) as command:
            runner.collect_logs(self.directory, '2026-11-19T00:00:00Z', receipts)
        saved = json.loads((self.directory / 'correlated-logs.json').read_text(encoding='utf-8'))
        self.assertEqual(command.call_count, 3)
        self.assertEqual(saved['errors'], [{'service': 'api', 'error': 'TimeoutExpired'},
                                          {'service': 'rag_api', 'error': 'docker_logs_failed'}])
        self.assertEqual(len(saved['events']), 1)
        self.assertEqual(saved['events'][0]['service'], 'ere')
        self.assertNotIn('SECRET_SENTINEL', json.dumps(saved))

    def test_missing_docker_records_three_errors_instead_of_raising(self):
        with patch.object(runner.subprocess, 'run', side_effect=FileNotFoundError('not installed')):
            runner.collect_logs(self.directory, '2026-11-19T00:00:00Z', [])
        saved = json.loads((self.directory / 'correlated-logs.json').read_text(encoding='utf-8'))
        self.assertEqual(len(saved['errors']), 3)
        self.assertEqual(saved['events'], [])


class FrozenEvaluationTests(TempTest):
    def setup_run(self):
        root = self.directory / 'repo'
        here = root / 'experiment'
        output = self.directory / 'run'
        output.mkdir()
        case = {'id': 'FROZEN-001', 'expected': {'items': {
            'post': {'claims': [{'factual_verdict': 'SUPPORTED'}]}}}}
        write(output / 'cases-snapshot.json', {'cases': [case]})
        write(output / 'catalog-snapshot.json', {'series': []})
        write(output / 'source-manifest.json', {
            'experiment/cases.json': {'snapshot': 'cases-snapshot.json', 'sha256': sha(output / 'cases-snapshot.json')},
            'configs/fred_catalog.json': {'snapshot': 'catalog-snapshot.json', 'sha256': sha(output / 'catalog-snapshot.json')},
        })
        write(output / 'run.json', {'cases': [{'case_id': 'FROZEN-001', 'directory': 'c01', 'status': 'classification_error'}]})
        return root, here, output

    def test_evaluation_uses_only_frozen_sources_not_mutable_repo_files(self):
        root, here, output = self.setup_run()
        # The supposed current repository deliberately does not exist.
        self.assertFalse(here.exists())
        with patch.object(evaluate_run, 'ROOT', root), patch.object(evaluate_run, 'HERE', here):
            report = evaluate_run.evaluate(output)
        self.assertEqual(report['totals']['expected_sources'], 1)
        self.assertEqual(report['totals']['expected_mentions'], 1)
        self.assertEqual(report['totals']['expected_numeric_mentions'], 1)
        self.assertEqual(report['totals']['recovered_exact_mentions'], 0)
        self.assertTrue(report['cases'][0]['all_expected_retained_in_denominator'])

    def test_tampered_case_snapshot_rejected(self):
        root, here, output = self.setup_run()
        with (output / 'cases-snapshot.json').open('a', encoding='utf-8') as stream:
            stream.write(' ')
        with patch.object(evaluate_run, 'ROOT', root), patch.object(evaluate_run, 'HERE', here), self.assertRaisesRegex(ValueError, 'changed'):
            evaluate_run.evaluate(output)

    def test_tampered_catalog_snapshot_rejected(self):
        root, here, output = self.setup_run()
        with (output / 'catalog-snapshot.json').open('a', encoding='utf-8') as stream:
            stream.write(' ')
        with patch.object(evaluate_run, 'ROOT', root), patch.object(evaluate_run, 'HERE', here), self.assertRaisesRegex(ValueError, 'changed'):
            evaluate_run.evaluate(output)


if __name__ == '__main__':
    unittest.main()
