"""Actual per-statement RAG + two-call Jev, with source-linked context selection.

This runner never loads references. Native compilation is a separate offline step.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import re
from time import perf_counter
from dotenv import dotenv_values
from typesafe_sdk import TypeSafeClient,RetryPolicy
import pipeline

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
V3=HERE.with_name('jev-grounding-v3-2026-11-04');V2=HERE.with_name('jev-grounding-v2-2026-11-04')
sys.path.insert(0,str(V3));import semantic,settings
from explicit_ids import explicit_series_ids
from explicit_ids import REVIEWED_PATTERNS
from literal_dates import candidates as literal_dates
settings.ARM='series';settings.SEQUENTIAL=True
sys.path.insert(0,str(V2));import retrieval


def reviewed_mentions(text):
    rules=json.loads((ROOT/'configs/metric_phrases.json').read_bytes());hits=[]
    for rule in rules:
        for m in re.finditer(r'(?<!\w)(?:'+rule['pattern']+r')(?!\w)',text,re.I):hits.append((m.start(),m.end(),rule))
    accepted=[]
    for a,b,rule in sorted(hits,key=lambda h:(-(h[1]-h[0]),h[0])):
        if not any(a<y and b>x for x,y,_ in accepted):accepted.append((a,b,rule))
    return [{'text':text[a:b],'start':a,'end':b,'reading':rule} for a,b,rule in sorted(accepted)]


def resolve_context(argument,node,call):
    by={s['id']:s for s in argument['statements']};references={}
    for kind in ('date','subject'):
        ref=node[kind+'_context']
        if ref in ('self','none'):continue
        if ref=='unresolved':return {'status':'unresolved','reason':kind+' reference ambiguous'}
        source=by[ref] if ref in by else {'text':argument['submitted_text'],'start':0}
        if kind=='date':
            hits=list(literal_dates(source['text']).values());phrases={}
            for i,a in enumerate(hits):
                for b in hits[i:]:
                    begin=a['start'];prefix=re.search(r'(?i)\b(?:from|between|in|during)\s+$',source['text'][:begin])
                    if prefix:begin=prefix.start()
                    phrases[f'phrase{len(phrases)}']={'text':source['text'][begin:b['end']],'start':begin,'end':b['end']}
            if phrases and len(phrases)<255:
                options={**phrases,'none':'No explicit unambiguous inherited date/range in source'}
                request={'state':{'target':node['text'],'source':source['text'],'argument':argument['submitted_text']},'questions':{
                    'dates':pipeline.v1.choice('Which complete verbatim date phrase supplies the date context explicitly referenced by the target? For same period/interval inherit the FULL range (both endpoints) from its named antecedent, not just one endpoint. Shared leading dates govern their clauses. Never choose dates from an unrelated clause.',options)}}
                d=pipeline.v1.picked(call(request,'context_complete_dates'),request)['dates']
                if d['choice']=='none' or d['probability']<.65:return {'status':'unresolved','reason':'Complete inherited date phrase unresolved'}
                phrase=phrases[d['choice']];references[kind]={'text':phrase['text'],'start':source['start']+phrase['start'],'end':source['start']+phrase['end'],'reference':ref}
                continue
        ts=pipeline.v1.tokens(source['text'])
        options={t['id']:{'text':t['text'],'start':t['start'],'end':t['end']} for t in ts};options['none']='Cannot resolve this reference from explicit source evidence'
        question=f'For the target {node["text"]!r}, locate the exact inherited {kind} phrase in the supplied source. For dates copy only the date/range phrase, including both endpoints if present; exclude the source subject/predicate. For subject copy only the economic metric name or explicit series ID, not dates or verbs. Do not infer context merely because information is nearby. '
        request={'state':{'target':node,'source_reference':source['text'],'argument':argument['submitted_text']},'questions':{
            'start':pipeline.v1.choice(question+'First token of that phrase?',options),
            'end':pipeline.v1.choice(question+'Last token of that phrase?',options)}}
        d=pipeline.v1.picked(call(request,'context_'+kind),request)
        if any(v['choice']=='none' for v in d.values()):return {'status':'unresolved','reason':kind+' span unresolved'}
        lookup={t['id']:t for t in ts};a=lookup[d['start']['choice']]['start'];b=lookup[d['end']['choice']]['end']
        if a>=b:return {'status':'unresolved','reason':'Invalid inherited span'}
        quote=source['text'][a:b];trimmed=quote.strip(pipeline.TRIM);a+=len(quote)-len(quote.lstrip(pipeline.TRIM));b=a+len(trimmed)
        references[kind]={'text':trimmed,'start':source['start']+a,'end':source['start']+b,'reference':ref}
        assert argument['submitted_text'][references[kind]['start']:references[kind]['end']]==trimmed
        if any(v['probability']<.65 for v in d.values()):
            check={'state':{'target':node['text'],'source':source['text'],'proposed_inherited_phrase':trimmed},'questions':{
                'faithful':pipeline.v1.choice('Does the proposed phrase faithfully supply the explicitly referenced '+kind+' for this target? It must include every needed date endpoint or the complete subject, with no invented information. Optional boundary words such as from/between do not change the dates. If the reference itself is ambiguous or the phrase omits needed data, choose no.',{'yes':'Explicit reference and complete faithful phrase.','no':'Missing/ambiguous reference or incomplete/incorrect phrase.'})}}
            answer=pipeline.v1.picked(call(check,'confirm_context_'+kind),check)['faithful']
            if answer['choice']!='yes' or answer['probability']<.65:return {'status':'unresolved','reason':'Context confirmation failed'}
    query=node['text'];rewrites=[]
    if 'subject' in references:
        subject=references['subject']['text'];pronoun=re.match(r'(?i)^(?:it|they|this series|that series)\b',query)
        query=subject+query[pronoun.end():] if pronoun else subject+' '+query
        rewrites.append('Replace explicit anaphoric/missing subject with model-selected source subject')
    if 'date' in references:
        phrase=references['date']['text']
        match=re.search(r'(?i)\b(?:(?:during|over|in|for)\s+)?(?:the\s+)?same\s+(?:period|interval|time frame)\b',query)
        query=query[:match.start()]+phrase+query[match.end():] if match else query+' '+phrase
        rewrites.append('Replace explicit date anaphor or append shared date phrase selected from source')
    for evidence in references.values():assert argument['submitted_text'][evidence['start']:evidence['end']]==evidence['text']
    return {'status':'resolved','query':query,'source_context':references,'rendering_steps':rewrites,'original_text':node['text']}


def main():
    p=argparse.ArgumentParser();p.add_argument('--graphs',nargs='+',required=True);p.add_argument('--tag',required=True);args=p.parse_args()
    out=HERE/'runs'/args.tag;out.mkdir(parents=True,exist_ok=False)
    tasks=[];graph_sources={}
    for name in args.graphs:
        source=HERE/'runs'/name/'results.json';graph_sources[name]=hashlib.sha256(source.read_bytes()).hexdigest()
        for r in json.loads(source.read_bytes())['results']:
            if r['prediction'] and r['prediction']['status'] not in ('overflow','error'):
                tasks.extend((r['id'],r['prediction'],s) for s in r['prediction']['statements'])
    ready=retrieval.service_ready();key=dotenv_values(ROOT/'.env').get('JEV_API_KEY');assert key
    protocol={'started_at_utc':datetime.now(timezone.utc).isoformat(),'graph_sources':graph_sources,'rag_ready':ready,
        'rag_local_provenance':retrieval.local_provenance(),'model':pipeline.MODEL,'top_k':10,'arms':['frozen','targeted'],
        'source_sha256':{f.name:hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in HERE.glob('*.py')},
        'reference_date':'2026-10-18','variant':'reviewed_metric_definitions_and_retrieval_alternatives',
        'metric_rules_sha256':hashlib.sha256((ROOT/'configs/metric_phrases.json').read_bytes()).hexdigest(),
        'schema_reference_corrections_sha256':hashlib.sha256((ROOT/'golden_dataset/arguments/edge-reference-corrections-v1.json').read_bytes()).hexdigest()}
    (out/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n',encoding='utf-8')
    def work(task):
        cid,argument,node=task;stages=[];start=perf_counter()
        row={'id':cid+':'+node['id'],'argument_id':cid,'statement':node,'source_argument':argument['submitted_text'],'stages':stages}
        def call(request,tag):
            with TypeSafeClient(api_key=key,base_url='https://api.typesafe.ai',model=pipeline.MODEL,timeout=30,retry=RetryPolicy(max_retries=0)) as client:
                response=client.system_one(**request).model_dump(mode='json')
            stages.append({'stage':tag,'request':request,'response':response});assert response['model']==pipeline.MODEL
            return response
        try:
            if node['assertion_mode']!='asserted' or node['statement_type']!='historical_numeric':row.update(status='skipped_scope_or_type')
            elif node['negated']:row.update(status='abstained',reason='Logical negation is not silently converted to an opposite comparison')
            else:
                context=resolve_context(argument,node,call);row['context_resolution']=context
                if context['status']!='resolved':row.update(status='abstained',reason=context['reason'])
                else:
                    query=context['query'];retrieved=retrieval.retrieve(query,top_k=10);row['retrieval']=retrieved
                    candidates=list(retrieved['candidate_context']);seen={c['series_id'] for c in candidates};extras=[]
                    explicit=set(explicit_series_ids(query,semantic.catalog()))
                    for m in re.finditer(r'\b[A-Z][A-Z0-9_]+\b',query):
                        if m[0] in semantic.catalog() and not any(x.start()<=m.start() and x.end()>m.end() for pattern in REVIEWED_PATTERNS for x in pattern.finditer(query)):explicit.add(m[0])
                    mentions=reviewed_mentions(query)
                    for mention in mentions:explicit.update(mention['reading']['series'])
                    for sid in sorted(explicit):
                        if sid in seen:continue
                        extra=retrieval.retrieve(sid,top_k=5);extras.append(extra)
                        for candidate in extra['candidate_context']:
                            if candidate['series_id']==sid and sid not in seen:candidates.append(candidate);seen.add(sid)
                    row['retrieval']['source_explicit_searches']=extras
                    row['retrieval']['unaugmented_candidate_context']=retrieved['candidate_context']
                    row['retrieval']['candidate_context']=candidates
                    row['retrieval']['reviewed_phrase_matches']=mentions
                    row['retrieval']['augmentation_mode']='Source explicit IDs plus reviewed phrase definitions; added series actually fetched through RAG. Never golden-label injection.'
                    row['arms']={}
                    for arm in ('frozen','targeted'):
                        request=semantic.build_request(query,candidates)
                        request['state']['reviewed_project_metric_conventions']=mentions
                        for q in request['questions'].values():
                            q['instructions']='Apply the project metric conventions in state.reviewed_project_metric_conventions ONLY if the FULL user definition matches: preserve country, population, frequency and other qualifiers. Bare inflation uses the specified CPI alternatives with yoy transformation; a CPI level is not inflation. A reviewed alternatives list means retain those unresolved readings together; do not arbitrarily pick one. Longer phrase matches supersede generic substrings. These conventions never license dropping extra qualifiers or substituting a subgroup with the general population. '+q['instructions']
                        if arm=='targeted':
                            request['state'].update(original_argument=argument['submitted_text'],focus_statement=node,explicit_context=context['source_context'])
                            for q in request['questions'].values():
                                q['instructions']='Populate ONLY the target claim in state.claim. Other clauses in original_argument are context, never additional operands or extra claims. Bracketed inherited context supplies explicitly linked source information for this same target; it is not a second assertion. '+q['instructions']
                        first_keys={'scope','metric0','metric1','period_count'}|{k for k in request['questions'] if k.startswith('extract_')}
                        first={'state':request['state'],'questions':{k:q for k,q in request['questions'].items() if k in first_keys}}
                        a=call(first,arm+'_source')
                        selected={k:{'choice':v['choice'],'selected_option':first['questions'][k]['criteria'][v['choice']],'probability':v['probabilities'][v['choice']]} for k,v in a['answers'].items()}
                        second={'state':{**request['state'],'resolved_source_selections':selected},'questions':{k:q for k,q in request['questions'].items() if k not in first_keys}}
                        b=call(second,arm+'_calculation')
                        selected_role=b['answers'].get('comparison_target')
                        if selected_role and selected_role['probabilities'][selected_role['choice']]<.65:
                            q=pipeline.v1.choice('Identify the TARGET operand described by higher/lower/unchanged, using the claim and resolved source periods. In rose/fell FROM A TO B, or rose/fell BETWEEN A AND B, the target is B (second mention). In A was lower/higher THAN B the target is A (first mention). For a cross-series comparison X below Y, the target is X (first metric). Equal comparisons may use either with consistent assembly. For a one-period threshold there is no comparison target.',{'p0':'First source-mentioned period/metric is the target.','p1':'Second source-mentioned period/metric is the target.','none':'No two-operand comparison or target unresolved.'})
                            check={'state':second['state'],'questions':{'comparison_target':q}}
                            corrected=call(check,arm+'_role_check')['answers']['comparison_target']
                            b={'model':b['model'],'answers':{**b['answers'],'comparison_target':corrected},'response_origin':'Local replacement of one role answer with separately recorded focused check; original response retained in stages.'}
                        row['arms'][arm]={'request':request,'response':{'model':pipeline.MODEL,'answers':{**a['answers'],**b['answers']},'response_origin':'Local merge of disjoint actual stage responses'}}
                    row['status']='received'
        except Exception as e:row.update(status='error',error=type(e).__name__+': '+str(e))
        row['latency_ms']=(perf_counter()-start)*1000
        content=json.dumps(row,ensure_ascii=False);assert key not in content
        (out/(row['id'].replace(':','-')+'.json')).write_text(content+'\n',encoding='utf-8')
        return row
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=[]
        for i,row in enumerate(pool.map(work,tasks),1):
            results.append(row)
            if i%10==0 or i==len(tasks):print(json.dumps({'tag':args.tag,'completed':i,'total':len(tasks),'errors':sum(r['status']=='error' for r in results)}),flush=True)
    report={'protocol':protocol,'results':results}
    (out/'results.json').write_text(json.dumps(report,ensure_ascii=False)+'\n',encoding='utf-8')


if __name__=='__main__':main()
