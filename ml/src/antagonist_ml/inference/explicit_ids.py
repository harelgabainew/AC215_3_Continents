"""Conservative source-identifier detection for Jev grounding.

Only explicit identifier syntax or a leading catalog token is recognized.
Reviewed phrase patterns can suppress a misleading leading token; their mapped
series are never returned. No labels, parser predictions, provider calls or
candidate metadata outside the supplied catalog keys influence selection.
"""

import json
import re


VERSION = "source-explicit-ids-v1"
from antagonist_ml.catalog import ROOT

RULE_PATH = ROOT / "configs/metric_phrases.json"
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
        if sid is not None and not covered:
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
