"""Train/evaluate the four-class evidence verdict model; no network required."""

import argparse
import json
import platform
import sys
from pathlib import Path

import sklearn
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.tree import DecisionTreeClassifier

from antagonist_ml.catalog import CATALOG, ROOT
from antagonist_ml.data.dataset import content_hash
from antagonist_ml.data.verdict_dataset import (
    DEFAULT_DATASET,
    audit,
    read_verdict_dataset,
)
from antagonist_ml.verdict import (
    FEATURE_NAMES,
    FEATURE_VERSION,
    LABELS,
    evidence_features,
    load_verdict_model,
)


def features_for(row):
    from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier

    result = QuantitativeVerifier().verify(row.claim, row.observations)
    # Only calculation availability is passed from the validator, never its label.
    return evidence_features(
        row.claim,
        row.observations,
        calculation_available=result.calculation is not None,
    )


def fit(train_x, train_y, validation_x, validation_y):
    best, trials = None, []
    for depth in (3, 5, 8, 12):
        model = DecisionTreeClassifier(
            max_depth=depth, class_weight="balanced", random_state=2026
        ).fit(train_x, train_y)
        score = f1_score(
            validation_y,
            model.predict(validation_x),
            labels=sorted(LABELS),
            average="macro",
            zero_division=0,
        )
        trials.append({"max_depth": depth, "validation_macro_f1": score})
        if best is None or score > best[0]:
            best = score, model, depth
    return best[1], {"max_depth": best[2], "validation_macro_f1": best[0]}, trials


def export(model):
    tree = model.tree_
    nodes = []
    for i in range(tree.node_count):
        if tree.children_left[i] == -1:
            values = tree.value[i][0]
            nodes.append({"feature": -1, "scores": (values / values.sum()).tolist()})
        else:
            nodes.append(
                {
                    "feature": int(tree.feature[i]),
                    "threshold": float(tree.threshold[i]),
                    "left": int(tree.children_left[i]),
                    "right": int(tree.children_right[i]),
                }
            )
    artifact = {
        "format_version": 1,
        "feature_version": FEATURE_VERSION,
        "features": list(FEATURE_NAMES),
        "labels": model.classes_.tolist(),
        "nodes": nodes,
        "catalog_fingerprint": CATALOG["fingerprint"],
        "catalog_policy_version": CATALOG["version"],
    }
    artifact["model_version"] = "tree-verdict-" + content_hash(artifact)[:16]
    return artifact


def evaluate(model, rows):
    expected = [r.label for r in rows]
    predicted = [model.predict_vector(features_for(r))[0] for r in rows]
    return {
        "count": len(rows),
        "accuracy": accuracy_score(expected, predicted),
        "macro_f1": f1_score(
            expected, predicted, labels=sorted(LABELS), average="macro", zero_division=0
        ),
        "labels": sorted(LABELS),
        "confusion_matrix": confusion_matrix(
            expected, predicted, labels=sorted(LABELS)
        ).tolist(),
        "per_class": classification_report(
            expected,
            predicted,
            labels=sorted(LABELS),
            output_dict=True,
            zero_division=0,
        ),
        "errors": [
            {
                "example_id": r.example_id,
                "scenario": r.scenario,
                "expected": y,
                "predicted": p,
            }
            for r, y, p in zip(rows, expected, predicted)
            if y != p
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/verdict-v1")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "services/api/src"))
    rows = read_verdict_dataset(args.dataset)
    splits = audit(rows)
    grouped = {s: [r for r in rows if r.split == s] for s in splits}
    train, validation = grouped["train"], grouped["validation"]
    model, selected, trials = fit(
        [features_for(r) for r in train],
        [r.label for r in train],
        [features_for(r) for r in validation],
        [r.label for r in validation],
    )
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / "model.json"
    path.write_text(json.dumps(export(model), indent=2) + "\n", encoding="utf-8")
    portable = load_verdict_model(path)
    report = {
        "model_version": portable.version,
        "model": "DecisionTreeClassifier",
        "mode": "shadow",
        "target": list(LABELS),
        "dataset_sha256": content_hash([r.model_dump(mode="json") for r in rows]),
        "splits": splits,
        "selected": selected,
        "trials": trials,
        "sklearn_version": sklearn.__version__,
        "python_version": platform.python_version(),
        "source_hashes": {
            str(path.relative_to(ROOT)): content_hash(path.read_text(encoding="utf-8"))
            for path in (
                ROOT / "ml/src/antagonist_ml/verdict.py",
                ROOT / "ml/src/antagonist_ml/training/train_verdict.py",
                ROOT / "ml/src/antagonist_ml/data/verdict_dataset.py",
                ROOT
                / "services/api/src/antagonist_api/verification/quantitative_verifier.py",
            )
        },
        "test": evaluate(portable, grouped["test"]),
        "limitations": [
            "Synthetic claims and controlled mutations; not a human-reviewed golden set.",
            "Structured-interpretation evaluation, not an end-to-end language benchmark.",
            "Approximates the existing verifier from engineered arithmetic and capability features.",
            "Shares scenario templates across date-family splits; tests numeric and source-pair holdout only.",
            "Leaf frequencies are uncalibrated scores, not probabilities of truth.",
        ],
    }
    (args.output / "evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "model_version": portable.version,
                "splits": splits,
                "selected": selected,
                "test_accuracy": report["test"]["accuracy"],
                "test_macro_f1": report["test"]["macro_f1"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
