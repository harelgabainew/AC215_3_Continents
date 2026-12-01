"""Conservative source-identifier detection for Jev grounding.

Only explicit identifier syntax or a leading catalog token is recognized.
Reviewed phrase patterns can suppress a misleading leading token; their mapped
series are never returned. No labels, parser predictions, provider calls or
candidate metadata outside the supplied catalog keys influence selection.
"""

import json
import re
from pathlib import Path

VERSION = "source-explicit-ids-v2"
RULE_PATH = Path(__file__).with_name("metric_phrases.json")
# Read pattern strings only, not the rule's mapped series or transformation.
# The public functions below perform no I/O and leave their inputs unchanged.
REVIEWED_PATTERNS = tuple(
    re.compile(r"(?<!\w)(?:" + row["pattern"] + r")(?!\w)", re.I)
    for row in json.loads(RULE_PATH.read_bytes())
)
TOKEN = r"(?P<id>[A-Za-z][A-Za-z0-9_]*)"
MARKERS = (
    ("parenthesized", re.compile(r"\(\s*" + TOKEN + r"\s*\)")),
    ("backticked", re.compile(r"`\s*" + TOKEN + r"\s*`")),
    (
        "series_id_label",
        re.compile(r"\bseries\s+id\s*(?:[:=]\s*)?[`'\"(]?\s*" + TOKEN + r"\b", re.I),
    ),
)
LEADING = re.compile(r"^\s*(?:the\s+)?" + TOKEN + r"\b", re.I)


def prose_acronym(text, start, end, *, parenthesized=False):
    """Distinguish a spelled-out abbreviation or qualified metric from ID syntax.

    This detects wording, not a replacement series. Explicit labels/backticks
    remain authoritative even when the prose conflicts with them.
    """
    token = text[start:end].upper()
    if parenthesized:
        words = re.findall(r"[A-Za-z]+", text[:start].rstrip(" ("))
        if len(token) >= 2 and len(words) >= len(token):
            if "".join(w[0].upper() for w in words[-len(token):]) == token:
                return True
    # These words qualify the economic subject instead of identifying a series.
    # Do not apply to arbitrary identifiers such as CPIAUCSL or PAYEMS.
    return token in {"GDP", "GDI", "PCE", "CPI", "PPI"} and bool(re.match(
        r"\s+(?:price\s+index|inflation|deflator|per\s+capita|growth\s+rate)\b", text[end:], re.I))


def explicit_series_mentions(text, catalog):
    """Return source spans for recognized known identifiers, in source order.

    ``catalog`` is a mapping keyed by canonical series IDs. A leading token is
    ignored when a longer reviewed metric phrase covers it (for example PCE in
    'PCE inflation'). Marker syntax remains explicit even with contradictory
    prose; this helper does not resolve that contradiction or substitute IDs.
    """
    if not isinstance(text, str):
        raise TypeError("Expected raw claim text")
    canonical = {sid.casefold(): sid for sid in catalog}
    if len(canonical) != len(catalog):
        raise ValueError("Catalog IDs collide under case-insensitive matching")
    found = {}
    for kind, pattern in MARKERS:
        for match in pattern.finditer(text):
            sid = canonical.get(match["id"].casefold())
            if sid is not None:
                start, end = match.span("id")
                if kind == "parenthesized" and prose_acronym(text, start, end, parenthesized=True):
                    continue
                found.setdefault(
                    (start, end),
                    {
                        "series_id": sid,
                        "start": start,
                        "end": end,
                        "text": text[start:end],
                        "kind": kind,
                    },
                )
    leading = LEADING.match(text)
    if leading:
        sid = canonical.get(leading["id"].casefold())
        start, end = leading.span("id")
        covered = any(
            match.start() <= start and match.end() > end
            for pattern in REVIEWED_PATTERNS
            for match in pattern.finditer(text)
        )
        if sid is not None and not covered and not prose_acronym(text, start, end):
            found.setdefault(
                (start, end),
                {
                    "series_id": sid,
                    "start": start,
                    "end": end,
                    "text": text[start:end],
                    "kind": "leading_id",
                },
            )
    return [found[key] for key in sorted(found)]


def explicit_series_ids(text, catalog):
    """Return deduplicated canonical source IDs; never infer a natural metric."""
    return list(
        dict.fromkeys(
            row["series_id"] for row in explicit_series_mentions(text, catalog)
        )
    )
