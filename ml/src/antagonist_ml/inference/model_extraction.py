"""Model-selected temporal components and verbatim numeric spans for Jev v2.

No provider calls, credentials or numerical evidence. Bounded source-date syntax
provides choices; the model selects operands. Whitespace token boundaries are
selection coordinates, not linguistic labels.
The model reads source operands in mention order; callers own operation semantics,
series eligibility and any chronological comparison canonicalization.
"""

import calendar
import math
import re
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, localcontext

from .literal_dates import distinct_candidates as date_candidates

VERSION = "jev-source-candidates-v3-distinct-periods"
PREFIX = "extract_"
NONE = "none"
MAX_TOKENS = 254
YEARS = tuple(str(y) for y in range(1850, 2101))
KINDS = {
    "none": "No such temporal reference is stated.",
    "day": "An exact calendar day is stated.",
    "month": "A calendar month is stated, not a daily measurement.",
    "quarter": "A calendar quarter is stated.",
    "year": "A calendar year is stated, without an end-of-year qualifier.",
    "fiscal_year": "A fiscal year is stated; its observation calendar is not implied.",
    "year_end": "The end of a named year is stated; retain that qualifier.",
    "relative": "The period is stated relative to the supplied reference_date.",
    "unresolved": "A temporal reference exists but its kind or boundaries are unclear.",
}
RELATIVE = {
    "none": "No relative expression for this operand.",
    **{
        x: x.replace("_", " ")
        for x in (
            "today",
            "yesterday",
            "tomorrow",
            "this_month",
            "last_month",
            "next_month",
            "this_quarter",
            "last_quarter",
            "next_quarter",
            "this_year",
            "last_year",
            "next_year",
            "this_week",
            "last_week",
            "next_week",
            "days_ago",
            "days_ahead",
            "months_ago",
            "months_ahead",
            "years_ago",
            "years_ahead",
        )
    },
    "unresolved": "Another relative expression, or the anchor is ambiguous.",
}
UNITS = {
    "none": "No unit is stated for a numeric amount, or no numeric amount exists.",
    "relative_percent": "The literal unit is percent or %, including a percentage level such as 6.50%. The operation determines level versus relative change; this label does not.",
    "percentage_points": "Percentage point(s) is explicitly stated.",
    "basis_points": "Basis point(s) is explicitly stated.",
    "index_points": "Index point(s) is explicitly stated.",
    "currency": "A currency amount, possibly per a physical unit.",
    "count": "A count such as people, jobs, homes, vehicles or claims.",
    "physical": "A physical quantity such as barrels, gallons or hours.",
    "other": "A different explicit unit; copy its source span without inventing a conversion.",
    "unclear": "The quantity's unit is ambiguous or contradictory.",
}


def source_tokens(text):
    if not isinstance(text, str) or not text.strip() or len(text) > 8000:
        raise ValueError("Use a nonempty claim of at most 8000 characters")
    tokens = [
        {"text": m[0], "start": m.start(), "end": m.end()}
        for m in re.finditer(r"\S+", text)
    ]
    if len(tokens) > MAX_TOKENS:
        raise ValueError(
            "Source-span selection exceeds 254 tokens; no input was truncated"
        )
    return tokens


def _context(reference_date, time_zone):
    anchor = date.fromisoformat(str(reference_date))
    if not isinstance(time_zone, str) or not time_zone.strip():
        raise ValueError("A time-zone name is required with the reference date")
    return anchor


def _choice(instructions, options):
    if not 1 <= len(options) <= 255:
        raise ValueError("Choice options must fit the provider's 255-option limit")
    return {"type": "choice", "instructions": instructions, "criteria": options}


