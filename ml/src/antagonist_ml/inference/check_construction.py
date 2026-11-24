"""Typed check construction and normalized calendar operations; no text grounder."""

import calendar
import re
from datetime import date

from antagonist_contracts import VerificationCheck


def make_check(
    kind,
    left,
    right,
    periods,
    operator,
    quantity=None,
    measure="absolute",
    scale="1",
    direction=1,
):
    return VerificationCheck(
        kind=kind,
        left=left,
        right=right,
        periods=periods,
        operator=operator,
        quantity=quantity,
        measure=measure,
        scale=scale,
        direction=direction,
    )


def period(text):
    value = text.lower().replace("the ", "").replace(",", "")
    if "quarter" in value:
        q = {"first": 1, "second": 2, "third": 3, "fourth": 4}[value.split()[0]]
        return f"{value[-4:]}Q{q}"
    if value.startswith("end of "):
        return value[-4:] + "Q4"
    if value.startswith("fiscal year "):
        return value[-4:]
    if re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?|q[1-4])?", value):
        return value.upper()
    parts = value.split()
    month = [m.lower() for m in calendar.month_name].index(parts[0])
    if len(parts) == 2:
        return f"{int(parts[1]):04}-{month:02}"
    return date(int(parts[2]), month, int(parts[1])).isoformat()


def shift(period_value, months):
    if not re.fullmatch(r"\d{4}-\d{2}", period_value):
        raise ValueError("Implicit previous/year-earlier period requires monthly data")
    year, month = map(int, period_value.split("-"))
    total = year * 12 + month - 1 + months
    return f"{total // 12:04}-{total % 12 + 1:02}"
