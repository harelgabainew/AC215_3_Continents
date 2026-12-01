"""Versioned preparation boundary. Interpretation is never a factual verdict.

This family is separate from the unchanged legacy analysis envelope. Persistence
and public continuation routes are subsequent work; these models do not add them.
"""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import Field, model_validator

from .argument import PreparedArgument, Record, RelationshipAssessment, Span
from .assessment import ClaimAssessment
from .models import AnalysisResponse, ClaimResult, ClaimSpec, DecimalText

PREPARATION_VERSION = "preparation-1.0"
PreparationField = Literal[
    "metric", "periods", "quantity", "operation", "ownership", "context", "tolerance"
]
PreparationOperation = Literal[
    "value",
    "change",
    "compare",
    "range_high",
    "range_low",
    "path",
    "annualized",
    "revision",
    "unsupported",
]
PreparationIssueKind = Literal[
    "missing_context",
    "ambiguous_meaning",
    "interpretation_failure",
    "retrieval_gap",
    "unsupported_calculation",
    "unsupported_definition",
    "data_unavailable",
    "provider_unavailable",
    "budget_exhausted",
]


class PreparationSource(Record):
    id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
    text: str = Field(min_length=1, max_length=8000)


class PreparationContext(PreparationSource):
    source_id: str
    origin: Literal["supplied_source_context", "user_answer"]


class PreparationRequest(Record):
    schema_version: Literal["preparation-1.0"] = PREPARATION_VERSION
    source: PreparationSource
    context: list[PreparationContext] = Field(default_factory=list, max_length=8)
    reference_date: date
    time_zone: str = "UTC"
    evidence_first: bool = False

    @model_validator(mode="after")
    def context_ownership(self):
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

        try:
            ZoneInfo(self.time_zone)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Use a named IANA time zone") from None
        ids = [self.source.id, *(c.id for c in self.context)]
        if len(set(ids)) != len(ids) or any(
            c.source_id != self.source.id for c in self.context
        ):
            raise ValueError(
                "Context must have unique IDs and belong to the supplied source"
            )
        if (
            sum(len(c.text.encode("utf-8")) for c in self.context)
            + len(self.source.text.encode("utf-8"))
            > 24000
        ):
            raise ValueError("Preparation context exceeds its byte bound")
        return self


class PreparationInterpretation(Record):
    """Partial semantics, before deterministic compilation and issue assignment."""

    description: str = Field(min_length=1, max_length=1000)
    ownership: Literal["asserted", "quoted", "uncertain"]
    metric: str | None = Field(default=None, max_length=80)
    operation: PreparationOperation
    transform: Literal["level", "yoy"] = "level"
    periods: list[str] = Field(default_factory=list, max_length=2)
    quantity: DecimalText | None = None
    quantity_quote: str | None = Field(default=None, max_length=160)
    measure: Literal["absolute", "percent", "pp"] = "absolute"
    scale: Literal["1", "1000", "1000000", "1000000000", "1000000000000", "0.01"] = "1"
    operator: Literal[
        "about", "equal", "above", "below", "more", "less", "higher", "lower", "same"
    ] = "about"
    direction: Literal[-1, 1] = 1
    range_ties: Literal["allowed", "strict"] | None = None
    negated: bool = False
    missing: list[PreparationField] = Field(default_factory=list, max_length=7)

    @model_validator(mode="after")
    def literal_shape(self):
        import re

        if len(set(self.missing)) != len(self.missing):
            raise ValueError("Missing fields must be unique")
        if any(
            not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])|\d{4}Q[1-4]", p)
            for p in self.periods
        ):
            raise ValueError("Use complete monthly or quarterly periods")
        if (self.quantity is None) != (self.quantity_quote is None):
            raise ValueError("Quantity and original quantity quote must occur together")
        if self.quantity is not None:
            if not Decimal(self.quantity).is_finite():
                raise ValueError("Finite quantity required")
            values = re.findall(
                r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?", self.quantity_quote
            )
            if self.quantity not in [v.replace(",", "") for v in values]:
                raise ValueError(
                    "Quantity must preserve a literal number and its precision"
                )
        return self


