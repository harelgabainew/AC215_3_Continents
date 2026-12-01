"""Source-scoped preparation record; not a legacy Discussion factual result.

Initial Phase 4 boundary. Job scheduling, answers and binding to classified
mentions are implemented separately before this can be exposed in Discussion.
"""

from typing import Literal

from pydantic import Field, model_validator

from .argument import Record
from .discussion import DiscussionSource
from .preparation import PreparationResult


class DiscussionPreparationScope(Record):
    job_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    input_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    source: DiscussionSource

    @property
    def preparation_id(self):
        return f"discussion:{self.job_id}:{self.input_revision}:{self.source.id}"


class DiscussionSourcePreparation(DiscussionPreparationScope):
    schema_version: Literal["discussion-source-preparation-1"] = "discussion-source-preparation-1"
    preparation: PreparationResult

    @model_validator(mode="after")
    def owned_source(self):
        source = self.preparation.request.source
        if source.id != self.source.id or source.text != self.source.text:
            raise ValueError("Discussion preparation must retain its exact source identity and text")
        if self.preparation.id != self.preparation_id:
            raise ValueError("Preparation must be scoped to the parent job, input revision and source")
        return self
