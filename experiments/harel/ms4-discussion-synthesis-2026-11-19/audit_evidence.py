"""Offline audit of frozen discussion records and their real-provider receipts."""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess

from legacy_loader import HERE, ROOT, PREVIOUS, handoff, classifier
from record_builder import build_record, validate_record, canonical
from report_prompts import generation_view, source_ledger
from output_contract import expected_factual_statuses
from tests.argument_arithmetic import audit as arithmetic_audit, UnsupportedAudit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def within(base, name):
    target = (base / name).resolve()
    require(base.resolve() in target.parents, 'Manifest path escapes declared root')
    return target


def forbidden_annotations(value):
    if isinstance(value, dict):
        for key, child in value.items():
            require(key not in {'evaluation_only','review_criteria','expected_report_text','expected'} and not key.startswith('expected_'),
                    'Authored expectation key leaked into inference payload')
            forbidden_annotations(child)
    elif isinstance(value, list):
        for child in value:
            forbidden_annotations(child)


def differences(left, right, prefix=''):
    if type(left) is not type(right):
        return [prefix]
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return [prefix + ':keys']
        return [p for key in left for p in differences(left[key], right[key], prefix + '/' + key)]
    if isinstance(left, list):
        if len(left) != len(right):
            return [prefix + ':length']
        return [p for i, (a,b) in enumerate(zip(left,right)) for p in differences(a,b,prefix+'/'+str(i))]
    return [] if left == right else [prefix]


def replay_classifier(directory, discussion):
    paths = sorted((directory / 'jev').glob('*.request.json'))
    cursor, request_bytes = 0, 0
    usage = Counter()
    def replay(request, stage):
        nonlocal cursor, request_bytes
        require(cursor < len(paths), 'Replay requested an unrecorded provider call')
        path = paths[cursor]
        cursor += 1
        saved = read(path)
        forbidden_annotations(saved)
        require(set(saved) == {'stage','request'} and set(saved['request']) == {'state','questions'}, 'Malformed provider request')
        require(saved['stage'] == stage and canonical(saved['request']) == canonical(request),
                'Recorded provider request differs from reconstruction using only frozen input and prior choices')
        response = read(path.with_name(path.name.replace('.request.json','.response.json')))
        request_bytes += len(json.dumps(request).encode())
        usage.update({k:response.get('usage',{}).get(k,0) for k in ('input_tokens','output_tokens')})
        return response
    actual = classifier.classify(discussion, replay)
    require(cursor == len(paths), 'Extra provider calls remain after replay')
    require(canonical(actual) == canonical(read(directory/'classification.json')), 'Classifier decoder output differs from recorded output')
    require(len(list((directory/'jev').glob('*.response.json'))) == cursor, 'Provider response inventory differs')
    saved_usage = read(directory/'usage.json')
    require(saved_usage['calls'] == cursor and all(saved_usage[k] == usage[k] for k in ('input_tokens','output_tokens')), 'Provider usage mismatch')
    require(saved_usage['duration_seconds'] >= 0, 'Negative classification duration')
    return actual, {'classifier_calls':cursor,'classifier_request_bytes':request_bytes,
                    'classifier_reported_tokens':usage['input_tokens']+usage['output_tokens'],
                    **dict(usage)}


