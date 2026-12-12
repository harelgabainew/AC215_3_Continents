"""Regression controls for arithmetic, coverage, writer packets and stage diagnostics."""

import json
import logging
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from antagonist_api.discussion.engine import DiscussionEngine
from antagonist_api.discussion.generation import messages_for
from antagonist_api.discussion.recovery import needs_recovery, recover_source
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.preparation.assessment import packet
from antagonist_api.preparation.evidence_first import unresolved
from antagonist_api.verification.compositional_verifier import verify_check
from antagonist_contracts.discussion import DiscussionRequest, DiscussionSourceRecord
from antagonist_ml.inference.check_construction import make_check
from tests.argument_helpers import NOW, RECORDINGS, replay_pipeline
from tests.unit.test_compositional_verifier_edges import claim_for, metric, rows_for
from tests.unit.test_discussion_domain import Control
from tests.unit.test_evidence_first_flow import analysis, source_record
from tests.unit.test_phase5_cases import case_record


@pytest.mark.parametrize("sid", ["PAYEMS", "BOPGSTB", "CPIAUCSL"])
@pytest.mark.parametrize("measure", ["absolute", "percent"])
def test_derived_percentage_does_not_inherit_native_unit_scale(sid, measure):
    claim = claim_for(make_check("value", metric(sid, transform="yoy"), None,
        ["2020-05"], "equal", "2", measure=measure))
    result = verify_check(claim, rows_for(claim, ["100", "102"]))
    assert result.verdict == "SUPPORTED"
    assert result.calculation.result == "2"
    assert result.calculation.unit == "percent"


@pytest.mark.parametrize("sid,quantity,scale", [
    ("PAYEMS", "100000", "1"), ("PAYEMS", "100", "1000"),
    ("BOPGSTB", "100000000", "1"), ("BOPGSTB", "100", "1000000"),
])
def test_level_scaling_is_unchanged(sid, quantity, scale):
    claim = claim_for(make_check("value", metric(sid), None, ["2020-05"], "equal", quantity, scale=scale))
    assert verify_check(claim, rows_for(claim, ["100"])).verdict == "SUPPORTED"


@pytest.mark.parametrize("measure,quantity,units", [("pp", "1", "percentage points"), ("percent", "50", "percent change")])
def test_change_between_derived_rates_keeps_percent_and_points_distinct(measure, quantity, units):
    claim = claim_for(make_check("change", metric("PAYEMS", transform="yoy"), None,
        ["2020-04", "2020-05"], "about", quantity, measure=measure))
    result = verify_check(claim, rows_for(claim, ["100", "100", "102", "103"]))
    assert result.verdict == "SUPPORTED"
    assert result.calculation.unit == units


@pytest.mark.parametrize("kind,measure,scale", [("value", "absolute", "1000"),
    ("value", "percent", "1000"), ("change", "absolute", "1"), ("change", "pp", "1000")])
def test_incompatible_derived_rate_scaling_abstains(kind, measure, scale):
    periods = ["2020-05"] if kind == "value" else ["2020-04", "2020-05"]
    claim = claim_for(make_check(kind, metric("PAYEMS", transform="yoy"), None,
        periods, "equal" if kind == "value" else "about", "2", measure=measure, scale=scale))
    result = verify_check(claim, rows_for(claim, ["100", "102"] if kind == "value" else ["100", "100", "102", "103"]))
    assert result.verdict == "INSUFFICIENT_EVIDENCE"
    assert result.reasons[0].code == "UNIT_MISMATCH"


@pytest.mark.parametrize("coverage,expected", [("complete", False), ("incomplete", True), ("uncertain", True)])
def test_claim_completion_preserves_explicit_coverage(coverage, expected):
    value = analysis()
    facts = deepcopy(value.claim_results)
    value.argument.coverage["model_assessment"] = coverage
    assert unresolved(value) is expected
    assert value.claim_results == facts


def test_uncertified_complete_coverage_and_connectors_are_not_failures():
    value = analysis()
    value.argument.coverage.update(model_assessment="complete", completeness_certified=False,
        outside_statement_spans=[dict(start=0, end=3, text="and")])
    assert not unresolved(value)


