"""Portable linear softmax inference; sklearn is needed only for training."""

import math
import re
from antagonist_ml.data.dataset import REJECT
from antagonist_ml.inference.grounding import normalize_subject

COMMON_WORDS = set(
    "overall nationwide headline aggregate total national seasonally adjusted in the for on".split()
)
SERIES_WORDS = {
    "UNRATE": set("civilian unemployment jobless rate".split()),
    "PAYEMS": set("nonfarm payroll payrolls jobs employment employees all".split()),
    "CPIAUCSL": set("consumer price index cpi level urban consumers all items".split()),
}


def subject_in_scope(subject, series_id):
    """Explicit semantic boundary for the three-series pilot, not learned confidence."""
    text = normalize_subject(subject)
    text, national = re.subn(r"\bu\.s\.|\bus\b|\bunited states\b", " ", text)
    if re.search(r"[^a-z\s.-]", text):
        return False  # Do not discard numeric age groups or other qualifiers.
    words = set(re.findall(r"[a-z]+", text))
    if (
        not national
        or not words
        or not words <= COMMON_WORDS | SERIES_WORDS.get(series_id, set())
    ):
        return False
    if series_id == "UNRATE":
        return (
            bool(words & {"unemployment", "jobless"})
            and "rate" in words
            and not words & {"nonfarm", "payroll", "cpi", "index"}
        )
    if series_id == "PAYEMS":
        return (
            "nonfarm" in words
            and bool(words & {"employment", "jobs", "employees", "payrolls"})
            and not words & {"rate", "cpi", "index", "unemployment"}
        )
    if series_id == "CPIAUCSL":
        return (
            "cpi" in words or {"consumer", "price", "index"} <= words
        ) and not words & {"rate", "unemployment", "payroll", "nonfarm"}
    return False


def probabilities(vector, weights, intercept):
    scores = [
        bias + sum(x * w for x, w in zip(vector, row))
        for row, bias in zip(weights, intercept)
    ]
    largest = max(scores)
    values = [math.exp(score - largest) for score in scores]
    total = sum(values)
    return [value / total for value in values]


def choose(probs, labels, threshold, margin):
    order = sorted(range(len(probs)), key=lambda i: probs[i], reverse=True)
    first, second = order[:2]
    if (
        labels[first] == REJECT
        or probs[first] < threshold
        or probs[first] - probs[second] < margin
    ):
        return None
    return labels[first]


class SeriesSelector:
    def __init__(self, artifact, encoder):
        self.artifact, self.encoder = artifact, encoder
        self.version = artifact["model_version"]

    def select_vector(self, subject, vector, guarded=True):
        probs = probabilities(
            vector, self.artifact["weights"], self.artifact["intercept"]
        )
        selected = choose(
            probs,
            self.artifact["labels"],
            self.artifact["threshold"],
            self.artifact["margin"],
        )
        return (
            selected
            if selected and (not guarded or subject_in_scope(subject, selected))
            else None
        )

    def select(self, subject):
        # Unknown populations, transformations and adjustments never reach softmax.
        if not any(
            subject_in_scope(subject, key) for key in ("UNRATE", "PAYEMS", "CPIAUCSL")
        ):
            return None
        return self.select_vector(subject, self.encoder.encode([subject])[0])
