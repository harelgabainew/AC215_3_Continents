"""Source and calculation questions for the pinned two-stage Jev protocol."""

import json
import re
from itertools import combinations

from antagonist_ml.catalog import CATALOG, ROOT

from .explicit_ids import explicit_series_ids
from .model_extraction import build_extraction_questions

CALCULATIONS = {}
for _form in ("compare", "value", "change"):
    for _view in ("level", "yoy", "magnitude", "magnitude_yoy"):
        CALCULATIONS[f"{_form}_{_view}"] = dict(
            form=_form, view0=_view, view1="level", aggregation="observation"
        )
for _view in ("level", "yoy"):
    CALCULATIONS[f"cross_{_view}"] = dict(
        form="cross", view0=_view, view1=_view, aggregation="observation"
    )
CALCULATIONS["annual_mean"] = dict(
    form="compare", view0="level", view1="level", aggregation="annual_mean"
)
CALCULATIONS["prior_year_level"] = dict(
    form="compare", view0="level", view1="level", aggregation="year_over_year_endpoints"
)
CALCULATIONS["unsupported"] = dict(
    form="other", view0="level", view1="level", aggregation="other"
)
for _form in ("range_high", "range_low"):
    for _view in ("level", "yoy"):
        CALCULATIONS[f"{_form}_{_view}"] = dict(
            form=_form, view0=_view, view1="level", aggregation="observation"
        )


def catalog():
    return CATALOG["series"]


def choice(instructions, options):
    if not 1 <= len(options) <= 255:
        raise ValueError("Choice candidates must fit 255 options")
    return {"type": "choice", "instructions": instructions, "criteria": options}


