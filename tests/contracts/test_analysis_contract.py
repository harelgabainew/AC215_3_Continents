# Contract: analysis schema matches the model; unknown fields rejected.
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from antagonist_contracts import AnalysisResponse, AnalyzeRequest, Observation

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_PATHS = sorted((ROOT / "packages/contracts/examples").glob("analysis_response.*.json"))
assert EXAMPLE_PATHS, "Required analysis contract examples are missing; the fixture corpus must be copied into the test image."


@pytest.mark.parametrize(
    "path",
    EXAMPLE_PATHS,
)
def test_existing_examples_still_validate(path):
    body = json.loads(path.read_text(encoding="utf-8"))
    response = AnalysisResponse.model_validate(body)
    assert response.execution_mode == "fixture"
    ids = {o.observation_id for r in response.claim_results for o in r.observations}
    for result in response.claim_results:
        if result.calculation:
            assert set(result.calculation.evidence_ids) <= ids


@pytest.mark.parametrize("value", ["NaN", "Infinity", "1e10", 3.9])
def test_contract_preserves_exact_decimal_strings(observations, value):
    data = observations[0].model_dump()
    data["value"] = value
    with pytest.raises(ValidationError):
        Observation.model_validate(data)


def test_unknown_fields_are_rejected(observations):
    data = observations[0].model_dump()
    data["surprise"] = True
    with pytest.raises(ValidationError):
        Observation.model_validate(data)


@pytest.mark.parametrize(
    "name,model",
    [("analysis_response", AnalysisResponse), ("analyze_request", AnalyzeRequest)],
)
def test_exported_schema_matches_models(name, model):
    schema = json.loads(
        (ROOT / f"packages/contracts/schemas/{name}.json").read_text(encoding="utf-8")
    )
    assert schema == model.model_json_schema()
