"""Conservative ordering constraints, separate from the frozen neural weights."""

import re

POLICY_VERSION = "preserve-rules-dollar-basis-v2"


def dollar_basis(text):
    """Recognize explicit real/nominal wording; mixed requests stay unconstrained."""
    text = re.sub(r"[‐‑–—]", "-", text.lower())
    nominal = bool(re.search(
        r"\b(nominal|current[- ](?:dollars?|prices?)|not adjusted for inflation|unadjusted for inflation)\b",
        text,
    ))
    text = re.sub(r"\b(?:not adjusted for inflation|unadjusted for inflation)\b", "", text)
    # Negated or comparative requests need interpretation beyond this narrow guard.
    if re.search(r"\b(?:not|rather than|instead of)\b", text):
        return None
    real = bool(re.search(
        r"\b(real|chained|constant[- ](?:dollars?|prices?)|inflation[- ]adjusted|cpi[- ]adjusted|adjusted for inflation)\b",
        text,
    ))
    if real == nominal:
        return None
    return "real" if real else "nominal"


def dollar_mismatch_penalties(query, records):
    """Only demote known opposing dollar units, never infer truth or delete hits.

    A guard applies only when both real and nominal dollar candidates are present.
    Percent/index/person units are unknown here, including real Treasury yields.
    """
    requested = dollar_basis(query)
    bases = []
    for record in records:
        units = record.get("metadata", {}).get("units", "").lower()
        if "dollar" not in units:
            bases.append(None)
        else:
            bases.append("real" if re.search(r"chained|constant|adjusted|\d{4}", units) else "nominal")
    if requested is None or not {"real", "nominal"}.issubset(set(bases)):
        return [0] * len(records)
    return [int(basis is not None and basis != requested) for basis in bases]