@pytest.mark.parametrize("status,expected", [("no_claims", False), ("overflow", True), ("error", True)])
def test_empty_graph_status_is_not_confused_with_successful_coverage(status, expected):
    value = analysis().model_dump(mode="json")
    value["argument"].update(status=status, statements=[], links=[], disjunction=[], coverage={})
    value.update(claim_results=[], executions=[], relationships=[])
    assert unresolved(value) is expected


def discussion_job(a):
    request = DiscussionRequest(main_post=dict(id="post", author="A", text=a.submitted_text), reference_date="2026-10-18")
    mentions = [dict(id="post:" + s.id, source_id="post", text=s.text, start=s.start, end=s.end,
        attribution="self", attributed_source_id="post", endorsement="asserted", stance="supports") for s in a.argument.statements]
    return dict(id="coverage-job", input_revision="revision", deadline_at=(datetime.now(UTC) + timedelta(minutes=20)).isoformat(),
        request=request.model_dump(mode="json"), time_context=a.time_context.model_dump(mode="json"),
        checkpoints={"classify:post": dict(classification={"status": "complete"}, mentions=mentions)})


@pytest.mark.parametrize("coverage,expected", [("complete", "completed"), ("incomplete", "partial"), ("uncertain", "partial")])
def test_discussion_source_status_honors_coverage(coverage, expected):
    a = analysis()
    a.argument.coverage["model_assessment"] = coverage
    pipeline = SimpleNamespace(analyze=lambda *_args, **_kwargs: a)
    output = DiscussionEngine(pipeline=pipeline).run_stage(discussion_job(a), "verify:post", Control())
    assert output["status"] == expected
    assert output["analysis"]["claim_results"] == [f.model_dump(mode="json") for f in a.claim_results]
    # A coverage flag alone must not promise that exact-span recovery can add omitted claims.
    assert not needs_recovery(output)


def test_discussion_recovery_preserves_unresolved_coverage_and_completed_facts(monkeypatch):
    from antagonist_api.discussion import prepared_execution
    request = DiscussionRequest(schema_version="discussion-2.0", evidence_first=True, facts_only=True,
        comments=[dict(id="a", author="A", text=analysis().submitted_text)])
    original = source_record(request.sources[0], partial=True)
    original.analysis.argument.coverage["model_assessment"] = "incomplete"
    recovered = source_record(request.sources[0])
    kept = original.analysis.claim_results[0].model_dump()
    monkeypatch.setattr(prepared_execution, "execute_source", lambda *args: recovered.model_dump(mode="json"))
    engine = SimpleNamespace(preparation_adapter=SimpleNamespace(prepare=lambda *args, **kwargs:
        SimpleNamespace(model_dump=lambda **kwargs: {})), pipeline=SimpleNamespace(ere_client=None))
    job = dict(request=request.model_dump(mode="json"), checkpoints={}, source_context={"a": []},
        recovery_originals={"a": original.model_dump(mode="json")}, time_context=original.analysis.time_context.model_dump(mode="json"),
        deadline_at="2100-01-01T00:00:00Z", id="recovery", input_revision=1)
    result = DiscussionSourceRecord.model_validate(recover_source(engine, job, "a", Control()))
    assert result.status == "partial"
    assert result.analysis.claim_results[0].model_dump() == kept
    assert len(result.analysis.claim_results) == 2


@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("role", ["support", "oppose", "arbiter"])
def test_writer_packet_carries_source_owned_coverage_and_vintage(monkeypatch, legacy, role):
    record = case_record(monkeypatch)
    record.sources[0].analysis.argument.coverage["model_assessment"] = "incomplete"
    record.sources[0].analysis.argument.uncertainties = ["coverage needs review"]
    record.sources[0].analysis.warnings = ["FRED observations use the current acquisition vintage."]
    if legacy:
        record.case_coverage = None
    messages = messages_for(record, role)
    sources = json.loads(messages[1]["content"])["evidence"]["sources"]
    assert sources[0]["argument_coverage"]["model_assessment"] == "incomplete"
    assert sources[0]["argument_uncertainties"] == ["coverage needs review"]
    assert sources[1]["argument_coverage"]["model_assessment"] != "incomplete"
    assert sources[0]["analysis_warnings"] == record.sources[0].analysis.warnings
    assert "original release" in messages[0]["content"]
    assert "incomplete" in messages[0]["content"]


