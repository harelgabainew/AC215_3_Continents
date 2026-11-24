"""Closed, full-match grammar. Explicit IDs work across the catalog; aliases are reviewed."""

import re
from datetime import date

from antagonist_contracts import ClaimSpec, SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.time_resolution import (
    PERIOD,
    RELATIVE,
    observation_date,
    resolve_period,
)
from antagonist_ml.periods import ANNUAL_MEAN

PARSER_VERSION = "fred-calculation-rules-6"
EXAMPLE = "The U.S. unemployment rate increased from May 2024 to June 2024."
SUBJECT = r"(?P<subject>.+?)"
VERB = r"(?P<op>increased|decreased|rose|fell|went up|went down|was unchanged|stayed the same)"
AMOUNT = r"(?:\s+by\s+(?P<quantity>\d+(?:\.\d+)?)(?:\s*(?P<quantity_unit>%|percent|[A-Za-z ]+?)))?"
FORWARD = re.compile(
    rf"{SUBJECT}\s+{VERB}{AMOUNT}"
    rf"\s+from\s+(?P<a>{PERIOD})\s+to\s+(?P<b>{PERIOD})\.?",
    re.IGNORECASE,
)
ANNUAL = re.compile(
    rf"{SUBJECT}\s+annual average\s+{VERB}{AMOUNT}\s+from\s+(?P<a>{PERIOD})\s+to\s+(?P<b>{PERIOD})\.?",
    re.IGNORECASE,
)
YEAR_OVER_YEAR = re.compile(
    rf"{SUBJECT}\s+{VERB}{AMOUNT}\s+year[ -]over[ -]year\s+in\s+(?P<b>{PERIOD})\.?",
    re.IGNORECASE,
)
COMPARISON = re.compile(
    rf"{SUBJECT}\s+(?:was|is)\s+(?P<op>higher|lower)\s+(?:(?:in|on)\s+)?(?P<b>{PERIOD})\s+than\s+(?:(?:in|on)\s+)?(?P<a>{PERIOD})\.?",
    re.IGNORECASE,
)
WINDOW = re.compile(
    rf"{SUBJECT}\s+{VERB}{AMOUNT}\s+(?:(?:during|over|in)\s+)?(?P<window>{RELATIVE})\.?",
    re.IGNORECASE,
)
OPERATORS = {
    "increased": "higher",
    "rose": "higher",
    "went up": "higher",
    "higher": "higher",
    "decreased": "lower",
    "fell": "lower",
    "went down": "lower",
    "lower": "lower",
    "was unchanged": "unchanged",
    "stayed the same": "unchanged",
}


def month_date(value: str) -> str:
    return resolve_period(value).start.isoformat()


def normalize_subject(text):
    return re.sub(r"^the\s+", "", " ".join(text.lower().split()))


def parse_form(text):
    normalized = " ".join(text.split())
    for kind, pattern in (
        ("annual", ANNUAL),
        ("year_over_year", YEAR_OVER_YEAR),
        ("point", FORWARD),
        ("point", COMPARISON),
        ("window", WINDOW),
    ):
        match = pattern.fullmatch(normalized)
        if match:
            return kind, match
    return None, None


