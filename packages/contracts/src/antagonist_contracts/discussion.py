"""Independent, source-owned discussion transport. Generation never supplies facts."""

from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from pydantic import AwareDatetime, Field, StringConstraints, model_validator

from .models import AnalysisResponse, AnalyzeRequest, Contract, TimeContext

DISCUSSION_SCHEMA_VERSION = "discussion-1.0"
SourceID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")]
Text = Annotated[str, StringConstraints(min_length=1, max_length=8000)]
Stance = Literal["supports", "refutes", "mixed", "neutral", "unclear"]
TargetKind = Literal["descriptive", "mixed", "normative", "unclear"]
RoleName = Literal["support", "oppose", "arbiter"]
JobStatus = Literal["queued", "running", "completed", "partial", "failed", "cancel_requested", "cancelled", "expired"]


class DiscussionSource(Contract):
    id: SourceID
    author: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    text: Text
    reply_to: SourceID | None = None

    @model_validator(mode="after")
    def exact_source(self):
        if self.text != self.text.strip() or not self.text.strip():
            raise ValueError("Trim source boundary whitespace before submission")
        if self.id in {"external", "unknown"}:
            raise ValueError("Reserved source identity")
        return self


class DiscussionRequest(Contract):
    schema_version: Literal["discussion-1.0"] = DISCUSSION_SCHEMA_VERSION
    main_post: DiscussionSource
    comments: list[DiscussionSource] = Field(default_factory=list, max_length=4)
    reference_date: str | None = None
    time_zone: str = "UTC"

    @model_validator(mode="after")
    def valid_input(self):
        AnalyzeRequest(text=self.main_post.text, reference_date=self.reference_date, time_zone=self.time_zone)
        if self.main_post.reply_to is not None:
            raise ValueError("The main post cannot reply to another source")
        seen = {self.main_post.id}
        for source in self.comments:
            if source.id in seen or (source.reply_to is not None and source.reply_to not in seen):
                raise ValueError("Source IDs must be unique and replies must name an earlier source")
            seen.add(source.id)
        if sum(len(s.text) for s in self.sources) > 16000:
            raise ValueError("Discussion text exceeds 16000 characters")
        return self

    @property
    def sources(self):
        return [self.main_post, *self.comments]


class DiscussionClassification(Contract):
    status: Literal["complete", "partial", "unavailable"] = "unavailable"
    stance: Stance = "unclear"
    relevance: Literal["relevant", "irrelevant", "unclear"] = "unclear"
    content_types: list[Literal["argument", "factual_assertion", "opinion", "question", "reaction"]] = Field(default_factory=list, max_length=5)
    inflammatory_present: bool | None = None
    target_kind: TargetKind = "unclear"
    uncertainties: list[str] = Field(default_factory=list, max_length=30)


class DiscussionMention(Contract):
    id: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    source_id: SourceID
    text: Text
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    attribution: Literal["self", "quoted_other", "unclear"]
    attributed_source_id: SourceID | None = None
    endorsement: Literal["asserted", "rejected", "reported", "unclear"]
    stance: Stance = "unclear"
    binding_status: Literal["bound", "unmatched", "withheld", "not_attempted"] = "not_attempted"
    statement_id: str | None = None


class DiscussionSourceRecord(Contract):
    source: DiscussionSource
    classification: DiscussionClassification = Field(default_factory=DiscussionClassification)
    mentions: list[DiscussionMention] = Field(default_factory=list, max_length=6)
    analysis: AnalysisResponse | None = None
    status: Literal["pending", "completed", "partial", "error"] = "pending"
    error_code: str | None = None

    @model_validator(mode="after")
    def ownership(self):
        if self.analysis is not None and self.analysis.submitted_text != self.source.text:
            raise ValueError("Analysis must preserve its source text")
        if self.analysis is not None and (self.analysis.execution_mode != "live" or self.analysis.schema_version != "0.10.0"):
            raise ValueError("Discussion requires the current live analysis contract")
        nodes = {s.id: s for s in self.analysis.argument.statements} if self.analysis and self.analysis.argument else {}
        ids = set()
        for m in self.mentions:
            if m.id in ids or m.source_id != self.source.id or m.end <= m.start or self.source.text[m.start:m.end] != m.text:
                raise ValueError("Invalid mention ownership or source span")
            ids.add(m.id)
            if (m.binding_status == "bound") != (m.statement_id is not None):
                raise ValueError("Only bound mentions have statement references")
            if m.binding_status == "bound":
                node = nodes.get(m.statement_id)
                if node is None or (node.start, node.end, node.text) != (m.start, m.end, m.text):
                    raise ValueError("Bound mention must match its exact source statement")
                if m.attribution != "self" or m.attributed_source_id != self.source.id or m.endorsement != "asserted":
                    raise ValueError("Only self asserted mentions can receive factual bindings")
        return self


