"""Offline source, scope, graph and scorer invariants; no provider calls."""
import json
from pathlib import Path
import unittest
from copy import deepcopy
from argument_schema import Argument
import extractor as ex
from evaluate import score

ROOT=Path(__file__).resolve().parents[3]


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.cases=json.loads((ROOT/'golden_dataset/arguments/v1.json').read_bytes())['cases']

    def test_fifty_unique_ids_texts_balanced_families(self):
        from collections import Counter
        self.assertEqual(len(self.cases),50)
        self.assertEqual(len({c['id'] for c in self.cases}),50)
        self.assertEqual(len({c['submitted_text'] for c in self.cases}),50)
        self.assertEqual(set(Counter(c['family'] for c in self.cases).values()),{5})

    def test_reference_spans_links_and_scoring(self):
        for c in self.cases:
            g=c['expected'];text=c['submitted_text']
            for s in g['statements']:self.assertEqual(text[s['start']:s['end']],s['text'])
            for l in g['links']:
                m=l['connective'];self.assertEqual(text[m['start']:m['end']],m['text'])
            if g['expected_limit_status']=='overflow':continue
            pred=Argument(submitted_text=text,status='partial',statements=g['statements'],links=g['links'],
                disjunction=g['disjunction'],coverage={},provenance={'source':'oracle test'}).model_dump(mode='json')
            self.assertTrue(score(c,{'prediction':pred})['graph_exact'])

    def test_reference_boundaries_available_in_source_tokens(self):
        for c in self.cases:
            ts=ex.tokens(c['submitted_text']);self.assertLessEqual(len(ts),ex.MAX_TOKENS)
            for s in c['expected']['statements']:
                self.assertIn(s['start'],{t['start'] for t in ts});self.assertIn(s['end'],{t['end'] for t in ts})

    def test_all_reference_link_options_representable(self):
        kinds={('asserted_inference','unspecified','positive'):'inference',('asserted_inference','causal','positive'):'causal',
            ('asserted_inference','causal','negative'):'causal_denied',('asserted_inference','predictive','positive'):'predictive',
            ('conditional','unspecified','positive'):'conditional',('contrast','unspecified','positive'):'contrast'}
        for c in self.cases:
            nodes=[{k:s[k] for k in ('id','text','start','end')} for s in c['expected']['statements']]
            for l in c['expected']['links']:
                target=next(s for s in nodes if s['id']==l['conclusion_id'])
                req=ex.link_request(c['submitted_text'],nodes,target)
                option='|'.join(l['premise_ids'])+'__'+kinds[(l['relation'],l['inference_kind'],l['polarity'])]
                self.assertIn(option,req['questions']['link']['criteria'])

    def test_raw_request_does_not_contain_expected(self):
        r=ex.count_request('Inflation rose. Unemployment fell.')
        self.assertNotIn('expected',r['state']);self.assertNotIn('statements',r['state'])

    def test_six_claim_question_bounds(self):
        c=self.cases[-2];s=c['expected']['statements']
        for n in s:
            r=ex.link_request(c['submitted_text'],s,n)
            self.assertLessEqual(len(r['questions']['link']['criteria']),255)

    def test_reversed_link_scores_wrong(self):
        c=self.cases[5];g=deepcopy(c['expected']);l=g['links'][0]
        l['premise_ids'],l['conclusion_id']=[l['conclusion_id']],l['premise_ids'][0]
        pred={'submitted_text':c['submitted_text'],'status':'partial','statements':g['statements'],'links':g['links'],
            'disjunction':[],'coverage':{},'uncertainties':[],'provenance':{}}
        self.assertFalse(score(c,{'prediction':pred})['graph_exact'])

    def test_invalid_span_rejected(self):
        c=self.cases[0];g=deepcopy(c['expected']);g['statements'][0]['end']-=1
        with self.assertRaises(ValueError):Argument(submitted_text=c['submitted_text'],status='partial',statements=g['statements'],links=[],disjunction=[],coverage={},provenance={})

    def test_dangling_id_rejected(self):
        c=self.cases[5];g=deepcopy(c['expected']);g['links'][0]['premise_ids']=['C99']
        with self.assertRaises(ValueError):Argument(submitted_text=c['submitted_text'],status='partial',statements=g['statements'],links=g['links'],disjunction=[],coverage={},provenance={})

    def test_conditional_assertion_error_is_scored(self):
        c=self.cases[25];g=deepcopy(c['expected']);g['statements'][0]['assertion_mode']='asserted'
        pred=Argument(submitted_text=c['submitted_text'],status='partial',statements=g['statements'],links=g['links'],disjunction=[],coverage={},provenance={}).model_dump(mode='json')
        self.assertFalse(score(c,{'prediction':pred})['graph_exact'])

    def test_overflow_preserves_entire_source(self):
        c=self.cases[-1];p=ex.limited(c['submitted_text'],'seven claims','raw')
        self.assertEqual(p['coverage']['unhandled_spans'][0]['text'],c['submitted_text'])
        self.assertTrue(score(c,{'prediction':p})['limit_correct'])

    def test_negated_causal_link_not_negated_propositions(self):
        c=self.cases[31];g=c['expected'];self.assertEqual(g['links'][0]['polarity'],'negative')
        self.assertFalse(any(s['negated'] for s in g['statements']))


if __name__=='__main__':unittest.main()
