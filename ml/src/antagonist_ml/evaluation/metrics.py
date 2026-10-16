"""Metrics with explicit denominators, including rejection as a separate class."""

from antagonist_ml.data.dataset import REJECT


def classification_metrics(expected, predicted):
    if not expected or len(expected) != len(predicted):
        raise ValueError("Expected nonempty aligned labels")
    predicted = [p or REJECT for p in predicted]
    labels = sorted(set(expected) | set(predicted))
    f1s = []
    for label in labels:
        tp = sum(a == b == label for a, b in zip(expected, predicted))
        fp = sum(a != label and b == label for a, b in zip(expected, predicted))
        fn = sum(a == label and b != label for a, b in zip(expected, predicted))
        f1s.append(2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0)
    accepted = [(a, b) for a, b in zip(expected, predicted) if b != REJECT]
    rejects = [(a, b) for a, b in zip(expected, predicted) if a == REJECT]
    positive = [(a, b) for a, b in zip(expected, predicted) if a != REJECT]
    return {
        "count": len(expected),
        "accuracy": sum(a == b for a, b in zip(expected, predicted)) / len(expected),
        "macro_f1": sum(f1s) / len(f1s),
        "accepted": len(accepted),
        "coverage": len(accepted) / len(expected),
        "error_among_accepted": sum(a != b for a, b in accepted) / len(accepted)
        if accepted
        else None,
        "supported_series_accuracy": sum(a == b for a, b in positive) / len(positive)
        if positive
        else None,
        "false_accepts": sum(b != REJECT for _, b in rejects),
        "rejection_accuracy": sum(b == REJECT for _, b in rejects) / len(rejects)
        if rejects
        else None,
    }
