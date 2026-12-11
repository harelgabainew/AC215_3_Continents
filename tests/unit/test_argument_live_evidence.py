# Re-checks the math of 9 recorded live results by hand.
"""Independent arithmetic over nine live results; not extraction-accuracy claims."""
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import pytest

from antagonist_ml.catalog import CATALOG
from tests.argument_arithmetic import audit, rounded

ROWS=json.loads((Path(__file__).parents[1]/'fixtures/jev/live-calculations.json').read_text())

@pytest.mark.parametrize('row',ROWS,ids=lambda r:r['case']+'-'+r['result']['claim']['claim_id'])
def test_live_arithmetic_independently(row):
    r=row['result']
    claim=r['claim']
    check=claim['verification_check']
    evidence=r['observations']
    if row['case']=='annual':
        means=[]
        for key in ('period_a','period_b'):
            year=claim[key][:4]
            values={o['date']:Fraction(o['value']) for o in evidence if o['date'].startswith(year)}
            assert set(values)=={f'{year}-{m:02}-01' for m in range(1,13)}
            means.append(sum(values.values())/12)
        expected=means[1]-means[0]
        verdict='SUPPORTED' if expected>0 else 'REFUTED'
    elif row['case']=='amount':
        assert check['kind']=='change' and check['measure']=='pp' and check['direction']==1 and check['operator']=='about'
        by={o['date']:Fraction(o['value']) for o in evidence}
        expected=by[check['periods'][1]+'-01']-by[check['periods'][0]+'-01']
        quantity=Fraction(check['quantity'])
        half=Fraction(Decimal(5).scaleb(Decimal(check['quantity']).as_tuple().exponent-1))
        verdict='SUPPORTED' if expected>0 and quantity-half <= expected < quantity+half else 'REFUTED'
    else:
        independent=audit(claim,evidence,CATALOG['series'])
        assert independent['verdict']==r['verdict']
        expected=Fraction(independent['readings'][0]['result_exact'])
        verdict=independent['verdict']
    assert r['verdict']==verdict
    assert rounded(expected)==Decimal(r['calculation']['result'])
