"""Source-linked argument structure; extraction is not a truth assessment."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .ere import EREHistoricalAssessment, ERERequest, EREResponse
from .ere_model import EREModelAssessment


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(Record):
    text: str
    start: int = Field(ge=0)
    end: int = Field(gt=0)

    @model_validator(mode="after")
    def ordered_span(self):
        if self.end <= self.start:
            raise ValueError("Span must have positive length")
        return self


class Statement(Span):
    id: str
    assertion_mode: Literal["asserted", "hypothetical", "alternative", "uncertain"]
    statement_type: Literal[
        "historical_numeric", "forecast", "non_quantitative", "unknown"
    ]
    negated: bool
    date_context: str
    subject_context: str


class Link(Record):
    id: str
    premise_ids: list[str] = Field(min_length=1)
    conclusion_id: str
    premise_combination: Literal["all_of", "any_of"]
    relation: Literal["asserted_inference", "conditional", "contrast"]
    inference_kind: Literal["unspecified", "causal", "predictive"]
    polarity: Literal["positive", "negative"]
    connective: Span | None
    assessment_status: Literal["not_assessed"] = "not_assessed"
    matched_rule_id: None = None


class Argument(Record):
    schema_version: Literal["argument-1.0"] = "argument-1.0"
    submitted_text: str = Field(max_length=8000)
    status: Literal["complete", "partial", "no_claims", "overflow", "error"]
    statements: list[Statement] = Field(max_length=6)
    links: list[Link] = Field(max_length=12)
    disjunction: list[str]
    coverage: dict
    uncertainties: list[str] = Field(default_factory=list)
    provenance: dict

    @model_validator(mode="after")
    def check_references(self):
        if self.status in ("no_claims", "overflow", "error") and (
            self.statements or self.links
        ):
            raise ValueError("No-result extraction cannot contain selected statements")
        ids = {c.id for c in self.statements}
        if len(ids) != len(self.statements):
            raise ValueError("Duplicate statement IDs")
        previous = 0
        for c in self.statements:
            if (
                (self.schema_version == "argument-1.0" and c.start < previous)
                or c.end > len(self.submitted_text)
                or c.end <= c.start
                or self.submitted_text[c.start : c.end] != c.text
            ):
                raise ValueError("Invalid or overlapping statement span")
            previous = c.end
            for ref in (c.date_context, c.subject_context):
                if ref not in {"self", "none", "argument", "unresolved"} | ids:
                    raise ValueError("Unknown context reference")
                if ref == c.id:
                    raise ValueError("Use self for own context")
        if len({link.id for link in self.links}) != len(self.links):
            raise ValueError("Duplicate link IDs")
        seen = set()
        for link in self.links:
            if (
                link.conclusion_id not in ids
                or not set(link.premise_ids) <= ids
                or link.conclusion_id in link.premise_ids
            ):
                raise ValueError("Dangling or self inference")
            if len(set(link.premise_ids)) != len(link.premise_ids):
                raise ValueError("Duplicate premise")
            key = (
                tuple(sorted(link.premise_ids)),
                link.conclusion_id,
                link.relation,
                link.inference_kind,
                link.polarity,
            )
            if key in seen:
                raise ValueError("Duplicate link")
            seen.add(key)
            if link.connective and (
                link.connective.end > len(self.submitted_text)
                or self.submitted_text[link.connective.start : link.connective.end]
                != link.connective.text
            ):
                raise ValueError("Invalid connective span")
        if (
            not set(self.disjunction) <= ids
            or len(self.disjunction) != len(set(self.disjunction))
            or len(self.disjunction) == 1
        ):
            raise ValueError("Invalid disjunction")
        return self


class PreparedStatement(Statement):
    # Supplied by the deterministic preparation adapter, never a model truth label.
    interpretation_key: str = Field(pattern=r"^[a-f0-9]{64}$")


class PreparedArgument(Argument):
    """Separate version for reviewed predicates that can share source words.

    Legacy Argument still accepts argument-1.0 only and rejects overlapping spans.
    Phase 4 also carries this version in the prepared Discussion analysis envelope.
    """
    schema_version: Literal["argument-1.1"] = "argument-1.1"
    statements: list[PreparedStatement] = Field(max_length=6)

    @model_validator(mode="after")
    def distinct_interpretations(self):
        keys = [s.interpretation_key for s in self.statements]
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate prepared predicate interpretations")
        return self


class SourceContext(Span):
    reference: str


class StatementExecution(Record):
    statement_id: str
    status: Literal["verified", "needs_clarification", "skipped", "provider_error"]
    reason: str
    resolved_text: str | None = None
    source_context: dict[str, SourceContext] = Field(default_factory=dict)
    result_id: str | None = None


class RelationshipAssessment(Record):
    link_id: str
    required_statement_ids: list[str] = Field(min_length=2)
    gate: Literal["passed", "failed", "unresolved", "unsupported"]
    reason: str
    assessment_status: Literal["not_assessed"] = "not_assessed"
    ere_status: Literal["unavailable", "blocked", "unsupported", "completed", "error"]
    ere_code: str | None = None
    ere_message: str | None = None
    ere_request: ERERequest | None = None
    ere_response: EREResponse | None = None
    ere_live: EREHistoricalAssessment | None = None
    ere_model: EREModelAssessment | None = None

    @model_validator(mode="after")
    def diagnostic_consistency(self):
        """Statistical context cannot promote or replace the factual gate."""
        if self.gate == "passed":
            if self.ere_status == "blocked":
                raise ValueError("A passed gate cannot have a blocked ERE status")
        elif self.ere_status != {
            "failed": "blocked",
            "unresolved": "blocked",
            "unsupported": "unsupported",
        }[self.gate]:
            raise ValueError("Gate and ERE status disagree")
        if (self.ere_code is None) != (self.ere_message is None):
            raise ValueError("ERE code and message must be provided together")
        if self.ere_model is not None:
            request, response = self.ere_model.request, self.ere_model.response
            if (self.gate != "passed" or self.ere_live is not None or self.ere_request is not None or self.ere_response is not None
                    or request.link_id != self.link_id
                    or sorted(self.required_statement_ids) != sorted([*request.premise_statement_ids, request.conclusion_statement_id])
                    or (self.ere_status, self.ere_code, self.ere_message) != (response.status, response.code, response.message)):
                raise ValueError("Model ERE must match source statements and its passed factual gate")
            return self
        if self.ere_live is not None:
            request, response = self.ere_live.request, self.ere_live.response
            if (
                self.gate != "passed" or self.ere_request is not None or self.ere_response is not None
                or request.link_id != self.link_id or len(self.required_statement_ids) != 2
                or set(self.required_statement_ids) != {request.premise_statement_id, request.conclusion_statement_id}
                or (self.ere_status, self.ere_code, self.ere_message) != (response.status, response.code, response.message)
            ):
                raise ValueError("Historical ERE must match the assessed relationship and its factual gate")
            return self
        if (self.ere_request is None) != (self.ere_response is None):
            raise ValueError("ERE request and response must be provided together")
        if self.ere_status in {"completed", "error"} and self.ere_response is None:
            raise ValueError("Completed or error ERE status requires request and response")
        if self.ere_request is None:
            return self
        if self.gate != "passed":
            raise ValueError("ERE diagnostics require a passed factual gate")
        request, response = self.ere_request, self.ere_response
        if (
            response.status != self.ere_status
            or response.code != self.ere_code
            or response.message != self.ere_message
        ):
            raise ValueError("ERE status, code and message must match its response")
        if request.link_id != self.link_id or set(self.required_statement_ids) != {
            request.premise_statement_id, request.conclusion_statement_id
        } or len(self.required_statement_ids) != 2:
            raise ValueError("ERE references must match the assessed relationship")
        for field in (
            "analysis_id", "link_id", "premise_statement_id",
            "conclusion_statement_id", "profile_id",
        ):
            if getattr(request, field) != getattr(response, field):
                raise ValueError("ERE response references must match its request")
        result = response.result
        if result is not None and (
            result.target != request.target
            or result.predictor != request.predictor
            or result.sample.start > request.claim_window.start
            or result.sample.end < request.claim_window.end
        ):
            raise ValueError("ERE result metrics and sample must cover its request")
        return self