def _component_questions(text, reference_date, time_zone):
    """Return typed question dictionaries to merge with semantic questions.

    Send the same text in state.claim. Date/source roles are first-mentioned and
    second-mentioned, never earlier/later. No expected values are accepted here.
    """
    _context(reference_date, time_zone)
    tokens = source_tokens(text)
    boundaries = {
        f"t{i}": {"text": t["text"], "start": t["start"], "end": t["end"]}
        for i, t in enumerate(tokens)
    }
    boundaries[NONE] = "No such source span is stated."
    prefix = "Read only what claim states; do not evaluate factual truth. "
    clock = f"Reference date: {reference_date}; time zone: {time_zone}. "
    questions = {}
    for index in (0, 1):
        key = f"{PREFIX}p{index}_"
        role = (
            "FIRST" if index == 0 else "SECOND"
        ) + " temporal operand mentioned in the claim"
        context = (
            prefix
            + f"For the {role}, in source mention order, not chronological order: "
            "exclude amounts, series IDs, index-base years and bond maturities. "
            "Repeated mentions of the same operand are not a new operand. "
        )
        questions[key + "kind"] = _choice(
            context + "What kind of period is stated?", KINDS
        )
        questions[key + "year"] = _choice(
            context
            + "Which year is explicitly assigned to this operand? A year explicitly shared by "
            "two coordinated periods may apply to both. Never fill an unstated year from today's date. "
            "For relative expressions choose none; code resolves them from the supplied anchor.",
            {
                **{y: y for y in YEARS},
                NONE: "No explicit or explicitly shared year.",
                "out_of_range": "An explicit year is outside 1850 through 2100.",
            },
        )
        questions[key + "month"] = _choice(
            context + "Which calendar month is explicitly named?",
            {
                **{str(i): calendar.month_name[i] for i in range(1, 13)},
                NONE: "Not stated/not applicable.",
            },
        )
        questions[key + "quarter"] = _choice(
            context + "Which calendar quarter is explicitly named?",
            {
                **{str(i): f"Quarter {i}" for i in range(1, 5)},
                NONE: "Not stated/not applicable.",
            },
        )
        questions[key + "day"] = _choice(
            context + "Which day of the month is explicitly named? "
            "Do not supply day 1 for a monthly period.",
            {
                **{str(i): str(i) for i in range(1, 32)},
                NONE: "Not stated/not applicable.",
            },
        )
        questions[key + "relative"] = _choice(
            context
            + clock
            + "Which relative expression is stated? Read the expression; do not calculate the resulting date.",
            RELATIVE,
        )
        for component, limit in (("hundreds", 3), ("remainder", 99)):
            questions[key + "offset_" + component] = _choice(
                context
                + "Only for a counted relative expression such as 'seven days ago' or '12 months ago': "
                + (
                    "read the hundreds digit of the stated positive count (0 for counts below 100)."
                    if component == "hundreds"
                    else "read its remainder after removing hundreds (7 for seven, 66 for 366)."
                )
                + " Otherwise choose none. Do not calculate a date or use calendar-year digits.",
                {
                    **{str(i): str(i) for i in range(limit + 1)},
                    NONE: "Not a counted relative expression.",
                },
            )
        for boundary in ("start", "end"):
            questions[key + boundary] = _choice(
                context
                + f"Choose the {'first' if boundary == 'start' else 'last'} token of the source phrase "
                "stating this temporal operand. Shared year context may occur elsewhere; do not include "
                "an unrelated operand just to copy its year. Choose none if absent.",
                boundaries,
            )
    questions[PREFIX + "quantity"] = _choice(
        prefix
        + "Select the COMPLETE explicitly stated numeric change magnitude or level threshold from the "
        "verbatim source candidates. Include the full number, sign, decimal precision and any stated "
        "thousand/million/billion/trillion scale; do not select just a subpart of a larger number. "
        "Candidates are syntactically numeric, NOT preclassified: ignore date years/days, series IDs, "
        "bond maturities, index-base years and other irrelevant numbers. Choose none when no numeric "
        "amount is stated. Equality or 'did not change' does NOT state zero; 'doubled' and 'negative' "
        "are operations, not explicit numeric literals. Do not manufacture an amount.",
        {
            **quantity_candidates(text),
            NONE: "No explicit numeric magnitude or threshold is stated.",
        },
    )
    for boundary in ("start", "end"):
        questions[PREFIX + "unit_" + boundary] = _choice(
            prefix
            + f"Choose the {'first' if boundary == 'start' else 'last'} token of the stated amount unit. "
            "If a symbol shares a token with the amount, select that token. Exclude thousand/million "
            "scale words when a separate unit follows. Choose none if no numeric amount/unit is stated.",
            boundaries,
        )
    questions[PREFIX + "unit_concept"] = _choice(
        prefix
        + "Which unit concept is explicitly stated for the numeric amount? Classify the user's words, "
        "independently of the native unit of any candidate series. The '%' symbol and the word percent "
        "both select relative_percent, whether the statement is a percentage LEVEL or a percent CHANGE. "
        "The caller decides level versus relative change. Relative percent changes can apply to counts "
        "or dollar series. Explicit percentage points are a distinct unit. Do not call '%' unclear "
        "merely because a rate change could require later percent-versus-percentage-point policy. "
        "With no numeric amount choose none.",
        UNITS,
    )
    return questions


