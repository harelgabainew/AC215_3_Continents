"""Check sklearn training against the exported lightweight inference math."""

import numpy as np
from antagonist_ml.training.train import fit
from antagonist_ml.baseline.classifier_baseline import probabilities, choose
from antagonist_ml.data.dataset import REJECT


def test_trained_coefficients_match_sklearn_probabilities():
    labels = ["CPIAUCSL", "PAYEMS", "UNRATE", REJECT]
    train_x, train_y = [], []
    for i, label in enumerate(labels):
        for scale in (0.9, 1.0, 1.1):
            row = [0.0] * 4
            row[i] = scale
            train_x.append(row)
            train_y.append(label)
    validation_x = np.eye(4).tolist()
    model, settings, trials = fit(train_x, train_y, validation_x, labels)
    assert len(trials) == 48
    expected = model.predict_proba(validation_x)
    for vector, expected_prob, label in zip(validation_x, expected, labels):
        actual = probabilities(vector, model.coef_.tolist(), model.intercept_.tolist())
        np.testing.assert_allclose(actual, expected_prob, rtol=1e-12)
        prediction = choose(
            actual, model.classes_, settings["threshold"], settings["margin"]
        )
        assert prediction == (None if label == REJECT else label)