class PreparationFieldSources(Record):
    metric: list[str] = Field(min_length=1, max_length=9)
    periods: list[str] = Field(min_length=1, max_length=9)
    quantity: list[str] = Field(min_length=1, max_length=9)
    operation: list[str] = Field(min_length=1, max_length=9)
    ownership: list[str] = Field(min_length=1, max_length=9)
    context: list[str] = Field(min_length=0, max_length=9)


class PreparationProposalItem(Record):
    quote: str = Field(min_length=1, max_length=8000)
    context_ids: list[str] = Field(default_factory=list, max_length=8)
    interpretation: PreparationInterpretation
    field_sources: PreparationFieldSources


class PreparationLink(Record):
    premise_ids: list[str] = Field(min_length=1, max_length=5)
    conclusion_id: str
    connective_quote: str = Field(min_length=1, max_length=80)
    premise_combination: Literal["all_of", "any_of"] = "all_of"
    relation: Literal["asserted_inference", "conditional", "contrast"] = (
        "asserted_inference"
    )
    inference_kind: Literal["unspecified", "causal", "predictive"] = "unspecified"
    polarity: Literal["positive", "negative"] = "positive"


class PreparationProposal(Record):
    predicates: list[PreparationProposalItem] = Field(max_length=6)
    links: list[PreparationLink] = Field(default_factory=list, max_length=6)


class PreparationIssue(Record):
    kind: PreparationIssueKind
    code: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    field: PreparationField | None = None
    message: str = Field(min_length=1, max_length=1000)


class PreparationQuestion(Record):
    id: str
    predicate_id: str
    field: PreparationField
    issue_code: str
    text: str = Field(min_length=1, max_length=1000)
    suggestions: list[str] = Field(default_factory=list, max_length=8)
    allow_unknown: Literal[True] = True


class PreparationReview(Record):
    question: str
    choice: Literal["yes", "no", "uncertain"]
    selected_probability: float = Field(ge=0, le=1, allow_inf_nan=False)
    provider_confidence: float | None = Field(
        default=None, ge=0, le=1, allow_inf_nan=False
    )


class PreparedPredicate(Record):
    id: str
    source_id: str
    evidence: Span
    context_ids: list[str] = Field(default_factory=list, max_length=8)
    interpretation: PreparationInterpretation
    field_sources: PreparationFieldSources
    status: Literal["ready", "needs_input", "blocked", "skipped"]
    issues: list[PreparationIssue] = Field(default_factory=list, max_length=20)
    review: list[PreparationReview] = Field(default_factory=list, max_length=14)
    claim: ClaimSpec | None = None

    @model_validator(mode="after")
    def execution_authority(self):
        if self.status == "ready":
            if (
                self.issues
                or self.claim is None
                or self.interpretation.ownership != "asserted"
                or self.interpretation.missing
            ):
                raise ValueError(
                    "Ready predicates require an asserted complete interpretation and compiled claim"
                )
        elif self.claim is not None:
            raise ValueError("Only ready predicates may carry executable claims")
        if self.status == "needs_input" and not any(
            i.kind in ("missing_context", "ambiguous_meaning") for i in self.issues
        ):
            raise ValueError(
                "Needs-input is reserved for unresolved user meaning/context"
            )
        if self.claim and (
            self.claim.claim_id != self.id
            or self.claim.claim_text != self.evidence.text
        ):
            raise ValueError(
                "Executable claim must preserve predicate identity and source evidence"
            )
        if self.claim:
            spec, check = self.interpretation, self.claim.verification_check
            if (
                check is None
                or spec.negated
                or check.right is not None
                or check.left.magnitude
                or check.left.daily
            ):
                raise ValueError("Executable claim must match the prepared operation")
            if (
                check.left.series != [spec.metric]
                or check.left.transform != spec.transform
                or self.claim.series_id != spec.metric
                or any(
                    getattr(check, key) != getattr(spec, key)
                    for key in (
                        "periods",
                        "quantity",
                        "measure",
                        "scale",
                        "operator",
                        "direction",
                        "range_ties",
                    )
                )
                or check.kind != spec.operation
            ):
                raise ValueError("Executable claim must match the prepared meaning")
        return self


