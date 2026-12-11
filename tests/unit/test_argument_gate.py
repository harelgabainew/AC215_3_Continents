# Factual gate: a link passes only if its facts pass; the gate never changes a verdict.
from copy import deepcopy

import pytest

from antagonist_api.orchestration.argument_gate import assess_relationships
from antagonist_contracts import ClaimResult, ClaimSpec
from antagonist_contracts.argument import Argument
from tests.argument_helpers import RECORDINGS


def graph():
    raw = deepcopy(RECORDINGS["graphs"]["ARG-006"]["prediction"])
    raw["schema_version"] = "argument-1.0"
    return Argument.model_validate(raw)


def result(sid, verdict):
    return ClaimResult(
        claim=ClaimSpec(claim_id=sid, claim_text=sid, parser_version="test"),
        eligibility="in_scope",
        verdict=verdict,
        explanation="test",
    )


@pytest.mark.parametrize(
    "verdicts,expected",
    [
        (["SUPPORTED", "SUPPORTED"], "passed"),
        (["REFUTED", "SUPPORTED"], "failed"),
        (["SUPPORTED", "REFUTED"], "failed"),
        (["SUPPORTED", "INSUFFICIENT_EVIDENCE"], "unresolved"),
        (["SUPPORTED"], "unresolved"),
        ([], "unresolved"),
    ],
)
def test_fact_gate_does_not_change_individual_verdicts(verdicts, expected):
    rows = [result(f"C{i + 1}", v) for i, v in enumerate(verdicts)]
    assert assess_relationships(graph(), rows)[0].gate == expected
    assert [r.verdict for r in rows] == verdicts
    assert assess_relationships(graph(), rows)[0].assessment_status == "not_assessed"


@pytest.mark.parametrize(
    "field,value",
    [
        ("premise_combination", "any_of"),
        ("polarity", "negative"),
        ("relation", "conditional"),
        ("relation", "contrast"),
    ],
)
def test_unsupported_structures_never_use_any_false_rule(field, value):
    g = graph()
    setattr(g.links[0], field, value)
    assert (
        assess_relationships(g, [result("C1", "REFUTED"), result("C2", "SUPPORTED")])[
            0
        ].gate
        == "unsupported"
    )


def test_incomplete_extraction_cannot_pass():
    for coverage, uncertainties in [("incomplete", []), ("complete", ["C1:uncertain"])]:
        g = graph()
        g.coverage["model_assessment"] = coverage
        g.uncertainties = uncertainties
        assert (
            assess_relationships(
                g, [result("C1", "SUPPORTED"), result("C2", "SUPPORTED")]
            )[0].gate
            == "unresolved"
        )


def test_unrelated_failure_does_not_block_link():
    assert (
        assess_relationships(
            graph(),
            [
                result("C1", "SUPPORTED"),
                result("C2", "SUPPORTED"),
                result("C3", "REFUTED"),
            ],
        )[0].gate
        == "passed"
    )


def test_disjunction_membership_blocks_conflicting_all_of_link():
    g = graph()
    g.disjunction = ["C1", "C2"]
    # Independently selected model fields can disagree: membership is sufficient
    # to prevent interpreting alternatives as jointly asserted facts.
    assert all(s.assertion_mode == "asserted" for s in g.statements)
    assert (
        assess_relationships(g, [result("C1", "REFUTED"), result("C2", "SUPPORTED")])[
            0
        ].gate
        == "unsupported"
    )
