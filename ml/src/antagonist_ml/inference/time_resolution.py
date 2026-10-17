"""Resolve date expressions against one supplied clock; never select observations."""

import calendar
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from antagonist_contracts import ResolvedPeriod, TimeContext

MONTHS = {
    name.lower(): number
    for names in (calendar.month_name, calendar.month_abbr)
    for number, name in enumerate(names)
    if name
}
MONTHS["sept"] = 9
RELATIVE = r"(?:today|yesterday|(?:this|last) (?:week|month|year)|(?:seven|\d+) days ago|(?:the )?last (?:seven|\d+) days)"
ABSOLUTE = r"(?:\d{4}-\d{2}(?:-\d{2})?|[A-Za-z]+\.?\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z]+\.?\s+\d{4}|[A-Za-z]+\.?\s+\d{4}|\d{4})"
PERIOD = rf"(?:{RELATIVE}|{ABSOLUTE})"


def time_context(reference_date=None, time_zone="UTC", now=None):
    captured = now if now is not None else datetime.now(timezone.utc)
    if captured.tzinfo is None or captured.utcoffset() is None:
        raise ValueError("The analysis clock must include a time zone.")
    local_date = captured.astimezone(ZoneInfo(time_zone)).date()
    return TimeContext(
        analyzed_at=captured,
        reference_date=date.fromisoformat(reference_date)
        if reference_date
        else local_date,
        time_zone=time_zone,
        reference_source="user_supplied" if reference_date else "submission",
    )


def resolve_period(expression, context=None):
    text = " ".join(expression.lower().split())
    if re.fullmatch(RELATIVE, text):
        if context is None:
            raise ValueError("Relative dates require a reference date and time zone.")
        anchor = context.reference_date
        if text in ("today", "yesterday"):
            start = anchor - timedelta(days=text == "yesterday")
            end, kind = start, "day"
        elif text.endswith(" days ago"):
            count = text.split()[0]
            start = anchor - timedelta(days=7 if count == "seven" else int(count))
            end, kind = start, "day"
        elif text.endswith(" days"):
            count = text.split()[-2]
            count = 7 if count == "seven" else int(count)
            if not 1 <= count <= 366:
                raise ValueError("Use a rolling period between 1 and 366 days.")
            start, end, kind = (
                anchor - timedelta(days=count),
                anchor - timedelta(days=1),
                "rolling_days",
            )
        elif text.endswith("week"):
            start = anchor - timedelta(
                days=anchor.weekday() + (7 if text.startswith("last") else 0)
            )
            end, kind = start + timedelta(days=6), "week"
        elif text.endswith("month"):
            start = anchor.replace(day=1)
            if text.startswith("last"):
                start = (start - timedelta(days=1)).replace(day=1)
            end, kind = (
                date(
                    start.year,
                    start.month,
                    calendar.monthrange(start.year, start.month)[1],
                ),
                "month",
            )
        else:
            year = anchor.year - (text.startswith("last"))
            start, end, kind = date(year, 1, 1), date(year, 12, 31), "year"
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        start = end = date.fromisoformat(text)
        kind = "day"
    elif re.fullmatch(r"\d{4}", text):
        start, end, kind = date(int(text), 1, 1), date(int(text), 12, 31), "year"
    else:
        parts = text.replace(",", "").replace(".", "").split()
        if re.fullmatch(r"\d{4}-\d{2}", text):
            year, month = map(int, text.split("-"))
            day, kind = 1, "month"
        elif len(parts) == 2:
            month, year, day, kind = MONTHS[parts[0]], int(parts[1]), 1, "month"
        else:
            day, month = (
                (int(parts[0]), MONTHS[parts[1]])
                if parts[0].isdigit()
                else (int(parts[1]), MONTHS[parts[0]])
            )
            year, kind = int(parts[2]), "day"
        start = date(year, month, day)
        end = (
            date(year, month, calendar.monthrange(year, month)[1])
            if kind == "month"
            else start
        )
    return ResolvedPeriod(expression=expression, start=start, end=end, granularity=kind)


def observation_date(period, meta, *, annual=False, context=None):
    """Check period meaning before converting to the series' observation-date convention."""
    kind = period.granularity
    if kind in ("week", "rolling_days"):
        raise ValueError(
            "This is a date range. Specify exact observation dates; weekly averages and end-of-week comparisons are not enabled."
        )
    if annual:
        if (
            kind != "year"
            or not meta.get("annual_average")
            or meta["frequency_short"] != "M"
        ):
            raise ValueError(
                "Annual averages require calendar years and a reviewed monthly series (UNRATE, PAYEMS or CPIAUCSL)."
            )
    elif kind == "year":
        raise ValueError(
            "Specify observation dates, or explicitly request an annual average."
        )
    elif kind == "month" and meta["frequency_short"] != "M":
        raise ValueError(
            "This series requires an exact observation date, not a whole month."
        )
    elif kind == "day" and meta["frequency_short"] == "M":
        relative = re.fullmatch(RELATIVE, period.expression.lower())
        if relative or period.start.day != 1:
            raise ValueError(
                "This series is monthly, not daily. Specify two published months; today is not the latest published observation."
            )
    cutoff = (
        context.analyzed_at.astimezone(ZoneInfo(context.time_zone)).date()
        if context
        else None
    )
    if context and re.fullmatch(RELATIVE, period.expression.lower()):
        cutoff = min(cutoff, context.reference_date)
    if cutoff and period.end > cutoff:
        raise ValueError(
            "The requested period has not finished. Specify completed periods; forecasts and partial-period comparisons are not enabled."
        )
    return period.start.isoformat()
