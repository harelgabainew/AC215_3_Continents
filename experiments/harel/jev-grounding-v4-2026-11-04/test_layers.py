"""Test boundaries with supplied selections, independently of model accuracy."""
import unittest
from copy import deepcopy
from prepare import build_request
from operations import reference
from layers import decode,compile_frame,eligibility
from dataset import canonicalize_claim


def fixture(text,ids=('UNRATE',),overrides=None,weak=None):
    req=build_request(text,[{'series_id':s} for s in ids],reference())
    selected={'scope':'single','calculation':'compare_level','metric0':ids[0],'metric1':'none',
        'period_count':'two','relation':'higher','comparison_target':'p1',
        'extract_p0_date':'d0','extract_p1_date':'d1','definition_fit':'yes'}
    selected.update(overrides or {})
    if selected['period_count']=='one':selected['extract_p1_date']='none'
    answers={}
    for name,q in req['questions'].items():
        value=selected.get(name,'none' if 'none' in q['criteria'] else next(iter(q['criteria'])))
        assert value in q['criteria'],(name,value)
        p=.6 if name==weak else 1.;others=len(q['criteria'])-1
        answers[name]=dict(type='choice',choice=value,confidence=p,probabilities={k:p if k==value else (1-p)/others for k in q['criteria']})
    frame=decode({'answers':answers},req)
    compiled=compile_frame(frame,req)
    return req,frame,compiled,eligibility(compiled,frame,req)


class LayersTests(unittest.TestCase):
    def test_future_is_extracted_and_constructed_but_not_eligible(self):
        _,f,c,e=fixture('UNRATE rose from May 2037 to June 2037.')
        self.assertEqual(f['source_dates'],['2037-05','2037-06'])
        self.assertEqual(c['status'],'constructed');self.assertFalse(e['eligible'])
        self.assertIn('future',[x['kind'] for x in e['issues']])

    def test_nonfirst_monthly_day_is_preserved(self):
        _,f,c,e=fixture('UNRATE rose from May 13, 2020 to June 14, 2020.')
        self.assertEqual(c['claim']['verification_check']['periods'],['2020-05-13','2020-06-14'])
        self.assertEqual(c['status'],'constructed');self.assertFalse(e['eligible'])

    def test_confidence_does_not_erase_interpretation(self):
        _,f,c,e=fixture('UNRATE rose from May 2020 to June 2020.',weak='calculation')
        self.assertEqual(c['status'],'constructed');self.assertFalse(e['eligible'])
        self.assertEqual(c['weak_fields'],['calculation'])

    def test_definition_rejection_retains_schema(self):
        _,f,c,e=fixture('UNRATE rose from May 2020 to June 2020.',overrides={'definition_fit':'no'})
        self.assertEqual(c['status'],'constructed');self.assertFalse(e['eligible'])

    def test_reverse_mention_order_uses_target(self):
        _,_,c,e=fixture('UNRATE was higher in June 2020 than in May 2020.',overrides={'comparison_target':'p0'})
        self.assertEqual(c['claim']['verification_check']['periods'],['2020-05','2020-06'])
        self.assertTrue(e['eligible'])

    def test_cross_second_mentioned_target(self):
        _,_,c,e=fixture('DGS2 was lower than DGS10 on May 1, 2020.',ids=('DGS2','DGS10'),
            overrides={'metric1':'DGS10','period_count':'one','calculation':'cross_level','comparison_target':'p1','relation':'higher'})
        self.assertEqual(c['claim']['verification_check']['left']['series'],['DGS10'])
        self.assertEqual(c['claim']['verification_check']['right']['series'],['DGS2'])
        self.assertTrue(e['eligible'])

    def test_source_amount_cannot_be_silently_dropped(self):
        _,f,c,e=fixture('DCOILWTICO was about -$37 on May 1, 2020.',ids=('DCOILWTICO',),
            overrides={'period_count':'one','calculation':'value_level','implicit_amount':'zero_below'})
        self.assertEqual(c['status'],'unresolved_selection');self.assertFalse(e['eligible'])

    def test_forecast_ineligible_has_meaningful_canonical_predicate(self):
        _,_,c,e=fixture('UNRATE rose from May 2037 to June 2037.')
        self.assertEqual(canonicalize_claim(c['claim'])['readings'][0]['b']['dates'],['2037-06-01'])
        self.assertFalse(e['eligible'])

    def test_shared_contract_and_rules_are_given_to_model(self):
        req,_,_,_=fixture('UNRATE rose from May 2020 to June 2020.')
        self.assertEqual(req['state']['operational_reference']['operators_by_kind']['change'],['about','less','more'])
        self.assertTrue(req['state']['reviewed_metric_readings'])
        self.assertIn('verification_check',req['state']['operational_reference']['claim_schema']['properties'])

    def test_no_label_or_baseline_in_prompt(self):
        req,_,_,_=fixture('UNRATE rose from May 2020 to June 2020.')
        self.assertFalse({'expected','raw_expected','baseline','reference'} & req['state'].keys())

    def test_incompatible_unit_keeps_source_meaning(self):
        text='CPIAUCSL rose by more than 2.5 percentage points from May 2019 to June 2019.'
        req=build_request(text,[{'series_id':'CPIAUCSL'}],reference())
        amount=next(k for k,v in req['questions']['extract_quantity']['criteria'].items() if isinstance(v,dict) and v['text']=='2.5')
        _,f,c,e=fixture(text,ids=('CPIAUCSL',),overrides={'calculation':'change_level','change_direction':'increase',
            'change_baseline':'p0','amount_comparator':'gt','extract_quantity':amount,'extract_unit_concept':'percentage_points'})
        self.assertEqual(c['status'],'constructed');self.assertEqual(c['claim']['verification_check']['measure'],'pp')
        self.assertEqual(f['quantity'],'2.5');self.assertFalse(e['eligible'])

    def test_implausible_assertion_is_not_fact_checked(self):
        text='UNRATE was exactly 104.20% in May 2019.'
        req=build_request(text,[{'series_id':'UNRATE'}],reference())
        amount=next(k for k,v in req['questions']['extract_quantity']['criteria'].items() if isinstance(v,dict) and v['text']=='104.20%')
        _,f,c,e=fixture(text,overrides={'calculation':'value_level','period_count':'one','amount_comparator':'equal',
            'extract_quantity':amount,'extract_unit_concept':'relative_percent'})
        self.assertEqual(c['claim']['verification_check']['quantity'],'104.20')
        self.assertTrue(e['eligible'])


if __name__=='__main__':unittest.main()