def build_request(text, candidate_context, reference_date, time_zone="UTC"):
    # A routing hint exposes existing range operations; it never selects a verdict.
    range_hint = bool(re.search(r"\b(?:highest|lowest)\b", text, re.IGNORECASE))
    metadata = {}
    for row in candidate_context:
        sid = row["series_id"]
        if sid not in catalog():
            raise ValueError("Unknown retrieved series")
        meta = catalog()[sid]
        metadata[sid] = {
            key: meta[key]
            for key in (
                "title",
                "units",
                "frequency",
                "frequency_short",
                "seasonal_adjustment",
                "geography",
            )
        }
        metadata[sid]["definition_excerpt"] = (meta.get("notes") or "")[:700]
        metadata[sid]["reviewed_aliases"] = meta.get("aliases", [])
    options = {
        sid: {"series": [sid], "title": meta["title"]} for sid, meta in metadata.items()
    }
    for a, b in combinations(metadata, 2):
        if len(options) >= 240:
            break
        allowed = (metadata[a]["units"], metadata[a]["frequency_short"]) == (
            metadata[b]["units"],
            metadata[b]["frequency_short"],
        )
        rules = json.loads((ROOT / "configs/metric_phrases.json").read_bytes())
        reviewed = {frozenset(r["series"]) for r in rules if len(r["series"]) > 1}
        allowed = frozenset((a, b)) in reviewed
        if allowed:
            options[f"alternatives:{a}|{b}"] = {
                "series": [a, b],
                "meaning": "Both definitions remain possible; wording does not choose between them.",
                "titles": [metadata[a]["title"], metadata[b]["title"]],
            }
    options["none"] = {
        "series": [],
        "meaning": "The full measure does not match available definitions, is absent, or cannot be disambiguated among these options.",
    }
    state = {
        "claim": text,
        "reference_date": reference_date,
        "time_zone": time_zone,
        "series_candidates": metadata,
        "metric_options": options,
        "user_explicit_series_ids": explicit_series_ids(text, catalog()),
        "task": "Interpret one economic claim using its complete wording and retrieved metadata. Do not evaluate its truth.",
    }
    prefix = "Interpret the user's wording, regardless of whether its numerical assertion is true. "
    subject = "Use the full economic definition: geography, demographic group, real/nominal basis, seasonal adjustment and frequency. Do not replace a subgroup with a national measure. Bare unemployment rate means US overall unemployment; bare employment is ambiguous. A price index LEVEL differs from inflation, which may require year-over-year transformation of that index. Preserve user_explicit_series_ids: they are literal identifiers the user named, not suggestions. If an ID conflicts with the prose definition, choose none. Pick alternatives only when the wording leaves those specific definitions unresolved; do not add a related but distinct measure. "
    questions = {
        "scope": choice(
            prefix
            + "Which describes the complete claim? A direct two-metric comparison is one claim; a causal explanation contains extra meaning. Equality and 'did not change' are supported.",
            {
                "single": "One historical comparison, level/threshold assertion, change amount or reviewed sign/binary assertion.",
                "causal": "Contains a causal explanation or inference linking claims.",
                "continuous": "Requires every intervening observation or a continuously monotonic path.",
                "vintage": "Requires a first release, first estimate or historical vintage.",
                "negated": "An unresolved negated comparison such as not higher/not increased, without specifying equality or the opposite direction.",
                "multiple": "Multiple separate assertions or additional quantities would be lost by a single check.",
                "other": "Another unsupported meaning or incomplete assertion.",
            },
        ),
        "form": choice(
            prefix
            + "What mathematical statement is being made? A lower reading at a later date is a comparison; an explicit change magnitude is a change. A metric already defined as a growth rate can have a level/threshold assertion.",
            {
                "compare": "One metric at two periods; direction or equality without a numeric change amount.",
                "change": "One metric changes by a numeric magnitude or an explicit doubling/half-change operation.",
                "value": "One metric at one period compared with a numeric threshold/rounded value, zero/sign, or binary indicator.",
                "cross": "Two different metrics compared at one common period; no numeric difference magnitude.",
                "other": "Cannot faithfully represent the statement with these forms.",
            },
        ),
        "period_count": choice(
            prefix
            + "How many distinct observation periods does the claim explicitly mention? 'The second quarter of 2023' is ONE period, not a second operand. A bond maturity, index-base year or numeric amount is not an observation period. A shared year can apply to two named months/quarters. Count only the stated targets; do not add an implied previous month or year.",
            {
                "none": "No observation period is stated.",
                "one": "One observation period.",
                "two": "Two observation periods.",
                "more": "Three or more distinct observation periods.",
            },
        ),
        "metric0": choice(
            prefix
            + subject
            + "Which option represents the FIRST economic metric mentioned?",
            options,
        ),
        "metric1": choice(
            prefix
            + subject
            + "Which option represents the SECOND different economic metric, only for a two-metric comparison? Otherwise choose none.",
            options,
        ),
        "relation": choice(
            prefix
            + "What relationship does the claim explicitly assert about its comparison TARGET relative to its reference/baseline? Read the direction words: increased/rose/higher/larger means higher; decreased/fell/lower/smaller means lower; equal/unchanged means same. Do not reverse this word-level relation for source mention order; a separate question identifies the target operand.",
            {
                "higher": "The target value is stated to be larger.",
                "lower": "The target value is stated to be smaller.",
                "same": "The values are equal.",
                "none": "No comparison relation is stated or applicable.",
            },
        ),
        "comparison_target": choice(
            prefix
            + "Which SOURCE-MENTIONED operand is the TARGET described by the comparison direction? For a temporal comparison, operands are the first and second date mentions. For a two-metric comparison, operands are the first and second economic measures. 'A was higher than B' describes A; 'increased from A to B' describes B; 'compared with A, B was lower' describes B. Use source mention order, not chronological sorting. Equality can use the first operand as target.",
            {
                "p0": "The FIRST source-mentioned period or metric is the target.",
                "p1": "The SECOND source-mentioned period or metric is the target.",
                "none": "No two-operand comparison applies or its roles are unclear.",
            },
        ),
        "amount_comparator": choice(
            prefix
            + "For a numeric threshold or change amount, what comparison is asserted? Ordinary reported measurements without 'exactly' use rounded/about precision; explicit exact equality is equal.",
            {
                "about": "Approximately or rounded to the stated precision, including an ordinary reported amount.",
                "equal": "Explicit exact equality.",
                "above": "The LEVEL is above a threshold.",
                "below": "The LEVEL is below a threshold.",
                "more": "The magnitude of CHANGE is more than a threshold.",
                "less": "The magnitude of CHANGE is less than a threshold.",
                "none": "No numeric comparison applies.",
            },
        ),
        "change_direction": choice(
            prefix
            + "For a change assertion (including year-over-year direction without an amount), is the named measure asserted to increase, decrease or stay unchanged? Read baseline-to-target, not token order.",
            {
                "increase": "Increase/gain/rise/growth.",
                "decrease": "Decrease/loss/fall/shrinkage.",
                "unchanged": "No change/equal values.",
                "none": "No change assertion applies.",
            },
        ),
        "change_baseline": choice(
            prefix
            + "For an amount-of-change claim, which source-mentioned period is the stated starting/baseline period? For other forms this answer is ignored.",
            {
                "p0": "First-mentioned period.",
                "p1": "Second-mentioned period.",
                "previous_month": "Only the target month is named; the assertion is a month-to-month change.",
                "none": "Not stated or not applicable.",
            },
        ),
        "aggregation": choice(
            prefix
            + "Which temporal calculation is asserted? Do not infer an annual average from an annual series definition.",
            {
                "observation": "Use the series' own observations at stated periods.",
                "annual_mean": "Explicit calendar-year average of a monthly series.",
                "year_over_year_endpoints": "Says a level increased/decreased year over year at one named month; compare it with that month one year earlier.",
                "other": "An unsupported temporal aggregation.",
            },
        ),
        "implicit_amount": choice(
            prefix
            + "If no literal numeric amount is stated, does a known operation itself specify a threshold or magnitude? Choose none for ordinary higher/lower/unchanged comparisons.",
            {
                "none": "No implicit numeric operation.",
                "zero_below": "A balance/series is negative, below zero, or a yield spread is inverted.",
                "zero_above": "A balance/series is positive, above zero.",
                "binary_one": "A recession indicator states recession occurred (indicator equals one).",
                "double": "The series doubled: a 100 percent relative increase.",
                "half": "The stated change is half/half the baseline: 50 percent relative change.",
            },
        ),
    }
    for index in (0, 1):
        questions[f"view{index}"] = choice(
            prefix
            + f"How should the {('FIRST' if index == 0 else 'SECOND')} economic measure mentioned in the claim be read? Treat an already-published rate series as its own level; use year-over-year only when the requested rate must be computed from a monthly LEVEL series. If this measure is absent choose level.",
            {
                "level": "Use published values directly.",
                "yoy": "Compute year-over-year percentage changes from monthly levels.",
                "magnitude": "A deficit is expressed as a positive magnitude of a published signed balance.",
                "magnitude_yoy": "Both signed-balance magnitude and year-over-year transformation are requested.",
            },
        )
    questions.update(build_extraction_questions(text, reference_date, time_zone))
    for key in ("form", "aggregation", "view0", "view1"):
        del questions[key]
    descriptions = {}
    for name, mapping in CALCULATIONS.items():
        form, view = (mapping["form"], mapping["view0"])
        if form.startswith("range_") and not range_hint:
            continue
        descriptions[name] = {
            "form": form,
            "interpretation": {
                "compare": "Compare one metric at TWO explicitly stated observation periods; no numeric change amount.",
                "cross": "Compare two different metrics at ONE stated period; no numeric difference amount.",
                "value": "Compare a metric at ONE stated period with a number, zero/sign or binary value.",
                "change": "Calculate an amount of change between a baseline and target, then compare its magnitude with a number.",
                "range_high": "The target is the highest value across every observation in a bounded interval, not just higher than the starting value.",
                "range_low": "The target is the lowest value across every observation in a bounded interval, not just lower than the starting value.",
                "other": "Cannot preserve the complete claim with a supported calculation.",
            }[form],
            "metric_reading": {
                "level": "Published values directly; published rate series already are rates.",
                "yoy": "Year-over-year percentage rate computed FROM monthly LEVEL data, such as inflation from a price index.",
                "magnitude": "Negate a signed deficit balance to describe its positive magnitude.",
                "magnitude_yoy": "Year-over-year rate of a signed-balance magnitude.",
            }[view],
        }
    descriptions["annual_mean"] = (
        "Explicit comparison of calendar-year averages of monthly observations."
    )
    descriptions["prior_year_level"] = (
        "Only ONE target month is stated and says a LEVEL rose/fell from a year earlier WITHOUT a numeric amount. Code supplies the prior-year baseline. Never choose for TWO explicitly stated dates."
    )
    questions["calculation"] = choice(
        prefix
        + "Choose ONE complete calculation. Comparing two inflation rates is compare_yoy; a price LEVEL increasing by X percent is change_level. 'Inflation above X percent' is value_yoy unless an already-published inflation rate is the selected series. Two explicit dates use compare/change, even when exactly a year apart. 'Year to June' names a June target, not an annual average. A deficit 'larger' means a larger positive magnitude, not a larger signed balance. Do not infer causation or drop amounts.",
        descriptions,
    )
    questions["amount_comparator"] = choice(
        prefix
        + "Classify explicit comparison wording ONLY, separately from number rounding policy. Use measured for plain 'was 3.9%' or 'rose 2%'. For an explicitly stated amount, do not replace it with a sign-only statement.",
        {
            "measured": "Plain reported measurement/change amount without an explicit inequality, exactly, or approximately.",
            "about": "Explicit approximately/about/roughly.",
            "equal": "Explicit exactly/equal to.",
            "gt": "Explicit above/more than/exceeded/topped.",
            "lt": "Explicit below/less than.",
            "none": "No numeric comparison.",
        },
    )
    questions["definition_fit"] = choice(
        "Check ENTITY DEFINITIONS ONLY, not claim truth, dates, quantities, calculation, probabilities, or extraction completeness. Consider metric0 and any NONEMPTY metric1 in resolved_source_selections; metric1=none is normal for one measure. Compare the selected series' titles/definitions with the claim's stated geography, population/age range, seasonal adjustment and real/nominal basis. A broader age range cannot stand for a narrower group, even if they overlap. An explicit ID contradicting its prose is incompatible. Do not demand a seasonal adjustment the user did not specify. Return unresolved ONLY if metric0 itself is none. A numerical assertion can be false and still refer to the correct entity.",
        {
            "yes": "Selected nonempty metric definitions match the entity the user describes; no stated qualifier is contradicted.",
            "no": "A specific stated entity qualifier is contradicted or replaced by a different population/measure.",
            "unresolved": "No first metric was selected.",
        },
    )
    if range_hint:
        questions["scope"]["criteria"]["single"] += " Includes a bounded highest/lowest assertion."
        questions["scope"]["criteria"]["continuous"] = (
            "Requires a continuously monotonic path (e.g. increased every month); "
            "a highest/lowest value within a bounded interval is single, not continuous."
        )
        questions["calculation"]["instructions"] += (
            " Highest/lowest requires range_high/range_low over the whole interval. "
            "Never replace it with an endpoint comparison or discard an additional amount. "
            "An all-time record without a bounded interval is unsupported."
        )
        questions["comparison_target"]["instructions"] += (
            " For a range, identify the period described as highest/lowest; the other "
            "period is the interval boundary. In 'in August, highest since May', August "
            "is the target even though it is mentioned first."
        )
        questions["range_bounds"] = choice(
            "Does the source include or exclude the starting observation in its range? "
            "Use inclusive for an explicitly inclusive interval (including its start, "
            "or from X through Y); exclusive for explicitly after/excluding its start. "
            "Bare 'since' without clarification is unresolved. Never infer missing "
            "years or a publication date from the reference clock.",
            {"inclusive": "Include the starting observation.",
             "exclusive": "Begin with the observation immediately after the stated start.",
             "unresolved": "The interval boundary is unclear or not applicable."},
        )
        questions["range_ties"] = choice(
            "For ordinary highest/lowest, ties are allowed. Choose strict only if the "
            "source explicitly requires strictly above/below every earlier value; "
            "do not infer strictness from highest/lowest alone.",
            {"allowed": "Equal extrema count.", "strict": "Must be strictly above/below every earlier value.",
             "unresolved": "Tie semantics are unresolved or not applicable."},
        )
    return {"state": state, "questions": questions}
