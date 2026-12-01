"""Shared contracts. Decimal values travel as strings, never floats."""

from datetime import date
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from .argument import (
    Argument,
    PreparedArgument,
    RelationshipAssessment,
    StatementExecution,
)

SCHEMA_VERSION = "0.10.0"


def _require_ascii(value: str) -> str:
    # pydantic's regex \d matches every Unicode digit, but the published JSON schema
    # pattern is ASCII-only in ECMAScript clients. Keep the schema text and close the gap here.
    if not value.isascii():
        raise ValueError("decimal text must contain only ASCII digits")
    return value


DecimalText = Annotated[
    str, StringConstraints(pattern=r"^-?\d+(\.\d+)?$"), AfterValidator(_require_ascii)
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AnalyzeRequest(Contract):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=8000)
    ]
    input_type: Literal["single_claim", "discussion"] = "single_claim"
    reference_date: (
        Annotated[str, StringConstraints(pattern=r"^\d{4}-\d{2}-\d{2}$")] | None
    ) = None
    time_zone: str = "UTC"

    @field_validator("reference_date")
    @classmethod
    def valid_reference_date(cls, value):
        if value is not None:
            date.fromisoformat(value)
        return value

    @field_validator("time_zone")
    @classmethod
    def valid_time_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError(
                "Use a named IANA time zone, for example Asia/Jerusalem."
            ) from None
        return value


class TimeContext(Contract):
    analyzed_at: AwareDatetime
    reference_date: date
    time_zone: str
    reference_source: Literal["submission", "user_supplied"]
    week_starts_on: Literal["Monday"] = "Monday"
    observation_policy: Literal["exact_periods"] = "exact_periods"


class ResolvedPeriod(Contract):
    expression: str
    start: date
    end: date
    granularity: Literal["day", "month", "year", "week", "rolling_days"]


class Reason(Contract):
    code: str
    message: str


class RerankingInfo(Contract):
    status: Literal["applied", "skipped", "unavailable", "busy", "failed"]
    model_version: str | None = None
    policy_version: str = Field(min_length=1)
    score: float | None = Field(default=None, allow_inf_nan=False)
    original_rank: int = Field(ge=1, le=20)
    rank: int = Field(ge=1, le=20)

    @model_validator(mode="after")
    def consistent_status(self):
        if self.status == "applied":
            if not self.model_version or self.score is None:
                raise ValueError("Applied reranking needs model and score provenance")
        elif self.score is not None or self.rank != self.original_rank:
            raise ValueError(
                "Skipped or failed reranking must preserve the original position"
            )
        return self


class SeriesCandidate(Contract):
    series_id: str
    title: str
    units: str
    frequency: str
    seasonal_adjustment: str
    provider: str
    chunk_id: str
    score: float = Field(allow_inf_nan=False)
    score_type: str
    embedding_revision: str
    source_url: str | None = None
    reranking: RerankingInfo | None = None
    # Compatibility with the original synthetic examples; live data has no snapshot.
    snapshot_id: str | None = None


class VerificationMetric(Contract):
    series: list[str] = Field(min_length=1, max_length=4)
    transform: Literal["level", "yoy"] = "level"
    magnitude: bool = False  # Signed deficit view: negate the published balance.
    daily: str | None = None


class VerificationCheck(Contract):
    kind: Literal["compare", "cross", "value", "change", "range_high", "range_low"]
    left: VerificationMetric
    right: VerificationMetric | None = None
    periods: list[str] = Field(min_length=1, max_length=2)
    operator: Literal[
        "higher", "lower", "same", "above", "below", "equal", "about", "more", "less"
    ]
    quantity: DecimalText | None = None
    measure: Literal["absolute", "percent", "pp", "percent_or_pp"] = "absolute"
    scale: DecimalText = "1"
    direction: Literal[-1, 1] = 1
    range_ties: Literal["allowed", "strict"] | None = None


class ClaimSpec(Contract):
    claim_id: str = "claim-1"
    claim_text: str
    metric: str | None = None
    series_id: str | None = None
    geography: str | None = None
    period_a: str | None = None
    period_b: str | None = None
    aggregation: str | None = None
    transformation: Literal["absolute_change", "relative_percent_change"] = (
        "absolute_change"
    )
    comparison_basis: Literal["point", "year_over_year"] = "point"
    operator: str | None = None
    claimed_quantity: DecimalText | None = None
    claimed_quantity_unit: str | None = None
    unit: str | None = None
    unresolved_fields: list[str] = Field(default_factory=list)
    parser_version: str
    resolved_periods: list[ResolvedPeriod] = Field(default_factory=list)
    temporal_issue: str | None = None
    verification_check: VerificationCheck | None = None


class Observation(Contract):
    observation_id: str
    series_id: str
    date: str
    value: DecimalText | None
    units: str
    source: str
    provider: str
    acquired_at: AwareDatetime
    realtime_start: str | None = None
    realtime_end: str | None = None
    frequency: str | None = None
    seasonal_adjustment: str | None = None
    geography: str | None = None
    source_url: str | None = None
    snapshot_id: str | None = None
    vintage_date: str | None = None


class Calculation(Contract):
    operation: str
    expression: str
    result: DecimalText
    unit: str
    evidence_ids: list[str]
    interpretation: str


class GroundingInfo(Contract):
    model: str | None = None
    prompt_version: str | None = None
    implementation: Literal["rule_baseline", "fixture", "jev"]
    version: str


