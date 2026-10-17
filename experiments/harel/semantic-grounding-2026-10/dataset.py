"""Frozen metadata-derived development queries; no challenge/golden text is used to train."""
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def family(meta):
    title = meta['title'].lower()
    for name, pattern in [
        ('housing', r'\bhousing\b|house price|home price|home sales|homeownership|houses sold|mortgage|rent of|rental|construction|building permit'),
        ('labor', r'unemploy|employ|payroll|labor|labour|earnings|wage|job|participation'),
        ('prices', r'price index|inflation|deflator|consumer price|producer price'),
        ('rates', r'interest|yield|treasury|funds rate|discount rate|spread|sofr'),
        ('output', r'gross domestic|gross national|production|capacity|income|consumption|saving|recession'),
        ('money', r'money|deposit|credit|bank|m1|m2|monetary|reserve balance|debt'),
        ('trade', r'export|import|exchange|trade balance'),
    ]:
        if re.search(pattern, title):
            return name
    return 'other'


# Hand-written training paraphrases of documented concepts, not evaluation questions.
SUBJECTS = {
    'UNRATE': 'the seasonally adjusted U.S. civilian unemployment rate',
    'UNEMPLOY': 'the seasonally adjusted number of unemployed people in the U.S. in thousands',
    'U6RATE': 'the seasonally adjusted U.S. U-6 labor underutilization percentage',
    'PAYEMS': 'U.S. total nonfarm payroll employment in thousands, seasonally adjusted',
    'GDP': 'U.S. nominal GDP at a seasonally adjusted annual rate',
    'GDPC1': 'U.S. real GDP in chained 2017 dollars at a seasonally adjusted annual rate',
    'CPIAUCSL': 'the seasonally adjusted all-items U.S. urban consumer price index',
    'CPIAUCNS': 'the unadjusted all-items U.S. urban consumer price index',
    'CPILFESL': 'the seasonally adjusted U.S. urban consumer price index excluding food and energy',
    'PCEPI': 'the U.S. personal consumption expenditures chain-type price index',
    'PCEPILFE': 'the U.S. personal consumption expenditures price index excluding food and energy',
    'DGS30': 'the daily 30-year U.S. Treasury constant maturity yield',
    'DGS10': 'the daily 10-year U.S. Treasury constant maturity yield',
    'DGS2': 'the daily 2-year U.S. Treasury constant maturity yield',
    'FEDFUNDS': 'the monthly effective U.S. federal funds rate',
    'DFF': 'the daily effective U.S. federal funds rate',
    'CES0500000003': 'seasonally adjusted average hourly earnings for all U.S. private payroll employees',
    'AHETPI': 'seasonally adjusted average hourly earnings for U.S. private production and nonsupervisory employees',
    'M2SL': 'seasonally adjusted U.S. M2 money stock in billions of dollars',
    'CAUR': 'the seasonally adjusted California unemployment rate',
    'TXUR': 'the seasonally adjusted Texas unemployment rate',
    'NYUR': 'the seasonally adjusted New York unemployment rate',
    'FLUR': 'the seasonally adjusted Florida unemployment rate',
}

TEMPLATES = {
    'train': [
        ('{s} increased from {a} to {b}.', 'higher'),
        ('From {a} to {b}, {s} decreased.', 'lower'),
        ('The reading for {s} was higher on {b} than on {a}.', 'higher'),
        ('Between {a} and {b}, {s} fell.', 'lower'),
        ('{s} went up from {a} to {b}.', 'higher'),
        ('{s} was unchanged from {a} to {b}.', 'unchanged'),
        ('Comparing {a} with {b}, the value of {s} rose.', 'higher'),
        ('{s} stayed the same from {a} to {b}.', 'unchanged'),
    ],
    'validation': [
        ('Check whether {s} had a lower reading at {b} compared with {a}.', 'lower'),
        ('At {b}, {s} exceeded its value at {a}.', 'higher'),
    ],
    'test': [
        ('My claim is that {s} moved upward between the observations dated {a} and {b}.', 'higher'),
        ('For {s}, the observation from {b} is smaller than the one from {a}.', 'lower'),
    ],
}


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')