class PreparationResult(Record):
    schema_version: Literal["preparation-1.0"] = PREPARATION_VERSION
    id: str
    revision: int = Field(ge=0)
    request: PreparationRequest
    status: Literal[
        "ready",
        "needs_input",
        "partial_ready",
        "failed",
        "cancelled",
        "expired",
        "not_verifiable",
    ]
    predicates: list[PreparedPredicate] = Field(default_factory=list, max_length=6)
    questions: list[PreparationQuestion] = Field(default_factory=list, max_length=42)
    issues: list[PreparationIssue] = Field(default_factory=list, max_length=20)
    argument: PreparedArgument | None = None
    attempts: int = Field(ge=0, le=2)
    implementation: str

    @model_validator(mode="after")
    def consistency(self):
        source = self.request.source
        ids = {p.id for p in self.predicates}
        contexts = {c.id for c in self.request.context}
        if len(ids) != len(self.predicates):
            raise ValueError("Duplicate predicate IDs")
        for p in self.predicates:
            if (
                p.source_id != source.id
                or source.text[p.evidence.start : p.evidence.end] != p.evidence.text
                or p.evidence.end > len(source.text)
            ):
                raise ValueError(
                    "Predicate evidence must be an exact owned source span"
                )
            if not set(p.context_ids) <= contexts or len(set(p.context_ids)) != len(
                p.context_ids
            ):
                raise ValueError("Unknown or duplicate context reference")
            validate_field_sources(p.field_sources, source.id, p.context_ids)
            if (
                p.interpretation.quantity_quote
                and p.interpretation.quantity_quote not in p.evidence.text
            ):
                raise ValueError("Quantity evidence must belong to this predicate")
        if len({q.id for q in self.questions}) != len(self.questions):
            raise ValueError("Duplicate question IDs")
        for q in self.questions:
            predicate = next(
                (p for p in self.predicates if p.id == q.predicate_id), None
            )
            if predicate is None or not any(
                i.code == q.issue_code
                and i.field == q.field
                and i.kind in ("missing_context", "ambiguous_meaning")
                for i in predicate.issues
            ):
                raise ValueError(
                    "Questions must refer to an owned missing-context/meaning issue"
                )
        ready = sum(p.status == "ready" for p in self.predicates)
        if self.status == "ready" and (
            not ready or ready != len(self.predicates) or self.questions or self.issues
        ):
            raise ValueError("Ready preparation must contain only ready predicates")
        if self.status == "partial_ready" and (
            not ready or ready == len(self.predicates) and not self.issues
        ):
            raise ValueError("Partial readiness needs completed and outstanding work")
        if self.status == "needs_input" and (ready or not self.questions):
            raise ValueError(
                "Needs-input preparation must have questions and no ready checks"
            )
        if self.argument:
            if (
                self.argument.submitted_text != source.text
                or {s.id for s in self.argument.statements} != ids
            ):
                raise ValueError(
                    "Argument and preparation must preserve identical source/predicate identities"
                )
            for statement, predicate in zip(
                self.argument.statements, self.predicates, strict=True
            ):
                if statement.id != predicate.id or (
                    statement.start,
                    statement.end,
                    statement.text,
                ) != (
                    predicate.evidence.start,
                    predicate.evidence.end,
                    predicate.evidence.text,
                ):
                    raise ValueError(
                        "Argument statements must preserve predicate order and exact evidence"
                    )
        return self


class PreparationAnswer(Record):
    preparation_id: str
    expected_revision: int = Field(ge=0)
    question_id: str
    text: str = Field(min_length=1, max_length=2000)
    unknown: bool = False


class PreparationAction(Record):
    expected_revision: int = Field(ge=0)
    allow_partial: bool = False


class PreparationEvidence(Record):
    predicate_id: str
    receipt_id: str
    result: ClaimResult
    reused: bool


