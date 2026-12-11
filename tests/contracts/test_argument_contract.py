# Contract: argument responses validate; bad references rejected.
import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import ValidationError

from antagonist_contracts import AnalysisResponse

EXAMPLES = json.loads(
    (Path(__file__).parents[1] / "fixtures/jev/responses.json").read_text(
        encoding="utf-8"
    )
)


@pytest.mark.parametrize("raw", list(EXAMPLES.values()))
def test_recorded_responses_validate(raw):
    AnalysisResponse.model_validate(raw)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda x: x["argument"]["statements"][0].update(start=1),
        lambda x: x["argument"]["statements"][1].update(id="C1"),
        lambda x: x["argument"]["links"][0].update(premise_ids=["C99"]),
        lambda x: x["executions"][0].update(result_id="C2"),
        lambda x: x["executions"].pop(),
        lambda x: x["claim_results"].append(x["claim_results"][0]),
        lambda x: x["relationships"][0].update(gate="passed", ere_status="unavailable"),
        lambda x: x["relationships"][0].update(required_statement_ids=["C1", "C1"]),
        lambda x: x["relationships"].clear(),
    ],
)
def test_invalid_references_and_invented_pass_rejected(mutation):
    raw = deepcopy(EXAMPLES["ARG-006"])
    mutation(raw)
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(raw)


def test_span_must_not_overrun_source_even_when_python_slice_would_match():
    raw = deepcopy(EXAMPLES["ARG-006"])
    raw["argument"]["statements"][-1]["end"] = len(raw["submitted_text"]) + 100
    raw["argument"]["statements"][-1]["text"] = raw["submitted_text"][
        raw["argument"]["statements"][-1]["start"] :
    ]
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(raw)


@pytest.mark.parametrize("field", ["date_context", "subject_context"])
def test_passing_gate_rejects_unresolved_context(field):
    raw = deepcopy(EXAMPLES["ARG-006"])
    for result in raw["claim_results"]:
        result["verdict"] = "SUPPORTED"
    raw["argument"]["statements"][0][field] = "unresolved"
    raw["relationships"][0].update(gate="passed", ere_status="unavailable")
    with pytest.raises(ValidationError, match="resolved supported structure"):
        AnalysisResponse.model_validate(raw)


def test_passing_gate_rejects_conflicting_disjunction_membership():
    raw = deepcopy(EXAMPLES["ARG-006"])
    for result in raw["claim_results"]:
        result["verdict"] = "SUPPORTED"
    raw["argument"]["disjunction"] = ["C1", "C2"]
    raw["relationships"][0].update(gate="passed", ere_status="unavailable")
    with pytest.raises(ValidationError, match="resolved supported structure"):
        AnalysisResponse.model_validate(raw)
