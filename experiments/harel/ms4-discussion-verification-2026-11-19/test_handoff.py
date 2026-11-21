"""Offline safeguards using a preserved live receipt, never fresh provider calls.

Tests validate binding and comparison mechanics, not semantic model accuracy.
The historical receipt remains unchanged on disk.
"""
from copy import deepcopy
import json
import unittest

from bootstrap import ROOT
import handoff


def receipt():
    path = ROOT / 'tests/fixtures/jev/ms4-ere-response.json'
    response = json.loads(path.read_text(encoding='utf-8'))
    response['time_context']['reference_date'] = '2026-11-19'
    response['time_context']['time_zone'] = 'UTC'
    return response


def new_analysis(response, identity='standalone-analysis'):
    other = deepcopy(response)
    other['analysis_id'] = identity
    for rel in other['relationships']:
        for field in ('ere_request', 'ere_response'):
            if rel[field] is not None:
                rel[field]['analysis_id'] = identity
    return other


def plan_for(response, source_id='post', author='Supplied author'):
    text = response['submitted_text']
    return {
        'source_id': source_id, 'author': author, 'reply_to': None,
        'text': text, 'source_sha256': handoff.source_hash(text),
        'comment_stance': 'supports', 'relevance': 'relevant',
        'content_types': ['argument', 'factual_assertion'],
        'classifier_status': 'complete', 'uncertainties': [], 'route': True,
        'request': {'text': text, 'input_type': 'single_claim',
                    'reference_date': '2026-11-19', 'time_zone': 'UTC'},
        'mentions': [
            {'id': f'{source_id}:C{number}', 'source_id': source_id,
             'text': statement['text'], 'start': statement['start'], 'end': statement['end'],
             'attribution': 'self', 'attributed_source_id': source_id,
             'endorsement': 'asserted', 'stance': 'supports',
             'routing_status': 'candidate_for_engine'}
            for number, statement in enumerate(response['argument']['statements'], 1)
        ],
    }


def policy_item():
    claim = {'id': 'c1:C1', 'attribution': 'self', 'attributed_source_id': 'c1',
             'endorsement': 'asserted', 'stance': 'unclear'}
    return {'id': 'c1', 'claims': [claim], 'stance': 'unclear', 'status': 'partial',
            'decisions': {'attributes': {
                'owner_1': {'choice': 'self', 'probability': .9},
                'endorsement_1': {'choice': 'asserted', 'probability': .9},
                'stance_1': {'choice': 'unclear', 'probability': .2},
            }}}, claim


