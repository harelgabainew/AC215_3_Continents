"""Typed, source-owned coverage; generated prose never supplies these values."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CoverageMetric(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    unit: Literal["comments", "sources", "checks", "relationships"]
    member_ids: list[str]
    population_ids: list[str]
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)

    @model_validator(mode="after")
    def counts(self):
        if (len(set(self.member_ids)) != len(self.member_ids)
                or len(set(self.population_ids)) != len(self.population_ids)
                or not set(self.member_ids) <= set(self.population_ids)
                or self.numerator != len(self.member_ids) or self.denominator != len(self.population_ids)):
            raise ValueError("Coverage counts must match their unique evidence identities")
        return self


class CaseMembership(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str
    is_main_post: bool
    stance: Literal["supports", "refutes", "mixed", "neutral", "unclear", "unavailable"]
    support_mention_ids: list[str] = Field(default_factory=list)
    oppose_mention_ids: list[str] = Field(default_factory=list)
    sides: list[Literal["support", "oppose"]] = Field(default_factory=list, max_length=2)
    reason: str


class CaseCoverage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal["case-coverage-1"] = "case-coverage-1"
    evidence_revision: str
    main_source_id: str | None
    target_origin: Literal["main_post", "selected_comment", "inferred", "user_topic", "facts_only"]
    memberships: list[CaseMembership] = Field(max_length=5)
    metrics: list[CoverageMetric]

    @model_validator(mode="after")
    def unique(self):
        if len({m.source_id for m in self.memberships}) != len(self.memberships):
            raise ValueError("Duplicate coverage source")
        if len({m.id for m in self.metrics}) != len(self.metrics):
            raise ValueError("Duplicate metric")
        return self
