"""Four-class verdict baseline on structured evidence, independent of verdict labels.

The API calls this in shadow mode. Exact verification remains authoritative.
No verdict, explanation, reason text, or reference label enters the features.
"""

import json
import math
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from antagonist_ml.catalog import CATALOG
from antagonist_ml.data.dataset import content_hash
from antagonist_ml.inference.grounding import normalize_subject, parse_form
from antagonist_ml.periods import ANNUAL_MEAN, observation_groups

LABELS = ("SUPPORTED", "REFUTED", "NO_CONCLUSION", "OUT_OF_SCOPE")
FEATURE_VERSION = "verdict-evidence-v1"
FEATURE_NAMES = (
    "causal_language",
    "forecast_language",
    "unsupported_series",
    "unsupported_operator",
    "unsupported_aggregation",
    "unsupported_quantity_unit",
    "calculation_available",
    "unresolved_interpretation",
    "operator_higher",
    "operator_lower",
    "operator_unchanged",
    "observed_change_sign",
    "has_claimed_amount",
    "amount_difference_sign",
)


def scope_features(claim):
    """Capability signals, not a claim about whether an assertion is true.

    Unknown wording is unresolved, not automatically out of scope. This first
    baseline recognizes explicit causal/forecast wording and known capability gaps.
    """
    kind, match = parse_form(claim.claim_text)
    series_id = claim.series_id
    if series_id is None and match:
        subject = normalize_subject(match["subject"])
        series_id = next(
            (
                key
                for key, meta in CATALOG["series"].items()
                if subject
                in [
                    normalize_subject(key),
                    *map(normalize_subject, meta.get("aliases", [])),
                ]
            ),
            None,
        )
    meta = CATALOG["series"].get(series_id)
    unit = claim.claimed_quantity_unit
    if unit is None and match:
        unit = match.groupdict().get("quantity_unit")
        unit = unit.lower() if unit else None
    unsupported_aggregation = bool(
        meta
        and (
            (
                (claim.aggregation == ANNUAL_MEAN or kind == "annual")
                and not meta.get("annual_average")
            )
            or (kind == "year_over_year" and meta["frequency_short"] != "M")
            or (
                claim.aggregation is not None
                and claim.aggregation not in (meta["aggregation"], ANNUAL_MEAN)
            )
        )
    )
    return [
        int(
            bool(
                re.search(
                    r"\b(cause[ds]?|causing|because of|due to)\b",
                    claim.claim_text,
                    re.I,
                )
            )
        ),
        int(
            bool(
                re.search(
                    r"\b(will|forecast[sd]?|predict[sd]?)\b", claim.claim_text, re.I
                )
            )
        ),
        int(series_id is not None and meta is None),
        int(
            claim.operator is not None
            and claim.operator not in ("higher", "lower", "unchanged")
        ),
        int(unsupported_aggregation),
        int(
            bool(
                meta
                and unit
                and unit not in ("%", "percent")
                and unit not in meta.get("quantity_units", {})
            )
        ),
    ]


def sign(value):
    return int(value > 0) - int(value < 0)


def rounded_fraction(value, places):
    """Exact half-up rounding without a float or Decimal context limit."""
    scale = 10**places
    numerator = abs(value.numerator) * scale
    whole, remainder = divmod(numerator, value.denominator)
    return Fraction(
        sign(value) * (whole + int(2 * remainder >= value.denominator)), scale
    )


def evidence_features(claim, observations, *, calculation_available):
    """Use validated evidence and arithmetic; never accept a verifier verdict.

    Signs are exact rational comparisons, including changes too small for a float.
    Amount distance is measured separately from direction, so no feature is itself
    the SUPPORTED/REFUTED target. Availability comes from the evidence validator.
    """
    delta_sign, amount_sign = 0, 0
    if calculation_available:
        groups = observation_groups(claim)
        values = {row.date: Fraction(row.value) for row in observations}
        a, b = [
            sum((values[d] for d in group), Fraction(0)) / len(group)
            for group in groups
        ]
        delta_sign = sign(b - a)
        actual = (
            (b - a) / a * 100
            if claim.transformation == "relative_percent_change"
            else b - a
        )
        if claim.claimed_quantity is not None:
            expected = Fraction(claim.claimed_quantity)
            if claim.transformation == "relative_percent_change":
                actual = rounded_fraction(
                    actual, -Decimal(claim.claimed_quantity).as_tuple().exponent
                )
            else:
                expected *= Fraction(
                    CATALOG["series"][claim.series_id]["quantity_units"][
                        claim.claimed_quantity_unit
                    ]
                )
            amount_sign = sign(abs(actual) - expected)
    return [
        *scope_features(claim),
        int(calculation_available),
        int(bool(claim.unresolved_fields)),
        *[
            int(calculation_available and claim.operator == op)
            for op in ("higher", "lower", "unchanged")
        ],
        delta_sign,
        int(calculation_available and claim.claimed_quantity is not None),
        amount_sign,
    ]


class VerdictClassifier:
    """Portable tree inference: sklearn is used only in the training job."""

    def __init__(self, artifact):
        self.artifact = artifact
        self.version = artifact["model_version"]

    def predict_vector(self, vector):
        if len(vector) != len(FEATURE_NAMES) or any(
            not math.isfinite(x) for x in vector
        ):
            raise ValueError("Invalid verdict feature vector")
        node = 0
        nodes = self.artifact["nodes"]
        while nodes[node]["feature"] >= 0:
            branch = (
                "left"
                if vector[nodes[node]["feature"]] <= nodes[node]["threshold"]
                else "right"
            )
            node = nodes[node][branch]
        scores = dict(zip(self.artifact["labels"], nodes[node]["scores"]))
        return max(scores, key=scores.get), scores

    def predict(self, claim, observations, *, calculation_available):
        return self.predict_vector(
            evidence_features(
                claim,
                observations,
                calculation_available=calculation_available,
            )
        )


def load_verdict_model(path):
    def require(condition):
        if not condition:
            raise ValueError()

    try:
        artifact = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(artifact, dict):
            raise ValueError()
        body = {k: v for k, v in artifact.items() if k != "model_version"}
        require(artifact["model_version"] == "tree-verdict-" + content_hash(body)[:16])
        require(artifact["format_version"] == 1)
        require(artifact["feature_version"] == FEATURE_VERSION)
        require(artifact["features"] == list(FEATURE_NAMES))
        require(artifact["catalog_fingerprint"] == CATALOG["fingerprint"])
        require(artifact["catalog_policy_version"] == CATALOG["version"])
        require(artifact["labels"] == sorted(LABELS))
        nodes = artifact["nodes"]
        require(isinstance(nodes, list) and 1 <= len(nodes) <= 4095)
        visited = set()
        pending = [0]
        while pending:
            i = pending.pop()
            require(type(i) is int and 0 <= i < len(nodes) and i not in visited)
            visited.add(i)
            node = nodes[i]
            feature = node["feature"]
            require(type(feature) is int and -1 <= feature < len(FEATURE_NAMES))
            if feature == -1:
                scores = node["scores"]
                require(len(scores) == len(LABELS))
                require(
                    all(
                        type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
                        for v in scores
                    )
                )
                require(abs(sum(scores) - 1) < 1e-8)
            else:
                require(
                    type(node["threshold"]) in (int, float)
                    and math.isfinite(node["threshold"])
                )
                pending.extend([node["left"], node["right"]])
        require(len(visited) == len(nodes))
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError("Verdict model artifact is missing or incompatible") from None
    return VerdictClassifier(artifact)
