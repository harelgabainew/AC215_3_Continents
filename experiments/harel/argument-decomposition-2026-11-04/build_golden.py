"""Author the 50-example argument golden set. Never imported by inference.

References describe what the speaker asserts, not economic truth. All semantic
labels below are explicit author annotations; offsets alone are computed.
"""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
TARGET=ROOT/'golden_dataset/arguments/v1.json'


def main():
    cases=[]
    def add(family,text,clauses,links=(),*,modes=None,types=None,negated=(),dates=None,subjects=None,disjunction=(),overflow=False):
        statements=[];cursor=0
        for i,quote in enumerate(clauses,1):
            start=text.index(quote,cursor);end=start+len(quote);cursor=end
            statements.append(dict(id=f'C{i}',text=quote,start=start,end=end,
                assertion_mode=(modes or {}).get(i,'asserted'),statement_type=(types or {}).get(i,'historical_numeric'),
                negated=i in negated,date_context=(dates or {}).get(i,'self'),subject_context=(subjects or {}).get(i,'self')))
        relations=[]
        for premises,conclusion,kind,marker in links:
            # Explicit annotation selects the occurrence nearest the conclusion.
            starts=[i for i in range(len(text)) if text.startswith(marker,i)]
            target=statements[conclusion-1]['start'];p=min(starts,key=lambda a:abs(a-target))
            relations.append(dict(id=f'L{len(relations)+1}',premise_ids=[f'C{x}' for x in premises],
                conclusion_id=f'C{conclusion}',premise_combination='any_of' if disjunction and set(premises)==set(disjunction) else 'all_of',
                relation='conditional' if kind=='conditional' else 'contrast' if kind=='contrast' else 'asserted_inference',
                inference_kind='causal' if kind in ('causal','causal_denied') else 'predictive' if kind=='predictive' else 'unspecified',
                polarity='negative' if kind=='causal_denied' else 'positive',connective=dict(text=marker,start=p,end=p+len(marker))))
        cases.append(dict(id=f'ARG-{len(cases)+1:03}',family=family,submitted_text=text,reference_date='2026-10-18',
            expected=dict(statements=statements,links=relations,
                disjunction=[f'C{i}' for i in disjunction],expected_limit_status='overflow' if overflow else 'within_limit'),
            annotation_status='agent_authored_not_independently_reviewed'))

    add('independent','Inflation rose from January 2020 to January 2021. Unemployment fell from March 2020 to March 2021.',
        ['Inflation rose from January 2020 to January 2021','Unemployment fell from March 2020 to March 2021'])
    add('independent','UNRATE rose from May 2019 to June 2019, and CPIAUCSL fell from July 2019 to August 2019.',
        ['UNRATE rose from May 2019 to June 2019','CPIAUCSL fell from July 2019 to August 2019'])
    add('independent','In June 2022, inflation exceeded 8%. In July 2022, unemployment was below 4%.',
        ['In June 2022, inflation exceeded 8%','In July 2022, unemployment was below 4%'])
    add('independent','The 10-year Treasury yield rose between January 3, 2022 and June 1, 2022; oil prices declined between June 1, 2022 and December 1, 2022.',
        ['The 10-year Treasury yield rose between January 3, 2022 and June 1, 2022','oil prices declined between June 1, 2022 and December 1, 2022'])
    add('independent','GDP grew between the first and second quarter of 2021. Payroll employment increased from May 2021 to June 2021.',
        ['GDP grew between the first and second quarter of 2021','Payroll employment increased from May 2021 to June 2021'])

    add('inference','Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.',
        ['Inflation rose from January 2020 to January 2021','unemployment rose from March 2020 to March 2021'],[([1],2,'inference','therefore')])
    add('inference','UNRATE fell from May 2020 to June 2020. Thus, payroll employment rose from May 2020 to June 2020.',
        ['UNRATE fell from May 2020 to June 2020','payroll employment rose from May 2020 to June 2020'],[([1],2,'inference','Thus')])
    add('inference','Oil prices were higher in June 2022 than in June 2021; hence, inflation was higher in June 2022 than in June 2021.',
        ['Oil prices were higher in June 2022 than in June 2021','inflation was higher in June 2022 than in June 2021'],[([1],2,'inference','hence')])
    add('inference','Real GDP increased from Q1 2021 to Q2 2021. On that basis, unemployment decreased from April 2021 to June 2021.',
        ['Real GDP increased from Q1 2021 to Q2 2021','unemployment decreased from April 2021 to June 2021'],[([1],2,'inference','On that basis')])
    add('inference','Inflation will be lower in December 2027; I infer this from the fact that oil prices fell from June 2026 to September 2026.',
        ['Inflation will be lower in December 2027','oil prices fell from June 2026 to September 2026'],[([2],1,'predictive','I infer this from')],types={1:'forecast'})

    add('causal','Unemployment rose from January 2020 to April 2020 because inflation increased from October 2019 to January 2020.',
        ['Unemployment rose from January 2020 to April 2020','inflation increased from October 2019 to January 2020'],[([2],1,'causal','because')])
    add('causal','Oil prices rose from January 2022 to March 2022, which caused inflation to rise from March 2022 to June 2022.',
        ['Oil prices rose from January 2022 to March 2022','inflation to rise from March 2022 to June 2022'],[([1],2,'causal','caused')])
    add('causal','Inflation fell from June 2022 to December 2022 because unemployment rose from June 2022 to December 2022.',
        ['Inflation fell from June 2022 to December 2022','unemployment rose from June 2022 to December 2022'],[([2],1,'causal','because')])
    add('causal','Mortgage rates increased from January 2022 to October 2022, causing building permits to decrease from October 2022 to January 2023.',
        ['Mortgage rates increased from January 2022 to October 2022','building permits to decrease from October 2022 to January 2023'],[([1],2,'causal','causing')])
    add('causal','Payroll employment rose from May 2021 to June 2021 as a result of real GDP increasing from Q1 2021 to Q2 2021.',
        ['Payroll employment rose from May 2021 to June 2021','real GDP increasing from Q1 2021 to Q2 2021'],[([2],1,'causal','as a result of')])

    add('joint','Inflation rose from January 2021 to June 2021 and unemployment rose from January 2021 to June 2021; taken together, these facts imply real wages fell from June 2021 to December 2021.',
        ['Inflation rose from January 2021 to June 2021','unemployment rose from January 2021 to June 2021','real wages fell from June 2021 to December 2021'],[([1,2],3,'inference','imply')])
    add('joint','Oil prices fell from June 2022 to July 2022, and import prices fell from June 2022 to July 2022. Together, these support the conclusion that inflation fell from July 2022 to August 2022.',
        ['Oil prices fell from June 2022 to July 2022','import prices fell from June 2022 to July 2022','inflation fell from July 2022 to August 2022'],[([1,2],3,'inference','support the conclusion that')])
    add('joint','Unemployment declined from January 2019 to March 2019 because both payroll employment rose from January 2019 to March 2019 and labor force participation fell from January 2019 to March 2019.',
        ['Unemployment declined from January 2019 to March 2019','payroll employment rose from January 2019 to March 2019','labor force participation fell from January 2019 to March 2019'],[([2,3],1,'causal','because')])
    add('joint','Inflation was above 5% in May 2022. Wage growth was below 4% in May 2022. Combining those observations, real wage growth was negative in May 2022.',
        ['Inflation was above 5% in May 2022','Wage growth was below 4% in May 2022','real wage growth was negative in May 2022'],[([1,2],3,'inference','Combining those observations')])
    add('joint','Real GDP rose from Q1 2021 to Q2 2021 and retail sales rose from April 2021 to June 2021; both are premises for the conclusion that payroll employment rose from June 2021 to July 2021.',
        ['Real GDP rose from Q1 2021 to Q2 2021','retail sales rose from April 2021 to June 2021','payroll employment rose from June 2021 to July 2021'],[([1,2],3,'inference','premises for the conclusion that')])

    add('chains','Oil prices rose from January 2021 to March 2021; therefore inflation rose from March 2021 to May 2021; therefore unemployment rose from May 2021 to July 2021.',
        ['Oil prices rose from January 2021 to March 2021','inflation rose from March 2021 to May 2021','unemployment rose from May 2021 to July 2021'],[([1],2,'inference','therefore'),([2],3,'inference','therefore')])
    add('chains','Inflation rose from January 2022 to June 2022. This is my reason for concluding that unemployment rose from June 2022 to July 2022. The same inflation observation also supports the conclusion that real wages fell from June 2022 to July 2022.',
        ['Inflation rose from January 2022 to June 2022','unemployment rose from June 2022 to July 2022','real wages fell from June 2022 to July 2022'],[([1],2,'inference','reason for concluding that'),([1],3,'inference','supports the conclusion that')])
    add('chains','Building permits fell from June 2022 to August 2022 because mortgage rates rose from March 2022 to June 2022. Consequently, construction employment fell from August 2022 to October 2022.',
        ['Building permits fell from June 2022 to August 2022','mortgage rates rose from March 2022 to June 2022','construction employment fell from August 2022 to October 2022'],[([2],1,'causal','because'),([1],3,'inference','Consequently')])
    add('chains','UNRATE fell from May 2019 to June 2019; therefore PAYEMS rose from May 2019 to June 2019. CPIAUCSL rose from May 2019 to June 2019; therefore real wages fell from May 2019 to June 2019.',
        ['UNRATE fell from May 2019 to June 2019','PAYEMS rose from May 2019 to June 2019','CPIAUCSL rose from May 2019 to June 2019','real wages fell from May 2019 to June 2019'],[([1],2,'inference','therefore'),([3],4,'inference','therefore')])
    add('chains','Inflation fell from June 2022 to July 2022; therefore real wages rose from July 2022 to August 2022; therefore retail sales rose from August 2022 to September 2022; therefore payroll employment rose from September 2022 to October 2022.',
        ['Inflation fell from June 2022 to July 2022','real wages rose from July 2022 to August 2022','retail sales rose from August 2022 to September 2022','payroll employment rose from September 2022 to October 2022'],[([1],2,'inference','therefore'),([2],3,'inference','therefore'),([3],4,'inference','therefore')])

    add('conditional','If inflation rises from January 2027 to June 2027, then unemployment will rise from June 2027 to December 2027.',
        ['inflation rises from January 2027 to June 2027','unemployment will rise from June 2027 to December 2027'],[([1],2,'conditional','then')],modes={1:'hypothetical',2:'hypothetical'},types={1:'forecast',2:'forecast'})
    add('conditional','Unemployment would have fallen from May 2020 to June 2020 if payroll employment had risen from May 2020 to June 2020.',
        ['Unemployment would have fallen from May 2020 to June 2020','payroll employment had risen from May 2020 to June 2020'],[([2],1,'conditional','if')],modes={1:'hypothetical',2:'hypothetical'})
    add('conditional','If oil prices fell from June 2022 to July 2022 and import prices fell from June 2022 to July 2022, then inflation fell from July 2022 to August 2022.',
        ['oil prices fell from June 2022 to July 2022','import prices fell from June 2022 to July 2022','inflation fell from July 2022 to August 2022'],[([1,2],3,'conditional','then')],modes={1:'hypothetical',2:'hypothetical',3:'hypothetical'})
    add('conditional','If UNRATE rose from May 2020 to June 2020, then PAYEMS fell from May 2020 to June 2020. CPIAUCSL rose from May 2020 to June 2020.',
        ['UNRATE rose from May 2020 to June 2020','PAYEMS fell from May 2020 to June 2020','CPIAUCSL rose from May 2020 to June 2020'],[([1],2,'conditional','then')],modes={1:'hypothetical',2:'hypothetical'})
    add('conditional','If unemployment falls from January 2028 to February 2028, then wages will rise from February 2028 to March 2028; in that event, retail sales will rise from March 2028 to April 2028.',
        ['unemployment falls from January 2028 to February 2028','wages will rise from February 2028 to March 2028','retail sales will rise from March 2028 to April 2028'],[([1],2,'conditional','then'),([2],3,'conditional','in that event')],modes={1:'hypothetical',2:'hypothetical',3:'hypothetical'},types={1:'forecast',2:'forecast',3:'forecast'})

    add('negation_contrast','Inflation rose from May 2021 to June 2021, but unemployment did not rise from May 2021 to June 2021.',
        ['Inflation rose from May 2021 to June 2021','unemployment did not rise from May 2021 to June 2021'],[([1],2,'contrast','but')],negated=(2,))
    add('negation_contrast','Unemployment rose from May 2020 to June 2020, not because inflation rose from April 2020 to May 2020.',
        ['Unemployment rose from May 2020 to June 2020','inflation rose from April 2020 to May 2020'],[([2],1,'causal_denied','not because')])
    add('negation_contrast','Although real GDP grew from Q1 2021 to Q2 2021, unemployment rose from April 2021 to June 2021.',
        ['real GDP grew from Q1 2021 to Q2 2021','unemployment rose from April 2021 to June 2021'],[([1],2,'contrast','Although')])
    add('negation_contrast','Inflation did not exceed 3% in June 2019; therefore unemployment was below 5% in July 2019.',
        ['Inflation did not exceed 3% in June 2019','unemployment was below 5% in July 2019'],[([1],2,'inference','therefore')],negated=(1,))
    add('negation_contrast','Texas unemployment rose from May 2020 to June 2020, whereas California unemployment fell from May 2020 to June 2020.',
        ['Texas unemployment rose from May 2020 to June 2020','California unemployment fell from May 2020 to June 2020'],[([1],2,'contrast','whereas')])

    add('context','Inflation rose from January 2021 to June 2021; unemployment fell during the same period.',
        ['Inflation rose from January 2021 to June 2021','unemployment fell during the same period'],dates={2:'C1'})
    add('context','The U.S. unemployment rate rose from January 2020 to April 2020. It then fell from April 2020 to June 2020.',
        ['The U.S. unemployment rate rose from January 2020 to April 2020','It then fell from April 2020 to June 2020'],subjects={2:'C1'})
    add('context','Between January 2021 and June 2021, inflation rose and unemployment fell.',
        ['inflation rose','unemployment fell'],dates={1:'argument',2:'argument'})
    add('context','Inflation increased; therefore unemployment increased from May 2020 to June 2020.',
        ['Inflation increased','unemployment increased from May 2020 to June 2020'],[([1],2,'inference','therefore')],dates={1:'none'})
    add('context','Inflation rose from January 2021 to June 2021. This caused unemployment to rise over the same interval.',
        ['Inflation rose from January 2021 to June 2021','unemployment to rise over the same interval'],[([1],2,'causal','caused')],dates={2:'C1'})

    add('disjunction','Either inflation rose from May 2020 to June 2020 or unemployment fell from May 2020 to June 2020.',
        ['inflation rose from May 2020 to June 2020','unemployment fell from May 2020 to June 2020'],modes={1:'alternative',2:'alternative'},disjunction=(1,2))
    add('disjunction','Oil prices fell from June 2022 to July 2022 or import prices fell from June 2022 to July 2022; either observation supports the conclusion that inflation fell from July 2022 to August 2022.',
        ['Oil prices fell from June 2022 to July 2022','import prices fell from June 2022 to July 2022','inflation fell from July 2022 to August 2022'],[([1,2],3,'inference','supports the conclusion that')],modes={1:'alternative',2:'alternative'},disjunction=(1,2))
    add('disjunction','In June 2021, UNRATE was below 4% or PAYEMS was above 150 million. CPIAUCSL rose from May 2021 to June 2021.',
        ['UNRATE was below 4%','PAYEMS was above 150 million','CPIAUCSL rose from May 2021 to June 2021'],modes={1:'alternative',2:'alternative'},dates={1:'argument',2:'argument'},disjunction=(1,2))
    add('disjunction','Either real GDP will grow from Q1 2027 to Q2 2027 or unemployment will rise from April 2027 to June 2027.',
        ['real GDP will grow from Q1 2027 to Q2 2027','unemployment will rise from April 2027 to June 2027'],modes={1:'alternative',2:'alternative'},types={1:'forecast',2:'forecast'},disjunction=(1,2))
    add('disjunction','Unemployment did not rise from May 2019 to June 2019, or payroll employment did not fall from May 2019 to June 2019.',
        ['Unemployment did not rise from May 2019 to June 2019','payroll employment did not fall from May 2019 to June 2019'],modes={1:'alternative',2:'alternative'},negated=(1,2),disjunction=(1,2))

    add('limits_unicode','UNRATE rose between January and June 2020.',['UNRATE rose between January and June 2020'])
    add('limits_unicode','“Inflation rose from May 2020 to June 2020”; therefore, “unemployment fell from June 2020 to July 2020”.',
        ['Inflation rose from May 2020 to June 2020','unemployment fell from June 2020 to July 2020'],[([1],2,'inference','therefore')])
    add('limits_unicode','WTI crude was about -$37.00 on April 20, 2020. UNRATE was exactly 104.20% in May 2020.',
        ['WTI crude was about -$37.00 on April 20, 2020','UNRATE was exactly 104.20% in May 2020'])
    six=['Inflation rose from May 2020 to June 2020','Unemployment fell from May 2020 to June 2020',
        'Payroll employment rose from May 2020 to June 2020','Retail sales rose from May 2020 to June 2020',
        'Import prices fell from May 2020 to June 2020','Oil prices fell from May 2020 to June 2020']
    add('limits_unicode','. '.join(six)+'.',six)
    seven=six+['Industrial production rose from May 2020 to June 2020']
    add('limits_unicode','. '.join(seven)+'.',seven,overflow=True)
    assert len(cases)==50 and len({c['submitted_text'] for c in cases})==50
    obj=dict(schema_version='argument-golden-1.0',created_at_utc=datetime.now(timezone.utc).isoformat(),
        author='coding agent at Harel\u2019s request',review_status='not independently reviewed',
        purpose='Frozen argument decomposition regression references; not economic truth labels or an independent benchmark.',
        cases=cases)
    TARGET.parent.mkdir(parents=True,exist_ok=True)
    with TARGET.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({'cases':len(cases),'sha256':hashlib.sha256(TARGET.read_bytes()).hexdigest(),'path':str(TARGET)}))


if __name__=='__main__':main()
