"""Shared contracts. Decimal values travel as strings, never floats."""

from typing import Annotated, Literal
from datetime import date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

SCHEMA_VERSION = "0.8.0"
DecimalText = Annotated[str, StringConstraints(pattern=r"^-?\d+(\.\d+)?$")]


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
            raise ValueError("Skipped or failed reranking must preserve the original position")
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
    kind: Literal["compare", "cross", "value", "change"]
    left: VerificationMetric
    right: VerificationMetric | None = None
    periods: list[str] = Field(min_length=1, max_length=2)
    operator: Literal["higher", "lower", "same", "above", "below", "equal", "about", "more", "less"]
    quantity: DecimalText | None = None
    measure: Literal["absolute", "percent", "pp", "percent_or_pp"] = "absolute"
    scale: DecimalText = "1"
    direction: Literal[-1, 1] = 1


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
    implementation: Literal["rule_baseline", "fixture"]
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
    warnings: list[str] = Field(default_factory=list)
    time_context: TimeContext | None = None
