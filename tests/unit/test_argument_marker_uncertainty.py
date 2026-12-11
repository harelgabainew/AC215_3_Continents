# An unused connector word does not block a real link.
"""An unused connector answer must not block a separately asserted relationship.

Controlled Jev choice distributions exercise extraction's actual choice validator
and graph producer. They are not evidence about real-model extraction accuracy.
"""

import pytest

from antagonist_ml.inference.argument_extraction import extract


def run_extraction(*, absence_confidence=.95, actual_marker_confidence=.95,
                   coverage_confidence=.95):
    def call(request, stage):
        choices = {
            "count": "2", "start_1": "T0", "end_1": "T1",
            "start_2": "T5", "end_2": "T6",
            "coverage": "complete", "disjunction": "none",
        }
        answers = {}
        for key, question in request["questions"].items():
            confidence = .95
            if stage == "joint_relation_C1":
                value = "none"
                confidence = absence_confidence if key == "link" else .5
            elif stage == "joint_relation_C2":
                value = "C1__inference" if key == "link" else "M0"
                confidence = .95 if key == "link" else actual_marker_confidence
            elif key in choices:
                value = choices[key]
                if key == "coverage":
                    confidence = coverage_confidence
            else:
                value = {"mode": "asserted", "type": "historical_numeric",
                         "negated": "no", "dates": "none", "subject": "self"}[key.split("_")[-1]]
            options = list(question["criteria"])
            probabilities = {option: (1-confidence)/(len(options)-1) for option in options}
            probabilities[value] = confidence
            answers[key] = dict(type="choice", choice=value, probabilities=probabilities)
        return {"answers": answers}

    return extract("PCE fell; therefore, INDPRO fell.", call)


def test_unused_marker_does_not_contaminate_actual_link():
    graph = run_extraction()
    assert graph["uncertainties"] == []
    assert graph["links"][0]["premise_ids"] == ["C1"]
    assert graph["links"][0]["conclusion_id"] == "C2"
    assert graph["links"][0]["connective"]["text"] == "therefore"
    assert graph["provenance"]["inapplicable_decisions"] == ["joint_relation_C1:marker"]
    assert graph["provenance"]["adapter"] == "argument-v3-refined"


@pytest.mark.parametrize("options,expected", [
    ({"absence_confidence": .5}, {"joint_relation_C1:link", "joint_relation_C1:marker"}),
    ({"actual_marker_confidence": .5}, {"joint_relation_C2:marker"}),
    ({"coverage_confidence": .5}, {"groups:coverage"}),
])
def test_used_uncertainty_is_preserved(options, expected):
    graph = run_extraction(**options)
    assert expected <= set(graph["uncertainties"])
    assert len(graph["links"]) == 1
