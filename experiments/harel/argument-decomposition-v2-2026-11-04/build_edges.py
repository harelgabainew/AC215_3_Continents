"""Author an additional frozen set before model outcomes; never imported by inference."""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
cases=[]


def add(family,text,clauses,links=(),*,modes=None,negated=(),dates=None,subjects=None,disjunction=(),refs=None,types=None,overflow=False):
    ordinal=sum(c['family']==family for c in cases)+1
    nodes=[];cursor=0
    for i,quote in enumerate(clauses,1):
        start=text.index(quote,cursor);cursor=start+len(quote)
        nodes.append(dict(id=f'C{i}',text=quote,start=start,end=cursor,
            assertion_mode=(modes or {}).get(i,'asserted'),statement_type=(types or {}).get(i,'historical_numeric'),
            negated=i in negated,date_context=(dates or {}).get(i,'self'),subject_context=(subjects or {}).get(i,'self')))
    edges=[]
    for premises,target,kind,marker in links:
        starts=[i for i in range(len(text)) if text.startswith(marker,i)]
        start=min(starts,key=lambda i:abs(i-nodes[target-1]['start']))
        edges.append(dict(id=f'L{len(edges)+1}',premise_ids=[f'C{i}' for i in premises],conclusion_id=f'C{target}',
            premise_combination='any_of' if disjunction and set(premises)==set(disjunction) else 'all_of',
            relation='conditional' if kind=='conditional' else 'contrast' if kind=='contrast' else 'asserted_inference',
            inference_kind='causal' if kind in ('causal','causal_denied') else 'predictive' if kind=='predictive' else 'unspecified',
            polarity='negative' if kind=='causal_denied' else 'positive',connective=dict(text=marker,start=start,end=start+len(marker))))
    references={}
    for i,s in enumerate(nodes,1):
        if s['assertion_mode']!='asserted' or s['statement_type']!='historical_numeric':references[s['id']]={'status':'skipped_scope_or_type'}
        elif s['negated']:references[s['id']]={'status':'abstained','reason':'Native schema does not represent unresolved logical negation'}
        else:references[s['id']]=(refs or {}).get(i,{'status':'not_annotated'})
    cases.append(dict(id=f'EDGE-{len(cases)+1:03}',family=family,split='development' if ordinal<=6 else 'reserved',
        submitted_text=text,reference_date='2026-10-18',expected=dict(statements=nodes,links=edges,
        disjunction=[f'C{i}' for i in disjunction],expected_limit_status='overflow' if overflow else 'within_limit'),
        grounding_references=references))


def compare(sid,a,b,op='higher',transform='level'):
    return dict(status='grounded',series=[sid],periods=[a,b],kind='compare',operator=op,transform=transform)