def build():
    from antagonist_ml.catalog import CATALOG
    raw = json.loads((ROOT / 'configs/fred_catalog.json').read_text(encoding='utf-8'))
    catalog = {s['id']: s for s in raw['series']}
    groups = defaultdict(list)
    for s in raw['series']:
        if s['frequency_short'] in {'D', 'M', 'Q', 'A'}:
            groups[family(s)].append(s['id'])
    # Popularity is the fixed source ordering; reserve an entire economic family.
    selected = list(SUBJECTS)
    for ids in groups.values():
        for sid in ids[:25]:
            if sid not in selected:
                selected.append(sid)
    for s in raw['series']:
        if len(selected) >= 200:
            break
        if s['id'] not in selected and s['frequency_short'] in {'D','M','Q','A'}:
            selected.append(s['id'])
    selected = selected[:200]
    rows = []
    for sid in selected:
        meta, typed = catalog[sid], CATALOG['series'][sid]
        group = family(meta)
        for split, templates in TEMPLATES.items():
            if group == 'housing' and split != 'test':
                continue
            for index, (template, operator) in enumerate(templates):
                frequency = meta['frequency_short']
                if frequency == 'M':
                    a, b, pa, pb = 'May 2024', 'June 2024', '2024-05-01', '2024-06-01'
                elif frequency == 'Q':
                    a, b, pa, pb = '2024-01-01', '2024-04-01', '2024-01-01', '2024-04-01'
                elif frequency == 'A':
                    a, b, pa, pb = '2022-01-01', '2023-01-01', '2022-01-01', '2023-01-01'
                else:
                    a, b, pa, pb = '2024-05-01', '2024-06-03', '2024-05-01', '2024-06-03'
                if sid in SUBJECTS and index % 2 == 1:
                    subject = SUBJECTS[sid]
                else:
                    subject = f"{meta['title']} ({meta['frequency']}; {meta['units']}; {meta['seasonal_adjustment']})"
                text = template.format(s=subject, a=a, b=b)
                rows.append({
                    'id': f'meta-{sid}-{split}-{index}', 'text': text, 'split': split,
                    'family': group, 'template_group': f'{split}-{index}',
                    'tags': ['unseen_family'] if group == 'housing' else ['seen_family'],
                    'source': {'kind': 'metadata_derived_synthetic', 'catalog_version':raw['version'], 'urls':[f'https://fred.stlouisfed.org/series/{sid}']},
                    'reference_date':'2026-10-17','time_zone':'UTC',
                    'relevant_series_ids':[sid], 'status':'answerable',
                    'spec': {'series_id':sid,'period_a':pa,'period_b':pb,'operator':operator,
                        'transformation':'absolute_change','aggregation':'point','comparison_basis':'point',
                        'geography':typed['geography'],'frequency':meta['frequency'],
                        'seasonal_adjustment':meta['seasonal_adjustment'],'unit':meta['units']},
                    'date_spans':[{'start':text.index(value),'end':text.index(value)+len(value),'role':role,'text':value} for value,role in [(a,'period_a'),(b,'period_b')]],
                    'reason':'Series identity/definition and exact observation dates specified; answerability assumes required values exist. Direction is an assertion, not a truth label.',
                })
    # Negative templates are disjoint by split. They are author-labelled scope examples.
    negatives = {
        'ambiguous': {
            'train':['{s} improved recently.', '{s} increased last week.', 'The economy did better.', 'Prices changed a lot.', 'The level of {s} is higher now.', 'Compare {s} before and after.'],
            'validation':['Was {s} better this time?', 'Compare the recent trend in {s}.'],
            'test':['Is the latest number for {s} an improvement?', '{s} looks stronger over the past while.'],
        },
        'unsupported_inference': {
            'train':['{s} rose because taxes were cut.', 'Higher {s} caused employment to fall.', 'The president made {s} increase.', '{s} will be higher next year.', 'Policy changes caused the movement in {s}.', 'By next year, {s} will double.'],
            'validation':['The decline in {s} was driven by the policy.', 'Expect {s} to rise in 2028.'],
            'test':['The intervention is responsible for the jump in {s}.', 'I predict the next release of {s} will set a record.'],
        },
        'out_of_coverage': {
            'train':['The private records of {s} show higher revenue from May 2024 to June 2024.', 'Our {s} weekly sales increased.', 'Our unpublished survey of {s} satisfaction fell in June 2024.', 'The electricity meter reading at {s} increased last month.', 'The internal {s} attendance count fell in June 2024.', 'The confidential {s} project budget rose in 2024.'],
            'validation':['The private ledger for {s} records lower expenses in June than May.', 'Our internal {s} account balance increased.'],
            'test':['The unpublished inventory of {s} had more items in June than May.', 'According to our private {s} dataset, customer satisfaction rose.'],
        },
    }
    for status, splits in negatives.items():
        for split, templates in splits.items():
            subjects = list(SUBJECTS.values()) if status != 'out_of_coverage' else [
                'bakery','family household','school club','corner store','coffee shop','workshop',
                'research lab','charity office','startup','bookshop','dental practice','sports club',
                'university classroom','small hotel','pet shop','art studio','local gym','music school',
                'community garden','repair shop','theater group','campus team','private warehouse',
            ]
            for index, template in enumerate(templates):
                for j, subject in enumerate(subjects if '{s}' in template else ['']):
                    rows.append({'id':f'negative-{status}-{split}-{index}-{j}', 'text':template.format(s=subject),
                        'split':split,'family':'scope','template_group':f'{status}-{split}-{index}',
                        'tags':['scope_negative'],'source':{'kind':'agent_authored_synthetic'},
                        'reference_date':'2026-10-17','time_zone':'UTC','relevant_series_ids':[],
                        'status':status,'spec':None,'reason':status.replace('_',' ')})
    # Give the structured learner actual annual/relative/percent supervision too.
    for sid in ['UNRATE','PAYEMS','CPIAUCSL']:
        meta, typed = catalog[sid], CATALOG['series'][sid]
        for split, verbs in [('train',['rose','increased','fell','decreased']),('validation',['went up']),('test',['went down'])]:
            for j,verb in enumerate(verbs):
                for kind in ['annual','relative_month','percent']:
                    a,b,pa,pb,anchor = ('2022','2023','2022-01-01','2023-01-01','2026-10-17') if kind=='annual' else ('May 2024','last month','2024-05-01','2024-06-01','2024-07-15')
                    if kind=='percent':
                        a,b,pa,pb,anchor='May 2024','June 2024','2024-05-01','2024-06-01','2026-10-17'
                    subject=SUBJECTS[sid]
                    text=(f'{subject} annual average {verb} from {a} to {b}.' if kind=='annual' else
                          f'The relative percentage change in {subject} from {a} to {b} was '+('positive.' if verb in ['rose','increased','went up'] else 'negative.') if kind=='percent' else
                          f'{subject} {verb} from {a} to {b}.')
                    # Percentage examples with synonymous direction share text; retain one.
                    if text in {r['text'] for r in rows}: continue
                    rows.append({'id':f'extra-{sid}-{split}-{kind}-{j}','text':text,'split':split,
                        'family':family(meta),'template_group':f'extra-{split}-{kind}-{j}',
                        'tags':['seen_family',kind],'source':{'kind':'metadata_derived_synthetic'},
                        'reference_date':anchor,'time_zone':'UTC','relevant_series_ids':[sid],'status':'answerable',
                        'spec':{'series_id':sid,'period_a':pa,'period_b':pb,'operator':'higher' if verb in ['rose','increased','went up'] else 'lower',
                            'aggregation':'annual_mean' if kind=='annual' else 'point','comparison_basis':'point',
                            'transformation':'relative_percent_change' if kind=='percent' else 'absolute_change',
                            'geography':typed['geography'],'frequency':meta['frequency'],'seasonal_adjustment':meta['seasonal_adjustment'],'unit':meta['units']},
                        'date_spans':[{'start':text.index(v),'end':text.index(v)+len(v),'role':role,'text':v} for v,role in [(a,'period_a'),(b,'period_b')]],
                        'reason':'Synthetic supervision for calendar/transform semantics; not a truth label.'})
    texts = [r['text'].casefold() for r in rows]
    assert len(set(texts)) == len(texts), 'Duplicate development text'
    assert not ({r['template_group'] for r in rows if r['split']=='train'} & {r['template_group'] for r in rows if r['split']!='train'})
    write_jsonl(HERE/'data/development.jsonl', rows)
    (HERE/'data/selected_series.json').write_text(json.dumps({'catalog_version':raw['version'], 'series_ids':selected,'families':dict(Counter(family(catalog[s]) for s in selected))},indent=2)+'\n')
    manifest = {'seed':42,'catalog_sha256':hashlib.sha256((ROOT/'configs/fred_catalog.json').read_bytes()).hexdigest(),
        'development_sha256':hashlib.sha256((HERE/'data/development.jsonl').read_bytes()).hexdigest(),
        'counts':dict(Counter(r['split'] for r in rows)),'status_counts':dict(Counter(r['status'] for r in rows)),
        'series_count':len(selected),'unseen_family':'housing',
        'heldout_catalog_series_ids':[s['id'] for s in raw['series'] if family(s)=='housing'],
        'limitations':['Queries are metadata-derived/agent-authored, not naturally sampled claims.',
            'Shared series across ordinary splits; wording templates disjoint. Housing series queries absent from train/dev.',
            'Some catalog series may have missing requested observations; answerable here means specified, not guaranteed data availability.',
            'Golden and challenge text never enters training or threshold selection.']}
    (HERE/'data/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest,indent=2))


if __name__ == '__main__':
    build()
