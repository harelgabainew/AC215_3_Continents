"""Train a small linear classifier on frozen embeddings; export plain JSON weights.

Run: uv run --project ml --extra training python -m antagonist_ml.training.train
"""

import argparse
import json
import platform
import subprocess
from pathlib import Path
from datetime import datetime, timezone
import sklearn
from sklearn.linear_model import LogisticRegression
from antagonist_ml.catalog import CATALOG, ROOT
from antagonist_ml.features import EmbeddingClient, FEATURE_VERSION, DIMENSION
from antagonist_ml.data.dataset import read_dataset, content_hash, REJECT
from antagonist_ml.data.build_splits import audit_splits
from antagonist_ml.baseline.classifier_baseline import choose
from antagonist_ml.evaluation.metrics import classification_metrics
from antagonist_ml.inference.loader import load_selector


def fit(train_x, train_y, validation_x, validation_y):
    """No test data is accepted by this function. Tune only on validation."""
    best, trials = None, []
    for regularization in (0.1, 1.0, 10.0, 100.0):
        model = LogisticRegression(
            C=regularization, max_iter=2000, random_state=2026, class_weight="balanced"
        ).fit(train_x, train_y)
        probs = model.predict_proba(validation_x)
        for threshold in (0.4, 0.55, 0.7, 0.85):
            for margin in (0.0, 0.1, 0.2):
                predicted = [
                    choose(p, model.classes_, threshold, margin) for p in probs
                ]
                metrics = classification_metrics(validation_y, predicted)
                trial = {
                    "C": regularization,
                    "threshold": threshold,
                    "margin": margin,
                    **metrics,
                }
                trials.append(trial)
                # First avoid invalid accepted claims, then maximize macro-F1 and coverage.
                rank = (
                    -metrics["false_accepts"],
                    metrics["macro_f1"],
                    metrics["coverage"],
                )
                if best is None or rank > best[0]:
                    best = rank, model, trial
    return best[1], best[2], trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=ROOT / "ml/data/training/series_selector_v1.jsonl",
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / "artifacts/series-selector-v1"
    )
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    args = parser.parse_args()
    rows = read_dataset(args.dataset)
    splits = audit_splits(rows)
    dataset_hash = content_hash([row.model_dump(mode="json") for row in rows])
    subjects = list(dict.fromkeys(row.subject for row in rows))
    args.output.mkdir(parents=True, exist_ok=True)
    encoder = EmbeddingClient(args.rag_url)
    print(
        f"Embedding {len(subjects)} unique subjects with the pinned RAG encoder",
        flush=True,
    )
    vectors = encoder.encode(subjects)
    features = dict(zip(subjects, vectors))
    # Persist exact training features, tied to this dataset and encoder, for audit.
    (args.output / "features.json").write_text(
        json.dumps(
            {
                "dataset_sha256": dataset_hash,
                "embedding_revision": CATALOG["embedding_revision"],
                "feature_version": FEATURE_VERSION,
                "features": features,
            }
        ),
        encoding="utf-8",
    )
    unique = {
        split: list({r.subject: r for r in rows if r.split == split}.values())
        for split in splits
    }
    model, selected, trials = fit(
        [features[r.subject] for r in unique["train"]],
        [r.expected_series for r in unique["train"]],
        [features[r.subject] for r in unique["validation"]],
        [r.expected_series for r in unique["validation"]],
    )
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
        dirty = bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"], cwd=ROOT, text=True
            )
        )
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = "unavailable-in-container", None
    code_hash = content_hash(
        {
            str(p.relative_to(ROOT)): p.read_text(encoding="utf-8")
            for p in sorted((ROOT / "ml/src").rglob("*.py"))
        }
    )
    artifact = {
        "format_version": 1,
        "labels": model.classes_.tolist(),
        "weights": model.coef_.tolist(),
        "intercept": model.intercept_.tolist(),
        "dimension": DIMENSION,
        "feature_version": FEATURE_VERSION,
        "embedding_revision": CATALOG["embedding_revision"],
        "catalog_fingerprint": CATALOG["fingerprint"],
        "catalog_policy_version": CATALOG["version"],
        "threshold": selected["threshold"],
        "margin": selected["margin"],
        "C": selected["C"],
        "seed": 2026,
        "sklearn_version": sklearn.__version__,
        "dataset_sha256": dataset_hash,
        "splits": splits,
        "git_commit": commit,
        "dirty_worktree": dirty,
        "training_code_sha256": code_hash,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "score_semantics": "Uncalibrated series-selection softmax; never a claim-truth probability.",
    }
    artifact["model_version"] = "linear-series-" + content_hash(artifact)[:16]
    model_path = args.output / "model.json"
    model_path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    # Load the exported runtime artifact, not the sklearn object, for final evaluation.
    selector = load_selector(model_path, encoder)
    report = {
        "evaluation_kind": "synthetic_grouped_holdout_not_human_gold",
        "model_version": selector.version,
        "dataset_sha256": dataset_hash,
        "splits": splits,
        "selected_on": "validation only",
        "selected_hyperparameters": {
            k: selected[k] for k in ("C", "threshold", "margin")
        },
        "validation_trials": trials,
        "metrics": {},
        "results": [],
        "limitations": [
            "Three series plus reject, not 1,000 trained classes.",
            "Shared controlled grammar and related authored wording; no naturally sourced or human-reviewed test set.",
            "Each subject has three operator variants; report unique subjects as well as rows.",
            "Semantic scope guards are explicit rules, evaluated separately from the learned selector.",
        ],
    }
    for split in ("validation", "test"):
        subset = [r for r in rows if r.split == split]
        for guarded in (False, True):
            predictions = [
                selector.select_vector(r.subject, features[r.subject], guarded)
                for r in subset
            ]
            key = (
                "selector_with_scope_guards"
                if guarded
                else "selector_without_scope_guards"
            )
            report["metrics"][f"{split}_{key}"] = classification_metrics(
                [r.expected_series for r in subset], predictions
            )
            if guarded:
                report["results"].extend(
                    {
                        "id": r.example_id,
                        "split": split,
                        "expected": r.expected_series,
                        "predicted": p or REJECT,
                    }
                    for r, p in zip(subset, predictions)
                )
    (args.output / "evaluation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "model": str(model_path),
                "version": selector.version,
                "selected": report["selected_hyperparameters"],
                "metrics": report["metrics"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
