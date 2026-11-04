import unittest
import settings
import semantic
from literal_dates import candidates
from model_extraction import normalize_quantity

def response(text, ids, overrides, arm='series', probabilities=None):
    settings.ARM=arm
    request=semantic.build_request(text,[{'series_id':x} for x in ids])
    defaults={'scope':'single','calculation':'compare_level','form':'compare','aggregation':'observation',
              'view0':'level','view1':'level','period_count':'two','metric0':ids[0],
              'relation':'higher','comparison_target':'p1','extract_p0_date':'d0','extract_p1_date':'d1'}
    defaults.update(overrides); answers={}
    if defaults.get('period_count')=='one': defaults['extract_p1_date']='none'
    for key,q in request['questions'].items():
        selected=defaults.get(key,'none' if 'none' in q['criteria'] else next(iter(q['criteria'])))
        assert selected in q['criteria'],(key,selected)
        prob=(probabilities or {}).get(key,1.0)
        others=[x for x in q['criteria'] if x!=selected]
        answers[key]={'type':'choice','choice':selected,'confidence':1.0,
                      'probabilities':{x:prob if x==selected else (1-prob)/len(others) for x in q['criteria']}}
    return semantic.interpret_response({'answers':answers},request),request

class FixTests(unittest.TestCase):
    def test_signed_currency_preserves_sign_scale_precision(self):
        for source in ('-$37.00','$-37.00','−$37.00'):
            self.assertEqual(normalize_quantity(source)['quantity'],'-37.00')
        self.assertEqual(normalize_quantity('$2.50 million')['scale'],'1000000')

    def test_iso_date_whole_not_month_component(self):
        r,q=response('UNRATE increased from 1948-01-01 to 2024-06-01.',['UNRATE'],{})
        self.assertEqual(r['status'],'grounded')
        self.assertNotIn('extract_p0_month',q['questions'])
        self.assertEqual(r['prediction']['verification_check']['periods'],['1948-01','2024-06'])

    def test_source_order_and_comparison_target(self):
        r,_=response('UNRATE was higher in June 2024 than May 2024.',['UNRATE'],{'comparison_target':'p0'})
        self.assertEqual(r['prediction']['verification_check']['periods'],['2024-05','2024-06'])

    def test_shared_year_and_quarters(self):
        self.assertEqual([r['period'] for r in candidates('January to June 2020').values()],['2020-01','2020-06'])
        self.assertEqual([r['period'] for r in candidates('from the first to the second quarter of 2023').values()],['2023Q1','2023Q2'])

    def test_no_calendar_snapping_of_nonfirst_monthly_day(self):
        r,_=response('UNRATE rose from 2024-05-13 to 2024-06-14.',['UNRATE'],{})
        self.assertEqual(r['status'],'abstained')

    def test_missing_explicit_amount_never_becomes_sign_only(self):
        r,_=response('DCOILWTICO was about -$37 in April 2020.',['DCOILWTICO'],
            {'calculation':'value_level','period_count':'one','amount_comparator':'about','implicit_amount':'zero_below'})
        self.assertEqual(r['status'],'abstained')
        self.assertIn('explicit numeric amount',r['reason'])

    def test_reviewed_alternatives_only(self):
        settings.ARM='series'
        q=semantic.build_request('Consumer prices increased in June 2024.',[{'series_id':x} for x in ['CPIAUCSL','CPIAUCNS','RHORUSQ156N','RSAHORUSQ156S']])
        opts=q['state']['metric_options'].values()
        self.assertIn(['CPIAUCSL','CPIAUCNS'],[v['series'] for v in opts])
        self.assertNotIn(['RHORUSQ156N','RSAHORUSQ156S'],[v['series'] for v in opts])

    def test_low_semantic_selection_still_abstains(self):
        r,_=response('UNRATE rose from May 2024 to June 2024.',['UNRATE'],{},probabilities={'calculation':.60})
        self.assertEqual(r['status'],'abstained')

    def test_future_period_remains_rejected(self):
        r,_=response('UNRATE rose from May 2030 to June 2030.',['UNRATE'],{})
        self.assertEqual(r['status'],'abstained')

    def test_incompatible_percentage_points_still_rejected(self):
        text='CPIAUCSL rose 2 percentage points from May 2024 to June 2024.'
        settings.ARM='series';q=semantic.build_request(text,[{'series_id':'CPIAUCSL'}])
        amount=next(k for k,v in q['questions']['extract_quantity']['criteria'].items() if isinstance(v,dict) and v['text']=='2')
        r,_=response(text,['CPIAUCSL'],{'calculation':'change_level','change_direction':'increase',
            'change_baseline':'p0','amount_comparator':'measured','extract_quantity':amount,'extract_unit_concept':'percentage_points'})
        self.assertEqual(r['status'],'abstained')

if __name__=='__main__':unittest.main()