SMALL = dict(
    zip(
        (
            "zero one two three four five six seven eight nine ten eleven twelve thirteen "
            "fourteen fifteen sixteen seventeen eighteen nineteen"
        ).split(),
        range(20),
    )
)
TENS = dict(
    zip(
        "twenty thirty forty fifty sixty seventy eighty ninety".split(),
        range(20, 100, 10),
    )
)
BIG = {"thousand": 1000, "million": 10**6, "billion": 10**9, "trillion": 10**12}


def _whole_words(words):
    if words and (words[0] == "and" or words[-1] == "and"):
        raise ValueError("A conjunction is not a numeric value")
    total, group, last_big, previous = 0, 0, float("inf"), None
    for word in words:
        if word == "and":
            continue
        if word in SMALL:
            if previous == "small" or (previous == "tens" and SMALL[word] >= 10):
                raise ValueError("Ambiguous number-word sequence")
            group += SMALL[word]
            previous = "small"
        elif word in TENS:
            if previous in ("small", "tens"):
                raise ValueError("Ambiguous number-word sequence")
            group += TENS[word]
            previous = "tens"
        elif word == "hundred":
            if previous not in (None, "small") or group >= 10:
                raise ValueError("Invalid hundreds expression")
            group = (group or 1) * 100
            previous = "hundred"
        elif word in BIG:
            magnitude = BIG[word]
            if magnitude >= last_big:
                raise ValueError("Number-word scales must descend")
            total += (group or 1) * magnitude
            group, last_big, previous = 0, magnitude, None
        else:
            raise ValueError("Unsupported numeric word")
    return total + group


def normalize_quantity(span):
    """Normalize a selected numeric span; retain decimal precision and scale.

    Supported: exact digit decimals/grouping, English cardinal words, decimal
    words, half/quarter, and explicit large scale words. Unknown syntax fails.
    """
    text = span.strip().strip("\"\u201c\u201d'()[]").rstrip(".,;:")
    text = text.replace("\u2212", "-")
    text = re.sub(r"^([+-])((?:US)?[$£€¥])", r"\2\1", text, flags=re.I)
    text = re.sub(r"^(?:US)?[$\u00a3\u20ac\u00a5]", "", text, flags=re.I)
    text = text.rstrip("%").strip().lower()
    text = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", text)
    words = text.split()
    if not words:
        raise ValueError("No numeric text")
    scale = 1
    if words[-1] in BIG and not any(w in BIG for w in words[:-1]):
        scale = BIG[words.pop()]
        while words and words[-1] in ("of", "a", "an") and len(words) > 1:
            words.pop()
        if words in (["a"], ["an"]):
            words = ["one"]
    text = " ".join(words)
    if re.fullmatch(r"[-+]?\d[\d,]*(?:\.\d+)?", text):
        if "," in text and not re.fullmatch(r"[-+]?\d{1,3}(?:,\d{3})+(?:\.\d+)?", text):
            raise ValueError("Invalid digit grouping")
        quantity = text.replace(",", "").removeprefix("+")
    else:
        sign = ""
        if words and words[0] in ("minus", "negative", "plus", "positive"):
            sign = "-" if words[0] in ("minus", "negative") else ""
            words = words[1:]
        if not words:
            raise ValueError("Sign without numeric value")
        if "point" in words:
            if words.count("point") != 1:
                raise ValueError("Multiple decimal points")
            at = words.index("point")
            before, after = words[:at], words[at + 1 :]
            if not after or any(w not in SMALL or SMALL[w] > 9 for w in after):
                raise ValueError("Decimal words must name individual digits")
            quantity = (
                sign
                + str(_whole_words(before) if before else 0)
                + "."
                + "".join(str(SMALL[w]) for w in after)
            )
        elif words[-1] in ("half", "quarter"):
            fraction = Decimal("0.5" if words[-1] == "half" else "0.25")
            whole = [w for w in words[:-1] if w not in ("a", "an", "and", "of")]
            quantity = sign + format(
                Decimal(_whole_words(whole) if whole else 0) + fraction, "f"
            )
        else:
            quantity = sign + str(_whole_words(words))
    value = Decimal(quantity)
    if not value.is_finite():
        raise ValueError("Non-finite quantity")
    with localcontext() as context:
        context.prec = max(28, len(value.as_tuple().digits) + len(str(scale)) + 2)
        scaled = format(value * scale, "f")
    return {"quantity": quantity, "scale": str(scale), "scaled_quantity": scaled}