class PreparationSession(Record):
    schema_version: Literal["claim-preparation-session-1"] = (
        "claim-preparation-session-1"
    )
    id: str
    revision: int = Field(ge=0)
    status: Literal[
        "queued",
        "running",
        "ready",
        "needs_input",
        "partial_ready",
        "failed",
        "cancelled",
        "expired",
        "not_verifiable",
        "completed",
        "partial_evidence",
    ]
    work: Literal["prepare", "execute", "assess"]
    request: PreparationRequest
    preparation: PreparationResult | None
    evidence: list[PreparationEvidence] = Field(default_factory=list, max_length=6)
    relationships: list[RelationshipAssessment] = Field(
        default_factory=list, max_length=6
    )
    error: str | None = None
    expires_at: str
    usage: dict[str, int] = Field(default_factory=dict)
    analysis: AnalysisResponse | None = None
    recovery_attempted: bool = False
    assessment: ClaimAssessment | None = None
    assessment_enabled: bool = False

    @model_validator(mode="after")
    def identities(self):
        if self.analysis and (not self.request.evidence_first or self.analysis.submitted_text != self.request.source.text):
            raise ValueError("Initial evidence must belong to this evidence-first source")
        if self.recovery_attempted and not self.request.evidence_first:
            raise ValueError("Recovery requires an evidence-first session")
        if self.preparation and (
            self.preparation.id != self.id
            or self.preparation.revision != self.revision
            or self.preparation.request != self.request
        ):
            raise ValueError("Preparation identity differs from the session")
        if len({e.predicate_id for e in self.evidence}) != len(self.evidence):
            raise ValueError("Duplicate factual receipt")
        for e in self.evidence:
            predicate = (
                next(
                    (p for p in self.preparation.predicates if p.id == e.predicate_id),
                    None,
                )
                if self.preparation
                else None
            )
            if (
                not predicate
                or predicate.status != "ready"
                or e.result.claim != predicate.claim
            ):
                raise ValueError("Receipt is not bound to a current ready predicate")
        graph = self.preparation.argument if self.preparation else None
        links = {link.id: link for link in graph.links} if graph else {}
        facts = {e.predicate_id: e.result for e in self.evidence}
        if len({a.link_id for a in self.relationships}) != len(self.relationships):
            raise ValueError("Duplicate relationship assessment")
        for assessment in self.relationships:
            link = links.get(assessment.link_id)
            if link is None or set(assessment.required_statement_ids) != {
                *link.premise_ids,
                link.conclusion_id,
            }:
                raise ValueError("Assessment must reference its current argument link")
            if assessment.gate == "passed" and any(
                sid not in facts or facts[sid].verdict != "SUPPORTED"
                for sid in assessment.required_statement_ids
            ):
                raise ValueError(
                    "A passed gate requires every dependent fact to be supported"
                )
            if assessment.gate == "failed" and not any(
                sid in facts and facts[sid].verdict == "REFUTED"
                for sid in assessment.required_statement_ids
            ):
                raise ValueError("A failed gate requires a refuted dependent fact")
        return self


class PreparationCapabilities(Record):
    enabled: bool
    schema_version: Literal["preparation-1.0"] = "preparation-1.0"
    partial_review: bool = True
    evidence_first: bool = True
    single_claim_recovery: bool = True
    assessment: bool = False


class ClaimRecoveryAction(Record):
    expected_revision: int = Field(ge=0)
    context: str = Field(default="", max_length=2000)


def validate_field_sources(value, source_id, context_ids):
    """Every reviewed semantic field points to the source or explicitly linked context."""
    if isinstance(value, PreparationFieldSources):
        value = value.model_dump()
    required = {"metric", "periods", "quantity", "operation", "ownership", "context"}
    if not required <= value.keys():
        raise ValueError("Each reviewed field needs source provenance")
    allowed = {source_id, *context_ids}
    if any(
        (not refs and (field != "context" or context_ids))
        or len(refs) > 9
        or len(set(refs)) != len(refs)
        or not set(refs) <= allowed
        for field, refs in value.items()
    ):
        raise ValueError("Field provenance must refer to the source or linked context")


def validate_answer_reference(result, answer):
    """Pure reference validation; persistence and applying answers are separate work."""
    result, answer = (
        PreparationResult.model_validate(result),
        PreparationAnswer.model_validate(answer),
    )
    if (
        answer.preparation_id != result.id
        or answer.expected_revision != result.revision
    ):
        raise ValueError("Answer does not match the current preparation revision")
    if result.status not in {"needs_input", "partial_ready"}:
        raise ValueError("Preparation is not accepting answers")
    if not any(q.id == answer.question_id for q in result.questions):
        raise ValueError("Answer refers to an unknown question")
    return answer