def test_claim_writer_scope_changes_fingerprint_without_changing_facts(tmp_path):
    from tests.unit.test_claim_evidence_recovery import setup
    repo, _, sid, _, _, _ = setup(tmp_path, complete=True)
    value = repo.get(sid, "harel")
    body, before = packet(value)
    facts = deepcopy(body["citations"])
    value["analysis"]["argument"]["coverage"]["model_assessment"] = "incomplete"
    body, after = packet(value)
    assert before != after
    assert body["argument_coverage"]["model_assessment"] == "incomplete"
    for key in facts:
        if key.startswith("fact:"):
            assert body["citations"][key] == facts[key]


def test_claim_coverage_remains_partial_after_one_recovery(tmp_path, monkeypatch):
    from tests.unit import test_claim_evidence_recovery as helpers
    original_analysis = helpers.analysis
    def incomplete(*args, **kwargs):
        value = original_analysis(*args, **kwargs)
        value.argument.coverage["model_assessment"] = "incomplete"
        return value
    monkeypatch.setattr(helpers, "analysis", incomplete)
    repo, _, sid, worker, _, calls = helpers.setup(tmp_path, complete=True)
    before = repo.get(sid, "harel")
    assert before["status"] == "partial_evidence"
    repo.start_recovery(sid, "harel", 0, "Use the original dates.", "coverage-recovery")
    assert worker.run(sid, "harel") and worker.run(sid, "harel")
    after = repo.get(sid, "harel")
    assert after["status"] == "partial_evidence"
    assert after["analysis"]["claim_results"] == before["analysis"]["claim_results"]
    assert after["recovery_attempted"]
    assert not any(c.startswith("fred:") for c in calls)


@pytest.mark.parametrize("failed_stage", ["context", "retrieval", "grounding", "observations"])
def test_stage_failure_logs_locate_loss_without_request_contents(monkeypatch, caplog, failed_stage):
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    secret = "DO-NOT-LOG source or provider payload"
    def fail(*args, **kwargs):
        raise DependencyUnavailable(secret)
    if failed_stage == "context":
        pipeline.context_resolver = fail
    elif failed_stage == "retrieval":
        pipeline.retriever.retrieve = fail
    elif failed_stage == "grounding":
        pipeline.grounder = fail
    else:
        pipeline.observations.observations = fail
    caplog.set_level(logging.INFO, logger="antagonist_api.orchestration.argument_pipeline")
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    try:
        pipeline.analyze(text, reference_date="2026-10-18", now=NOW)
    except DependencyUnavailable:
        pass
    events = [r for r in caplog.records if r.message == "argument_statement_completed"]
    assert events and events[0].stage == failed_stage
    assert events[0].issue_code == "dependency_unavailable"
    assert events[0].statement_id == "C1" and events[0].duration_ms >= 0
    assert events[0].compiler_version and events[0].prompt_version
    assert secret not in str([r.__dict__ for r in caplog.records])
    assert text not in str([r.__dict__ for r in caplog.records])


def test_argument_requests_bounded_twenty_candidate_pool(monkeypatch):
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    retrieve = pipeline.retriever.retrieve
    requested = []
    def capture(query, top_k):
        requested.append(top_k)
        return retrieve(query, top_k)
    pipeline.retriever.retrieve = capture
    pipeline.analyze(RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"], reference_date="2026-10-18", now=NOW)
    assert requested == [20, 20]


@pytest.mark.parametrize("error,code", [(ValueError, "invalid_argument"), (DependencyUnavailable, "dependency_unavailable")])
def test_extraction_failures_are_logged_without_provider_payload(monkeypatch, caplog, error, code):
    pipeline, _ = replay_pipeline("ARG-006", monkeypatch)
    def fail(*args, **kwargs):
        raise error("private provider payload")
    pipeline.extractor = fail
    caplog.set_level(logging.INFO, logger="antagonist_api.orchestration.argument_pipeline")
    with pytest.raises(DependencyUnavailable):
        pipeline.analyze("private source text", reference_date="2026-10-18", now=NOW)
    [event] = [r for r in caplog.records if r.message == "argument_extraction_failed"]
    assert event.stage == "extraction" and event.issue_code == code
    assert "private" not in str(event.__dict__)