def quantity_candidates(text):
    """Enumerate every normalizable contiguous source span of up to six tokens.

    This is syntax-only proposal generation: dates and other numeric distractors
    remain candidates and the model assigns their role. Never silently truncate.
    """
    tokens = source_tokens(text)
    options = {}
    for first in range(len(tokens)):
        for last in range(first, min(first + 6, len(tokens))):
            start, end = tokens[first]["start"], tokens[last]["end"]
            literal = text[start:end]
            try:
                number = normalize_quantity(literal)
            except (ValueError, InvalidOperation):
                continue
            options[f"q{len(options)}"] = {
                "text": literal,
                "start": start,
                "end": end,
                **number,
            }
            if len(options) > 254:
                raise ValueError(
                    "Numeric-span selection exceeds 254 candidates; no candidates were truncated"
                )
    return options


def _span(start, end, tokens, text):
    if start == end == NONE:
        return None
    if start == NONE or end == NONE:
        raise ValueError("Only one source-span boundary is absent")
    a, b = int(start[1:]), int(end[1:])
    if a > b:
        raise ValueError("Reversed source-span boundaries")
    return {
        "text": text[tokens[a]["start"] : tokens[b]["end"]],
        "start": tokens[a]["start"],
        "end": tokens[b]["end"],
    }


def _month(year, month):
    start = date(year, month, 1)
    return (
        f"{year:04d}-{month:02d}",
        start,
        date(year, month, calendar.monthrange(year, month)[1]),
    )


