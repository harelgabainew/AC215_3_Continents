"""Versioned labeled examples; observations are evidence for these cases only."""

import hashlib
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict
from antagonist_contracts import ClaimSpec, Observation

DATASET_VERSION = "series-selector-pilot-v1"
REJECT = "__ABSTAIN__"


class Example(BaseModel):
    model_config = ConfigDict(extra="forbid")
    example_id: str
    family_id: str
    origin: Literal["synthetic", "team_authored", "natural"] = "synthetic"
    split: Literal["train", "validation", "test"]
    text: str
    subject: str
    expected_series: str
    expected_claim: ClaimSpec | None
    expected_verdict: Literal["SUPPORTED", "REFUTED"] | None
    observations: list[Observation]
    generator_version: str = DATASET_VERSION


def read_dataset(path):
    return [
        Example.model_validate_json(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def write_dataset(path, examples):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(row.model_dump_json() + "\n" for row in examples), encoding="utf-8"
    )


def content_hash(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