class ExactBindingTests(unittest.TestCase):
    def setUp(self):
        self.response = receipt()
        self.plan = plan_for(self.response)

    def test_exact_binding_preserves_two_facts_and_relationship(self):
        result = handoff.bind(self.plan, self.response)
        self.assertEqual([m['factual_verdict'] for m in result['mentions']], ['SUPPORTED', 'SUPPORTED'])
        self.assertEqual([m['engine_statement_id'] for m in result['mentions']], ['C1', 'C2'])
        self.assertEqual(result['relationships'][0]['mention_ids'], ['post:C1', 'post:C2'])
        self.assertEqual(result['relationships'][0]['factual_gate'], 'passed')
        self.assertEqual(result['relationships'][0]['ere_status'], 'completed')
        self.assertEqual(result['engine_only_statements'], [])

    def test_inputs_and_raw_receipt_are_unchanged(self):
        before_plan, before_response = deepcopy(self.plan), deepcopy(self.response)
        result = handoff.bind(self.plan, self.response)
        result['mentions'][0]['evidence']['verdict'] = 'REFUTED'
        result['relationships'][0]['assessment']['ere_status'] = 'error'
        self.assertEqual(self.plan, before_plan)
        self.assertEqual(self.response, before_response)

    def test_same_text_different_offset_does_not_match(self):
        self.plan['mentions'][0]['start'] += 1
        result = handoff.bind(self.plan, self.response)
        self.assertEqual(result['mentions'][0]['binding_status'], 'unresolved_exact_span_mismatch')
        self.assertIsNone(result['mentions'][0]['factual_verdict'])
        self.assertEqual(result['mentions'][1]['factual_verdict'], 'SUPPORTED')
        self.assertEqual([s['id'] for s in result['engine_only_statements']], ['C1'])
        self.assertEqual(result['relationships'][0]['ere_status'], 'withheld')

    def test_same_offset_similar_text_does_not_match(self):
        self.plan['mentions'][0]['text'] = self.plan['mentions'][0]['text'].lower()
        result = handoff.bind(self.plan, self.response)
        self.assertEqual(result['mentions'][0]['binding_status'], 'unresolved_exact_span_mismatch')

    def test_mention_order_is_not_used_as_join(self):
        self.plan['mentions'].reverse()
        result = handoff.bind(self.plan, self.response)
        self.assertEqual([m['engine_statement_id'] for m in result['mentions']], ['C2', 'C1'])
        self.assertEqual(result['mentions'][0]['evidence']['claim']['series_id'], 'UNRATE')

    def test_local_c1_ids_remain_scoped_to_distinct_sources(self):
        first = handoff.bind(self.plan, self.response)
        other = new_analysis(self.response, 'other-source-analysis')
        second = handoff.bind(plan_for(other, 'c1', 'Second author'), other)
        self.assertEqual(first['mentions'][0]['engine_statement_id'], second['mentions'][0]['engine_statement_id'])
        self.assertNotEqual(first['mentions'][0]['id'], second['mentions'][0]['id'])
        self.assertNotEqual(first['mentions'][0]['evidence_ref'], second['mentions'][0]['evidence_ref'])
        self.assertEqual(second['mentions'][0]['evidence_ref']['source_id'], 'c1')

    def test_held_required_statement_cannot_import_ere(self):
        self.plan['mentions'][0]['routing_status'] = 'held_endorsement'
        result = handoff.bind(self.plan, self.response)
        self.assertIsNone(result['mentions'][0]['factual_verdict'])
        self.assertEqual(result['mentions'][1]['factual_verdict'], 'SUPPORTED')
        rel = result['relationships'][0]
        self.assertEqual(rel['binding_status'], 'held_unbound_required_statement')
        self.assertIsNone(rel['assessment'])
        self.assertIsNone(rel['factual_gate'])
        self.assertEqual(rel['ere_status'], 'withheld')
        self.assertEqual(self.response['relationships'][0]['ere_status'], 'completed')

    def test_no_response_preserves_explicit_not_submitted(self):
        result = handoff.bind(self.plan)
        self.assertEqual([m['binding_status'] for m in result['mentions']], ['not_submitted'] * 2)
        self.assertEqual(result['relationships'], [])

    def test_provider_error_is_not_a_refutation(self):
        result = handoff.bind(self.plan, error={'type': 'TimeoutError'})
        self.assertEqual(result['error']['type'], 'TimeoutError')
        self.assertTrue(all(m['binding_status'] == 'engine_error' and m['factual_verdict'] is None
                            for m in result['mentions']))

    def test_wrong_source_text_rejected(self):
        self.plan['text'] += ' Different source.'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_wrong_reference_date_rejected(self):
        self.plan['request']['reference_date'] = '2020-01-01'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_wrong_time_zone_rejected(self):
        self.plan['request']['time_zone'] = 'Asia/Jerusalem'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_nonlive_response_rejected(self):
        self.response['execution_mode'] = 'fixture'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_malformed_response_schema_rejected(self):
        self.response['invented_extra_field'] = True
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_unknown_or_legacy_contract_version_rejected(self):
        for version in ('unknown', '0.9.0', None):
            with self.subTest(version=version):
                response = deepcopy(self.response)
                response['schema_version'] = version
                with self.assertRaisesRegex(ValueError, '0.10.0'):
                    handoff.bind(self.plan, response)

    def test_missing_execution_rejected(self):
        self.response['executions'].pop()
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_orphan_result_rejected(self):
        self.response['claim_results'][0]['claim']['claim_id'] = 'C999'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)

    def test_invalid_ere_gate_rejected(self):
        self.response['relationships'][0]['gate'] = 'failed'
        with self.assertRaises(ValueError):
            handoff.bind(self.plan, self.response)


