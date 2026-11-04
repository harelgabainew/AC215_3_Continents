"""Jev proposal builder for the existing full grounding representation.

Model reads source components and operations; deterministic code assembles and
checks existing catalog/date/unit constraints. No labels or parser predictions
enter requests. This is experiment code, not an application integration.
"""
import calendar
from datetime import date
from decimal import Decimal
from functools import lru_cache
import importlib.util
from itertools import combinations
import json
from pathlib import Path
import re
from types import SimpleNamespace

import yaml
import settings

from model_extraction import build_extraction_questions, decode_extraction
from explicit_ids import explicit_series_ids

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERSION = "source-grounded-v3b"
MIN_PROBABILITY = 0.65
MIN_COMPONENT_PROBABILITY = 0.65

# One typed choice produces a consistent form and metric transformation. These
# are code mappings, not extra model answers or new numerical truth judgments.
CALCULATIONS = {}
for _form in ('compare','value','change'):
    for _view in ('level','yoy','magnitude','magnitude_yoy'):
        CALCULATIONS[f'{_form}_{_view}'] = dict(form=_form,view0=_view,view1='level',aggregation='observation')
for _view in ('level','yoy'):
    CALCULATIONS[f'cross_{_view}'] = dict(form='cross',view0=_view,view1=_view,aggregation='observation')
CALCULATIONS['annual_mean'] = dict(form='compare',view0='level',view1='level',aggregation='annual_mean')
CALCULATIONS['prior_year_level'] = dict(form='compare',view0='level',view1='level',aggregation='year_over_year_endpoints')
CALCULATIONS['unsupported'] = dict(form='other',view0='level',view1='level',aggregation='other')


@lru_cache(maxsize=1)
def catalog():
    raw = json.loads((ROOT / "configs/fred_catalog.json").read_bytes())["series"]
    config = yaml.safe_load((ROOT / "configs/catalog.yaml").read_text(encoding="utf-8"))
    return {r["id"]: {**r, "geography": "As defined by the FRED series", "provider": "FRED",
                       "aggregation": "Exact observation comparison", **config["series"].get(r["id"], {})} for r in raw}