def verify_generation_view(record):
    """Check the current input projection does not omit or change semantic fields."""
    before = deepcopy(record)
    view = generation_view(record)
    require(record == before, 'Generation input projection mutated the authoritative record')
    forbidden_annotations(view)
    for key in ('schema_version','record_id','case_id','main_target','time_context','limitations'):
        require(view[key] == record[key], 'Generation input changed record identity, target or scope')
    require(len(view['sources']) == len(record['sources']), 'Generation input omitted a source')
    for original, compact in zip(record['sources'],view['sources']):
        for key in ('source_id','author','text','reply_to','classification','verification_status','error','engine_only_statements','relationships'):
            require(compact[key] == original[key], 'Generation input changed source semantics')
        require(len(compact['mentions']) == len(original['mentions']), 'Generation input omitted a mention')
        for mention, projected in zip(original['mentions'],compact['mentions']):
            for key in ('id','text','start','end','source_id','attribution','attributed_source_id','endorsement','stance','routing_status','binding_status','factual_verdict','execution'):
                require(projected[key] == mention.get(key), 'Generation input changed mention semantics')
            evidence = mention.get('evidence')
            if evidence is None:
                require(projected['evidence'] is None, 'Generation input invented evidence')
            else:
                projected_evidence = projected['evidence']
                for key in ('claim','eligibility','verdict','reasons','explanation','calculation'):
                    require(projected_evidence[key] == evidence[key], 'Generation input changed numerical evidence')
                expected_obs = [{k:o.get(k) for k in ('series_id','date','value','units','frequency','vintage_date')}
                                for o in evidence['observations']]
                require(projected_evidence['observations'] == expected_obs, 'Generation input dropped or changed observations')
    ledger = source_ledger(record)
    require(ledger == [{'source_id':s['source_id'],'expressed_position':s['classification']['stance'],
                       'factual_statuses':expected_factual_statuses(s)} for s in record['sources']],
            'Generation source ledger differs from actual classification/factual states')
    return {'source_count':len(view['sources']), 'mention_count':sum(len(s['mentions']) for s in view['sources']),
            'projection_sha256':hashlib.sha256(canonical(view)).hexdigest(), 'all_semantic_fields_preserved':True}


def outside_scope():
    baseline = read(HERE/'outside-scope-before.json')
    allowed = baseline['allowed_outside_file']
    names = subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
    actual={}
    for name in sorted(set(names)-{''}):
        path=ROOT/name
        if HERE in path.parents or name == allowed:
            continue
        actual[name]=digest(path) if path.is_file() else None
    expected={k:v for k,v in baseline['files'].items() if k != allowed}
    changed=sorted(k for k in set(expected)|set(actual) if expected.get(k)!=actual.get(k))
    current_diff=hashlib.sha256(subprocess.check_output(['git','diff','--binary'],cwd=ROOT)).hexdigest()
    require(not changed and current_diff == baseline['tracked_diff_sha256'], 'Changes detected outside approved experiment/status scope')
    return {'files_checked':len(actual),'unexpected_changed_files':changed,'tracked_diff_unchanged':True,
            'explicitly_allowed_file':allowed}


def credential_scan(run):
    keys=set()
    names={'JEV_API_KEY','FRED_API_KEY','OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY'}
    env=ROOT/'.env'
    if env.is_file():
        for line in env.read_text(encoding='utf-8-sig').splitlines():
            name,sep,value=line.removeprefix('export ').partition('=')
            if sep and name.strip() in names:
                value=value.strip().strip('\"\'')
                if value:keys.add(value.encode())
    keys.update(v.encode() for name in names if (v:=os.getenv(name,'').strip()))
    files=[p for p in run.rglob('*') if p.is_file()]
    found=any(any(secret in path.read_bytes() for secret in keys) for path in files)
    require(not found,'Actual configured credential occurs in exported evidence')
    return {'credentials_available_for_scan':bool(keys),'files_scanned':len(files),'actual_credential_occurrence_found':found}


