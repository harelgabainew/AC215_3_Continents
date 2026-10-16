"""Closed, full-match grammar. Explicit IDs work across the catalog; aliases are reviewed."""

import calendar
import re
from datetime import date
from antagonist_contracts import ClaimSpec, SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.periods import ANNUAL_MEAN

PARSER_VERSION = "fred-calculation-rules-3"
EXAMPLE = "The U.S. unemployment rate increased from May 2024 to June 2024."
MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_name) if name}
PERIOD = r"(?:[A-Za-z]+\s+\d{4}|\d{4}-\d{2}(?:-\d{2})?)"
SUBJECT = r"(?P<subject>.+?)"
VERB = r"(?P<op>increased|decreased|was unchanged|stayed the same)"
AMOUNT = r"(?:\s+by\s+(?P<quantity>\d+(?:\.\d+)?)(?:\s*(?P<quantity_unit>%|percent|[A-Za-z ]+?)))?"
FORWARD = re.compile(
    rf"{SUBJECT}\s+{VERB}{AMOUNT}"
    rf"\s+from\s+(?P<a>{PERIOD})\s+to\s+(?P<b>{PERIOD})\.?",
    re.IGNORECASE,
)
ANNUAL = re.compile(
    rf"{SUBJECT}\s+annual average\s+{VERB}{AMOUNT}\s+from\s+(?P<a>\d{{4}})\s+to\s+(?P<b>\d{{4}})\.?",
    re.IGNORECASE,
)
YEAR_OVER_YEAR = re.compile(
    rf"{SUBJECT}\s+{VERB}{AMOUNT}\s+year[ -]over[ -]year\s+in\s+(?P<b>{PERIOD})\.?",
    re.IGNORECASE,
)
COMPARISON = re.compile(
    rf"{SUBJECT}\s+was\s+(?P<op>higher|lower)\s+in\s+(?P<b>{PERIOD})\s+than\s+(?:in\s+)?(?P<a>{PERIOD})\.?",
    re.IGNORECASE,
)
OPERATORS = {
    "increased": "higher",
    "higher": "higher",
    "decreased": "lower",
    "lower": "lower",
    "was unchanged": "unchanged",
    "stayed the same": "unchanged",
}


def month_date(value: str) -> str:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date.fromisoformat(value).isoformat()
    if re.fullmatch(r"\d{4}-\d{2}", value):
        year, month = map(int, value.split("-"))
    else:
        name, year_text = value.lower().split()
        month, year = MONTHS[name], int(year_text)
    return date(year, month, 1).isoformat()


def normalize_subject(text):
    return re.sub(r"^the\s+", "", " ".join(text.lower().split()))


def parse_form(text):
    normalized = " ".join(text.split())
    for kind, pattern in (
        ("annual", ANNUAL),
        ("year_over_year", YEAR_OVER_YEAR),
        ("point", FORWARD),
        ("point", COMPARISON),
    ):
        match = pattern.fullmatch(normalized)
        if match:
            return kind, match
    return None, None


class ClaimGrounder:
    def __init__(self, catalog=None, selector=None):
        self.catalog = catalog or CATALOG
        self.selector = selector
        self.subjects = {}
        for series_id, meta in self.catalog["series"].items():
            for alias in [series_id, *meta.get("aliases", [])]:
                self.subjects[normalize_subject(alias)] = series_id

    def ground(self, text: str, candidates: list[SeriesCandidate]) -> ClaimSpec:
        claim = ClaimSpec(claim_text=text, parser_version=PARSER_VERSION)
        kind, match = parse_form(text)
        if not match:
            claim.unresolved_fields = ["interpretation"]
            return claim
        subject = normalize_subject(match["subject"])
        reviewed_id = self.subjects.get(subject)
        explicit_id = (
            subject.upper() if subject.upper() in self.catalog["series"] else None
        )
        model_used = self.selector is not None and explicit_id is None
        if model_used:
            claim.parser_version = f"{PARSER_VERSION}+{self.selector.version}"
            series_id = self.selector.select(subject)
            # A trained choice may not override a reviewed, exact alias definition.
            if reviewed_id and series_id != reviewed_id:
                series_id = None
        else:
            series_id = reviewed_id
        if not series_id:
            claim.unresolved_fields = ["series_id"]
            return claim
        meta = self.catalog["series"][series_id]
        try:
            if kind == "annual":
                if not meta.get("annual_average") or meta["frequency_short"] != "M":
                    raise ValueError()
                a, b = [date(int(match[key]), 1, 1).isoformat() for key in ("a", "b")]
            elif kind == "year_over_year":
                if meta["frequency_short"] != "M":
                    raise ValueError()
                end = date.fromisoformat(month_date(match["b"]))
                if end.day != 1:
                    raise ValueError()
                a, b = end.replace(year=end.year - 1).isoformat(), end.isoformat()
            elif meta["frequency_short"] != "M" and any(
                not re.fullmatch(r"\d{4}-\d{2}-\d{2}", match[key]) for key in ("a", "b")
            ):
                raise ValueError()
            else:
                a, b = month_date(match["a"]), month_date(match["b"])
        except (ValueError, KeyError):
            claim.unresolved_fields = ["period_a", "period_b"]
            return claim
        needs_candidate = not any(c.series_id == series_id for c in candidates)
        if needs_candidate and not model_used:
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
                "unresolved_fields": ["retrieval_candidate"] if needs_candidate else [],
            }
        )