def _relative_period(anchor, mode, count):
    if mode in ("today", "yesterday", "tomorrow", "days_ago", "days_ahead"):
        offset = {"today": 0, "yesterday": -1, "tomorrow": 1}.get(mode)
        offset = (
            offset
            if offset is not None
            else count * (-1 if mode.endswith("ago") else 1)
        )
        target = anchor + timedelta(days=offset)
        return "day", target.isoformat(), target, target
    if mode.endswith("week"):
        offset = {"this_week": 0, "last_week": -1, "next_week": 1}[mode]
        start = anchor - timedelta(days=anchor.weekday()) + timedelta(weeks=offset)
        return "week", None, start, start + timedelta(days=6)
    if mode in ("this_month", "last_month", "next_month", "months_ago", "months_ahead"):
        offset = {"this_month": 0, "last_month": -1, "next_month": 1}.get(mode)
        offset = (
            offset
            if offset is not None
            else count * (-1 if mode.endswith("ago") else 1)
        )
        total = anchor.year * 12 + anchor.month - 1 + offset
        period, start, end = _month(total // 12, total % 12 + 1)
        return "month", period, start, end
    if mode.endswith("quarter"):
        offset = {"this_quarter": 0, "last_quarter": -1, "next_quarter": 1}[mode]
        total = anchor.year * 4 + (anchor.month - 1) // 3 + offset
        year, quarter = total // 4, total % 4 + 1
        return (
            "quarter",
            f"{year:04d}Q{quarter}",
            date(year, quarter * 3 - 2, 1),
            date(year, quarter * 3, calendar.monthrange(year, quarter * 3)[1]),
        )
    if mode in ("this_year", "last_year", "next_year", "years_ago", "years_ahead"):
        offset = {"this_year": 0, "last_year": -1, "next_year": 1}.get(mode)
        offset = (
            offset
            if offset is not None
            else count * (-1 if mode.endswith("ago") else 1)
        )
        year = anchor.year + offset
        return "year", str(year), date(year, 1, 1), date(year, 12, 31)
    raise ValueError("Unresolved relative expression")


def _component_decoder(answers, text, reference_date, time_zone, active_periods=2):
    """Decode only extraction questions; extra semantic answers are ignored.

    Component probabilities are retained, not multiplied or interpreted as a
    joint correctness probability. No acceptance threshold is applied here.
    The caller may supply a separately model-selected operand count (0..2).
    All responses are structurally validated and retained, but inactive period
    answers have no semantic effect and never enter required components.
    """
    if (
        isinstance(active_periods, bool)
        or not isinstance(active_periods, int)
        or active_periods not in (0, 1, 2)
    ):
        raise ValueError("active_periods must be an integer from zero through two")
    anchor = _context(reference_date, time_zone)
    tokens = source_tokens(text)
    questions = build_extraction_questions(text, reference_date, time_zone)
    result = {
        "version": VERSION,
        "status": "decoded",
        "active_periods": active_periods,
        "periods": [],
        "quantity": None,
        "scale": "1",
        "unit": None,
        "quantity_span": None,
        "unit_span": None,
        "component_probabilities": {},
        "raw_components": {},
        "used_components": [],
        "issues": [],
        "provenance_issues": [],
    }
    choices = {}
    for key, question in questions.items():
        a = answers.get(key) if isinstance(answers, dict) else None
        if hasattr(a, "model_dump"):
            a = a.model_dump(mode="json")
        probabilities = a.get("probabilities") if isinstance(a, dict) else None
        selected = a.get("choice") if isinstance(a, dict) else None

        def valid_number(v):
            return (
                isinstance(v, (int, float))
                and not isinstance(v, bool)
                and math.isfinite(v)
                and 0 <= v <= 1
            )

        if (
            not isinstance(a, dict)
            or a.get("type") != "choice"
            or not isinstance(selected, str)
            or selected not in question["criteria"]
            or not isinstance(probabilities, dict)
            or set(probabilities) != set(question["criteria"])
            or not all(valid_number(v) for v in probabilities.values())
            or abs(sum(probabilities.values()) - 1) > 0.001
            or not valid_number(a.get("confidence"))
            or probabilities[selected] < max(probabilities.values()) - 1e-9
        ):
            result["status"] = "invalid_response"
            result["issues"].append(f"Malformed extraction answer: {key}")
            return result
        choices[key] = selected
        result["component_probabilities"][key] = probabilities[selected]
        result["raw_components"][key] = a
    for index in range(active_periods):
        key = f"{PREFIX}p{index}_"

        def get(name, key=key):
            return choices[key + name]

        kind = get("kind")
        used = [key + "kind"]
        row = {
            "role": f"p{index}",
            "status": "absent" if kind == NONE else "unresolved",
            "kind": kind,
            "period": None,
            "start": None,
            "end": None,
            "source_span": None,
            "source_span_policy": "best_effort_provenance_only",
            "relative_anchor": None,
            "used_components": used,
            "issues": [],
        }
        if kind != NONE:
            try:
                row["source_span"] = _span(get("start"), get("end"), tokens, text)
                if row["source_span"] is None:
                    result["provenance_issues"].append(
                        f"p{index}: no source span selected; typed date components retained"
                    )
            except (ValueError, IndexError) as exc:
                result["provenance_issues"].append(f"p{index}: {exc}")
            try:
                if kind == "relative":
                    used.append(key + "relative")
                    relative = get("relative")
                    count = 0
                    if relative.endswith(("_ago", "_ahead")):
                        used += [key + "offset_hundreds", key + "offset_remainder"]
                        count = 100 * int(get("offset_hundreds")) + int(
                            get("offset_remainder")
                        )
                        if not 1 <= count <= 366:
                            raise ValueError(
                                "Counted relative offsets must be between 1 and 366"
                            )
                    resolved_kind, period, start, end = _relative_period(
                        anchor, relative, count
                    )
                    row.update(
                        kind=resolved_kind,
                        period=period,
                        start=start.isoformat(),
                        end=end.isoformat(),
                        relative_anchor={
                            "expression": relative,
                            "reference_date": anchor.isoformat(),
                            "time_zone": time_zone,
                        },
                    )
                else:
                    used.append(key + "year")
                    year = int(get("year"))
                    if kind == "day":
                        used += [key + "month", key + "day"]
                        start = end = date(year, int(get("month")), int(get("day")))
                        period = start.isoformat()
                    elif kind == "month":
                        used.append(key + "month")
                        period, start, end = _month(year, int(get("month")))
                    elif kind == "quarter":
                        used.append(key + "quarter")
                        quarter = int(get("quarter"))
                        period = f"{year:04d}Q{quarter}"
                        start, end = (
                            date(year, quarter * 3 - 2, 1),
                            date(
                                year,
                                quarter * 3,
                                calendar.monthrange(year, quarter * 3)[1],
                            ),
                        )
                    elif kind == "year":
                        period, start, end = (
                            str(year),
                            date(year, 1, 1),
                            date(year, 12, 31),
                        )
                    elif kind in ("fiscal_year", "year_end"):
                        period, start, end = str(year), None, None
                    else:
                        raise ValueError("Unresolved temporal kind")
                    row.update(
                        period=period,
                        start=start.isoformat() if start else None,
                        end=end.isoformat() if end else None,
                    )
                row["status"] = "resolved"
            except (ValueError, KeyError, IndexError, OverflowError) as exc:
                row["issues"].append(str(exc))
                result["issues"].append(f"p{index}: {exc}")
        result["used_components"] += used
        result["periods"].append(row)
    stated = [p for p in result["periods"] if p["source_span"]]
    if (
        len(result["periods"]) == 2
        and result["periods"][0]["status"] == "absent"
        and result["periods"][1]["status"] != "absent"
    ):
        result["issues"].append(
            "A second temporal operand cannot exist without the first"
        )
    if (
        len(stated) == 2
        and stated[0]["source_span"]["start"] >= stated[1]["source_span"]["start"]
    ):
        result["provenance_issues"].append(
            "Selected temporal source spans are not in distinct mention order; typed operand roles retained"
        )
    qkey = PREFIX + "quantity"
    result["used_components"].append(qkey)
    try:
        selected = choices[qkey]
        if selected != NONE:
            option = questions[qkey]["criteria"][selected]
            result["quantity_span"] = {
                key: option[key] for key in ("text", "start", "end")
            }
            result.update(normalize_quantity(option["text"]))
            ukeys = [PREFIX + "unit_start", PREFIX + "unit_end"]
            result["used_components"].append(PREFIX + "unit_concept")
            try:
                result["unit_span"] = _span(*(choices[k] for k in ukeys), tokens, text)
            except (ValueError, IndexError) as exc:
                result["provenance_issues"].append(f"unit: {exc}")
            result["unit"] = choices[PREFIX + "unit_concept"]
            if result["unit"] not in (NONE, "unclear") and result["unit_span"] is None:
                result["provenance_issues"].append(
                    "No unit span selected; typed unit concept retained"
                )
            if result["unit"] == NONE and result["unit_span"] is not None:
                result["provenance_issues"].append(
                    "Unit is marked absent but a best-effort unit span was selected"
                )
            if result["unit"] == "unclear":
                raise ValueError("The amount unit is unresolved")
    except (ValueError, IndexError, InvalidOperation) as exc:
        result["issues"].append(f"quantity: {exc}")
    if result["issues"]:
        result["status"] = "unresolved"
    return result


def build_extraction_questions(text, reference_date, time_zone):
    questions = {
        k: v
        for k, v in _component_questions(text, reference_date, time_zone).items()
        if not k.startswith(("extract_p0_", "extract_p1_"))
    }
    options = {
        **date_candidates(text, reference_date=reference_date, time_zone=time_zone),
        "none": "No such observation date is stated.",
        "unresolved": "The temporal expression cannot be represented by these complete source candidates.",
    }
    relative_hint = (
        "A last-month candidate is the previous calendar month of the supplied reference date, with its original source span retained. "
        if any(isinstance(option, dict) and option.get("relative_anchor") for option in options.values())
        else ""
    )
    for i in (0, 1):
        questions[f"extract_p{i}_date"] = _choice(
            f"Select the {'FIRST' if i == 0 else 'SECOND'} distinct observation date mentioned in the claim, in source order. "
            "Use the whole candidate with its explicit/shared year. "
            f"{relative_hint}Numeric ISO YYYY-MM-DD is a complete date. "
            "Exclude forecasts' horizons, maturities, index-base years and numeric amounts. A week-ending dated observation "
            "uses its stated day; do not invent an average over a week. 'In the year to June 2023' targets June 2023. "
            "A year-earlier baseline not literally dated is computed later; do not invent a second source date. "
            "Keep source order, even when the later date comes first. Select none if absent, unresolved if required but unavailable.",
            options,
        )
    return questions


def decode_extraction(answers, text, reference_date, time_zone, active_periods=2):
    questions = build_extraction_questions(text, reference_date, time_zone)
    result = dict(
        version=VERSION,
        status="decoded",
        active_periods=active_periods,
        periods=[],
        quantity=None,
        scale="1",
        unit=None,
        quantity_span=None,
        unit_span=None,
        component_probabilities={},
        raw_components={},
        used_components=[],
        issues=[],
        provenance_issues=[],
    )
    choices = {}
    for key, question in questions.items():
        a = answers.get(key, {})
        p = a.get("probabilities", {})
        selected = a.get("choice")
        if (
            a.get("type") != "choice"
            or selected not in question["criteria"]
            or set(p) != set(question["criteria"])
            or not all(
                isinstance(v, (int, float))
                and not isinstance(v, bool)
                and math.isfinite(v)
                and 0 <= v <= 1
                for v in p.values()
            )
            or abs(sum(p.values()) - 1) > 0.001
            or p.get(selected, -1) < max(p.values(), default=0) - 1e-9
        ):
            result.update(
                status="invalid_response", issues=[f"Malformed selection: {key}"]
            )
            return result
        choices[key] = selected
        result["component_probabilities"][key] = p[selected]
        result["raw_components"][key] = a
    for i in range(active_periods):
        key = f"extract_p{i}_date"
        selected = choices[key]
        result["used_components"].append(key)
        option = questions[key]["criteria"][selected]
        if not isinstance(option, dict):
            result["issues"].append(f"p{i}: source date absent or unresolved")
            continue
        result["periods"].append(
            dict(
                role=f"p{i}",
                status="resolved",
                kind=option["kind"],
                period=option["period"],
                start=option.get("calendar_start"),
                end=option.get("calendar_end"),
                source_span={k: option[k] for k in ("text", "start", "end")},
                **({"relative_anchor": dict(option["relative_anchor"])} if "relative_anchor" in option else {}),
                used_components=[key],
                issues=[],
            )
        )
    if (
        len(result["periods"]) == 2
        and result["periods"][0]["source_span"]["start"]
        >= result["periods"][1]["source_span"]["start"]
    ):
        result["issues"].append("Dates must remain distinct and in source order")
    key = "extract_quantity"
    selected = choices[key]
    result["used_components"].append(key)
    if selected != "none":
        option = questions[key]["criteria"][selected]
        result.update(normalize_quantity(option["text"]))
        result["quantity_span"] = {k: option[k] for k in ("text", "start", "end")}
        result["unit"] = choices["extract_unit_concept"]
        result["used_components"].append("extract_unit_concept")
        try:
            result["unit_span"] = _span(
                choices["extract_unit_start"],
                choices["extract_unit_end"],
                source_tokens(text),
                text,
            )
        except (ValueError, IndexError):
            result["provenance_issues"].append("Unit span unresolved")
        if result["unit"] == "unclear":
            result["issues"].append("Amount unit unclear")
    elif re.search(
        r"[$£€¥]\s*[+-]?\d|\d(?:[\d,.]*)\s*(?:%|percentage points?|percent\b|jobs\b)",
        text,
    ):
        result["issues"].append(
            "An explicit numeric amount must not be discarded or replaced by an implicit operation"
        )
    if result["issues"]:
        result["status"] = "unresolved"
    return result
