"""Experimental compositional rules. No benchmark files, IDs, labels or network access."""

from dataclasses import asdict, dataclass
from datetime import date
import calendar
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MONTH = "(?:" + "|".join(calendar.month_name[1:]) + ")"
DATES = re.compile(
    rf"(?:the )?(?:first|second|third|fourth) quarter of \d{{4}}"
    rf"|(?:the )?end of \d{{4}}|fiscal year \d{{4}}"
    rf"|{MONTH} \d{{1,2}},? \d{{4}}|{MONTH} \d{{4}}"
    r"|\d{4}-\d{2}(?:-\d{2})?|\d{4}Q[1-4]|\b(?:19|20)\d{2}\b",
    re.I,
)
UP = r"higher|larger|wider|more expensive|worth more|cost more|more job openings"
DOWN = r"lower|smaller|narrower|fewer|below"
RISE = r"increased|rose|grew|gained|strengthened|added|doubled"
FALL = r"decreased|fell|shrank|lost|declined"


class Unresolved(ValueError):
    """A specific unsupported or ambiguous interpretation, never a false verdict."""


@dataclass
class Metric:
    series: list[str]
    transform: str = "level"
    magnitude: bool = False
    daily: str | None = None


@dataclass
class Spec:
    kind: str
    left: Metric
    right: Metric | None
    periods: list[str]
    operator: str
    quantity: str | None = None
    measure: str = "absolute"
    scale: str = "1"
    direction: int = 1

    def to_dict(self):
        return asdict(self)


def normalize(text):
    # Inference receives raw text only; normalizations preserve its meaning.
    text = " ".join(text.replace("’", "'").split())
    text = re.sub(
        rf"\b({MONTH}) (and|to) ({MONTH}) (\d{{4}})",
        r"\1 \4 \2 \3 \4", text, flags=re.I,
    )
    text = re.sub(
        r"from the (first|second|third|fourth) to the (first|second|third|fourth) quarter of (\d{4})",
        r"from the \1 quarter of \3 to the \2 quarter of \3", text, flags=re.I,
    )
    return text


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
        raise Unresolved("Implicit previous/year-earlier period requires monthly data")
    year, month = map(int, period_value.split("-"))
    total = year * 12 + month - 1 + months
    return f"{total // 12:04}-{total % 12 + 1:02}"


