import pytest
from ground_resolved import resolve_context


def fixture():
    text='UNRATE rose from January 2015 to February 2015 and PAYEMS fell during the same period'
    first='UNRATE rose from January 2015 to February 2015';second='PAYEMS fell during the same period'
    a={'id':'C1','text':first,'start':0,'end':len(first),'date_context':'self','subject_context':'self'}
    b={'id':'C2','text':second,'start':text.index(second),'end':len(text),'date_context':'C1','subject_context':'self'}
    return {'submitted_text':text,'statements':[a,b]},b


def test_explicit_context_splice_keeps_source_evidence():
    argument,node=fixture()
    def call(request,tag):
        assert tag=='context_complete_dates'
        options=request['questions']['dates']['criteria']
        selected=next(k for k,v in options.items() if isinstance(v,dict) and v['text']=='from January 2015 to February 2015')
        return {'answers':{'dates':{'type':'choice','choice':selected,'probabilities':{k:float(k==selected) for k in options}}}}
    result=resolve_context(argument,node,call)
    assert result['query']=='PAYEMS fell from January 2015 to February 2015'
    evidence=result['source_context']['date']
    assert argument['submitted_text'][evidence['start']:evidence['end']]==evidence['text']
    assert result['original_text']==node['text']


def test_ambiguous_context_is_not_invented():
    argument,node=fixture()
    def call(request,tag):
        return {'answers':{'dates':{'type':'choice','choice':'none','probabilities':{k:float(k=='none') for k in request['questions']['dates']['criteria']}}}}
    result=resolve_context(argument,node,call)
    assert result['status']=='unresolved' and 'query' not in result


def test_explicit_own_context_makes_no_context_call():
    argument,node=fixture();node=dict(argument['statements'][0])
    result=resolve_context(argument,node,lambda *args:pytest.fail('Own dates do not require resolution'))
    assert result['query']==node['text'] and result['source_context']=={}
