"""Source-literal date candidates. No labels, metric guesses or observed values.

Code parses syntax; the model chooses relevant source operands and roles. No
frequency snapping, missing-year guess, implied previous date or week average.
"""

import calendar
from datetime import date
import re

MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
MONTHS.update({name.lower(): i for i, name in enumerate(calendar.month_abbr) if name})
MN = "(?:" + "|".join(sorted(MONTHS, key=len, reverse=True)) + ")"
Q = {"first": 1, "second": 2, "third": 3, "fourth": 4}


def candidates(text):
    hits = []

    def add(start, end, kind, period):
        if any(start < h["end"] and end > h["start"] for h in hits):
            return
        if kind == "day":
            date.fromisoformat(period)
        if kind == "month":
            date.fromisoformat(period + "-01")
        hits.append(
            dict(start=start, end=end, text=text[start:end], kind=kind, period=period)
        )

    # Longer explicit forms take precedence over their component years.
    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        try:
            add(m.start(), m.end(), "day", m[0])
        except ValueError:
            pass
    for m in re.finditer(
        rf"\b({MN})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?[,]?\s+(\d{{4}})\b", text, re.I
    ):
        try:
            add(
                m.start(),
                m.end(),
                "day",
                f"{int(m[3]):04d}-{MONTHS[m[1].lower()]:02d}-{int(m[2]):02d}",
            )
        except ValueError:
            pass
    for m in re.finditer(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MN})\.?\s+(\d{{4}})\b", text, re.I
    ):
        try:
            add(
                m.start(),
                m.end(),
                "day",
                f"{int(m[3]):04d}-{MONTHS[m[2].lower()]:02d}-{int(m[1]):02d}",
            )
        except ValueError:
            pass
    for m in re.finditer(
        r"\b(first|second|third|fourth)\s+quarter\s+(?:of\s+)?(\d{4})\b", text, re.I
    ):
        add(m.start(), m.end(), "quarter", f"{m[2]}Q{Q[m[1].lower()]}")
    for m in re.finditer(r"\b(?:Q([1-4])\s+(\d{4})|(\d{4})Q([1-4]))\b", text, re.I):
        add(m.start(), m.end(), "quarter", f"{m[2] or m[3]}Q{m[1] or m[4]}")
    for m in re.finditer(r"\b(fiscal year|end of)\s+(\d{4})\b", text, re.I):
        add(
            m.start(),
            m.end(),
            "fiscal_year" if m[1].lower() == "fiscal year" else "year_end",
            m[2],
        )
    for m in re.finditer(rf"\b({MN})\.?\s+(\d{{4}})\b", text, re.I):
        add(m.start(), m.end(), "month", f"{m[2]}-{MONTHS[m[1].lower()]:02d}")
    for m in re.finditer(r"\b(\d{4})-(\d{2})\b", text):
        try:
            add(m.start(), m.end(), "month", m[0])
        except ValueError:
            pass
    # Explicit coordinated shared-year constructions, without global year guessing.
    for m in re.finditer(rf"\b({MN})\s+(?:and|to)\s+({MN})\s+(\d{{4}})\b", text, re.I):
        add(m.start(1), m.end(1), "month", f"{m[3]}-{MONTHS[m[1].lower()]:02d}")
    for m in re.finditer(
        r"\b(first|second|third|fourth)\s+to\s+(?:the\s+)?(first|second|third|fourth)\s+quarter\s+(?:of\s+)?(\d{4})\b",
        text,
        re.I,
    ):
        add(m.start(1), m.end(1), "quarter", f"{m[3]}Q{Q[m[1].lower()]}")
    for m in re.finditer(r"\b(?:18|19|20)\d{2}\b", text):
        add(m.start(), m.end(), "year", m[0])
    # Bounds are explicit, never silently truncate provider choices.
    hits.sort(key=lambda h: h["start"])
    if len(hits) > 250:
        raise ValueError("Too many literal date candidates")
    return {f"d{i}": h for i, h in enumerate(hits)}
