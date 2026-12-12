# Which comments go in the support and oppose cases, and their counts.
"""Case membership, authority and computed coverage with controlled evidence."""

import json

import pytest
from pydantic import ValidationError

from antagonist_api.discussion.cases import build_coverage
from antagonist_api.discussion.engine import assemble_records
from antagonist_api.discussion.generation import (
    evidence_view,
    generate_role,
    messages_for,
)
from antagonist_contracts.cases import CoverageMetric
from antagonist_contracts.discussion import DiscussionRequest, DiscussionResult
from tests.unit.test_discussion_domain import Control, Generator
from tests.unit.test_evidence_first_flow import analysis, source_record


def case_record(monkeypatch):
    monkeypatch.setenv("PHASE5_REPORTS_ENABLED", "true")
    text = analysis().submitted_text
    request = DiscussionRequest(main_post=dict(id="post", author="Post", text=text),
        comments=[dict(id="a", author="A", text=text), dict(id="b", author="B", text=text)])
    records = [source_record(s, partial=s.id == "b") for s in request.sources]
    records[0].classification.stance = "supports"
    records[1].classification.stance = "supports"
    records[1].classification.inflammatory_present = True
    records[1].classification.content_types.append("opinion")
    records[2].classification.stance = "refutes"
    records[2].classification.inflammatory_present = None
    return assemble_records(request, {"verify:" + r.source.id: r.model_dump(mode="json") for r in records})


def test_counts_keep_tone_truth_and_comment_denominators_separate(monkeypatch):
    record = case_record(monkeypatch)
    metrics = {m.id: m for m in record.case_coverage.metrics}
    assert metrics["stance.supports"].member_ids == ["a"]
    assert metrics["stance.supports"].denominator == 2
    assert metrics["support.tone.flagged"].numerator == 1
    assert metrics["support.content.opinion"].numerator == 1
    assert metrics["oppose.tone.unknown"].numerator == 1
    assert metrics["oppose.checks.unexecuted"].numerator == 1
    assert metrics["discussion.statistical_context"].numerator == 0
    assert metrics["discussion.statistical_context"].denominator > 0
    assert metrics["discussion.checks.SUPPORTED"].denominator == 6
    assert {m.source_id for m in record.case_coverage.memberships} == {"post", "a", "b"}
    DiscussionResult.model_validate(record.model_dump())


def test_mixed_counts_only_assigned_points_and_unknown_keeps_context(monkeypatch):
    record = case_record(monkeypatch)
    source = record.sources[1]
    source.classification.stance = "mixed"
    source.mentions[0].stance = "supports"
    source.mentions[1].stance = "refutes"
    record.sources[2].classification.status = "unavailable"
    coverage = build_coverage(record, main_id="post")
    mixed = coverage.memberships[1]
    assert mixed.sides == ["support", "oppose"]
    assert coverage.memberships[2].sides == []
    metrics = {m.id: m for m in coverage.metrics}
    assert metrics["oppose.checks.SUPPORTED"].denominator == 1
    assert metrics["discussion.checks.SUPPORTED"].denominator == 6
    source.mentions[1].endorsement = "rejected"
    assert build_coverage(record).memberships[1].sides == ["support"]


@pytest.mark.parametrize("stance, side", [("supports", "support"), ("refutes", "oppose")])
@pytest.mark.parametrize("issue", [
    "attributes:stance_1: low_selected_probability",
    "a:C1:stance: model_selected_unclear",
])
def test_sentence_stance_uncertainty_does_not_erase_speaker_position(monkeypatch, stance, side, issue):
    record = case_record(monkeypatch)
    source = record.sources[1]
    source.classification.stance = stance
    source.classification.status = "partial"
    source.classification.uncertainties = [issue]
    before = source.model_dump()
    member = build_coverage(record).memberships[1]
    assert member.stance == stance and member.sides == [side]
    view = evidence_view(record)["sources"][1]
    assert view["writing_scope"]["stance_interpretation"] == stance
    assert view["mentions"][0]["stance_interpretation"] == "uncertain"
    assert source.model_dump() == before


@pytest.mark.parametrize("issue", [
    "classification:stance: low_selected_probability",
    "stance: model_selected_unclear",
    "unknown_stage:stance: new_uncertainty",
])
def test_source_stance_uncertainty_still_withholds_case_assignment(monkeypatch, issue):
    record = case_record(monkeypatch)
    record.sources[1].classification.uncertainties = [issue]
    member = build_coverage(record).memberships[1]
    assert member.stance == "unclear" and member.sides == []
    assert evidence_view(record)["sources"][1]["writing_scope"]["stance_interpretation"] == "uncertain"


def test_mixed_source_only_assigns_points_with_confident_stance(monkeypatch):
    record = case_record(monkeypatch)
    source = record.sources[1]
    source.classification.stance = "mixed"
    source.mentions[0].stance = "supports"
    source.mentions[1].stance = "refutes"
    source.classification.uncertainties = ["attributes:stance_1: low_selected_probability"]
    member = build_coverage(record).memberships[1]
    assert member.stance == "mixed" and member.sides == ["oppose"]
    assert member.support_mention_ids == []
    assert member.oppose_mention_ids == [source.mentions[1].id]
    source.classification.uncertainties.append(source.mentions[1].id + ":stance: model_selected_unclear")
    assert build_coverage(record).memberships[1].sides == []