class DiscussionTarget(Contract):
    source_id: SourceID
    author: str
    text: Text
    kind: TargetKind = "unclear"


class DiscussionCitation(Contract):
    id: Annotated[str, StringConstraints(min_length=1, max_length=160)]
    kind: Literal["source", "claim", "relationship"]
    source_id: SourceID
    analysis_id: str | None = None
    statement_id: str | None = None
    relationship_id: str | None = None
    label: Annotated[str, StringConstraints(min_length=1, max_length=300)]


class DiscussionNarrative(Contract):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2400)]
    citation_ids: list[str] = Field(min_length=1, max_length=64)


class DiscussionContribution(Contract):
    source_id: SourceID
    summary: DiscussionNarrative
    assessment: DiscussionNarrative


class DiscussionRole(Contract):
    status: Literal["pending", "completed", "rejected", "unavailable"] = "pending"
    role: RoleName
    summary: list[DiscussionNarrative] = Field(default_factory=list, max_length=12)
    contributions: list[DiscussionContribution] = Field(default_factory=list, max_length=5)
    conclusion: list[DiscussionNarrative] = Field(default_factory=list, max_length=12)
    model: str | None = None
    prompt_version: str | None = None
    error_code: str | None = None
    evidence_revision: str | None = None
    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    semantic_status: Literal["not_evaluated"] = "not_evaluated"

    @model_validator(mode="after")
    def accepted_output(self):
        if self.status == "completed":
            if not self.summary or not self.conclusion or not self.contributions or not self.model or not self.prompt_version or not self.evidence_revision or self.error_code:
                raise ValueError("Completed role requires a complete attributed report and provenance")
        elif self.summary or self.contributions or self.conclusion:
            raise ValueError("Unaccepted model text cannot be exposed as a report")
        return self


class DiscussionRoles(Contract):
    support: DiscussionRole = Field(default_factory=lambda: DiscussionRole(role="support"))
    oppose: DiscussionRole = Field(default_factory=lambda: DiscussionRole(role="oppose"))
    arbiter: DiscussionRole = Field(default_factory=lambda: DiscussionRole(role="arbiter"))


class DiscussionResult(Contract):
    schema_version: Literal["discussion-1.0"] = DISCUSSION_SCHEMA_VERSION
    target: DiscussionTarget
    sources: list[DiscussionSourceRecord] = Field(min_length=1, max_length=5)
    citations: list[DiscussionCitation] = Field(default_factory=list, max_length=100)
    roles: DiscussionRoles = Field(default_factory=DiscussionRoles)
    evidence_revision: Annotated[str, StringConstraints(min_length=1, max_length=100)]
    warnings: list[str] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def references(self):
        by = {s.source.id: s for s in self.sources}
        if len(by) != len(self.sources):
            raise ValueError("Duplicate source identity")
        first = self.sources[0].source
        if (self.target.source_id, self.target.author, self.target.text) != (first.id, first.author, first.text):
            raise ValueError("The complete original main target must be retained")
        mentions = set()
        for source in self.sources:
            for m in source.mentions:
                if m.id in mentions or (m.attributed_source_id is not None and m.attributed_source_id not in by):
                    raise ValueError("Duplicate mention or unknown attribution")
                mentions.add(m.id)
        registry = {}
        for cite in self.citations:
            if cite.id in registry or cite.source_id not in by:
                raise ValueError("Invalid citation identity or source")
            registry[cite.id] = cite
            source = by[cite.source_id]
            analysis = source.analysis
            if cite.kind == "source":
                if any((cite.analysis_id, cite.statement_id, cite.relationship_id)):
                    raise ValueError("Source citation cannot claim verified evidence")
            else:
                if analysis is None or cite.analysis_id != analysis.analysis_id:
                    raise ValueError("Citation belongs to a different analysis")
                if cite.kind == "claim":
                    bound = {m.statement_id for m in source.mentions if m.binding_status == "bound"}
                    if cite.statement_id not in bound or cite.relationship_id is not None:
                        raise ValueError("Claim citation must point to an exactly bound source assertion")
                else:
                    relationship = next((r for r in analysis.relationships if r.link_id == cite.relationship_id), None)
                    bound = {m.statement_id for m in source.mentions if m.binding_status == "bound"}
                    if relationship is None or cite.statement_id is not None or not set(relationship.required_statement_ids) <= bound:
                        raise ValueError("Relationship citation requires all statements to be source-bound")
        for name in ("support", "oppose", "arbiter"):
            role = getattr(self.roles, name)
            if role.role != name:
                raise ValueError("Role identity mismatch")
            if role.status != "completed":
                continue
            if role.evidence_revision != self.evidence_revision:
                raise ValueError("Report must use the frozen evidence revision")
            if len(role.contributions) != len(by) or {c.source_id for c in role.contributions} != set(by):
                raise ValueError("Report must retain every source exactly once")
            for contribution in role.contributions:
                for item in (contribution.summary, contribution.assessment):
                    if any(cid not in registry or registry[cid].source_id != contribution.source_id for cid in item.citation_ids):
                        raise ValueError("Contribution citation must belong to its source")
            for item in [*role.summary, *role.conclusion, *(n for c in role.contributions for n in (c.summary, c.assessment))]:
                if len(set(item.citation_ids)) != len(item.citation_ids) or any(cid not in registry for cid in item.citation_ids):
                    raise ValueError("Unknown or duplicate report citation")
        return self