@lru_cache(maxsize=1)
def period_validator():
    path = ROOT / "ml/src/antagonist_ml/inference/check_periods.py"
    spec = importlib.util.spec_from_file_location("existing_period_constraints", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def choice(instructions, options):
    if not 1 <= len(options) <= 255:
        raise ValueError("Choice candidates must fit 255 options")
    return {"type": "choice", "instructions": instructions, "criteria": options}


def build_request(text, candidate_context, reference_date="2026-10-18", time_zone="UTC", extraction_mode="model"):
    if extraction_mode != "model":
        raise ValueError("This full-representation arm uses model extraction; atomic.py preserves the regex control")
    metadata = {}
    for row in candidate_context:
        sid = row["series_id"]
        if sid not in catalog():
            raise ValueError("Unknown retrieved series")
        meta = catalog()[sid]
        metadata[sid] = {key: meta[key] for key in ("title", "units", "frequency", "frequency_short", "seasonal_adjustment", "geography")}
        metadata[sid]["definition_excerpt"] = (meta.get("notes") or "")[:700]
        metadata[sid]["reviewed_aliases"] = meta.get("aliases", [])
    options = {sid: {"series": [sid], "title": meta["title"]} for sid, meta in metadata.items()}
    # Alternatives are actual retrieved definitions, never expected per-case IDs.
    # Common ambiguity pairs are allowed when native units and frequency agree.
    for a, b in combinations(metadata, 2):
        if len(options) >= 240:
            break
        allowed = (metadata[a]["units"], metadata[a]["frequency_short"]) == (metadata[b]["units"], metadata[b]["frequency_short"])
        if settings.enabled('series'):
            rules=json.loads((ROOT/'configs/metric_phrases.json').read_bytes())
            reviewed={frozenset(r['series']) for r in rules if len(r['series'])>1}
            allowed = frozenset((a,b)) in reviewed
        if allowed:
            options[f"alternatives:{a}|{b}"] = {"series": [a, b], "meaning": "Both definitions remain possible; wording does not choose between them.", "titles": [metadata[a]["title"], metadata[b]["title"]]}
    options["none"] = {"series": [], "meaning": "The full measure does not match available definitions, is absent, or cannot be disambiguated among these options."}
    state = {"claim": text, "reference_date": reference_date, "time_zone": time_zone,
             "series_candidates": metadata, "metric_options": options,
             "user_explicit_series_ids": explicit_series_ids(text, catalog()),
             "task": "Interpret one economic claim using its complete wording and retrieved metadata. Do not evaluate its truth."}
    prefix = "Interpret the user's wording, regardless of whether its numerical assertion is true. "
    subject = ("Use the full economic definition: geography, demographic group, real/nominal basis, seasonal adjustment and frequency. "
               "Do not replace a subgroup with a national measure. Bare unemployment rate means US overall unemployment; bare employment is ambiguous. "
               "A price index LEVEL differs from inflation, which may require year-over-year transformation of that index. "
               "Preserve user_explicit_series_ids: they are literal identifiers the user named, not suggestions. If an ID conflicts with the prose definition, choose none. "
               "Pick alternatives only when the wording leaves those specific definitions unresolved; do not add a related but distinct measure. ")
    questions = {
        "scope": choice(prefix + "Which describes the complete claim? A direct two-metric comparison is one claim; a causal explanation contains extra meaning. Equality and 'did not change' are supported.", {
            "single": "One historical comparison, level/threshold assertion, change amount or reviewed sign/binary assertion.",
            "causal": "Contains a causal explanation or inference linking claims.",
            "continuous": "Requires every intervening observation or a continuously monotonic path.",
            "vintage": "Requires a first release, first estimate or historical vintage.",
            "negated": "An unresolved negated comparison such as not higher/not increased, without specifying equality or the opposite direction.",
            "multiple": "Multiple separate assertions or additional quantities would be lost by a single check.",
            "other": "Another unsupported meaning or incomplete assertion.",
        }),
        "form": choice(prefix + "What mathematical statement is being made? A lower reading at a later date is a comparison; an explicit change magnitude is a change. A metric already defined as a growth rate can have a level/threshold assertion.", {
            "compare": "One metric at two periods; direction or equality without a numeric change amount.",
            "change": "One metric changes by a numeric magnitude or an explicit doubling/half-change operation.",
            "value": "One metric at one period compared with a numeric threshold/rounded value, zero/sign, or binary indicator.",
            "cross": "Two different metrics compared at one common period; no numeric difference magnitude.",
            "other": "Cannot faithfully represent the statement with these forms.",
        }),
        "period_count": choice(prefix + "How many distinct observation periods does the claim explicitly mention? 'The second quarter of 2023' is ONE period, not a second operand. A bond maturity, index-base year or numeric amount is not an observation period. A shared year can apply to two named months/quarters. Count only the stated targets; do not add an implied previous month or year.", {
            "none": "No observation period is stated.", "one": "One observation period.",
            "two": "Two observation periods.", "more": "Three or more distinct observation periods.",
        }),
        "metric0": choice(prefix + subject + "Which option represents the FIRST economic metric mentioned?", options),
        "metric1": choice(prefix + subject + "Which option represents the SECOND different economic metric, only for a two-metric comparison? Otherwise choose none.", options),
        "relation": choice(prefix +
            "What relationship does the claim explicitly assert about its comparison TARGET relative to its reference/baseline? "
            "Read the direction words: increased/rose/higher/larger means higher; decreased/fell/lower/smaller means lower; equal/unchanged means same. "
            "Do not reverse this word-level relation for source mention order; a separate question identifies the target operand.", {
                "higher": "The target value is stated to be larger.", "lower": "The target value is stated to be smaller.", "same": "The values are equal.", "none": "No comparison relation is stated or applicable.",
            }),
        "comparison_target": choice(prefix +
            "Which SOURCE-MENTIONED operand is the TARGET described by the comparison direction? For a temporal comparison, operands are the first and second date mentions. "
            "For a two-metric comparison, operands are the first and second economic measures. "
            "'A was higher than B' describes A; 'increased from A to B' describes B; 'compared with A, B was lower' describes B. "
            "Use source mention order, not chronological sorting. Equality can use the first operand as target.", {
                "p0": "The FIRST source-mentioned period or metric is the target.",
                "p1": "The SECOND source-mentioned period or metric is the target.",
                "none": "No two-operand comparison applies or its roles are unclear.",
            }),
        "amount_comparator": choice(prefix + "For a numeric threshold or change amount, what comparison is asserted? Ordinary reported measurements without 'exactly' use rounded/about precision; explicit exact equality is equal.", {
            "about": "Approximately or rounded to the stated precision, including an ordinary reported amount.",
            "equal": "Explicit exact equality.", "above": "The LEVEL is above a threshold.", "below": "The LEVEL is below a threshold.",
            "more": "The magnitude of CHANGE is more than a threshold.", "less": "The magnitude of CHANGE is less than a threshold.", "none": "No numeric comparison applies.",
        }),
        "change_direction": choice(prefix + "For a change assertion (including year-over-year direction without an amount), is the named measure asserted to increase, decrease or stay unchanged? Read baseline-to-target, not token order.", {
            "increase": "Increase/gain/rise/growth.", "decrease": "Decrease/loss/fall/shrinkage.", "unchanged": "No change/equal values.", "none": "No change assertion applies.",
        }),
        "change_baseline": choice(prefix + "For an amount-of-change claim, which source-mentioned period is the stated starting/baseline period? For other forms this answer is ignored.", {
            "p0": "First-mentioned period.", "p1": "Second-mentioned period.", "previous_month": "Only the target month is named; the assertion is a month-to-month change.", "none": "Not stated or not applicable.",
        }),
        "aggregation": choice(prefix + "Which temporal calculation is asserted? Do not infer an annual average from an annual series definition.", {
            "observation": "Use the series' own observations at stated periods.",
            "annual_mean": "Explicit calendar-year average of a monthly series.",
            "year_over_year_endpoints": "Says a level increased/decreased year over year at one named month; compare it with that month one year earlier.",
            "other": "An unsupported temporal aggregation.",
        }),
        "implicit_amount": choice(prefix + "If no literal numeric amount is stated, does a known operation itself specify a threshold or magnitude? Choose none for ordinary higher/lower/unchanged comparisons.", {
            "none": "No implicit numeric operation.", "zero_below": "A balance/series is negative, below zero, or a yield spread is inverted.",
            "zero_above": "A balance/series is positive, above zero.", "binary_one": "A recession indicator states recession occurred (indicator equals one).",
            "double": "The series doubled: a 100 percent relative increase.", "half": "The stated change is half/half the baseline: 50 percent relative change.",
        }),
    }
    for index in (0, 1):
        questions[f"view{index}"] = choice(prefix + f"How should the {'FIRST' if index == 0 else 'SECOND'} economic measure mentioned in the claim be read? Treat an already-published rate series as its own level; use year-over-year only when the requested rate must be computed from a monthly LEVEL series. If this measure is absent choose level.", {
            "level": "Use published values directly.", "yoy": "Compute year-over-year percentage changes from monthly levels.",
            "magnitude": "A deficit is expressed as a positive magnitude of a published signed balance.",
            "magnitude_yoy": "Both signed-balance magnitude and year-over-year transformation are requested.",
        })
    questions.update(build_extraction_questions(text, reference_date, time_zone))
    if settings.enabled('calculation'):
        for key in ('form','aggregation','view0','view1'):
            del questions[key]
        descriptions={}
        for name, mapping in CALCULATIONS.items():
            form,view=mapping['form'],mapping['view0']
            descriptions[name]={'form':form,'interpretation': {
                'compare':'Compare one metric at TWO explicitly stated observation periods; no numeric change amount.',
                'cross':'Compare two different metrics at ONE stated period; no numeric difference amount.',
                'value':'Compare a metric at ONE stated period with a number, zero/sign or binary value.',
                'change':'Calculate an amount of change between a baseline and target, then compare its magnitude with a number.',
                'other':'Cannot preserve the complete claim with a supported calculation.'}[form],
                'metric_reading':{'level':'Published values directly; published rate series already are rates.',
                   'yoy':'Year-over-year percentage rate computed FROM monthly LEVEL data, such as inflation from a price index.',
                   'magnitude':'Negate a signed deficit balance to describe its positive magnitude.',
                   'magnitude_yoy':'Year-over-year rate of a signed-balance magnitude.'}[view]}
        descriptions['annual_mean']='Explicit comparison of calendar-year averages of monthly observations.'
        descriptions['prior_year_level']='Only ONE target month is stated and says a LEVEL rose/fell from a year earlier WITHOUT a numeric amount. Code supplies the prior-year baseline. Never choose for TWO explicitly stated dates.'
        questions['calculation']=choice(prefix+
            "Choose ONE complete calculation. Comparing two inflation rates is compare_yoy; a price LEVEL increasing by X percent is change_level. "
            "'Inflation above X percent' is value_yoy unless an already-published inflation rate is the selected series. "
            "Two explicit dates use compare/change, even when exactly a year apart. 'Year to June' names a June target, not an annual average. "
            "A deficit 'larger' means a larger positive magnitude, not a larger signed balance. Do not infer causation or drop amounts.",descriptions)
    if settings.enabled('precision'):
        questions['amount_comparator']=choice(prefix+
            "Classify explicit comparison wording ONLY, separately from number rounding policy. Use measured for plain 'was 3.9%' or 'rose 2%'. "
            "For an explicitly stated amount, do not replace it with a sign-only statement.",{
                'measured':'Plain reported measurement/change amount without an explicit inequality, exactly, or approximately.',
                'about':'Explicit approximately/about/roughly.', 'equal':'Explicit exactly/equal to.',
                'gt':'Explicit above/more than/exceeded/topped.', 'lt':'Explicit below/less than.',
                'none':'No numeric comparison.'})
    state['experiment_arm']=settings.ARM
    if settings.SEQUENTIAL:
        questions['definition_fit']=choice(
            "Check ENTITY DEFINITIONS ONLY, not claim truth, dates, quantities, calculation, probabilities, or extraction completeness. "
            "Consider metric0 and any NONEMPTY metric1 in resolved_source_selections; metric1=none is normal for one measure. "
            "Compare the selected series' titles/definitions with the claim's stated geography, population/age range, seasonal adjustment and real/nominal basis. "
            "A broader age range cannot stand for a narrower group, even if they overlap. An explicit ID contradicting its prose is incompatible. "
            "Do not demand a seasonal adjustment the user did not specify. Return unresolved ONLY if metric0 itself is none. "
            "A numerical assertion can be false and still refer to the correct entity.",{
                'yes':'Selected nonempty metric definitions match the entity the user describes; no stated qualifier is contradicted.',
                'no':'A specific stated entity qualifier is contradicted or replaced by a different population/measure.',
                'unresolved':'No first metric was selected.'})
    return {"state": state, "questions": questions}


def normalized_period(row, meta):
    period, kind, frequency = row["period"], row["kind"], meta["frequency_short"]
    if row["status"] != "resolved":
        raise ValueError("Unresolved temporal operand")
    if kind == "year_end":
        return period + "Q4" if frequency == "Q" else period + "-12" if frequency == "M" else period if frequency == "A" else period + "-12-31"
    if kind == "day" and frequency in {"M", "Q", "A"}:
        day = date.fromisoformat(period)
        if frequency == "M" and day.day == 1:
            return period[:7]
        if frequency == "Q" and day.day == 1 and day.month in (1, 4, 7, 10):
            return f"{day.year}Q{(day.month - 1) // 3 + 1}"
        if frequency == "A" and period[5:] == meta.get("annual_observation_day", "01-01"):
            return period[:4]
        raise ValueError("Exact date does not match the published observation calendar")
    if kind == "fiscal_year" and "Fiscal" not in meta["frequency"]:
        raise ValueError("Fiscal-year claim requires a fiscal series definition")
    return period


def interpret_response(payload, request):
    state = request["state"]
    text = state["claim"]
    decisions = {}
    extraction = None

    def finish(status, reason, prediction=None):
        return {"status": status, "prediction": prediction, "reason": reason,
                "decisions": decisions, "extraction": extraction}

    answers = payload.get("answers", {})
    if set(answers) != set(request["questions"]):
        return finish("invalid_response", "Unexpected answer keys")
    for name, question in request["questions"].items():
        a = answers[name]
        p = a.get("probabilities", {})
        if a.get("type") != "choice" or a.get("choice") not in question["criteria"] or set(p) != set(question["criteria"]):
            return finish("invalid_response", "Malformed typed selection")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in p.values()) or abs(sum(p.values()) - 1) > 0.001:
            return finish("invalid_response", "Invalid probability distribution")
        decisions[name] = {"choice": a["choice"], "probability": p[a["choice"]]}
    if settings.enabled('calculation'):
        answer=decisions['calculation']
        for key,value in CALCULATIONS[answer['choice']].items():
            decisions[key]={'choice':value,'probability':answer['probability'],'derived_from':'calculation'}
    if settings.enabled('precision'):
        answer=dict(decisions['amount_comparator'])
        form=decisions['form']['choice']
        metric_key=decisions['metric0']['choice']
        series=state['metric_options'][metric_key]['series']
        raw=answer['choice']
        mapped=({'gt':'more' if form=='change' else 'above','lt':'less' if form=='change' else 'below',
                 'measured':'equal' if form=='value' and series==['DFEDTARU'] else 'about'}).get(raw,raw)
        decisions['amount_comparator']={**answer,'choice':mapped,'raw_wording_choice':raw,'derived_from':'wording plus existing precision policy'}
    pick = lambda key: decisions[key]["choice"]
    required = ["scope", "form", "metric0", "aggregation", "view0", "period_count"]
    if settings.SEQUENTIAL:
        if pick('definition_fit')!='yes':
            return finish('abstained','Second-stage selected-metric definition validation did not pass')
        required.append('definition_fit')
    if pick("scope") != "single" or pick("form") == "other" or pick("metric0") == "none" or pick("aggregation") == "other":
        return finish("abstained", "Full assertion or metric is unsupported/ambiguous")
    period_count = {"none": 0, "one": 1, "two": 2}.get(pick("period_count"))
    if not period_count:
        return finish("abstained", "A supported number of observation periods is not stated")
    if pick("form") in {"value", "cross"} and period_count != 1:
        return finish("abstained", "A value or cross-series comparison needs one common period")
    extraction = decode_extraction(answers, text, state["reference_date"], state["time_zone"], active_periods=period_count)
    if extraction["status"] == "invalid_response":
        return finish("invalid_response", "Malformed extraction response")
    if extraction["status"] != "decoded":
        return finish("abstained", "Unresolved source extraction: " + "; ".join(extraction["issues"]))
    required += extraction["used_components"]
    form = pick("form")
    if form in {"compare", "cross"}:
        required += ["relation", "comparison_target"]
    if pick("aggregation") == "year_over_year_endpoints":
        required = [key for key in required if key not in {"relation", "comparison_target"}]
        required += ["change_direction"]
    if form == "cross":
        required += ["metric1", "view1"]
        if pick("metric1") == "none":
            return finish("abstained", "Second metric is unavailable")
    if form in {"value", "change"}:
        required += ["amount_comparator"]
        if extraction["quantity"] is None:
            required += ["implicit_amount"]
    if form == "change":
        required += ["change_direction", "change_baseline"]
    weak = [k for k in required if decisions[k]["probability"] < settings.FIELD_THRESHOLDS.get(k, MIN_COMPONENT_PROBABILITY if k.startswith("extract_") else MIN_PROBABILITY)]
    if weak:
        return finish("abstained", "Uncertain required decisions: " + ", ".join(weak))
    try:
        def metric(index):
            series = state["metric_options"][pick(f"metric{index}")]["series"]
            view = pick(f"view{index}")
            return {"series": series, "transform": "yoy" if "yoy" in view else "level", "magnitude": "magnitude" in view, "daily": None}
        left = metric(0)
        right = metric(1) if form == "cross" else None
        explicitly_named = set(state["user_explicit_series_ids"])
        selected = set(left["series"]) | (set(right["series"]) if right else set())
        if not explicitly_named <= selected:
            return finish("abstained", "The proposed interpretation would substitute or discard an explicit series ID")
        if any(explicitly_named & set(m["series"]) and len(m["series"]) > 1 for m in (left, right) if m):
            return finish("abstained", "An explicit series identifier cannot become an alternative-metric set")
        sid = left["series"][0]
        meta = catalog()[sid]
        stated = [p for p in extraction["periods"] if p["status"] != "absent"]
        if not stated:
            return finish("abstained", "No observation period is stated")
        quantity, scale = extraction["quantity"], extraction["scale"]
        unit = extraction["unit"]
        claim = {"claim_text": text, "parser_version": VERSION, "series_id": sid,
                 "metric": meta["title"], "unit": meta["units"], "geography": meta["geography"],
                 "unresolved_fields": [], "aggregation": "Exact observation comparison", "comparison_basis": "point"}
        if pick("aggregation") == "annual_mean":
            if len(left["series"]) != 1 or left["transform"] != "level" or left["magnitude"]:
                return finish("abstained", "Legacy annual means cannot preserve alternative-series or transformed readings")
            if form != "compare" or len(stated) != 2 or not meta.get("annual_average") or quantity is not None:
                return finish("abstained", "Annual averaging is not reviewed for this combination")
            if any(p["kind"] != "year" for p in stated):
                return finish("abstained", "Annual mean requires complete calendar years")
            if pick("comparison_target") == "none" or stated[0]["period"] == stated[1]["period"]:
                return finish("abstained", "Annual means need distinct years and an explicit comparison target")
            if any(p["period"] + "-12-31" > state["reference_date"] for p in stated):
                return finish("abstained", "Annual means require completed calendar years")
            periods = sorted(p["period"] + "-01-01" for p in stated)
            op = pick("relation")
            target_index = 0 if pick("comparison_target") == "p0" else 1
            if stated[target_index]["period"] < stated[1-target_index]["period"]:
                op = {"higher": "lower", "lower": "higher", "same": "same"}.get(op, op)
            claim.update(period_a=periods[0], period_b=periods[1], operator="unchanged" if op == "same" else op,
                         aggregation="Calendar-year mean of 12 monthly observations", transformation="absolute_change",
                         claimed_quantity=None, claimed_quantity_unit=None, verification_check=None)
            return finish("grounded", "Model interpretation assembled as an existing annual-mean claim", claim)
        periods = [normalized_period(p, meta) for p in stated]
        if form == "compare" and pick("aggregation") != "year_over_year_endpoints":
            if pick("comparison_target") == "none":
                return finish("abstained", "Comparison target is unclear")
            if pick("comparison_target") == "p0":
                periods = list(reversed(periods))
        if form == "cross" and pick("comparison_target") == "p1":
            left, right = right, left
            sid, meta = left["series"][0], catalog()[left["series"][0]]
            claim.update(series_id=sid, metric=meta["title"], unit=meta["units"], geography=meta["geography"])
        if pick("aggregation") == "year_over_year_endpoints":
            if form != "compare" or len(periods) != 1 or meta["frequency_short"] != "M":
                return finish("abstained", "Year-earlier endpoint comparison requires one monthly target")
            periods = [f"{int(periods[0][:4])-1}{periods[0][4:]}", periods[0]]
            # relation question mentions two source operands; this form instead
            # needs the asserted direction, so it must still state one uniquely.
        if form == "compare" and quantity is not None:
            return finish("abstained", "A comparison cannot discard an explicit numeric amount")
        if form == "cross":
            if pick("comparison_target") == "none":
                return finish("abstained", "Cross-series comparison target is unclear")
            if quantity is not None:
                return finish("abstained", "A cross-series comparison cannot discard a numeric difference")
            if left["transform"] != right["transform"]:
                return finish("abstained", "Cross-series transformations differ")
            for a in left["series"]:
                for b in right["series"]:
                    units = [catalog()[s]["units"].lower() for s in (a, b)]
                    if left["transform"] == "level" and units[0] != units[1] and not all(u in ("millions of dollars", "billions of dollars") for u in units) and {a,b} != {"JTSJOL", "UNEMPLOY"}:
                        return finish("abstained", "Cross-series unit conversion is not reviewed")
        measure = "absolute"
        operator = pick("relation") if form in {"compare", "cross"} else pick("amount_comparator")
        if pick("aggregation") == "year_over_year_endpoints":
            operator = {"increase": "higher", "decrease": "lower", "unchanged": "same"}.get(pick("change_direction"), "none")
        direction = -1 if pick("change_direction") == "decrease" else 1
        if quantity is not None and form in {"value", "change"}:
            native = meta["units"].lower()
            if unit == "basis_points":
                return finish("abstained", "Basis-point tolerance conversion is not represented by existing policy")
            if unit == "currency" and not any(word in native for word in ("dollar", "yen", "euro", "pound", "currency")):
                return finish("abstained", "Currency amount does not match native units")
            if unit == "count" and not any(word in native for word in ("person", "people", "employee", "number", "unit", "job", "claim", "vehicle", "house")):
                return finish("abstained", "Count amount does not match native units")
            if unit == "index_points" and "index" not in native:
                return finish("abstained", "Index-point amount requires an index series")
            if unit == "percentage_points" and native != "percent" and left["transform"] != "yoy":
                return finish("abstained", "Percentage-point amount requires percentage units")
            if form == "value" and unit == "relative_percent" and "percent" not in native and left["transform"] != "yoy":
                return finish("abstained", "A percentage LEVEL requires a percentage-valued metric")
            if unit in {"unclear", "other"}:
                return finish("abstained", "Unreviewed or ambiguous explicit amount unit")
            if unit == "physical":
                unit_text = (extraction.get("unit_span") or {}).get("text", "").lower()
                if not any(word in native and word in unit_text for word in ("hour", "barrel", "gallon", "ton", "mile", "watt")):
                    return finish("abstained", "Physical-unit conversion is not established")
        if form == "change":
            if pick("change_direction") == "none":
                return finish("abstained", "Missing change direction")
            if pick("change_baseline") == "p1":
                periods = list(reversed(periods))
            elif pick("change_baseline") == "previous_month" and len(periods) == 1 and meta["frequency_short"] == "M":
                year, month = map(int, periods[0].split("-")); total = year * 12 + month - 2
                periods = [f"{total//12:04d}-{total%12+1:02d}", periods[0]]
            elif pick("change_baseline") != "p0":
                return finish("abstained", "Missing/ambiguous change baseline")
            if unit == "relative_percent":
                measure = "percent_or_pp" if meta["units"] == "Percent" and "%" in text and not re.search(r"\brelative\b", text, re.I) else "percent"
            elif unit == "percentage_points":
                if meta["units"] != "Percent":
                    return finish("abstained", "Percentage points require a percentage-valued series")
                measure = "pp"
            elif unit == "basis_points":
                if meta["units"] != "Percent":
                    return finish("abstained", "Basis points require a percentage-valued series")
                # Existing quantity precision/rounding must be preserved. Defer
                # this unit conversion rather than invent a tolerance policy.
                return finish("abstained", "Basis-point tolerance conversion is not represented by existing check policy")
            elif unit == "index_points" and not meta["units"].lower().startswith("index"):
                return finish("abstained", "Index points require an index-valued series")
        if quantity is None and form in {"value", "change"}:
            implicit = pick("implicit_amount")
            if implicit in {"zero_below", "zero_above", "binary_one"} and form == "value":
                quantity = "1" if implicit == "binary_one" else "0"
                operator = {"zero_below": "below", "zero_above": "above", "binary_one": "equal"}[implicit]
            elif implicit in {"double", "half"} and form == "change":
                quantity, measure = ("100" if implicit == "double" else "50"), "percent"
            else:
                return finish("abstained", "A numeric threshold or change magnitude is missing")
        if quantity is not None:
            numeric = Decimal(quantity)
            if not numeric.is_finite() or numeric.as_tuple().exponent < -6 or (form == "change" and numeric <= 0):
                return finish("abstained", "Quantity violates the existing calculation policy")
        check = {"kind": form, "left": left, "right": right, "periods": periods,
                 "operator": operator, "quantity": quantity, "measure": measure, "scale": scale, "direction": direction}
        converted = SimpleNamespace(**{**check, "left": SimpleNamespace(**left), "right": SimpleNamespace(**right) if right else None})
        required_days = period_validator().required_observations(converted, catalog())
        if any(day > state["reference_date"] for _, day in required_days):
            return finish("abstained", "Historical checks cannot use future observation dates")
        claim.update(verification_check=check, operator=operator,
                     period_a=period_validator().observation_day(sid, periods[0], catalog()),
                     period_b=period_validator().observation_day(sid, periods[-1], catalog()))
        return finish("grounded", "Typed model proposal satisfies existing period/shape constraints", claim)
    except (KeyError, TypeError, ValueError, IndexError, ArithmeticError):
        return finish("abstained", "Proposal violates existing representation or observation-calendar constraints")
