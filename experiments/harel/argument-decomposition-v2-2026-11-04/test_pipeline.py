import json
from pathlib import Path
import pytest
import pipeline
from argument_schema import Argument

ROOT=Path(__file__).resolve().parents[3]


def test_edge_split_and_references():
    cases=json.loads((ROOT/'golden_dataset/arguments/edge-v1.json').read_bytes())['cases']
    assert len(cases)==len({c['id'] for c in cases})==50
    assert sum(c['split']=='reserved' for c in cases)==20
    assert sum(not c['expected']['statements'] for c in cases)==10
    for c in cases:
        for s in c['expected']['statements']:assert c['submitted_text'][s['start']:s['end']]==s['text']


def test_empty_does_not_call_provider_or_invent_claims():
    result=pipeline.run('',lambda *args:pytest.fail('Provider called for empty input'))
    assert result['status']=='no_claims' and result['statements']==[] and result['links']==[]


def test_zero_model_decision_is_not_overflow():
    def call(request,tag):
        assert tag=='count'
        return {'answers':{'count':{'type':'choice','choice':'0','probabilities':{k:float(k=='0') for k in request['questions']['count']['criteria']}}}}
    assert pipeline.run('Hello',call)['status']=='no_claims'


def test_trim_preserves_decimal_and_negation():
    text='“UNRATE did not exceed 3.5%.”'
    nodes=pipeline.clean(text,[dict(id='C1',text=text,start=0,end=len(text))])
    assert nodes[0]['text']=='UNRATE did not exceed 3.5%'
    assert text[nodes[0]['start']:nodes[0]['end']]==nodes[0]['text']


def test_overflow_retains_source():
    text=' '.join(['word']*241)
    result=pipeline.run(text,lambda *args:pytest.fail('Should reject before model'))
    assert result['status']=='overflow'
    assert result['coverage']['unhandled_spans'][0]['text']==text


def test_references_do_not_enter_runtime():
    source=Path(pipeline.__file__).read_text(encoding='utf-8')
    assert 'golden_dataset' not in source and 'grounding_references' not in source