class DiscussionStage(Contract):
    id: str
    status: Literal["pending", "running", "completed", "failed", "skipped", "uncertain"] = "pending"
    attempts: int = Field(default=0, ge=0)
    error_code: str | None = None


class DiscussionJob(Contract):
    schema_version: Literal["discussion-1.0"] = DISCUSSION_SCHEMA_VERSION
    job_id: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32}$")]
    input_revision: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]
    revision: int = Field(ge=1)
    status: JobStatus
    created_at: AwareDatetime
    updated_at: AwareDatetime
    expires_at: AwareDatetime
    deadline_at: AwareDatetime
    time_context: TimeContext
    request: DiscussionRequest
    stages: list[DiscussionStage]
    result: DiscussionResult | None = None
    error_code: str | None = None
    warnings: list[str] = Field(default_factory=list)
    status_url: str

    @model_validator(mode="after")
    def consistent_job(self):
        if self.status_url != f"/api/v1/discussions/{self.job_id}":
            raise ValueError("Invalid job status URL")
        expected = [f"{kind}:{source.id}" for source in self.request.sources for kind in ("classify", "verify")]
        expected.extend(("assemble", "support", "oppose", "arbiter"))
        if [stage.id for stage in self.stages] != expected:
            raise ValueError("Discussion stages must match all source stages and report stages in order")
        context = self.time_context
        if context.time_zone != self.request.time_zone or context.analyzed_at != self.created_at:
            raise ValueError("Discussion clock and timezone must match submission")
        if self.request.reference_date is not None:
            if context.reference_date.isoformat() != self.request.reference_date or context.reference_source != "user_supplied":
                raise ValueError("Discussion reference date must preserve the supplied date")
        elif context.reference_source != "submission" or context.reference_date != self.created_at.astimezone(ZoneInfo(self.request.time_zone)).date():
            raise ValueError("Discussion reference date must use the submission's local date")
        if self.result is not None and [s.source for s in self.result.sources] != self.request.sources:
            raise ValueError("Result must preserve all original sources in order")
        if self.status == "completed" and (
            self.result is None or any(stage.status != "completed" for stage in self.stages)
            or any(source.status != "completed" for source in self.result.sources)
            or any(getattr(self.result.roles, name).status != "completed" for name in ("support", "oppose", "arbiter"))
        ):
            raise ValueError("Completed discussion requires every stage, source and role to complete")
        return self


class DiscussionLimits(Contract):
    max_sources: int = 5
    max_source_characters: int = 8000
    max_total_characters: int = 16000
    max_source_tokens: int = 240
    max_total_tokens: int = 600


class DiscussionCapabilities(Contract):
    schema_version: Literal["discussion-1.0"] = DISCUSSION_SCHEMA_VERSION
    enabled: bool
    synthesis_enabled: bool
    limits: DiscussionLimits = Field(default_factory=DiscussionLimits)
    reason: str | None = None
