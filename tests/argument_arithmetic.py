"""Independent numerical audit of compare/value/cross and level-change checks.

Compare/value/cross checks originated in the November 4 handoff experiment.
Level-change auditing was promoted from the November 19 MS4 experiment.
This module is evaluation/test tooling only.

Does not call the production verifier, its arithmetic helpers, or any model.
It tests the calculation of the emitted interpretation, not interpretation accuracy.
"""
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction
from itertools import product


def rounded(value):
    with localcontext() as ctx:
        ctx.prec=60
        return (Decimal(value.numerator)/Decimal(value.denominator)).quantize(Decimal('.000001'),rounding=ROUND_HALF_UP)


def _audit_legacy(claim,evidence,catalog):
    check=claim['verification_check']
    by={(o['series_id'],o['date']):o['value'] for o in evidence}
    readings=[]
    def observation_date(sid,period):
        freq=catalog[sid]['frequency_short']
        if freq=='M' and re.fullmatch(r'\d{4}-\d{2}',period):
            return period+'-01'
        if freq=='Q' and re.fullmatch(r'\d{4}Q[1-4]',period):
            return f'{period[:4]}-{3*int(period[-1])-2:02}-01'
        if freq in ('D','W') and re.fullmatch(r'\d{4}-\d{2}-\d{2}',period):
            return period
        if freq=='A' and re.fullmatch(r'\d{4}',period):
            return period+'-'+catalog[sid].get('annual_observation_day','01-01')
        raise ValueError('Independent auditor does not support this period/frequency')
    def value(sid,period,metric):
        day=observation_date(sid,period)
        raw=by.get((sid,day))
        if raw is None:
            raise LookupError('Missing observation')
        result=Fraction(raw)
        components=[{'series_id':sid,'date':day,'value':raw}]
        if metric['transform']=='yoy':
            prior=date.fromisoformat(day).replace(year=int(day[:4])-1).isoformat()
            base=by.get((sid,prior))
            if base is None:
                raise LookupError('Missing year-earlier observation')
            if Fraction(base)<=0:
                raise ArithmeticError('Nonpositive year-earlier baseline')
            result=(Fraction(raw)-Fraction(base))*100/Fraction(base)
            components.insert(0,{'series_id':sid,'date':prior,'value':base})
        elif metric['transform']!='level':
            raise ValueError('Unsupported audit transform')
        if metric.get('magnitude'):
            result=-result
        return result,components
    def scale(sid):
        units=catalog[sid]['units'].lower()
        return 10**9 if 'billions' in units else 10**6 if 'millions' in units else 1000 if 'thousands' in units else 1
    for left,right in product(check['left']['series'],check['right']['series'] if check.get('right') else [None]):
        if right and len(check['left']['series'])>1 and len(check['right']['series'])>1 and catalog[left]['seasonal_adjustment']!=catalog[right]['seasonal_adjustment']:
            continue
        try:
            if check['kind']=='compare':
                a,ea=value(left,check['periods'][0],check['left'])
                b,eb=value(left,check['periods'][1],check['left'])
                result=b-a
                holds={'higher':b>a,'lower':b<a,'same':b==a}[check['operator']]
            elif check['kind']=='cross':
                b,eb=value(left,check['periods'][0],check['left'])
                a,ea=value(right,check['periods'][0],check['right'])
                if check['left']['transform']!=check['right']['transform']:
                    return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'unit_mismatch'}
                if check['left']['transform']=='level' and catalog[left]['units']!=catalog[right]['units']:
                    compatible=all(catalog[s]['units'].lower() in ('millions of dollars','billions of dollars') for s in (left,right))
                    if compatible:
                        b*=scale(left)
                        a*=scale(right)
                    elif {left,right}!={'JTSJOL','UNEMPLOY'}:
                        return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'unit_mismatch'}
                result=b-a
                holds={'higher':b>a,'lower':b<a,'same':b==a}[check['operator']]
            elif check['kind']=='value':
                b,eb=value(left,check['periods'][0],check['left'])
                a=None
                ea=[]
                if check['measure']=='absolute':
                    b*=Fraction(scale(left),1)/Fraction(check['scale'])
                q=Fraction(check['quantity'])
                op=check['operator']
                result=b
                if op=='about':
                    half=Fraction(Decimal(5).scaleb(Decimal(check['quantity']).as_tuple().exponent-1))
                    holds=q-half<=b<q+half
                else:
                    holds={'above':b>q,'below':b<q,'equal':b==q}[op]
            else:
                raise ValueError('No independent auditor for this operation')
        except LookupError:
            return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'missing_observations','readings':readings}
        except ArithmeticError:
            return {'verdict':'INSUFFICIENT_EVIDENCE','reason':'nonpositive_baseline','readings':readings}
        readings.append({'left_series':left,'right_series':right,'a':str(a) if a is not None else None,'b':str(b),
            'result_exact':str(result),'result_rounded':str(rounded(result)),'holds':holds,'observations':ea+eb})
    verdict='INSUFFICIENT_EVIDENCE' if not readings or len({r['holds'] for r in readings})!=1 else 'SUPPORTED' if readings[0]['holds'] else 'REFUTED'
    return {'verdict':verdict,'readings':readings,'displayed_result':readings[0]['result_rounded'] if verdict!='INSUFFICIENT_EVIDENCE' else None}


