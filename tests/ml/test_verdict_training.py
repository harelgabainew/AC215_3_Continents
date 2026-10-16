"""Real four-class fit, held-out evaluation, export parity and live parser inputs."""

import json
import numpy as np
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_ml.data.verdict_dataset import read_verdict_dataset, audit
from antagonist_ml.inference.grounding import ClaimGrounder
from antagonist_ml.training.train_verdict import features_for, fit, export, evaluate
from antagonist_ml.verdict import LABELS, load_verdict_model


def test_verdict_training_and_portable_tree(tmp_path, candidate, observations):
    rows = read_verdict_dataset()
    audit(rows)
    train = [r for r in rows if r.split == "train"]
    validation = [r for r in rows if r.split == "validation"]
    test = [r for r in rows if r.split == "test"]
    model, _, trials = fit(
        [features_for(r) for r in train],
        [r.label for r in train],
        [features_for(r) for r in validation],
        [r.label for r in validation],
    )
    assert len(trials) == 4 and set(model.classes_) == set(LABELS)
    path = tmp_path / "model.json"
    path.write_text(json.dumps(export(model)), encoding="utf-8")
    portable = load_verdict_model(path)
    test_x = [features_for(r) for r in test]
    for vector, expected in zip(test_x, model.predict_proba(test_x)):
        _, scores = portable.predict_vector(vector)
        np.testing.assert_allclose(list(scores.values()), expected, atol=1e-12)
    assert evaluate(portable, test)["macro_f1"] >= 0.9
    # Exercise both sides of the amount boundary, both directions, equality and
    # both transformations. A live check caught training on overstatements only.
    for end in ("3.8", "3.9", "4.0", "4.1"):
        points = [observations[0], observations[1].model_copy(update={"value": end})]
        for operator, verb in (("higher", "increased"), ("lower", "decreased")):
            for quantity in ("0.1", "0.2", "0.5", "5.13", "10"):
                for unit in ("percentage points", "percent"):
                    text = f"UNRATE {verb} by {quantity} {unit} from May 2024 to June 2024."
                    claim = ClaimGrounder().ground(text, [candidate])
                    result = QuantitativeVerifier().verify(claim, points)
                    assert (
                        portable.predict(
                            claim,
                            points,
                            calculation_available=result.calculation is not None,
                        )[0]
                        == result.verdict
                    ), text
    # Exercise the real grounding path too, not only hand-authored logical forms.
    for text, points, label in (
        ("UNRATE increased from May 2024 to June 2024.", observations, "SUPPORTED"),
        ("UNRATE decreased from May 2024 to June 2024.", observations, "REFUTED"),
        ("UNRATE increased from May 2024 to June 2024.", [], "NO_CONCLUSION"),
        ("Policy caused unemployment to rise.", [], "OUT_OF_SCOPE"),
        ("UNRATE will increase next year.", [], "OUT_OF_SCOPE"),
        ("GDP annual average increased from 2023 to 2024.", [], "OUT_OF_SCOPE"),
        ("Unemployment rose recently.", [], "NO_CONCLUSION"),
    ):
        claim = ClaimGrounder().ground(text, [candidate])
        result = QuantitativeVerifier().verify(claim, points)
        assert (
            portable.predict(
                claim, points, calculation_available=result.calculation is not None
            )[0]
            == label
        ), text
