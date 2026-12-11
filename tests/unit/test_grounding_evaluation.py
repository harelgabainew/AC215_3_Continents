# Grounding eval is a regression check, not a model score.
import json
from pathlib import Path

from scripts.evaluate_baseline import evaluate, oracle_candidates


def test_development_examples_are_explicit_regression_not_a_trained_model_score():
    path = (
        Path(__file__).resolve().parents[2]
        / "ml/data/evaluation/grounding_development.json"
    )
    cases = json.loads(path.read_text(encoding="utf-8"))
    report = evaluate(cases, oracle_candidates)
    assert report["cases"] == 30
    assert report["exact_grounding_accuracy"] == 1
    assert report["unsupported_abstention_accuracy"] == 1
    assert report["evaluation_kind"] == "development_regression_not_held_out"


def test_evaluation_exposes_missing_retrieval_instead_of_inventing_a_candidate():
    path = (
        Path(__file__).resolve().parents[2]
        / "ml/data/evaluation/grounding_development.json"
    )
    report = evaluate(json.loads(path.read_text(encoding="utf-8")), lambda text: [])
    assert report["retrieval_recall_at_5"] == 0
    assert report["accepted_case_coverage"] == 0