class UnsupportedAudit(ValueError):
    """The check is outside this auditor's explicit coverage, not a pass."""


def _day(period, metadata):
    frequency = metadata["frequency_short"]
    if frequency == "M" and re.fullmatch(r"\d{4}-\d{2}", period):
        day = period + "-01"
    elif frequency == "Q" and re.fullmatch(r"\d{4}Q[1-4]", period):
        day = f"{period[:4]}-{3 * int(period[-1]) - 2:02}-01"
    elif frequency == "A" and re.fullmatch(r"\d{4}", period):
        day = period + "-" + metadata.get("annual_observation_day", "01-01")
    elif frequency in ("D", "W") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", period):
        day = period
    else:
        raise UnsupportedAudit("Unsupported change period/frequency")
    date.fromisoformat(day)
    return day


def _predicate(size, operator, quantity):
    if size <= 0:
        return False  # Direction is part of an asserted increase/decrease.
    target = Fraction(quantity)
    if operator == "about":
        # Decimal wording determines a half-open rounding interval.
        half = Fraction(Decimal(5).scaleb(Decimal(quantity).as_tuple().exponent - 1))
        return target - half <= size < target + half
    if operator in ("more", "above"):
        return size > target
    if operator in ("less", "below"):
        return size < target
    if operator == "equal":
        return size == target
    raise UnsupportedAudit("Unsupported change predicate")


def audit(claim, evidence, catalog):
    """Return independent verdict/readings, or explicitly reject unsupported checks.

    Missing or duplicate evidence, incompatible pp units, and nonpositive percent
    baselines produce INSUFFICIENT_EVIDENCE; unsupported transforms raise
    UnsupportedAudit so callers count them as unscored instead of successful.
    """
    check = claim.get("verification_check") or {}
    if check.get("kind") in ("compare", "cross", "value"):
        return _audit_legacy(claim, evidence, catalog)
    if check.get("kind") != "change":
        raise UnsupportedAudit("No independent auditor for this operation")
    metric = check.get("left") or {}
    if metric.get("transform") != "level" or metric.get("daily") or check.get("right"):
        raise UnsupportedAudit("Change auditing covers exact level observations only")
    if len(check.get("periods", [])) != 2 or not metric.get("series"):
        raise UnsupportedAudit("Change requires two periods and at least one series")
    if check.get("measure") not in ("percent", "absolute", "pp", "percent_or_pp"):
        raise UnsupportedAudit("Unsupported change measure")
    if check.get("operator") not in ("more", "less", "above", "below", "equal", "about"):
        raise UnsupportedAudit("Unsupported change predicate")
    if check.get("direction") not in (-1, 1) or isinstance(check.get("direction"), bool):
        raise UnsupportedAudit("Invalid change direction")
    if Fraction(check.get("quantity", "0")) <= 0 or Fraction(check.get("scale", "0")) <= 0:
        raise UnsupportedAudit("Positive quantity and scale required")
    readings = []

    def insufficient(reason):
        return {"verdict": "INSUFFICIENT_EVIDENCE", "reason": reason,
                "readings": readings, "displayed_result": None}

    by_key = {(o["series_id"], o["date"]): o["value"] for o in evidence}
    if len(by_key) != len(evidence):
        return insufficient("duplicate_observations")
    required = {(sid, _day(period, catalog[sid])) for sid in metric["series"]
                for period in check["periods"]}
    if set(by_key) != required or any(by_key[key] is None for key in required):
        return insufficient("missing_or_extra_observations")
    for sid in metric["series"]:
        days = [_day(period, catalog[sid]) for period in check["periods"]]
        a, b = (Fraction(by_key[(sid, day)]) for day in days)
        if metric.get("magnitude"):
            a, b = -a, -b
        measures = ("percent", "pp") if check["measure"] == "percent_or_pp" else (check["measure"],)
        for measure in measures:
            if measure == "percent":
                if a <= 0:
                    return insufficient("nonpositive_baseline")
                change = (b / a - 1) * 100
            elif measure == "pp":
                if catalog[sid]["units"] != "Percent":
                    return insufficient("unit_mismatch")
                change = b - a
            else:
                units = catalog[sid]["units"].lower()
                multiplier = 10**9 if "billions" in units else 10**6 if "millions" in units else 1000 if "thousands" in units else 1
                change = (b - a) * multiplier / Fraction(check["scale"])
            size = change * check["direction"]
            readings.append({"left_series": sid, "right_series": None,
                             "measure": measure, "a": str(a), "b": str(b),
                             "result_exact": str(change), "result_rounded": str(rounded(change)),
                             "directed_size_exact": str(size),
                             "holds": _predicate(size, check["operator"], check["quantity"]),
                             "observations": [{"series_id": sid, "date": day,
                                               "value": by_key[(sid, day)]} for day in days]})
    if len({reading["holds"] for reading in readings}) != 1:
        return insufficient("ambiguous_readings")
    return {"verdict": "SUPPORTED" if readings[0]["holds"] else "REFUTED",
            "readings": readings, "displayed_result": readings[0]["result_rounded"]}