class RoutingPolicyTests(unittest.TestCase):
    def test_uncertain_stance_does_not_decide_fact_eligibility(self):
        item, claim = policy_item()
        self.assertEqual(handoff.policy(item, claim), 'candidate_for_engine')

    def test_reported_rejected_unclear_endorsements_held(self):
        for endorsement in ('reported', 'rejected', 'unclear'):
            with self.subTest(endorsement=endorsement):
                item, claim = policy_item()
                claim['endorsement'] = endorsement
                self.assertEqual(handoff.policy(item, claim), 'held_endorsement')

    def test_other_or_unclear_ownership_held(self):
        for attribution, owner in (('quoted_other', 'post'), ('unclear', 'unknown'), ('self', 'other')):
            with self.subTest(attribution=attribution, owner=owner):
                item, claim = policy_item()
                claim['attribution'], claim['attributed_source_id'] = attribution, owner
                self.assertEqual(handoff.policy(item, claim), 'held_attribution')

    def test_low_ownership_or_endorsement_probability_held(self):
        for field in ('owner_1', 'endorsement_1'):
            with self.subTest(field=field):
                item, claim = policy_item()
                item['decisions']['attributes'][field]['probability'] = .64
                self.assertEqual(handoff.policy(item, claim), 'held_low_ownership_confidence')

    def test_absent_ownership_decision_is_held(self):
        item, claim = policy_item()
        item['decisions']['attributes'].pop('owner_1')
        self.assertEqual(handoff.policy(item, claim), 'held_low_ownership_confidence')

    def test_exact_threshold_is_inclusive(self):
        item, claim = policy_item()
        item['decisions']['attributes']['owner_1']['probability'] = .65
        self.assertEqual(handoff.policy(item, claim), 'candidate_for_engine')

    def test_payload_does_not_include_expected_labels_author_or_stance(self):
        discussion = {'reference_date': '2026-11-19', 'time_zone': 'UTC', 'expected': 'SECRET_LABEL'}
        item = {'text': 'UNRATE fell from May 2020 to June 2020.', 'author': 'Someone', 'stance': 'refutes',
                'expected': {'factual_verdict': 'SECRET_LABEL'}}
        body = handoff.request_payload(discussion, item)
        self.assertEqual(set(body), {'text', 'input_type', 'reference_date', 'time_zone'})
        self.assertNotIn('SECRET_LABEL', json.dumps(body))

    def test_padded_source_rejected_instead_of_silent_offset_change(self):
        for text in (' leading', 'trailing ', '\nnewlines\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                handoff.request_payload({'reference_date': '2026-11-19', 'time_zone': 'UTC'}, {'text': text})


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.response = receipt()
        self.plan = plan_for(self.response)

    def test_same_analysis_cannot_be_called_independent_comparison(self):
        with self.assertRaises(ValueError):
            handoff.compare(self.plan, self.response, deepcopy(self.response))

    def test_distinct_analyses_with_same_facts_compare_equal(self):
        result = handoff.compare(self.plan, self.response, new_analysis(self.response))
        self.assertTrue(result['distinct_analysis_ids'])
        self.assertTrue(result['facts_equal'])
        self.assertTrue(result['extraction_equal'])
        self.assertTrue(result['relationship_states_equal'])
        self.assertEqual(result['comparison_kind'], 'decisive_facts')
        self.assertEqual(result['decisive_result_count'], 2)

    def test_identical_abstentions_are_not_decisive_fact_parity(self):
        response = deepcopy(self.response)
        response['claim_results'] = []
        response['argument']['links'] = []
        response['relationships'] = []
        for execution in response['executions']:
            execution.update(status='needs_clarification', result_id=None,
                             reason='Offline fixture: interpretation requires clarification.')
        result = handoff.compare(self.plan, response, new_analysis(response))
        self.assertTrue(result['facts_equal'])
        self.assertEqual(result['comparison_kind'], 'abstention_or_no_result')
        self.assertEqual(result['decisive_result_count'], 0)
        self.assertEqual(result['numerical_result_count'], 0)

    def test_relationship_signature_preserves_premise_conclusion_direction(self):
        reverse = deepcopy(self.response)
        link = reverse['argument']['links'][0]
        link['premise_ids'], link['conclusion_id'] = [link['conclusion_id']], link['premise_ids'][0]
        self.assertEqual(handoff.factual_signature(self.response), handoff.factual_signature(reverse))
        self.assertNotEqual(handoff.relationship_signature(self.response), handoff.relationship_signature(reverse))

    def test_relationship_signature_preserves_metric_window_and_report_identity(self):
        mutations = (
            lambda r: r['relationships'][0]['ere_request']['predictor'].update(series_id='PAYEMS'),
            lambda r: r['relationships'][0]['ere_request']['claim_window'].update(start='2020-04-01'),
            lambda r: r['relationships'][0]['ere_response']['result'].update(report_sha256='different-report'),
        )
        signature = handoff.relationship_signature(self.response)
        for index, change in enumerate(mutations):
            with self.subTest(change=index):
                other = deepcopy(self.response)
                change(other)
                self.assertNotEqual(signature, handoff.relationship_signature(other))

    def test_relationship_signature_ignores_transport_analysis_id(self):
        self.assertEqual(handoff.relationship_signature(self.response),
                         handoff.relationship_signature(new_analysis(self.response)))

    def test_signature_ignores_transport_and_acquisition_identifiers(self):
        other = new_analysis(self.response)
        other['time_context']['analyzed_at'] = '2026-11-19T22:00:00Z'
        for result in other['claim_results']:
            for observation in result['observations']:
                observation['observation_id'] += '-new'
                observation['acquired_at'] = '2026-11-19T22:00:00Z'
        self.assertEqual(handoff.factual_signature(self.response), handoff.factual_signature(other))

    def test_signature_detects_verdict_check_observation_and_calculation_changes(self):
        changes = (
            lambda r: r['claim_results'][0].update(verdict='REFUTED'),
            lambda r: r['claim_results'][0]['claim']['verification_check'].update(quantity='2'),
            lambda r: r['claim_results'][0]['observations'][0].update(value='1'),
            lambda r: r['claim_results'][0]['calculation'].update(result='123'),
            lambda r: r['claim_results'][0]['observations'][0].update(vintage_date='2020-01-01'),
        )
        original = handoff.factual_signature(self.response)
        for index, change in enumerate(changes):
            with self.subTest(change=index):
                other = deepcopy(self.response)
                change(other)
                self.assertNotEqual(original, handoff.factual_signature(other))

    def test_signature_does_not_depend_on_result_or_execution_list_order(self):
        other = deepcopy(self.response)
        other['claim_results'].reverse()
        other['executions'].reverse()
        self.assertEqual(handoff.factual_signature(self.response), handoff.factual_signature(other))


class DisplayTests(unittest.TestCase):
    def test_stance_and_truth_have_separate_columns(self):
        response = receipt()
        plan = plan_for(response)
        plan['comment_stance'] = 'refutes'
        report = handoff.render_report('OFFLINE-TEST', [handoff.bind(plan, response)])
        self.assertIn('| Comment stance | Mention / content stance | Factual verdict |', report)
        self.assertIn('| refutes |', report)
        self.assertIn('| SUPPORTED |', report)
        self.assertIn('does not prove causation', report)

    def test_partial_classification_and_unresolved_mapping_remain_visible(self):
        response = receipt()
        plan = plan_for(response)
        plan['classifier_status'] = 'partial'
        plan['mentions'][0]['start'] += 1
        report = handoff.render_report('OFFLINE-TEST', [handoff.bind(plan, response)])
        self.assertIn('classifier partial', report)
        self.assertIn('unresolved_exact_span_mismatch', report)
        self.assertIn('withheld', report)

    def test_empty_source_kept_in_report(self):
        response = receipt()
        plan = plan_for(response)
        plan['mentions'] = []
        plan['route'] = False
        report = handoff.render_report('OFFLINE-TEST', [handoff.bind(plan)])
        self.assertIn('No extracted proposition', report)
        self.assertIn('No assertion routed', report)

    def test_user_table_markup_is_escaped(self):
        response = receipt()
        plan = plan_for(response, author='Name|with\nnewlines')
        report = handoff.render_report('OFFLINE-TEST', [handoff.bind(plan, response)])
        self.assertIn('Name\\|with newlines', report)


if __name__ == '__main__':
    unittest.main()
