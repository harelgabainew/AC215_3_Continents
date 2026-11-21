"""Unintegrated experiment: add anchored literal 'last month' date candidates.

No model call, raw-text rewrite, operand selection, truth calculation or runtime
patch. The maintained decoder is unchanged and never imports this file.
"""
import calendar
from datetime import date
import importlib.util
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[3]
_SPEC = importlib.util.spec_from_file_location(
    "experiment_literal_dates", ROOT / "ml/src/antagonist_ml/inference/literal_dates.py"
)
_LITERAL = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_LITERAL)


def candidates(text, *, reference_date, time_zone="UTC"):
    """Return native literal candidates plus bounded anchored last-month choices.

    An explicit ISO reference date is mandatory. The zone is provenance for that
    already-local calendar date; this prototype is deliberately limited to UTC,
    matching the challenge protocol. No inference from system time is allowed.
    """
    if not isinstance(text, str):
        raise TypeError("Text must be a string")
    if not isinstance(reference_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", reference_date):
        raise ValueError("An explicit ISO YYYY-MM-DD reference date is required")
    anchor = date.fromisoformat(reference_date)
    if time_zone != "UTC":
        raise ValueError("This experiment supports the UTC challenge context only")
    rows = [dict(row) for row in _LITERAL.candidates(text).values()]
    total = anchor.year * 12 + anchor.month - 2
    year, month = total // 12, total % 12 + 1
    # date() enforces calendar bounds, including the year-one underflow case.
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    for match in re.finditer(r"\blast\s+month\b", text, re.IGNORECASE):
        # 'Last month of 2020', 'last month before X' etc. need a different anchor.
        # Do not collapse them to the submission's previous calendar month.
        if re.match(r"\s+(?:of|before|after|in)\b", text[match.end():], re.IGNORECASE):
            continue
        if re.search(r"\b(?:second|third|fourth)\s+(?:to\s+)?$", text[:match.start()], re.IGNORECASE):
            continue
        if any(match.start() < row["end"] and match.end() > row["start"] for row in rows):
            continue
        rows.append({"start": match.start(), "end": match.end(), "text": match.group(),
                     "kind": "month", "period": f"{year:04d}-{month:02d}",
                     "relative_anchor": {"expression": "last_month", "reference_date": reference_date,
                                         "time_zone": time_zone},
                     "calendar_start": start.isoformat(), "calendar_end": end.isoformat(),
                     "candidate_source": "experimental_last_month_v1"})
    rows.sort(key=lambda row: row["start"])
    if len(rows) > 250:
        raise ValueError("Too many date candidates; no candidates were truncated")
    return {f"d{i}": row for i, row in enumerate(rows)}