def test_packet_primary_assignments_change_but_original_evidence_does_not(monkeypatch):
    record = case_record(monkeypatch)
    support = json.loads(messages_for(record, "support")[1]["content"])
    oppose = json.loads(messages_for(record, "oppose")[1]["content"])
    assert support["evidence"] == oppose["evidence"]
    assert support["assigned_primary_sources"] == ["post", "a"]
    assert oppose["assigned_primary_sources"] == ["b"]
    assert support["evidence"]["sources"][1]["classification"]["inflammatory_present"]


def test_compact_report_acceptance_and_legacy_compatibility(monkeypatch):
    record = case_record(monkeypatch)
    narrative = dict(text="The participant asserts an economic change; some checks need review.", citation_ids=["source:a"])
    result = generate_role(record, "support", Generator(dict(headline=narrative, summary=narrative, conclusion=narrative)), Control())
    assert result.status == "completed" and result.report_version == "case-3"
    assert not result.contributions
    record.roles.support = result
    DiscussionResult.model_validate(record.model_dump())
    record.evidence_revision = "changed"
    with pytest.raises(ValidationError):
        DiscussionResult.model_validate(record.model_dump())


def test_generated_aggregate_and_fabricated_citation_rejected(monkeypatch):
    record = case_record(monkeypatch)
    for text, citations in (("2 comments are correct.", ["source:a"]), ("This is confirmed.", ["invented"])):
        n = dict(text=text, citation_ids=citations)
        result = generate_role(record, "support", Generator(dict(headline=dict(text="A position with limits.", citation_ids=["source:a"]), summary=n, conclusion=n)), Control())
        assert result.status == "rejected" and not result.summary


def test_coverage_rejects_impossible_denominator():
    with pytest.raises(ValidationError):
        CoverageMetric(id="false", unit="checks", member_ids=["a"], population_ids=[], numerator=1, denominator=0)


def test_case_schema_requires_scalar_paragraphs_without_truncating(monkeypatch):
    record = case_record(monkeypatch)
    n = dict(text="The participant infers a conclusion from the premise.", citation_ids=["source:a"])
    result = generate_role(record, "support", Generator(dict(headline=n, summary=n, conclusion=[n, n])), Control())
    assert result.status == "rejected" and result.error_code == "generation_validation_failed"
    assert not result.summary and not result.conclusion


@pytest.mark.parametrize("phrase", ["led to", "caused", "asserted causal relationship"])
def test_unspecified_inference_cannot_be_upgraded_to_causality(monkeypatch, phrase):
    record = case_record(monkeypatch)
    assert all(link.inference_kind != "causal" for link in record.sources[1].analysis.argument.links)
    n = dict(text=f"The participant says the premise {phrase} the conclusion.", citation_ids=["source:a"])
    result = generate_role(record, "support", Generator(dict(headline=dict(text="A position with limits.", citation_ids=["source:a"]), summary=n, conclusion=n)), Control())
    assert result.status == "rejected" and result.error_code == "inference_kind_upgrade_rejected"


def test_schema_and_citations_do_not_certify_negation_meaning(monkeypatch):
    """Known audit limitation, deliberately retained as an observable boundary."""
    record = case_record(monkeypatch)
    original = record.sources[1].source.text
    # Reversing an assertion without adding numbers still passes narrow guards.
    n = dict(text="The participant denies this assertion: " + original, citation_ids=["source:a"])
    result = generate_role(record, "support", Generator(dict(headline=dict(text="A position with limits.", citation_ids=["source:a"]), summary=n, conclusion=n)), Control())
    assert result.status == "completed" and result.semantic_status == "not_evaluated"
    assert record.sources[1].source.text == original


@pytest.mark.parametrize("headline", [
    dict(text="A finding.", citation_ids=["invented"]),
    dict(text="Inflation is 87.34 percent.", citation_ids=["source:a"]),
    dict(text="The premise caused the conclusion.", citation_ids=["source:a"]),
    dict(text="A" * 181, citation_ids=["source:a"]),
])
def test_finding_headline_obeys_the_same_authority_checks(monkeypatch, headline):
    record = case_record(monkeypatch)
    narrative = dict(text="The participant makes an economic argument.", citation_ids=["source:a"])
    before = record.model_dump()
    result = generate_role(record, "support", Generator(dict(headline=headline, summary=narrative, conclusion=narrative)), Control())
    assert result.status == "rejected" and result.headline is None
    assert record.model_dump() == before


def test_old_compact_report_remains_readable_without_a_headline(monkeypatch):
    record = case_record(monkeypatch)
    from antagonist_contracts.discussion import DiscussionRole
    narrative = dict(text="A previously saved interpretation.", citation_ids=["source:a"])
    record.roles.support = DiscussionRole(role="support", report_version="case-2", status="completed",
        summary=[narrative], conclusion=[narrative], model="previous", prompt_version="discussion-cases-8",
        evidence_revision=record.evidence_revision)
    assert DiscussionResult.model_validate(record.model_dump()).roles.support.headline is None


def test_cited_thousands_separators_are_formatting_not_new_evidence():
    from decimal import Decimal

    from antagonist_api.discussion.generation import numeric_values
    assert numeric_values("13,812.8 and 12,249.2") == numeric_values("13812.8 and 12249.2")
    assert numeric_values("-1,234,567.89") == {Decimal("-1234567.89")}
    assert Decimal("1381.2") not in numeric_values("13,81.2")
    assert numeric_values("13,812.9") != numeric_values("13812.8")
