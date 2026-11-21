import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_evaluation import ROOT, baseline, score, UnsupportedAudit


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = {s['id']: s for s in baseline.read(ROOT / 'configs/fred_catalog.json')['series']}
        cls.case = baseline.read(ROOT / 'golden_dataset/arguments/ms4-ere-regression.json')
        report = baseline.read(ROOT / 'docs/milestones/ms4/evidence/jev-baseline-2026-11-19/report.json')
        cls.response = next(c['response'] for c in report['cases'] if c['id'] == cls.case['id'])

    def test_closes_previous_unscored_gap(self):
        old = baseline.score(self.case, self.response, self.catalog)
        new = score(self.case, self.response, self.catalog)
        self.assertEqual(sum(x['passed'] is None for x in old['arithmetic']), 1)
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
        # Standalone positive control avoids an unrelated factual gate failure.
        cases, _ = baseline.load_cases()
        case = next(c for c in cases if c['id'] == 'EDGE-011')
        report = baseline.read(ROOT / 'docs/milestones/ms4/evidence/jev-baseline-2026-11-19/report.json')
        for reason in ('MISSING_OBSERVATIONS', 'INCONSISTENT_RETRIEVAL'):
            with self.subTest(reason=reason):
                response = copy.deepcopy(next(c['response'] for c in report['cases'] if c['id'] == case['id']))
                response['claim_results'][0].update(verdict='INSUFFICIENT_EVIDENCE', calculation=None,
                    reasons=[{'code': reason, 'message': 'Synthetic evidence/provenance abstention'}])
                result = score(case, response, self.catalog)
                self.assertFalse(result['evaluation_complete'])
                self.assertFalse(result['all_scored_checks_passed'])
                self.assertEqual(result['stage_failures']['verification'], [])
                self.assertEqual(result['arithmetic'][0]['passed'], None)
                self.assertEqual(result['arithmetic'][0]['unscored'], 'nondecisive_verdict_requires_evidence_review')

    def test_unsupported_auditor_cannot_count_as_complete(self):
        with patch('run_evaluation.audit', side_effect=UnsupportedAudit('synthetic unsupported operation')):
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


if __name__ == '__main__':
    unittest.main()
