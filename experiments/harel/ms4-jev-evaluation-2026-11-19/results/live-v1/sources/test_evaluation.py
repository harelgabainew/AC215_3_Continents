import copy
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_evaluation import ROOT, baseline, score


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


if __name__ == '__main__':
    unittest.main()
