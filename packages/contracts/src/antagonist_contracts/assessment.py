"""Single Claim explanation envelope, separate from Discussion roles."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AssessmentSentence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=900)
    citation_ids: list[str] = Field(min_length=1, max_length=20)


class AssessmentHeadline(AssessmentSentence):
    text: str = Field(min_length=1, max_length=180)


class ClaimAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal["claim-assessment-1", "claim-assessment-2"] = "claim-assessment-1"
    headline: AssessmentHeadline | None = None
    status: Literal["pending", "completed", "rejected", "unavailable"]
    evidence_fingerprint: str
    sentences: list[AssessmentSentence] = Field(default_factory=list, max_length=2)
    model: str | None = None
    prompt_version: str | None = None
    error_code: str | None = None
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def accepted(self):
        if self.status == "completed":
            if len(self.sentences) != 2 or not self.model or not self.prompt_version or self.error_code:
                raise ValueError("Assessment requires two cited sentences and provenance")
            if self.version == "claim-assessment-2" and self.headline is None:
                raise ValueError("Finding-first assessment requires an attributed headline")
        elif self.sentences or self.headline:
            raise ValueError("Unaccepted assessment prose must not be exposed")
        return self