def main():
    for text in ['', 'Hello!', 'Thanks for your help.', 'UNRATE', 'January 2020 and June 2020',
                 'Please explain what inflation means.', 'Can you check the unemployment rate?',
                 'What happened to GDP in 2021?', '...', 'Show me a chart of PAYEMS.']:
        add('zero',text,[])
    singles=[
        ('UNRATE rose from January 2019 to June 2019.', 'UNRATE rose from January 2019 to June 2019', compare('UNRATE','2019-01','2019-06')),
        ('PAYEMS fell between March 2020 and April 2020.', 'PAYEMS fell between March 2020 and April 2020', compare('PAYEMS','2020-03','2020-04','lower')),
        ('CPIAUCSL increased from January 2018 to December 2018.', 'CPIAUCSL increased from January 2018 to December 2018', compare('CPIAUCSL','2018-01','2018-12')),
        ('UNRATE was unchanged between May 2017 and June 2017.', 'UNRATE was unchanged between May 2017 and June 2017', compare('UNRATE','2017-05','2017-06','same')),
        ('UNRATE did not rise from January 2020 to February 2020.', 'UNRATE did not rise from January 2020 to February 2020', {'status':'abstained'}),
        ('“FEDFUNDS rose from July 2021 to August 2021.”', 'FEDFUNDS rose from July 2021 to August 2021', compare('FEDFUNDS','2021-07','2021-08')),
        ('GDPC1 increased between Q1 2018 and Q2 2018.', 'GDPC1 increased between Q1 2018 and Q2 2018', compare('GDPC1','2018Q1','2018Q2')),
        ('The UNRATE reading in November 2020 was lower than the reading in October 2020.', 'The UNRATE reading in November 2020 was lower than the reading in October 2020', compare('UNRATE','2020-11','2020-10','lower')),
        ('DCOILWTICO rose between January 3, 2022 and January 4, 2022.', 'DCOILWTICO rose between January 3, 2022 and January 4, 2022', compare('DCOILWTICO','2022-01-03','2022-01-04')),
        ('Between January 2016 and February 2016, PAYEMS decreased.', 'Between January 2016 and February 2016, PAYEMS decreased', compare('PAYEMS','2016-01','2016-02','lower'))]
    for j,(text,clause,ref) in enumerate(singles):add('one',text,[clause],negated=(1,) if j==4 else (),refs={1:ref})
    for i in range(10):
        year=2010+i;a=f'UNRATE rose from January {year} to February {year}';b=f'PAYEMS fell from March {year} to April {year}'
        refs={1:compare('UNRATE',f'{year}-01',f'{year}-02'),2:compare('PAYEMS',f'{year}-03',f'{year}-04','lower')}
        if i==0:add('two',a+'. '+b+'.',[a,b],refs=refs)
        elif i==1:add('two',a+'; therefore '+b+'.',[a,b],[([1],2,'inference','therefore')],refs=refs)
        elif i==2:add('two',b+' because '+a+'.',[b,a],[([2],1,'causal','because')],refs={1:refs[2],2:refs[1]})
        elif i==3:add('two','If '+a+', then '+b+'.',[a,b],[([1],2,'conditional','then')],modes={1:'hypothetical',2:'hypothetical'})
        elif i==4:add('two','Either '+a+' or '+b+'.',[a,b],modes={1:'alternative',2:'alternative'},disjunction=(1,2))
        elif i==5:
            b=f'PAYEMS fell during the same period';refs[2]=compare('PAYEMS',f'{year}-01',f'{year}-02','lower')
            add('two',a+' and '+b+'.',[a,b],dates={2:'C1'},refs=refs)
        elif i==6:
            b=f'UNRATE did not fall from March {year} to April {year}'
            add('two',a+', but '+b+'.',[a,b],[([1],2,'contrast','but')],negated=(2,),refs=refs)
        elif i==7:add('two',b+', not because '+a+'.',[b,a],[([2],1,'causal_denied','not because')],refs={1:refs[2],2:refs[1]})
        elif i==8:
            b=f'It fell from March {year} to April {year}';refs[2]=compare('UNRATE',f'{year}-03',f'{year}-04','lower')
            add('two',a+'. '+b+'.',[a,b],subjects={2:'C1'},refs=refs)
        else:add('two',a+'; hence '+b+'.',[a,b],[([1],2,'inference','hence')],refs=refs)
    for i in range(10):
        year=2000+i;a=f'CPIAUCSL rose from January {year} to February {year}';b=f'UNRATE fell from March {year} to April {year}';c=f'PAYEMS rose from May {year} to June {year}'
        refs={1:compare('CPIAUCSL',f'{year}-01',f'{year}-02'),2:compare('UNRATE',f'{year}-03',f'{year}-04','lower'),3:compare('PAYEMS',f'{year}-05',f'{year}-06')}
        if i in (0,6):add('three',a+'. '+b+'. '+c+'.',[a,b,c],refs=refs)
        elif i in (1,7):add('three',a+'; therefore '+b+'; therefore '+c+'.',[a,b,c],[([1],2,'inference','therefore'),([2],3,'inference','therefore')],refs=refs)
        elif i in (2,8):add('three',a+' and '+b+'; together these support the conclusion that '+c+'.',[a,b,c],[([1,2],3,'inference','support the conclusion that')],refs=refs)
        elif i in (3,9):add('three',a+' or '+b+'; either observation supports the conclusion that '+c+'.',[a,b,c],[([1,2],3,'inference','supports the conclusion that')],modes={1:'alternative',2:'alternative'},disjunction=(1,2),refs=refs)
        elif i==4:add('three','If '+a+' and '+b+', then '+c+'.',[a,b,c],[([1,2],3,'conditional','then')],modes={1:'hypothetical',2:'hypothetical',3:'hypothetical'})
        else:add('three',a+' because '+b+'. '+c+'.',[a,b,c],[([2],1,'causal','because')],refs=refs)
    a='UNRATE rose from January 2019 to February 2019'
    add('hard',a+'. '+a+'.',[a,a],refs={1:compare('UNRATE','2019-01','2019-02'),2:compare('UNRATE','2019-01','2019-02')})
    add('hard','UNRATE rose, and PAYEMS fell.',['UNRATE rose','PAYEMS fell'],dates={1:'none',2:'none'},refs={1:{'status':'abstained'},2:{'status':'abstained'}})
    add('hard','From January 2021 to February 2021, UNRATE rose and PAYEMS fell.',['UNRATE rose','PAYEMS fell'],dates={1:'argument',2:'argument'},refs={1:compare('UNRATE','2021-01','2021-02'),2:compare('PAYEMS','2021-01','2021-02','lower')})
    add('hard','UNRATE rose from January 2018 to February 2018 and fell from March 2018 to April 2018.',['UNRATE rose from January 2018 to February 2018','fell from March 2018 to April 2018'],subjects={2:'C1'},refs={1:compare('UNRATE','2018-01','2018-02'),2:compare('UNRATE','2018-03','2018-04','lower')})
    add('hard','UNRATE was below FEDFUNDS in June 2018.',['UNRATE was below FEDFUNDS in June 2018'],refs={1:{'status':'grounded','series':['UNRATE'],'right_series':['FEDFUNDS'],'periods':['2018-06'],'kind':'cross','operator':'lower','transform':'level'}})
    add('hard','UNRATE did not rise from January 2019 to February 2019, or PAYEMS did not fall from March 2019 to April 2019.',['UNRATE did not rise from January 2019 to February 2019','PAYEMS did not fall from March 2019 to April 2019'],modes={1:'alternative',2:'alternative'},disjunction=(1,2),negated=(1,2))
    add('hard','UNRATE rose last month compared with the month before.',['UNRATE rose last month compared with the month before'],refs={1:compare('UNRATE','2026-08','2026-09')})
    add('hard','UNRATE will rise from January 2028 to February 2028; I infer this from PAYEMS falling from March 2026 to April 2026.',['UNRATE will rise from January 2028 to February 2028','PAYEMS falling from March 2026 to April 2026'],[([2],1,'predictive','I infer this from')],types={1:'forecast'},refs={2:compare('PAYEMS','2026-03','2026-04','lower')})
    for n in (6,7):
        clauses=[f'{sid} rose from January 2014 to February 2014' for sid in ['UNRATE','PAYEMS','CPIAUCSL','FEDFUNDS','HOUST','INDPRO','CIVPART'][:n]]
        add('hard','. '.join(clauses)+'.',clauses,overflow=n==7,refs={i+1:compare(sid,'2014-01','2014-02') for i,sid in enumerate(['UNRATE','PAYEMS','CPIAUCSL','FEDFUNDS','HOUST','INDPRO','CIVPART'][:n])})
    assert len(cases)==50
    out=ROOT/'golden_dataset/arguments/edge-v1.json'
    with out.open('x',encoding='utf-8',newline='\n') as f:json.dump(dict(version='argument-edge-v1',provenance='Agent authored, not independently reviewed; labels frozen before outcomes',cases=cases),f,indent=2,ensure_ascii=False);f.write('\n')
    print(hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':main()
