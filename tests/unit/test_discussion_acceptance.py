# Discussion evaluation tools do not leak answer labels.
"""Evaluation tooling safeguards; synthetic scorer fixtures are not model results."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import discussion_acceptance as evaluation


class FrozenSetTests(unittest.TestCase):
    def test_frozen_candidate_has_complete_coverage_without_automatic_acceptance(self):
        inputs, annotations, summary = evaluation.validate_bundle()
        self.assertEqual((len(inputs['cases']), len(annotations['cases'])), (40, 40))
        self.assertEqual(summary['sources'], 124)
        reviews = evaluation.read(evaluation.DEFAULT/'reviews.json')['cases']
        self.assertEqual(summary['reviewed_cases'], sum(r['status']=='accepted' for r in reviews))
        self.assertFalse(summary['acceptance_ready'])

    def test_real_contracts_accept_all_requests_when_available(self):
        try:
            import antagonist_contracts  # noqa: F401
        except ImportError:
            self.skipTest('Run locked API environment for actual contract validation')
        self.assertTrue(evaluation.validate_bundle(contract_check=True)[2]['contract_checked'])

    def test_input_export_contains_no_annotations(self):
        inputs, _, _ = evaluation.validate_bundle()
        exported = evaluation.request_cases(inputs)
        self.assertEqual(exported, inputs)
        self.assertNotIn('expectation', json.dumps(exported))
        self.assertNotIn('oracle_status', json.dumps(exported))

    def test_extra_label_field_is_rejected_at_export_boundary(self):
        inputs, _, _ = evaluation.validate_bundle()
        inputs['cases'][0]['input']['expected_stance'] = 'supports'
        with self.assertRaisesRegex(ValueError, 'request fields only'):
            evaluation.request_cases(inputs)

    def test_edited_frozen_data_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for path in evaluation.DEFAULT.iterdir():
                if path.is_file():
                    (directory/path.name).write_bytes(path.read_bytes())
            with (directory/'inputs.json').open('a') as stream:
                stream.write(' ')
            with self.assertRaisesRegex(ValueError, 'Frozen hash changed'):
                evaluation.validate_bundle(directory)

    def test_crlf_checkout_preserves_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for path in evaluation.DEFAULT.iterdir():
                if path.is_file():
                    raw = path.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
                    (directory/path.name).write_bytes(raw)
            self.assertEqual(evaluation.validate_bundle(directory)[2]['cases'], 40)

    def test_output_cannot_replace_a_previous_run(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'result.json'
            evaluation.write_new(path, {'first': True})
            with self.assertRaises(FileExistsError):
                evaluation.write_new(path, {'second': True})
            self.assertEqual(evaluation.read(path), {'first': True})


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {'files': {'inputs.json': 'INPUT', 'annotations.json': 'LABEL'}}
        self.review = dict(reviewer_id='Reviewer One', reviewed_at='2026-11-21T10:00:00Z',
            decision='accept', notes='Synthetic test only', inputs_sha256='INPUT', annotations_sha256='LABEL')
        self.row = dict(id='test', status='accepted', reviewer_a=self.review,
                       reviewer_b={**self.review, 'reviewer_id': 'Reviewer Two'},
                       adjudication=self.review.copy())

    def check(self):
        return evaluation.check_reviews({'cases': [self.row]}, ['test'], self.manifest)

    def test_two_distinct_attestations_bind_the_frozen_labels(self):
        self.assertEqual(self.check(), ['test'])

    def test_same_reviewer_cannot_count_twice(self):
        self.row['reviewer_b'] = self.review.copy()
        with self.assertRaisesRegex(ValueError, 'Reviewers must differ'):
            self.check()

    def test_author_assistant_cannot_supply_human_review(self):
        self.row['reviewer_a']['reviewer_id'] = 'Codex'
        with self.assertRaisesRegex(ValueError, 'human reviewer'):
            self.check()

    def test_review_for_old_labels_is_rejected(self):
        self.row['reviewer_b']['annotations_sha256'] = 'OLD'
        with self.assertRaisesRegex(ValueError, 'current frozen'):
            self.check()

    def test_missing_review_or_dispute_cannot_be_accepted(self):
        self.row['reviewer_b'] = None
        with self.assertRaisesRegex(ValueError, 'two reviews'):
            self.check()
        self.row['status'] = 'disputed'
        self.assertEqual(self.check(), [])


class ScoreTests(unittest.TestCase):
    def setUp(self):
        # No acceptance text is used to tune or mock production inference.
        self.input = dict(schema_version='discussion-1.0',
            main_post=dict(id='p', author='Test author', text='Test policy preference.', reply_to=None),
            comments=[], reference_date='2026-11-21', time_zone='UTC')
        self.inputs = {'dataset_version':'test', 'cases':[{'id':'T1', 'input':self.input},
                                                        {'id':'T2', 'input':copy.deepcopy(self.input)}]}
        self.label = dict(target_kind=['normative'], source_expectations=[dict(source_id='p',
            stance=['supports'], relevance=['relevant'], required_content_types=['opinion'],
            inflammatory_present=False)], mention_checks=[])
        self.labels = {'cases':[self.label, copy.deepcopy(self.label)]}
        self.record = dict(source=self.input['main_post'].copy(), classification=dict(status='complete',
            stance='supports', relevance='relevant', content_types=['opinion'], inflammatory_present=False))
        self.row = dict(id='T1', input_sha256=evaluation.object_digest(self.input),
            job=dict(status='completed', result=dict(target={'kind':'normative'}, sources=[self.record])))
        self.predictions = dict(dataset_version='test', inputs_object_sha256=evaluation.object_digest(self.inputs),
                                cases=[self.row])

    def score(self):
        return evaluation.score(self.inputs, self.labels, self.predictions, {'reviewed_cases':0})

    def test_missing_cases_stay_in_denominators(self):
        result = self.score()
        self.assertEqual(result['metrics']['stance'], {'correct':1, 'total':2, 'rate':0.5})
        self.assertEqual(result['job_statuses'], {'completed':1, 'missing':1})
        self.assertFalse(result['acceptance_passed'])

    def test_failed_and_unavailable_classifications_get_no_agreement_credit(self):
        self.row['job']['status'] = 'failed'
        self.record['classification']['status'] = 'unavailable'
        self.assertEqual(self.score()['metrics']['stance']['correct'], 0)

    def test_all_missing_is_zero_not_success(self):
        self.predictions['cases'] = []
        result = self.score()
        self.assertEqual(result['metrics']['stance']['rate'], 0)
        self.assertFalse(result['acceptance_passed'])

    def test_duplicate_cases_rejected(self):
        self.predictions['cases'].append(copy.deepcopy(self.row))
        with self.assertRaisesRegex(ValueError, 'Duplicate or unknown'):
            self.score()

    def test_unknown_case_rejected(self):
        self.row['id'] = 'UNKNOWN'
        with self.assertRaisesRegex(ValueError, 'Duplicate or unknown'):
            self.score()

    def test_wrong_run_input_hash_rejected(self):
        self.predictions['inputs_object_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'input identity'):
            self.score()

    def test_wrong_case_input_hash_rejected(self):
        self.row['input_sha256'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'input identity'):
            self.score()

    def test_source_text_swap_rejected(self):
        self.record['source']['text'] = 'Different participant text.'
        with self.assertRaisesRegex(ValueError, 'source/input mismatch'):
            self.score()

    def test_unknown_or_duplicate_source_rejected(self):
        self.record['source']['id'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Unknown prediction source'):
            self.score()
        self.record['source']['id'] = 'p'
        self.row['job']['result']['sources'].append(copy.deepcopy(self.record))
        with self.assertRaisesRegex(ValueError, 'Duplicate prediction source'):
            self.score()

    def test_content_recall_does_not_claim_precision(self):
        self.record['classification']['content_types'].append('question')
        result = self.score()
        self.assertEqual(result['metrics']['required_content_type_recall']['correct'], 1)
        self.assertIn('Content metric is required-label recall', result['limitations'][1])


class OverlapTests(unittest.TestCase):
    def test_normalization_detects_case_punctuation_and_whitespace(self):
        a = 'A quoted economic proposition contains enough words for this test.'
        self.assertEqual(evaluation.similarity(a, a.upper().replace(' ', '  ')), 'exact')

    def test_near_duplicate_is_flagged(self):
        a = 'The monthly economic series moved upward between the two dates specified in the submitted comparison.'
        self.assertEqual(evaluation.similarity(a, a+' yesterday'), 'near')

    def test_unrelated_and_short_texts_do_not_fake_overlap_guarantees(self):
        self.assertIsNone(evaluation.similarity('I agree', 'I agree'))
        self.assertIsNone(evaluation.similarity('One two three four five six seven eight.',
                                               'Nine ten eleven twelve thirteen fourteen fifteen sixteen.'))

    def test_nested_input_fields_are_screened(self):
        value = {'cases':[{'input': {'main_post': {'text':'Main words'}, 'comments':[{'text':'Reply words'}]}}]}
        self.assertEqual(list(evaluation.text_values(value)), ['Main words', 'Reply words'])

    def test_other_acceptance_versions_are_not_excluded(self):
        paths = ['golden_dataset/discussions/acceptance-v1/inputs.json',
                 'golden_dataset/discussions/acceptance-v2/inputs.json', 'ml/data/training.jsonl']
        with patch.object(evaluation.subprocess, 'check_output', return_value='\0'.join(paths).encode()):
            self.assertEqual(list(evaluation.corpus_paths('.')), paths[1:])


if __name__ == '__main__':
    unittest.main()
