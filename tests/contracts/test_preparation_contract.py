# Contract: preparation schema matches; no label leaks.
import hashlib
import json
from pathlib import Path

import pytest

from antagonist_contracts.preparation import (
    PreparationAnswer,
    PreparationRequest,
    PreparationResult,
)

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "name,model",
    [
        ("preparation_request", PreparationRequest),
        ("preparation_result", PreparationResult),
        ("preparation_answer", PreparationAnswer),
    ],
)
def test_preparation_export_matches_python(name, model):
    assert (
        json.loads((ROOT / f"packages/contracts/schemas/{name}.json").read_bytes())
        == model.model_json_schema()
    )


@pytest.mark.parametrize(
    "state",
    [
        "ready",
        "needs_input",
        "partial_ready",
        "failed",
        "cancelled",
        "expired",
        "not_verifiable",
    ],
)
def test_preparation_states_are_real_contract_fixtures(state):
    value = json.loads(
        (
            ROOT / f"packages/contracts/examples/preparation_result.{state}.json"
        ).read_bytes()
    )
    assert PreparationResult.model_validate(value).status == state


def test_evaluation_freeze_has_no_input_label_leakage_or_silent_edits():
    folder = ROOT / "tests/fixtures/preparation-evaluation-v1"
    manifest = json.loads((folder / "manifest.json").read_bytes())
    for name, digest in manifest["sha256"].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
    inputs = json.loads((folder / "development-inputs.json").read_bytes())
    assert len(inputs) == manifest["development_inputs"] == 58
    assert not any(
        "expected" in key or "verdict" in key for row in inputs for key in row
    )