class ClaimResult(Contract):
    claim: ClaimSpec
    eligibility: Literal["in_scope", "ambiguous", "out_of_scope", "not_verifiable"]
    verdict: Literal["SUPPORTED", "REFUTED", "INSUFFICIENT_EVIDENCE"] | None
    reasons: list[Reason] = Field(default_factory=list)
    observations: list[Observation] = Field(default_factory=list)
    calculation: Calculation | None = None
    explanation: str
    selected_series: SeriesCandidate | None = None
    grounding: GroundingInfo | None = None


class AnalysisResponse(Contract):
    schema_version: str = SCHEMA_VERSION
    analysis_id: str
    execution_mode: Literal["disabled", "fixture", "snapshot", "live"]
    submitted_text: str
    snapshot_id: str | None = None
    model_version: str | None = None
    verifier_version: str | None = None
    catalog_version: str | None = None
    claim_results: list[ClaimResult]
    argument: Argument | PreparedArgument | None = None
    executions: list[StatementExecution] = Field(default_factory=list)
    relationships: list[RelationshipAssessment] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    time_context: TimeContext | None = None

    @model_validator(mode="after")
    def argument_references(self):
        if self.argument is None:
            if self.executions or self.relationships:
                raise ValueError("Argument records require an argument")
            return self
        graph = self.argument
        if graph.submitted_text != self.submitted_text:
            raise ValueError("Argument text differs from submission")
        ids = {s.id for s in graph.statements}
        if {e.statement_id for e in self.executions} != ids or len(
            self.executions
        ) != len(ids):
            raise ValueError("Each statement requires exactly one execution record")
        results = {r.claim.claim_id: r for r in self.claim_results}
        if len(results) != len(self.claim_results) or not set(results) <= ids:
            raise ValueError("Invalid or duplicate result IDs")
        linked = []
        for e in self.executions:
            if e.result_id is not None:
                if e.result_id != e.statement_id or e.result_id not in results:
                    raise ValueError("Invalid statement result reference")
                linked.append(e.result_id)
                if results[e.result_id].claim.claim_text != e.resolved_text:
                    raise ValueError("Result differs from resolved statement")
            if (e.status == "verified") != (e.result_id is not None):
                raise ValueError("Only verified executions have numerical results")
            for source in e.source_context.values():
                if (
                    source.end <= source.start
                    or source.end > len(self.submitted_text)
                    or self.submitted_text[source.start : source.end] != source.text
                ):
                    raise ValueError("Invalid context source span")
                if source.reference not in ids | {"argument"}:
                    raise ValueError("Invalid context reference")
        if set(linked) != set(results):
            raise ValueError("Orphan claim result")
        links = {link.id: link for link in graph.links}
        if {a.link_id for a in self.relationships} != set(links) or len(
            self.relationships
        ) != len(links):
            raise ValueError("Each link requires exactly one assessment")
        for a in self.relationships:
            link = links[a.link_id]
            required = set(link.premise_ids) | {link.conclusion_id}
            if set(a.required_statement_ids) != required or len(
                a.required_statement_ids
            ) != len(required):
                raise ValueError("Assessment references incorrect statements")
            if a.gate == "passed" and (
                link.premise_combination != "all_of"
                or link.relation != "asserted_inference"
                or link.polarity != "positive"
                or any(sid in graph.disjunction for sid in required)
                or graph.uncertainties
                or graph.coverage.get("model_assessment") != "complete"
                or any(
                    s.assertion_mode != "asserted"
                    or s.statement_type != "historical_numeric"
                    or s.negated
                    or s.date_context == "unresolved"
                    or s.subject_context == "unresolved"
                    for s in graph.statements
                    if s.id in required
                )
            ):
                raise ValueError("Passing gate requires resolved supported structure")
            if a.gate == "passed" and any(
                sid not in results
                or results[sid].verdict != "SUPPORTED"
                or results[sid].eligibility != "in_scope"
                for sid in required
            ):
                raise ValueError("Passing gate requires supported factual results")
            if a.ere_model is not None:
                from .ere_model_mapping import map_model_request
                expected = map_model_request(analysis_id=self.analysis_id, link=link,
                    claims={sid: result.claim for sid, result in results.items()})
                if a.ere_model.request != expected:
                    raise ValueError("Model ERE request must match its factual claims and references")
            request = a.ere_live.request if a.ere_live is not None else a.ere_request
            if request is not None:
                from .ere_mapping import (
                    EREMappingUnsupported,
                    map_ere_request,
                    map_historical_request,
                )

                mapper = map_historical_request if a.ere_live is not None else map_ere_request
                expected = mapper(
                    analysis_id=self.analysis_id,
                    link=link,
                    claims={sid: result.claim for sid, result in results.items()},
                )
                if isinstance(expected, EREMappingUnsupported) or request != expected:
                    raise ValueError("ERE request must match its factual claims and argument references")
        return self


# Independent discussion envelopes keep the existing analysis schema unchanged.
# Import only after its reused foundational models have been defined.
from .discussion import DiscussionCapabilities, DiscussionJob, DiscussionRequest  # noqa: E402,F401
from .discussion_preparation import DiscussionSourcePreparation  # noqa: E402,F401
from .preparation import PreparationAnswer, PreparationRequest, PreparationResult  # noqa: E402,F401
