"""New variants; frozen v1 is imported without modification. No labels accepted."""
from copy import deepcopy
import importlib.util
from itertools import combinations
from pathlib import Path
import re
from argument_schema import Argument

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('frozen_argument_v1',HERE.with_name('argument-decomposition-2026-11-04')/'extractor.py')
v1=importlib.util.module_from_spec(spec);spec.loader.exec_module(v1)
MODEL=v1.MODEL
TRIM=' \t\r\n.,;:"“”‘’'


def clean(text,nodes):
    for n in nodes:
        a,b=n['start'],n['end']
        while a<b and text[a] in TRIM:a+=1
        while b>a and text[b-1] in TRIM:b-=1
        if b<=a:raise ValueError('Empty source after boundary normalization')
        n.update(start=a,end=b,text=text[a:b])
    return nodes


def run(text,call,arm='focused'):
    review=arm=='reviewed'
    if review:arm='refined'
    text=text.strip();uncertainties=[]
    def ask(request,tag):
        decisions=v1.picked(call(request,tag),request)
        uncertainties.extend(tag+':'+k for k,d in decisions.items() if d['probability']<.65)
        return decisions
    if len(text)>8000 or len(v1.tokens(text))>240:return v1.limited(text,'Input exceeds bounded transport/token limit','raw')
    if not text:
        count='0'
    else:
        request=v1.count_request(text)
        if arm!='baseline':
            request['questions']['count']['instructions']+=' A question, request, greeting, bare series identifier or bare dates alone asserts no proposition: select 0. Count distinct predicates, not numbers, date endpoints or metrics inside one direct comparison. UNRATE above FEDFUNDS in June is ONE proposition. UNRATE rose and PAYEMS fell contains TWO. Do not invent a second assertion to fill a slot.'
        count=ask(request,'count')['count']['choice']
    if count=='overflow':return v1.limited(text,'Model reported more than six propositions','raw')
    count=int(count)
    if not count:
        if arm=='baseline':return v1.limited(text,'No propositions selected','raw')
        return Argument(submitted_text=text,status='no_claims',statements=[],links=[],disjunction=[],
            coverage={'completeness_certified':False,'reason':'No asserted or hypothetical economic proposition selected','unhandled_text':text},
            provenance={'model':MODEL,'adapter':arm}).model_dump(mode='json')
    request=v1.span_request(text,count)
    if arm in ('focused','sequential','refined'):
        for q in request['questions'].values():
            q['instructions']+=' An explicit leading date attached to just this proposition belongs INSIDE its span (In June 2020, X rose). Keep a shared leading date outside only when it governs multiple propositions. Preserve missing subjects as references; do not copy words into the span.'
    if arm=='sequential':
        decisions={};previous=0;ts={t['id']:t for t in v1.tokens(text)}
        for i in range(1,count+1):
            sq=deepcopy(request['questions'][f'start_{i}'])
            sq['criteria']={k:v for k,v in sq['criteria'].items() if k=='unresolved' or ts[k]['start']>=previous}
            start=ask({'state':request['state'],'questions':{f'start_{i}':sq}},f'start_{i}')[f'start_{i}']
            if start['choice']=='unresolved':raise ValueError('Unresolved start')
            eq=deepcopy(request['questions'][f'end_{i}'])
            eq['criteria']={k:v for k,v in eq['criteria'].items() if k=='unresolved' or ts[k]['end']>ts[start['choice']]['start']}
            end=ask({'state':{**request['state'],'selected_start':ts[start['choice']]},'questions':{f'end_{i}':eq}},f'end_{i}')[f'end_{i}']
            decisions.update({f'start_{i}':start,f'end_{i}':end})
            if end['choice']=='unresolved':raise ValueError('Unresolved end')
            previous=ts[end['choice']]['end']
    else:decisions=ask(request,'spans')
    nodes=v1.statements_from_spans(text,count,decisions)
    if arm!='baseline':clean(text,nodes)
    if arm in ('baseline','clean'):
        attrs=ask(v1.attribute_request(text,nodes),'attributes')
        links={s['id']:ask(v1.link_request(text,nodes,s),'link_'+s['id']) for s in nodes}
    else:
        original=v1.attribute_request(text,nodes);attrs={}
        for s in nodes:
            cid=s['id']
            questions={k:q for k,q in original['questions'].items() if k.startswith(cid+'_')}
            questions[cid+'_negated']=v1.choice(
                f'Focus ONLY on this exact clause: {s["text"]!r}. Does it contain an explicit denial of its predicate (did not rise, not above, never increased)? Preserve negation regardless of whether the clause is hypothetical or an OR alternative. A decline/fall is not logical negation. Negation of a connector (not because) outside this clause does not negate the clause.',
                {'yes':'Explicit denial: the clause says the predicate is NOT true.','no':'Affirmative predicate: no explicit denial within this clause.'})
            if arm=='refined':
                questions[cid+'_subject']['instructions']+=' If this exact clause starts with a verb and omits its subject, inherit the explicit subject of the preceding coordinated clause; select that clause ID, not self. A subject named only in a different clause is never self.'
            attrs.update(ask({'state':{**original['state'],'focus_statement':s},'questions':questions},'attributes_'+cid))
        attrs.update(ask({'state':original['state'],'questions':{k:q for k,q in original['questions'].items() if k in ('coverage','disjunction')}},'groups'))
        links={}
        for s in nodes:
            cid=s['id'];other=[x['id'] for x in nodes if x['id']!=cid]
            if arm=='refined':
                request=v1.link_request(text,nodes,s)
                request['state']['selected_attributes']=attrs
                request['questions']['link']['instructions']+=' For P or Q; either supports R, both P and Q form the disjunctive premise group. Generic therefore/consequently/reason for concluding describes inference, not causation. A reason to BELIEVE a proposition is not necessarily a CAUSE of the economic event. If the target is a future forecast and the connection is evidential support, choose predictive. Referencing earlier dates (same period) without an explicit argumentative connector is NOT contrast or support. Contrast is only when the text explicitly contrasts the two propositions, not whenever directions differ.'
                links[cid]=ask(request,'joint_relation_'+cid)
                continue
            options={'none':'No incoming inference, causal, conditional or contrast relation.','unresolved':'Multiple independent incoming groups or unclear premises.'}
            for n in range(1,len(other)+1):
                for group in combinations(other,n):options['|'.join(group)]={'source_propositions':list(group),'target':cid}
            state={**v1.base(text),'statements':nodes,'focus_conclusion':s,'selected_attributes':attrs}
            q=v1.choice(f'Which exact group of propositions is offered as the reason, cause, conditional antecedent, or contrasting observation for {cid}: {s["text"]!r}? For P or Q; either supports R, select BOTH P and Q as the disjunctive source group. For P and Q together imply R, select BOTH. For chains select immediate premises only. Do not add adjacent unrelated statements. Q because P points P to Q. Contrast points earlier to later. More than one independent incoming argument is unresolved.',options)
            premises=ask({'state':state,'questions':{'premises':q}},'premises_'+cid)['premises']
            if premises['choice'] in ('none','unresolved'):
                links[cid]={'link':premises,'marker':{'choice':'none','probability':1.0}};continue
            original_link=v1.link_request(text,nodes,s)
            criteria={
                'inference':'Conclusion is historical/present; an inference is asserted without explicit causation (therefore, hence, consequently, supports).',
                'causal':'The text explicitly claims a cause: because, caused, causing, as a result of. Therefore/consequently alone do not assert a causal mechanism.',
                'predictive':'Premises are offered as evidence for a FUTURE forecast conclusion, without explicit causal/conditional wording.',
                'conditional':'An if/then or counterfactual antecedent leads to a consequent; not actual event assertions.',
                'contrast':'Only a contrast is stated, such as but/whereas, without inferential support.',
                'causal_denied':'The asserted cause is explicitly DENIED, e.g. Q not because P.'}
            q=v1.choice(f'Classify the relation from selected premises {premises["choice"]} to target {cid}. Use the connective applying to THIS edge, not a because/therefore elsewhere in a chain. Explicit denied causation, conditionals and contrasts take precedence; otherwise an explicit cause is causal, support for a future conclusion is predictive, and remaining therefore-style support is unspecified inference.',criteria)
            d=ask({'state':{**state,'selected_premises':premises['choice']},'questions':{'kind':q,'marker':original_link['questions']['marker']}},'relation_'+cid)
            links[cid]={'link':{'choice':premises['choice']+'__'+d['kind']['choice'],'probability':min(premises['probability'],d['kind']['probability'])},'marker':d['marker']}
    result=v1.envelope(text,nodes,attrs,links,uncertainties,'raw')
    if review:
        for s in result['statements']:
            match=re.match(r'(?i)(?:this|which)\s+(?:caused|causes)\s+',s['text'])
            if match:
                s['start']+=match.end();s['text']=text[s['start']:s['end']]
        by={s['id']:s for s in result['statements']}
        for link in result['links']:
            if link['relation']!='asserted_inference':continue
            request={'state':{'argument':text,'premises':[by[x] for x in link['premise_ids']],
                'conclusion':by[link['conclusion_id']],'connective':link['connective']},'questions':{
                'kind':v1.choice('Classify ONLY the given premise-to-conclusion connection. Evidence for believing an outcome is not itself a cause of that outcome. therefore/consequently/reason for concluding/supports mean unspecified inference UNLESS this same edge explicitly says cause/because/as a result. A because on a DIFFERENT edge in the argument must not change this edge. Evidence for a future conclusion is predictive. Preserve explicit causal denial.',
                {'unspecified':'Inference without an explicit cause; target is historical/present.','causal':'Explicit cause/explanation (including explicitly denied cause) on this edge.','predictive':'Evidential support for a future forecast, without explicit causation.'})}}
            decision=ask(request,'review_'+link['id'])['kind']
            link['inference_kind']=decision['choice']
        # Rebuild outside spans after any deterministic connective-prefix removal.
        gaps=[];cursor=0
        for s in result['statements']:
            if cursor<s['start']:gaps.append(dict(text=text[cursor:s['start']],start=cursor,end=s['start']))
            cursor=s['end']
        if cursor<len(text):gaps.append(dict(text=text[cursor:],start=cursor,end=len(text)))
        result['coverage']['outside_statement_spans']=gaps
        result['uncertainties']=sorted(set(uncertainties))
        Argument.model_validate(result)
        arm='reviewed'
    result['provenance']['adapter']='argument-v2-'+arm
    return result
