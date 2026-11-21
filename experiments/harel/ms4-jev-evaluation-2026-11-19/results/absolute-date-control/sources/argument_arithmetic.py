"""Independent numerical audit of compare/value/cross checks.

Promoted from the November 4 handoff experiment for regression tests only.

Does not call the production verifier, its arithmetic helpers, or any model.
It tests the calculation of the emitted interpretation, not interpretation accuracy.
"""
from datetime import date
from decimal import Decimal,ROUND_HALF_UP,localcontext
from fractions import Fraction
from itertools import product
import re


def rounded(value):
    with localcontext() as ctx:
        ctx.prec=60
        return (Decimal(value.numerator)/Decimal(value.denominator)).quantize(Decimal('.000001'),rounding=ROUND_HALF_UP)


def audit(claim,evidence,catalog):
    check=claim['verification_check'];by={(o['series_id'],o['date']):o['value'] for o in evidence}
    readings=[]
    def observation_date(sid,period):
        freq=catalog[sid]['frequency_short']
        if freq=='M' and re.fullmatch(r'\d{4}-\d{2}',period):return period+'-01'
        if freq=='Q' and re.fullmatch(r'\d{4}Q[1-4]',period):return f'{period[:4]}-{3*int(period[-1])-2:02}-01'
        if freq in ('D','W') and re.fullmatch(r'\d{4}-\d{2}-\d{2}',period):return period
        if freq=='A' and re.fullmatch(r'\d{4}',period):return period+'-'+catalog[sid].get('annual_observation_day','01-01')
        raise ValueError('Independent auditor does not support this period/frequency')
    def value(sid,period,metric):
        day=observation_date(sid,period);raw=by.get((sid,day))
        if raw is None:raise LookupError('Missing observation')
        result=Fraction(raw);components=[{'series_id':sid,'date':day,'value':raw}]
        if metric['transform']=='yoy':
            prior=date.fromisoformat(day).replace(year=int(day[:4])-1).isoformat();base=by.get((sid,prior))
            if base is None:raise LookupError('Missing year-earlier observation')
            if Fraction(base)<=0:raise ArithmeticError('Nonpositive year-earlier baseline')
            result=(Fraction(raw)-Fraction(base))*100/Fraction(base)
            components.insert(0,{'series_id':sid,'date':prior,'value':base})
        elif metric['transform']!='level':raise ValueError('Unsupported audit transform')
        if metric.get('magnitude'):result=-result
        return result,components
    def scale(sid):
        units=catalog[sid]['units'].lower()
        return 10**9 if 'billions' in units else 10**6 if 'millions' in units else 1000 if 'thousands' in units else 1
    for left,right in product(check['left']['series'],check['right']['series'] if check.get('right') else [None]):
        if right and len(check['left']['series'])>1 and len(check['right']['series'])>1 and catalog[left]['seasonal_adjustment']!=catalog[right]['seasonal_adjustment']:continue
        try:
            if check['kind']=='compare':
                a,ea=value(left,check['periods'][0],check['left']);b,eb=value(left,check['periods'][1],check['left']);result=b-a
                holds={'higher':b>a,'lower':b<a,'same':b==a}[check['operator']]
            elif check['kind']=='cross':
                b,eb=value(left,check['periods'][0],check['left']);a,ea=value(right,check['periods'][0],check['right'])
                if check['left']['transform']!=check['right']['transform']:return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'unit_mismatch'}
                if check['left']['transform']=='level' and catalog[left]['units']!=catalog[right]['units']:
                    compatible=all(catalog[s]['units'].lower() in ('millions of dollars','billions of dollars') for s in (left,right))
                    if compatible:b*=scale(left);a*=scale(right)
                    elif {left,right}!={'JTSJOL','UNEMPLOY'}:return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'unit_mismatch'}
                result=b-a;holds={'higher':b>a,'lower':b<a,'same':b==a}[check['operator']]
            elif check['kind']=='value':
                b,eb=value(left,check['periods'][0],check['left']);a=None;ea=[]
                if check['measure']=='absolute':b*=Fraction(scale(left),1)/Fraction(check['scale'])
                q=Fraction(check['quantity']);op=check['operator'];result=b
                if op=='about':
                    half=Fraction(Decimal(5).scaleb(Decimal(check['quantity']).as_tuple().exponent-1));holds=q-half<=b<q+half
                else:holds={'above':b>q,'below':b<q,'equal':b==q}[op]
            else:raise ValueError('No independent auditor for this operation')
        except LookupError:return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'missing_observations','readings':readings}
        except ArithmeticError:return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'nonpositive_baseline','readings':readings}
        readings.append({'left_series':left,'right_series':right,'a':str(a) if a is not None else None,'b':str(b),
            'result_exact':str(result),'result_rounded':str(rounded(result)),'holds':holds,'observations':ea+eb})
    verdict='INSUFFICIENT_EVIDENCE' if not readings or len({r['holds'] for r in readings})!=1 else 'SUPPORTED' if readings[0]['holds'] else 'REFUTED'
    return {'verdict':verdict,'readings':readings,'displayed_result':readings[0]['result_rounded'] if verdict!='INSUFFICIENT_EVIDENCE' else None}