class ClaimGrounder:
    def __init__(self, catalog=None):
        self.catalog = catalog or CATALOG
        self.subjects = {}
        for series_id, meta in self.catalog["series"].items():
            for alias in [series_id, *meta.get("aliases", [])]:
                self.subjects[normalize_subject(alias)] = series_id

    def ground(
        self, text: str, candidates: list[SeriesCandidate], *, context=None
    ) -> ClaimSpec:
        claim = ClaimSpec(claim_text=text, parser_version=PARSER_VERSION)
        kind, match = parse_form(text)
        if not match:
            return self._compositional(claim, candidates, context)
        subject = normalize_subject(match["subject"])
        series_id = self.subjects.get(subject)
        if not series_id:
            return self._compositional(claim, candidates, context)
        meta = self.catalog["series"][series_id]
        try:
            if kind == "window":
                claim.resolved_periods = [resolve_period(match["window"], context)]
                raise ValueError(
                    "The period is resolved, but the comparison is ambiguous. Specify starting and ending observations; weekly averages and end-of-week comparisons are not enabled."
                )
            if kind == "annual":
                claim.resolved_periods = [
                    resolve_period(match[key], context) for key in ("a", "b")
                ]
                a, b = [
                    observation_date(p, meta, annual=True, context=context)
                    for p in claim.resolved_periods
                ]
            elif kind == "year_over_year":
                if meta["frequency_short"] != "M":
                    raise ValueError(
                        "Year-over-year comparisons require a monthly series."
                    )
                resolved = resolve_period(match["b"], context)
                claim.resolved_periods = [resolved]
                end = date.fromisoformat(
                    observation_date(resolved, meta, context=context)
                )
                a, b = end.replace(year=end.year - 1).isoformat(), end.isoformat()
            else:
                claim.resolved_periods = [
                    resolve_period(match[key], context) for key in ("a", "b")
                ]
                a, b = [
                    observation_date(p, meta, context=context)
                    for p in claim.resolved_periods
                ]
        except (ValueError, KeyError, IndexError, OverflowError) as error:
            claim.unresolved_fields = ["period_a", "period_b"]
            claim.temporal_issue = (
                str(error)
                if isinstance(error, ValueError) and str(error)
                else "Use valid calendar dates and supported comparison periods."
            )
            claim.series_id, claim.metric = series_id, meta["title"]
            return claim
        if not any(c.series_id == series_id for c in candidates):
            claim.unresolved_fields = ["series_id"]
            return claim
        quantity, quantity_unit = (
            match.groupdict().get("quantity"),
            match.groupdict().get("quantity_unit"),
        )
        quantity_unit = quantity_unit.lower() if quantity_unit else None
        percentage = quantity_unit in ("%", "percent")
        if quantity is not None and (
            (not percentage and quantity_unit not in meta.get("quantity_units", {}))
            or OPERATORS[match["op"].lower()] == "unchanged"
        ):
            claim.unresolved_fields = ["claimed_quantity_unit"]
            return claim
        return claim.model_copy(
            update={
                "metric": meta["title"],
                "series_id": series_id,
                "geography": meta["geography"],
                "period_a": a,
                "period_b": b,
                "aggregation": ANNUAL_MEAN if kind == "annual" else meta["aggregation"],
                "transformation": "relative_percent_change"
                if percentage
                else "absolute_change",
                "comparison_basis": "year_over_year"
                if kind == "year_over_year"
                else "point",
                "operator": OPERATORS[match["op"].lower()],
                "unit": meta["units"],
                "claimed_quantity": quantity,
                "claimed_quantity_unit": "percent" if percentage else quantity_unit,
                "unresolved_fields": [],
            }
        )

    def _compositional(self, claim, candidates, context):
        from antagonist_ml.inference.check_periods import (
            observation_day,
            required_observations,
        )

        from .composition import CompositionalGrounder, Unresolved

        try:
            check = CompositionalGrounder(self.catalog["series"]).ground(claim.claim_text)
            required = required_observations(check, self.catalog["series"])
            sid = check.left.series[0]
            meta = self.catalog["series"][sid]
            claim.verification_check = check
            claim.series_id, claim.metric = sid, meta["title"]
            claim.geography, claim.unit = meta["geography"], meta["units"]
            claim.aggregation = meta["aggregation"]
            claim.operator = check.operator
            claim.claimed_quantity, claim.claimed_quantity_unit = check.quantity, check.measure if check.quantity is not None else None
            claim.period_a = observation_day(sid, check.periods[0], self.catalog["series"])
            claim.period_b = observation_day(sid, check.periods[-1], self.catalog["series"])
            if context and any(date.fromisoformat(day) > context.analyzed_at.date() for _, day in required):
                claim.unresolved_fields = ["period_a", "period_b"]
                claim.temporal_issue = "Specify completed observations; forecasts are not enabled."
            elif not {series for series, _ in required} <= {c.series_id for c in candidates}:
                claim.unresolved_fields = ["series_id"]
            return claim
        except (Unresolved, ValueError, KeyError, IndexError, OverflowError) as error:
            claim.unresolved_fields = ["series_id"] if str(error) == "No unambiguous metric" else ["interpretation"]
            claim.temporal_issue = str(error) or "Use supported metrics, periods and comparison wording."
            if re.search(r"\b(latest|currently|as of)\b", claim.claim_text, re.I):
                claim.temporal_issue = "Specify observation dates or months. Latest-available substitution and historical-vintage verification are not enabled."
            return claim
