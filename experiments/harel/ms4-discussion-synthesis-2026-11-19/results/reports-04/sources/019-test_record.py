"""Offline record integrity tests; preserved live receipts are historical inputs."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import legacy_loader
from legacy_loader import HERE, PREVIOUS, handoff
import record_builder as records
import run_evidence


def fixture(index='c02'):
    directory = PREVIOUS / 'results/live-01' / index
    data = {name: json.loads((directory / filename).read_text(encoding='utf-8')) for name, filename in
            [('input','input.json'),('classified','classification.json'),('handoffs','handoff.json')]}
    case = data['input']
    return case, data['classified'], data['handoffs']


def sealed(record):
    record['record_id'] = records.record_digest(record)
    return record


class CompleteRecordTests(unittest.TestCase):
    def setUp(self):
        self.case, self.classified, self.joined = fixture()
        self.record = records.build_record(self.case['id'], self.case['input'], self.classified, self.joined)

    def test_complete_target_every_source_and_owner_retained(self):
        self.assertEqual(len(self.record['sources']), 5)
        self.assertEqual(self.record['main_target']['text'], self.case['input']['main_post']['text'])
        self.assertEqual(self.record['main_target']['author'], self.case['input']['main_post']['author'])
        self.assertEqual([s['source_id'] for s in self.record['sources']], ['post','c1','c2','c3','c4'])
        self.assertEqual(self.record['sources'][0]['relationships'][0]['ere_status'], 'completed')
        self.assertEqual(self.record['sources'][1]['relationships'][0]['ere_status'], 'blocked')

    def test_failed_false_and_unresolved_points_are_not_removed(self):
        false_claim = self.record['sources'][1]['mentions'][0]
        self.assertEqual(false_claim['factual_verdict'], 'REFUTED')
        self.assertEqual(self.record['sources'][4]['text'], 'That did not happen there.')
        self.assertIsNone(self.record['sources'][4]['mentions'][0]['factual_verdict'])
        self.assertEqual(self.record['sources'][4]['classification']['status'], 'partial')

    def test_reported_quote_remains_without_speaker_fact(self):
        quote = self.record['sources'][3]['mentions'][0]
        self.assertEqual(quote['attribution'], 'quoted_other')
        self.assertEqual(quote['binding_status'], 'held_attribution')
        self.assertIsNone(quote['factual_verdict'])

    def test_no_input_mutation(self):
        before = deepcopy((self.case,self.classified,self.joined))
        self.record['sources'][0]['mentions'][0]['evidence']['verdict'] = 'REFUTED'
        self.assertEqual(before, (self.case,self.classified,self.joined))

    def test_stable_hash_ignores_dictionary_order(self):
        reordered = {k:self.record[k] for k in reversed(self.record)}
        self.assertEqual(records.record_digest(reordered), self.record['record_id'])
        self.assertEqual(records.build_record(self.case['id'],self.case['input'],self.classified,self.joined),
                         records.validate_record(self.record,self.case['input'],self.classified,self.joined))

    def test_hash_detects_any_unsealed_change(self):
        self.record['sources'][0]['author'] = 'Forged author'
        with self.assertRaisesRegex(ValueError,'hash'):
            records.validate_record(self.record)

    def test_complete_target_cannot_be_replaced_by_first_subclaim(self):
        self.record['main_target']['text'] = self.record['sources'][0]['mentions'][0]['text']
        with self.assertRaisesRegex(ValueError,'target'):
            records.validate_record(sealed(self.record))

    def test_source_removal_detected_against_original_discussion(self):
        self.record['sources'].pop()
        with self.assertRaisesRegex(ValueError,'source'):
            records.validate_record(sealed(self.record),self.case['input'])

    def test_source_author_change_detected_against_original(self):
        self.record['sources'][2]['author'] = 'Different participant'
        with self.assertRaisesRegex(ValueError,'supplied source'):
            records.validate_record(sealed(self.record),self.case['input'])

    def test_record_rejects_evaluation_or_unknown_fields(self):
        self.record['evaluation_only'] = {'desired_verdict':'SUPPORTED'}
        with self.assertRaisesRegex(ValueError,'Malformed'):
            records.validate_record(sealed(self.record))

    def test_changed_joined_source_identity_rejected_at_build(self):
        self.joined[0]['text'] = 'A different source'
        with self.assertRaisesRegex(ValueError,'Handoff changed'):
            records.build_record(self.case['id'],self.case['input'],self.classified,self.joined)

    def test_changed_joined_mention_or_stance_rejected_at_build(self):
        self.joined[0]['mentions'][0]['stance'] = 'refutes'
        with self.assertRaisesRegex(ValueError,'classified mention'):
            records.build_record(self.case['id'],self.case['input'],self.classified,self.joined)

    def test_missing_handoff_cannot_drop_source(self):
        with self.assertRaisesRegex(ValueError,'every classified source'):
            records.build_record(self.case['id'],self.case['input'],self.classified,self.joined[:-1])

    def test_duplicate_source_rejected(self):
        self.record['sources'][1]['source_id'] = 'post'
        with self.assertRaises(ValueError):
            records.validate_record(sealed(self.record))

    def test_inexact_mention_span_rejected(self):
        self.record['sources'][0]['mentions'][0]['start'] += 1
        with self.assertRaisesRegex(ValueError,'span'):
            records.validate_record(sealed(self.record))

    def test_quote_cannot_be_promoted_to_accepted_fact(self):
        self.record['sources'][0]['mentions'][0]['attribution'] = 'quoted_other'
        with self.assertRaisesRegex(ValueError,'self-owned'):
            records.validate_record(sealed(self.record))

    def test_unbound_mention_cannot_keep_factual_evidence(self):
        self.record['sources'][0]['mentions'][0]['binding_status'] = 'held_attribution'
        with self.assertRaisesRegex(ValueError,'Unbound'):
            records.validate_record(sealed(self.record))

    def test_result_id_and_owner_are_checked(self):
        for field,value in [('source_id','c2'),('statement_id','C5'),('result_id','C5')]:
            candidate = deepcopy(self.record)
            candidate['sources'][0]['mentions'][0]['evidence_ref'][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError,'ownership'):
                records.validate_record(sealed(candidate))

    def test_displayed_verdict_cannot_differ_from_evidence(self):
        self.record['sources'][0]['mentions'][0]['factual_verdict'] = 'REFUTED'
        with self.assertRaisesRegex(ValueError,'disagrees'):
            records.validate_record(sealed(self.record))

    def test_relationship_cannot_cross_authors(self):
        self.record['sources'][0]['relationships'][0]['source_id'] = 'c1'
        with self.assertRaisesRegex(ValueError,'ownership'):
            records.validate_record(sealed(self.record))

    def test_relationship_must_bind_its_actual_prerequisites(self):
        self.record['sources'][0]['relationships'][0]['mention_ids'] = ['post:C1']
        with self.assertRaisesRegex(ValueError,'prerequisites'):
            records.validate_record(sealed(self.record))

    def test_passed_relationship_cannot_hide_refuted_fact(self):
        mention = self.record['sources'][0]['mentions'][0]
        mention['factual_verdict'] = mention['evidence']['verdict'] = 'REFUTED'
        with self.assertRaisesRegex(ValueError,'supported factual'):
            records.validate_record(sealed(self.record))

    def test_full_original_handoff_comparison_detects_changed_numbers(self):
        self.record['sources'][0]['mentions'][0]['evidence']['observations'][0]['value'] = '123'
        with self.assertRaisesRegex(ValueError,'accepted classification/handoff'):
            records.validate_record(sealed(self.record),self.case['input'],self.classified,self.joined)


class FailureCoverageTests(unittest.TestCase):
    def test_original_http_failure_stays_visible_with_all_sources(self):
        case,classified,joined = fixture('c01')
        record = records.build_record(case['id'],case['input'],classified,joined)
        self.assertEqual(len(record['sources']),5)
        self.assertEqual(record['sources'][0]['verification_status'],'error')
        self.assertEqual(record['sources'][0]['error'],'HTTPError')
        self.assertEqual(record['sources'][4]['mentions'],[])
        self.assertEqual(record['sources'][4]['verification_status'],'not_attempted')

    def test_classifier_failure_preserves_all_fifteen_original_sources(self):
        inputs,_ = run_evidence.load_dataset()
        count=0
        for case in inputs:
            record=records.build_record(case['id'],case['input'],None,[])
            records.validate_record(record,case['input'])
            count += len(record['sources'])
            self.assertTrue(all(s['verification_status']=='classification_unavailable' for s in record['sources']))
            self.assertTrue(all(not s['mentions'] for s in record['sources']))
        self.assertEqual(count,15)

    def test_classifier_failure_cannot_accept_handoff(self):
        case,_,joined=fixture()
        with self.assertRaises(ValueError):
            records.build_record(case['id'],case['input'],None,joined)

    def test_missing_dates_are_not_filled_from_other_case(self):
        inputs,_=run_evidence.load_dataset()
        record=records.build_record(inputs[1]['id'],inputs[1]['input'],None,[])
        self.assertNotIn('2020',record['main_target']['text'])
        self.assertEqual(record['time_context']['reference_date'],'2026-11-19')
        self.assertTrue(all('2020' not in s['text'] for s in record['sources']))

    def test_invalid_case_id_rejected(self):
        inputs,_=run_evidence.load_dataset()
        with self.assertRaises(ValueError):
            records.build_record('../escape',inputs[0]['input'],None,[])


class DatasetAndBudgetTests(unittest.TestCase):
    def test_default_corrected_dataset_has_only_inputs(self):
        cases,selection=run_evidence.load_dataset()
        self.assertEqual(selection['directory'],'inputs-v2')
        self.assertEqual(selection['case_count'],3)
        self.assertEqual(selection['source_count'],15)
        self.assertTrue(all(set(case)=={'id','input'} for case in cases))
        self.assertNotIn('evaluation_only',json.dumps(cases))
        self.assertNotIn('review_criteria',json.dumps(cases))
        self.assertEqual(cases[0]['input']['comments'][3]['text'],'Absolutely right! '+chr(0x1F44D))

    def test_original_freeze_remains_loadable_and_distinct(self):
        old,old_selection=run_evidence.load_dataset(HERE)
        new,new_selection=run_evidence.load_dataset()
        self.assertEqual(old[0]['input']['comments'][3]['text'],'Absolutely right! ??')
        old[0]['input']['comments'][3]['text']=new[0]['input']['comments'][3]['text']
        self.assertEqual(old,new)
        self.assertNotEqual(old_selection['cases_sha256'],new_selection['cases_sha256'])

    def test_dataset_outside_experiment_rejected(self):
        with self.assertRaisesRegex(ValueError,'inside'):
            run_evidence.load_dataset(PREVIOUS)

    def test_empty_manifest_file_map_rejected(self):
        original=run_evidence.read
        def tampered(path):
            data=original(path)
            if Path(path).name=='dataset-manifest.json':data['files']={}
            return data
        with patch.object(run_evidence,'read',side_effect=tampered), self.assertRaisesRegex(ValueError,'manifest'):
            run_evidence.load_dataset()

    def test_changed_frozen_bytes_rejected(self):
        with patch.object(run_evidence,'digest',return_value='wrong'), self.assertRaisesRegex(ValueError,'bytes'):
            run_evidence.load_dataset()

    def test_unknown_manifest_schema_rejected(self):
        original=run_evidence.read
        def tampered(path):
            data=original(path)
            if Path(path).name=='dataset-manifest.json':data['schema_version']='unknown'
            return data
        with patch.object(run_evidence,'read',side_effect=tampered), self.assertRaisesRegex(ValueError,'manifest'):
            run_evidence.load_dataset()

    def test_shared_call_cap_prevents_transport_call(self):
        class Session:
            input_tokens=output_tokens=0
            def __call__(self,*args):raise AssertionError('must not call')
        budget={'classifier_calls':45,'classifier_request_bytes':0,'classifier_reported_tokens':0}
        recorder=run_evidence.SharedRecorder(Session(),HERE,budget)
        with self.assertRaisesRegex(RuntimeError,'budget'):
            recorder({},'test')

    def test_shared_byte_and_token_caps_prevent_transport_call(self):
        class Session:
            input_tokens=output_tokens=0
            def __call__(self,*args):raise AssertionError('must not call')
        for key,value in [('classifier_request_bytes',2_100_000),('classifier_reported_tokens',450_000)]:
            budget={'classifier_calls':0,'classifier_request_bytes':0,'classifier_reported_tokens':0}
            budget[key]=value
            recorder=run_evidence.SharedRecorder(Session(),HERE,budget)
            with self.subTest(key=key),self.assertRaisesRegex(RuntimeError,'budget'):
                recorder({},'test')

    def test_classifier_failure_runner_writes_complete_unavailable_record(self):
        inputs,_=run_evidence.load_dataset()
        class BrokenClient:
            @contextmanager
            def session(self):
                raise RuntimeError('do not write this provider error text')
                yield
        budget={'classifier_calls':0,'classifier_request_bytes':0,'classifier_reported_tokens':0,'api_calls':0}
        with tempfile.TemporaryDirectory(dir=HERE,prefix='offline-record-') as temporary:
            output=Path(temporary)/'c01'
            with patch('builtins.print'):
                result=run_evidence.run_case(inputs[0],output,BrokenClient(),budget,[])
            record=json.loads((output/'record.json').read_text(encoding='utf-8'))
            self.assertEqual(result['status'],'classification_error')
            self.assertEqual(len(record['sources']),5)
            self.assertEqual(budget['api_calls'],0)
            self.assertNotIn('do not write this', (output/'classification-error.json').read_text())

    def test_legacy_loader_uses_original_v3_path(self):
        self.assertEqual(handoff.V3, PREVIOUS.with_name('ms4-discussion-classification-v3-2026-11-19'))
        self.assertEqual(legacy_loader.runner.HERE,PREVIOUS)


if __name__=='__main__':
    unittest.main()