class Grounder:
    def __init__(self, catalog, *, domain=True):
        self.catalog = catalog
        self.rules = json.loads((HERE / "metrics.json").read_text()) if domain else []

    def metrics(self, text):
        # Longest nonoverlapping topic phrases outrank generic substrings.
        hits = []
        for rule in self.rules:
            for match in re.finditer(r"(?<!\w)(?:" + rule["pattern"] + r")(?!\w)", text, re.I):
                hits.append((match.start(), match.end(), rule))
        for sid in self.catalog:
            for match in re.finditer(r"(?<![\w])" + re.escape(sid) + r"(?![\w])", text, re.I):
                hits.append((match.start(), match.end(), {"series": [sid]}))
        accepted = []
        for start, end, rule in sorted(hits, key=lambda h: (-(h[1] - h[0]), h[0])):
            if not any(start < b and end > a for a, b, _ in accepted):
                accepted.append((start, end, rule))
        accepted.sort(key=lambda h: h[0])
        if any(r["series"] in (["TXUR"], ["CAUR"], ["FLUR"], ["NYUR"]) for _, _, r in accepted):
            accepted = [(a, b, r) for a, b, r in accepted if r["series"] != ["UNRATE"]]
        # Generic unemployment in a jurisdiction sentence must not silently mean US.
        if re.search(r"Vermont|Wyoming|teen unemployment|women's|men's|Asian American|Germany's unemployment|Canada|Germany's inflation|UK inflation", text, re.I):
            raise Unresolved("Unreviewed geography or demographic; catalog absence not established")
        if not accepted:
            raise Unresolved("No unambiguous metric")
        if len(accepted) > 2:
            raise Unresolved("More than two metric mentions")
        result = [Metric(**{k: v for k, v in r.items() if k != "pattern"}) for _, _, r in accepted]
        for metric in result:
            if any(s not in self.catalog for s in metric.series):
                raise Unresolved("Topic's exact series is outside catalog")
        return result

    def ground(self, raw_text):
        text = normalize(raw_text)
        dates = list(DATES.finditer(text))
        periods = [period(m.group()) for m in dates]
        if not 1 <= len(periods) <= 2:
            raise Unresolved("Requires one or two explicit periods")
        metrics = self.metrics(text)
        if re.search(r"federal debt.*% of GDP", text, re.I):
            metrics = [Metric(["GFDEGDQ188S"])]
        # Qualifiers select different economic measures, not just different words.
        if re.search(r"World Bank", text, re.I):
            metrics = [Metric(["FPCPITOTLZGUSA"])]
        if re.search(r"annualized rate|real GDP shrank", text, re.I):
            metrics = [Metric(["A191RL1Q225SBEA"])]
        if re.search(r"from a year earlier|than a year earlier", text, re.I):
            metrics[0].transform = "yoy"
            if re.search(r"lower.*than a year earlier", text, re.I):
                return Spec("value", metrics[0], None, periods, "below", "0")
        if re.search(r"grew faster.*in the year to", text, re.I):
            for metric in metrics:
                metric.transform = "yoy"
        for metric in metrics:
            if metric.daily and any(len(p) == 10 for p in periods):
                metric.series = [metric.daily]
        if re.search(r"(?:not|never) (?:higher|lower|above|below|increased|decreased|rose|fell)", text, re.I):
            raise Unresolved("Negation is not enabled")
        if re.search(r"recession", text, re.I):
            return Spec("value", metrics[0], None, periods, "equal", "1")
        if re.search(r"yield curve.*inverted", text, re.I):
            return Spec("value", metrics[0], None, periods, "below", "0")
        if re.search(r"was (?:negative|positive)", text, re.I):
            return Spec("value", metrics[0], None, periods,
                        "below" if re.search("negative", text, re.I) else "above", "0")
        if len(periods) == 2 and re.search(r"\b(?:than|as)\b", text[dates[0].end():dates[1].start()], re.I):
            # Comparative connector BETWEEN date mentions determines their roles.
            # "More than q between a and b" has no connector between dates.
            periods = list(reversed(periods))
        if len(metrics) == 2:
            if len(periods) != 1:
                raise Unresolved("Two-series comparisons require one common period")
            op = "higher" if re.search(UP + r"|grew faster", text, re.I) else "lower" if re.search(DOWN, text, re.I) else None
            if not op:
                raise Unresolved("Missing cross-series comparison operator")
            return Spec("cross", metrics[0], metrics[1], periods, op)
        metric = metrics[0]
        # Extract quantity only outside dates and topic names; dates never become values.
        masked = text
        for match in reversed(dates):
            masked = masked[:match.start()] + " " * (match.end() - match.start()) + masked[match.end():]
        # One pass prevents erasing "inflation" before matching its longer metric name.
        masked = re.sub("|".join("(?:" + r["pattern"] + ")" for r in self.rules), " ", masked, flags=re.I)
        qmatch = re.search(r"(?<![\w-])(-?\$?\d[\d,]*(?:\.\d+)?)\s*(trillion|billion|million|thousand)?", masked, re.I)
        quantity = qmatch[1].replace("$", "").replace(",", "") if qmatch else None
        multiplier = {None: 1, "thousand": 1000, "million": 10**6, "billion": 10**9, "trillion": 10**12}
        scale = multiplier[qmatch[2].lower() if qmatch and qmatch[2] else None]
        measure = "pp" if re.search(r"percentage points?", text, re.I) else "percent" if "%" in text else "absolute"
        if re.search(r"\b(?:" + RISE + "|" + FALL + r")\b", text, re.I) and not re.search("inflation", text, re.I):
            direction = -1 if re.search(FALL, text, re.I) else 1
            if len(periods) == 1:
                if metric.series == ["A191RL1Q225SBEA"]:
                    return Spec("value", metric, None, periods, "below" if direction < 0 else "above", quantity or "0")
                periods = [shift(periods[0], -1), periods[0]]
            if re.search(r"doubled", text, re.I):
                quantity, measure = "100", "percent"
            if re.search(r"more than half", text, re.I):
                quantity, measure = "50", "percent"
            if quantity is None:
                return Spec("compare", metric, None, periods, "higher" if direction > 0 else "lower")
            op = "more" if re.search(r"more than", text, re.I) or re.search(r"rose more|fell more", text, re.I) else "less" if re.search(r"less than", text, re.I) else "about"
            if measure == "percent" and self.catalog[metric.series[0]]["units"] == "Percent":
                # Rate claims often conflate relative percent and percentage points.
                # Keep both readings instead of silently picking the favorable one.
                measure = "percent_or_pp"
            return Spec("change", metric, None, periods, op, quantity, measure, str(scale), direction)
        if len(periods) == 2:
            op = "higher" if re.search(UP, text, re.I) else "lower" if re.search(DOWN, text, re.I) else "same" if re.search(r"the same", text, re.I) else None
            if not op:
                raise Unresolved("Missing temporal comparison operator")
            if op == "same":
                periods = sorted(periods)
            return Spec("compare", metric, None, periods, op)
        if quantity is None and re.search(r"less than one dollar", text, re.I):
            quantity = "1"
        if quantity is None:
            raise Unresolved("Missing threshold/value")
        op = "above" if re.search(r"above|more than|exceeded|topped", text, re.I) else "below" if re.search(r"below|less than", text, re.I) else "equal" if metric.series == ["DFEDTARU"] else "about"
        return Spec("value", metric, None, periods, op, quantity, measure, str(scale))
