# The evaluator cannot hide wrong percentages or skipped cases.
import copy
import unittest
from unittest.mock import patch

from scripts import evaluate_arguments as baseline
from scripts.evaluate_arguments import ROOT, UnsupportedAudit, score


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = {s['id']: s for s in baseline.read(ROOT / 'configs/fred_catalog.json')['series']}
        cls.case = baseline.read(ROOT / 'golden_dataset/arguments/ms4-ere-regression.json')
        cls.response = baseline.read(ROOT / 'tests/fixtures/jev/ms4-ere-response.json')

    def test_closes_previous_unscored_gap(self):
        new = score(self.case, self.response, self.catalog)
        self.assertEqual(sum(x['passed'] is None for x in new['arithmetic']), 0)
        self.assertTrue(new['all_scored_checks_passed'])
        self.assertTrue(new['evaluation_complete'])

    def test_wrong_percentage_result_fails(self):
        response = copy.deepcopy(self.response)
        response['claim_results'][0]['calculation']['result'] = '999'
        self.assertIn('C1', score(self.case, response, self.catalog)['stage_failures']['verification'])

    def test_relationship_outcome_enforced(self):
        case = copy.deepcopy(self.case)
        case['expected_relationships'] = [{'gate': 'failed'}]
        self.assertIn('annotated_relationship_outcome', score(case, self.response, self.catalog)['stage_failures']['routing'])

    def test_expected_execution_enforced(self):
        case = copy.deepcopy(self.case)
        case['expected_executions'] = {'C1': 'needs_clarification'}
        self.assertIn('execution:C1', score(case, self.response, self.catalog)['stage_failures']['interpretation'])

    def test_request_has_no_labels(self):
        self.assertEqual(set(baseline.request_payload(self.case)), {'text', 'input_type', 'reference_date', 'time_zone'})

    def test_nondecisive_verdict_remains_unscored_not_arithmetic_failure(self):
        case = copy.deepcopy(self.case)
        case.pop('expected_ere', None)
        for reason in ('MISSING_OBSERVATIONS', 'INCONSISTENT_RETRIEVAL'):
            with self.subTest(reason=reason):
                response = copy.deepcopy(self.response)
                response['relationships'][0].update(gate='unresolved', ere_status='blocked')
                response['claim_results'][0].update(verdict='INSUFFICIENT_EVIDENCE', calculation=None,
                    reasons=[{'code': reason, 'message': 'Synthetic evidence/provenance abstention'}])
                result = score(case, response, self.catalog)
                self.assertFalse(result['evaluation_complete'])
                self.assertFalse(result['all_scored_checks_passed'])
                self.assertEqual(result['stage_failures']['verification'], [])
                self.assertEqual(result['arithmetic'][0]['passed'], None)
                self.assertEqual(result['arithmetic'][0]['unscored'], 'nondecisive_verdict_requires_evidence_review')

    def test_unsupported_auditor_cannot_count_as_complete(self):
        with patch('scripts.evaluate_arguments.audit', side_effect=UnsupportedAudit('synthetic unsupported operation')):
            result = score(self.case, self.response, self.catalog)
        self.assertFalse(result['evaluation_complete'])
        self.assertFalse(result['all_scored_checks_passed'])
        self.assertEqual(result['stage_failures']['verification'], [])

    def test_duplicate_relationship_fails(self):
        response = copy.deepcopy(self.response)
        response['relationships'].append(copy.deepcopy(response['relationships'][0]))
        result = score(self.case, response, self.catalog)
        self.assertIn('duplicate_relationship_assessment', result['stage_failures']['routing'])
        self.assertFalse(result['all_scored_checks_passed'])

    def test_relationship_requires_exact_graph_statement_membership(self):
        for required in (['C2'], ['C1', 'C2', 'C2'], ['C1', 'UNKNOWN']):
            with self.subTest(required=required):
                response = copy.deepcopy(self.response)
                response['relationships'][0]['required_statement_ids'] = required
                result = score(self.case, response, self.catalog)
                self.assertIn('relationship_required_statements:L1', result['stage_failures']['routing'])
                self.assertFalse(result['all_scored_checks_passed'])

    def test_relationship_required_order_does_not_matter(self):
        response = copy.deepcopy(self.response)
        response['relationships'][0]['required_statement_ids'].reverse()
        self.assertTrue(score(self.case, response, self.catalog)['all_scored_checks_passed'])

    def test_result_reference_missing_or_wrong(self):
        for result_id in (None, 'MISSING', 'C2'):
            with self.subTest(result_id=result_id):
                response = copy.deepcopy(self.response)
                response['executions'][0]['result_id'] = result_id
                result = score(self.case, response, self.catalog)
                self.assertTrue(result['stage_failures']['routing'])
                self.assertFalse(result['all_scored_checks_passed'])

    def test_only_verified_execution_can_link_result(self):
        response = copy.deepcopy(self.response)
        response['executions'][0]['status'] = 'skipped'
        result = score(self.case, response, self.catalog)
        self.assertIn('execution_result_status:C1', result['stage_failures']['routing'])
        self.assertFalse(result['all_scored_checks_passed'])

    def test_resolved_text_must_match_linked_result(self):
        response = copy.deepcopy(self.response)
        response['executions'][0]['resolved_text'] = 'Different meaning'
        result = score(self.case, response, self.catalog)
        self.assertIn('execution_result_text:C1', result['stage_failures']['routing'])
        self.assertFalse(result['all_scored_checks_passed'])

    def test_passed_gate_requires_confident_complete_extraction(self):
        for field in ('uncertainties', 'coverage'):
            response = copy.deepcopy(self.response)
            if field == 'uncertainties':
                response['argument']['uncertainties'] = ['synthetic marker uncertainty']
            else:
                response['argument']['coverage']['model_assessment'] = 'partial'
            result = score(self.case, response, self.catalog)
            self.assertIn('gate_pass_without_resolved_structure', result['stage_failures']['routing'])
            self.assertFalse(result['all_scored_checks_passed'])

    def test_passed_gate_requires_in_scope_results(self):
        response = copy.deepcopy(self.response)
        response['claim_results'][0]['eligibility'] = 'ambiguous'
        self.assertIn('gate_pass_without_eligible_facts', score(self.case, response, self.catalog)['stage_failures']['routing'])

    def test_quantified_reference_is_checked(self):
        case = copy.deepcopy(self.case)
        check = self.response['claim_results'][0]['claim']['verification_check']
        case['grounding_references'] = {'C1': {'status': 'grounded',
            'series': check['left']['series'], 'transform': check['left']['transform'],
            'quantity': '999', 'direction': check['direction'], 'measure': check['measure'], 'scale': check['scale']}}
        self.assertIn('C1', score(case, self.response, self.catalog)['stage_failures']['interpretation'])

    def test_incomplete_counts_preserve_request_errors(self):
        with patch('scripts.evaluate_arguments.audit', side_effect=UnsupportedAudit('synthetic')):
            scored = score(self.case, self.response, self.catalog)
        summary = baseline.summarize([{'scores': scored}, {'error': 'HTTP_503'}])
        self.assertEqual(summary['attempted'], 2)
        self.assertEqual(summary['evaluation_incomplete_cases'], 2)
        self.assertEqual(summary['all_scored_checks_passed'], 0)


if __name__ == '__main__':
    unittest.main()