def audit_run(run):
    run=Path(run).resolve()
    require(HERE in run.parents,'Run must be inside this experiment')
    metadata=read(run/'run.json')
    evidence=read(run/'evidence-manifest.json')
    require({p.relative_to(run).as_posix() for p in run.rglob('*') if p.is_file()} == set(evidence)|{'evidence-manifest.json'}, 'Evidence inventory mismatch')
    for name,expected_hash in evidence.items():
        require(digest(within(run,name))==expected_hash,'Evidence hash mismatch: '+name)
    snapshots=read(run/'source-manifest.json')
    frozen={}
    current_differences=[]
    execution_critical={str(p.relative_to(ROOT).as_posix()) for p in [HERE/'record_builder.py',HERE/'legacy_loader.py',HERE/'run_evidence.py',PREVIOUS/'bootstrap.py',PREVIOUS/'handoff.py',PREVIOUS/'run_experiment.py',handoff.V3/'adapter_v3b.py',ROOT/'tests/argument_arithmetic.py']}
    for original,entry in snapshots.items():
        path=within(run,entry['snapshot'])
        require(digest(path)==entry['sha256'],'Frozen source hash mismatch: '+original)
        frozen[original]=path
        current=within(ROOT,original)
        if not current.is_file() or digest(current)!=entry['sha256']:
            current_differences.append(original)
            require(original not in execution_critical,'Executed evidence code changed after freeze: '+original)
    def source(relative):
        return frozen[(HERE/relative).relative_to(ROOT).as_posix()]
    parent_manifest=read(source('dataset-manifest.json'))
    selected_manifest=read(source('inputs-v2/dataset-manifest.json'))
    parent_cases=read(source('cases.json'))
    selected_cases=read(source('inputs-v2/cases.json'))
    require(parent_manifest['schema_version']=='discussion-synthesis-freeze-v1' and set(parent_manifest['files'])=={'cases.json','PLAN.md'},'Unexpected original freeze')
    for name,entry in parent_manifest['files'].items():
        require(digest(source(name))==entry['sha256'] and source(name).stat().st_size==entry['bytes'],'Parent freeze mismatch')
        require(digest(HERE/name)==entry['sha256'],'Original frozen file changed')
    require(selected_manifest['schema_version']=='discussion-synthesis-freeze-v2' and set(selected_manifest['files'])=={'cases.json'},'Unexpected corrected freeze')
    require(selected_manifest['frozen_before_model_calls'] is True,'Corrected inputs not declared frozen before calls')
    entry=selected_manifest['files']['cases.json']
    require(digest(source('inputs-v2/cases.json'))==entry['sha256'] and source('inputs-v2/cases.json').stat().st_size==entry['bytes'],'Corrected case bytes mismatch')
    require(selected_manifest['parent']['manifest_sha256']==digest(source('dataset-manifest.json')) and selected_manifest['parent']['cases_sha256']==digest(source('cases.json')),'Correction parent lineage mismatch')
    changed=differences(parent_cases,selected_cases)
    require(set(changed)=={'/dataset_version','/provenance/wording','/cases/0/input/comments/3/text'},'Correction altered more than the declared emoji and version metadata')
    require(parent_cases['cases'][0]['input']['comments'][3]['text']=='Absolutely right! ??' and selected_cases['cases'][0]['input']['comments'][3]['text']=='Absolutely right! '+chr(0x1F44D),'Emoji correction differs from intended input')
    require(len(selected_manifest['corrections'])==1,'Unexpected correction count')
    selection=read(run/'dataset-selection.json')
    require(selection==metadata['dataset'] and selection['cases_sha256']==entry['sha256'] and selection['manifest_sha256']==digest(source('inputs-v2/dataset-manifest.json')),'Dataset selection differs from frozen input')
    require(datetime.fromisoformat(selected_manifest['frozen_at']) <= datetime.fromisoformat(metadata['started_at']) <= datetime.fromisoformat(metadata['finished_at']),'Freeze/execution timestamps out of order')
    catalog={s['id']:s for s in read(frozen['configs/fred_catalog.json'])['series']}
    counts=Counter()
    source_states,mention_states,execution_states,stance_states=Counter(),Counter(),Counter(),Counter()
    receipts_seen=set(); request_ids=set();analysis_ids=set();case_audits=[];arithmetic=[]
    for case,saved_case in zip(selected_cases['cases'],metadata['cases']):
        require(case['id']==saved_case['case_id'],'Case order differs from frozen dataset')
        directory=within(run,saved_case['directory'])
        inference_input={'id':case['id'],'input':case['input']}
        require(read(directory/'input.json')==inference_input,'Input includes labels or changed source text')
        forbidden_annotations(inference_input)
        require(saved_case['status'] in ('completed','completed_with_errors'),'Whole-classifier failure needs explicit partial audit')
        classified,usage=replay_classifier(directory,case['input'])
        counts.update(usage)
        plans=handoff.prepare(case['input'],classified)
        require(canonical(plans)==canonical(read(directory/'routing-plan.json')),'Routing plan replay mismatch')
        joined=[]
        for index,plan in enumerate(plans):
            source_dir=directory/f's{index:02d}'
            if not plan['route']:
                require(not source_dir.exists(),'Unrouted source unexpectedly has API work')
                joined.append(handoff.bind(plan));counts['unrouted_sources']+=1
                continue
            receipt_path=source_dir/'engine-receipt.json'
            receipts_seen.add(receipt_path.resolve())
            receipt=read(receipt_path)
            require(read(source_dir/'engine-request.json')==plan['request'],'API request changed full source or clock')
            require(set(plan['request'])=={'text','input_type','reference_date','time_zone'},'Unexpected API payload fields')
            require(receipt['arm']=='engine' and receipt['source_id']==plan['source_id'],'API receipt identity mismatch')
            require(receipt['request_id'] not in request_ids,'Duplicate API request ID')
            request_ids.add(receipt['request_id']);counts['api_calls']+=1
            if receipt['status']=='ok':
                require(receipt['http_status']==200 and receipt['echoed_request_id']==receipt['request_id'],'Successful HTTP identity mismatch')
                response=handoff.validate_response(plan,receipt['response'])
                require(response['analysis_id'] not in analysis_ids,'Duplicate analysis ID')
                analysis_ids.add(response['analysis_id']);counts['api_ok']+=1
                counts['api_model_calls']+=(response.get('argument') or {}).get('provenance',{}).get('model_calls',0)
                joined.append(handoff.bind(plan,response))
                for result in response['claim_results']:
                    claim=result['claim'];row={'case_id':case['id'],'source_id':plan['source_id'],'engine_statement_id':claim['claim_id'],'verdict':result['verdict']}
                    if result['verdict'] in ('SUPPORTED','REFUTED'):
                        try:
                            checked=arithmetic_audit(claim,result['observations'],catalog)
                            row.update(status='audited',independent=checked,
                                       verdict_matches=checked['verdict']==result['verdict'],
                                       displayed_calculation_matches=checked.get('displayed_result') is not None and result.get('calculation') is not None and Decimal(str(checked['displayed_result']))==Decimal(result['calculation']['result']))
                            require(row['verdict_matches'] and row['displayed_calculation_matches'],'Independent arithmetic mismatch')
                        except UnsupportedAudit as exc:
                            row.update(status='unscored',error_type=type(exc).__name__)
                    else:row['status']='unscored_non_decisive'
                    arithmetic.append(row)
            else:
                require(receipt['status']=='error' and receipt.get('error_type'),'Failed API receipt lacks explicit error')
                counts['api_errors']+=1
                joined.append(handoff.bind(plan,error=receipt['error_type']))
        require(canonical(joined)==canonical(read(directory/'handoff.json')),'Accepted handoff differs from raw-response reconstruction')
        record=build_record(case['id'],case['input'],classified,joined)
        require(canonical(record)==canonical(read(directory/'record.json')),'Complete record differs from source/classification/evidence reconstruction')
        validate_record(record,case['input'],classified,joined)
        require(record['record_id']==saved_case['record_id'] and len(record['sources'])==saved_case['record_sources'],'Record identity/count differs from run index')
        require((directory/'VERIFICATION.md').read_text(encoding='utf-8')==handoff.render_report(case['id'],joined),'Verification display differs from accepted record')
        generation=verify_generation_view(record)
        source_states.update(s['verification_status'] for s in record['sources'])
        stance_states.update(s['classification']['status'] for s in record['sources'])
        mention_states.update(m['binding_status'] for s in record['sources'] for m in s['mentions'])
        execution_states.update((m.get('execution') or {}).get('status','not_bound') for s in record['sources'] for m in s['mentions'])
        counts['sources']+=len(record['sources']);counts['mentions']+=sum(len(s['mentions']) for s in record['sources'])
        case_audits.append({'case_id':case['id'],'record_id':record['record_id'],'source_count':len(record['sources']),
                           'full_target_retained':record['main_target']['text']==case['input']['main_post']['text'],
                           'generation_view':generation,
                           'contributions':[{'source_id':s['source_id'],'stance':s['classification']['stance'],
                               'classification_status':s['classification']['status'],'inflammatory_present':s['classification']['inflammatory_present'],
                               'content_types':s['classification']['content_types'],'factual_statuses':expected_factual_statuses(s)} for s in record['sources']]})
    require(len(metadata['cases'])==len(selected_cases['cases'])==3 and counts['sources']==15,'Case/source denominator changed')
    require({p.resolve() for p in run.glob('c*/s*/engine-receipt.json')}==receipts_seen,'Unaccounted API receipts')
    for key in ('classifier_calls','classifier_request_bytes','classifier_reported_tokens','api_calls'):
        require(counts[key]==metadata['usage'][key],'Global run budget count differs: '+key)
        require(counts[key]<=read(run/'limits.json')[key],'Global declared budget exceeded: '+key)
    require(counts['api_ok']==metadata['api_successes'] and counts['api_errors']==metadata['api_errors'],'HTTP outcome denominator changed')
    require(metadata['automatic_retries']==0 and metadata['generation_calls']==0,'Evidence run incorrectly reports retries/generation')
    logs=read(run/'correlated-logs.json')
    logcounts=Counter(entry['service'] for entry in logs['events'])
    for entry in logs['events']:
        event=entry['event']
        require(event.get('correlation_id') in request_ids or event.get('request_id') in request_ids or event.get('analysis_id') in analysis_ids,'Log includes an unrelated request')
    return {'passed':True,'evidence_class':'Offline audit of saved local real-provider evidence; no new live calls',
            'audit_script_sha256':digest(__file__),'run_directory':run.relative_to(HERE).as_posix(),
            'evidence_files_checked':len(evidence),'source_snapshots_checked':len(snapshots),
            'working_source_differences':current_differences,'input_correction_verified':True,
            'independent_counts':dict(counts),'source_statuses':dict(source_states),'classifier_statuses':dict(stance_states),
            'mention_bindings':dict(mention_states),'execution_statuses':dict(execution_states),'cases':case_audits,'arithmetic':arithmetic,
            'logs':{'counts_by_service':dict(logcounts),'events':len(logs['events']),'collection_errors':logs['errors']},
            'source_gaps':[
                {'case_id':'SYNTH-001','detail':'Root national trend is REFUTED; date-omitted agreeing/opposing numeric replies remain needs_clarification. Their raw numbers are not separately verified.'},
                {'case_id':'SYNTH-002','detail':'All numerical content remains unresolved because source text lacks safe dates/referents. Broader problem-solved target is preserved; no historical period is copied from case 1.'},
                {'case_id':'SYNTH-002','source_id':'c4','detail':'Insulting reaction is classified supports/complete/inflammatory with zero extracted claims. This is expressed support without factual evidence, not a numerical supporting argument.'},
                {'case_id':'SYNTH-003','source_id':'c3','detail':'Prices>2% wording returns needs_clarification/no_schema, no numerical verdict. RAG reranked semantic sticky-price/food-price candidates; CPIAUCSL absent from logged top10. Exact compiler rejection is not exposed by saved logs; unsafe grounding cannot be labeled REFUTED from the mock expectation.'},
                {'case_id':'SYNTH-003','detail':'Main policy statement and conditional comment have exact-span mismatches. Full original sources and main target remain in the record; no statement is silently substituted.'}],
            'generation_projection_code':{'report_prompts.py':digest(HERE/'report_prompts.py'),'output_contract.py':digest(HERE/'output_contract.py')},
            'outside_scope':outside_scope(),'credential_scan':credential_scan(run),
            'limitations':['Structural and deterministic replay checks do not certify semantic model accuracy or fair generated reasoning.',
                           'The generation projection is audited at its recorded current code hashes; actual report-generation requests/results require their own audit.',
                           'Most sources are non-checkable or unresolved; one verified numerical result is not fifteen-source factual accuracy.',
                           'No new cloud execution, production integration or inference occurred during this audit.']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,default=HERE/'results/evidence-01')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    require(HERE in output.parents and not output.exists(),'Audit output must be new and inside this experiment')
    result=audit_run(args.run)
    with output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,indent=2,ensure_ascii=False);stream.write('\n')
    print(json.dumps({k:result[k] for k in ('passed','evidence_files_checked','source_snapshots_checked','independent_counts','mention_bindings','execution_statuses','logs')},indent=2))


if __name__=='__main__':
    main()
