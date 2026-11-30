"""Domain boundaries exercised without inference providers or golden runtime data."""
import json
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from antagonist_api.discussion.engine import DiscussionEngine, assemble_records
from antagonist_api.discussion.generation import (
    GenerationClient,
    GenerationError,
    evidence_view,
    generate_role,
    messages_for,
    output_schema,
    parse_json,
    vertex_schema,
)
from antagonist_api.orchestration.verification_context import VerificationContext
from antagonist_contracts import TimeContext
from antagonist_contracts.discussion import (
    DiscussionRequest,
    DiscussionRole,
    DiscussionSourceRecord,
)
from antagonist_ml.inference.argument_prompts import attribute_request
from antagonist_ml.inference.discussion_classification import (
    classification_request,
    classify_source,
)


class Control:
    def __init__(self):
        self.begun, self.finished, self.charges = [], [], []
        self.cancel = False

    def check(self):
        if self.cancel:
            raise RuntimeError("cancelled")

    def charge(self, name, value):
        self.check()
        self.charges.append((name, value))

    def begin_call(self, provider, reservation):
        self.check()
        self.begun.append((provider, reservation))
        return str(len(self.begun))

    def finish_call(self, call_id, usage):
        self.finished.append((call_id, usage))


@pytest.fixture
def submission():
    return DiscussionRequest(main_post={"id": "post", "author": "A", "text": "Jobs should be prioritized."},
        comments=[{"id": "c1", "author": "B", "text": "I prefer stable prices."},
                  {"id": "c2", "author": "C", "text": "🤔"}], reference_date="2026-11-21")


@pytest.fixture
def record(submission):
    checkpoints = {}
    for index, source in enumerate(submission.sources):
        checkpoints[f"verify:{source.id}"] = DiscussionSourceRecord(source=source, status="completed",
            classification={"status": "complete", "stance": "supports" if index == 0 else "unclear",
                "relevance": "relevant", "content_types": ["opinion"] if index < 2 else ["reaction"],
                "target_kind": "normative" if index == 0 else "unclear"}).model_dump(mode="json")
    return assemble_records(submission, checkpoints)


def role_text(record):
    def narrative(sid, text="The participant expresses a preference; no numerical verdict applies."):
        return {"text": text, "citation_ids": [f"source:{sid}"]}
    return {"summary": [narrative("post")], "contributions": [
        {"source_id": s.source.id, "summary": narrative(s.source.id, "This contribution is retained."),
         "assessment": narrative(s.source.id)} for s in record.sources],
        "conclusion": [narrative("post", "These preferences require a value judgment.")]}


class Generator:
    def __init__(self, value):
        self.value = value

    def generate(self, messages, schema, control):
        control.check()
        self.messages, self.schema = messages, schema
        return deepcopy(self.value), {"model": "offline-fixture", "input_tokens": 100, "output_tokens": 50}


def test_date_context_is_dynamic_and_missing_date_is_explicit():
    nodes = [{"id": "C1", "text": "UNRATE rises", "start": 0, "end": 12}]
    for date in ("2020-01-01", "2026-11-21", "2027-01-01"):
        q = attribute_request("UNRATE rises", nodes, date)["questions"]["C1_type"]["instructions"]
        assert f"reference date {date}" in q
        assert "2026-10-18" not in q
    q = attribute_request("UNRATE rises", nodes)["questions"]["C1_type"]["instructions"]
    assert "No reference date was supplied" in q


def test_generation_preserves_every_source_normative_target_and_disables_cleanly(record):
    view = evidence_view(record)
    assert view["target"]["kind"] == "normative"
    assert len(view["sources"]) == 3
    assert view["sources"][2]["source"]["text"] == "🤔"
    output = generate_role(record, "support", GenerationClient(), Control())
    assert output.status == "unavailable" and output.error_code == "generation_disabled"
    assert not output.contributions


def test_role_complete_retains_source_coverage_and_semantic_limit(record):
    output = generate_role(record, "support", Generator(role_text(record)), Control())
    assert output.status == "completed", output
    assert output.semantic_status == "not_evaluated"
    assert [c.source_id for c in output.contributions] == ["post", "c1", "c2"]


@pytest.mark.parametrize("defect,code", [
    ("wrong_source", "generation_validation_failed"),
    ("missing_source", "generation_validation_failed"),
    ("new_number", "uncited_number_rejected"),
    ("new_url", "generated_url_rejected"),
    ("unverified", "unverified_promotion_rejected"),
])
def test_observed_semantic_and_identity_regressions_rejected(record, defect, code):
    text = role_text(record)
    target = text["contributions"][1]["assessment"]
    if defect == "wrong_source":
        target["citation_ids"] = ["source:post"]
    elif defect == "missing_source":
        text["contributions"].pop()
    elif defect == "new_number":
        target["text"] = "Inflation is 9.7 percent."
    elif defect == "new_url":
        target["text"] = "See https://untrusted.invalid"
    else:
        target["text"] = "The participant is correct and this is an established fact."
    before = record.model_dump(mode="json")
    output = generate_role(record, "oppose", Generator(text), Control())
    assert output.status == "rejected" and output.error_code == code
    assert not output.summary and not output.contributions
    assert record.model_dump(mode="json") == before


def test_both_roles_share_evidence_arbiter_also_receives_cases(record):
    support = json.loads(messages_for(record, "support")[1]["content"])
    oppose = json.loads(messages_for(record, "oppose")[1]["content"])
    arbiter = json.loads(messages_for(record, "arbiter")[1]["content"])
    assert support["evidence"] == oppose["evidence"] == arbiter["evidence"]
    assert set(arbiter["case_outputs"]) == {"support", "oppose"}


def test_source_local_writing_packets_cannot_borrow_other_source_authority(record):
    before = record.model_dump(mode="json")
    source = record.sources[1]
    source.classification.uncertainties = ["attributes:stance_1: low_selected_probability"]
    view = evidence_view(record)
    assert view["global_checked_observation_citation_ids"] == []
    for source_view in view["sources"]:
        own_id = source_view["source"]["id"]
        scope = source_view["writing_scope"]
        assert scope["allowed_citation_ids"] == ["source:" + own_id]
        assert scope["checked_observation_citation_ids"] == []
        assert scope["observation_authority"] == "no_checked_observations_for_this_source"
    assert view["sources"][1]["writing_scope"]["stance_interpretation"] == "uncertain"
    assert record.target.model_dump(mode="json") == before["target"]
    assert [s.source.model_dump(mode="json") for s in record.sources] == [s["source"] for s in before["sources"]]


def test_provider_composes_source_local_fields_before_global_comparisons(record):
    schema = output_schema(record)
    wire = vertex_schema(schema)
    assert wire["propertyOrdering"] == ["contributions", "summary", "conclusion"]
    assert schema["properties"]["summary"]["maxItems"] == 3
    assert schema["properties"]["conclusion"]["maxItems"] == 3
    assert schema["properties"]["contributions"]["minItems"] == len(record.sources)
    assert schema["properties"]["contributions"]["maxItems"] == len(record.sources)


@pytest.mark.parametrize("payload", ['{"a":1,"a":2}', '{"a":NaN}', '{"a":Infinity}'])
def test_noncanonical_json_rejected(payload):
    with pytest.raises(ValueError):
        parse_json(payload)


def test_vertex_transport_real_wire_shape_bounded_usage_and_schema(record):
    calls = []
    def handle(submission):
        calls.append(submission)
        body = json.loads(submission.content)
        assert submission.headers["authorization"] == "Bearer offline-token"
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert "$ref" not in json.dumps(body["generationConfig"]["responseSchema"])
        assert "maxItems" not in json.dumps(body["generationConfig"]["responseSchema"])
        assert "tools" not in body
        return httpx.Response(200, json={"modelVersion": "gemini-test-version",
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(role_text(record))}]}}],
            "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 80, "thoughtsTokenCount": 20}})
    control = Control()
    provider = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "offline-token", transport=httpx.MockTransport(handle))
    output = generate_role(record, "support", provider, control)
    assert output.status == "completed", output
    assert output.output_tokens == 100
    assert len(calls) == len(control.begun) == len(control.finished) == 1
    assert control.begun[0][0] == "vertex"


@pytest.mark.parametrize("response", [
    {"candidates": [{"finishReason": "MAX_TOKENS"}]},
    {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"functionCall": {}}]}}]},
])
def test_vertex_does_not_retry_or_accept_truncation_tools(record, response):
    attempts = []
    def handler(submission):
        attempts.append(submission)
        return httpx.Response(200, json=response)
    control = Control()
    provider = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "fixture", transport=httpx.MockTransport(handler))
    output = generate_role(record, "arbiter", provider, control)
    assert output.status == "rejected"
    assert len(attempts) == 1 and not control.finished


def test_oversized_context_never_calls_provider(record):
    control = Control()
    provider = GenerationClient(provider="vertex", model="gemini-test", project="test-project", context_tokens=1)
    output = generate_role(record, "support", provider, control)
    assert output.error_code == "generation_context_limit" and not control.begun


@pytest.mark.parametrize("usage", [
    {"promptTokenCount": 100},
    {"promptTokenCount": 100, "thoughtsTokenCount": 20},
    {"promptTokenCount": 100, "candidatesTokenCount": True},
    {"promptTokenCount": 100, "candidatesTokenCount": 80, "thoughtsTokenCount": "20"},
])
def test_missing_or_invalid_vertex_output_usage_keeps_reservation(record, usage):
    def handler(submission):
        return httpx.Response(200, json={"modelVersion": "gemini-test",
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(role_text(record))}]}}],
            "usageMetadata": usage})
    control = Control()
    provider = GenerationClient(provider="vertex", model="gemini-test", project="test-project",
        token_provider=lambda: "fixture", transport=httpx.MockTransport(handler))
    result = generate_role(record, "support", provider, control)
    assert result.error_code == "generation_usage_invalid"
    assert len(control.begun) == 1 and not control.finished


def test_source_classification_keeps_emoji_and_does_not_verify(submission):
    body = submission.model_dump(mode="json", exclude={"schema_version"})
    for source in [body["main_post"], *body["comments"]]:
        if source["reply_to"] is None:
            del source["reply_to"]
    def choose(question, stage):
        choices = {"stance": "unclear", "relevance": "relevant", "count": "0", "inflammatory": "none",
                   **{f"type_{t}": "yes" if t == "reaction" else "no" for t in ("argument", "factual_assertion", "opinion", "question", "reaction")}}
        return {"answers": {key: {"type": "choice", "choice": choices[key],
            "probabilities": {c: float(c == choices[key]) for c in q["criteria"]}}
            for key, q in question["questions"].items()}}
    item = classify_source(body, 2, choose)
    assert item["text"] == "🤔" and item["claims"] == []
    assert item["stance"] == "unclear" and item["content_types"] == ["reaction"]
    root_questions = classification_request(body, 0)["questions"]
    assert "target_kind" in root_questions


def test_shared_context_pins_time_ids_and_charges_every_fred_attempt():
    now = datetime.now(UTC)
    job = {"id": "job", "input_revision": "revision", "deadline_at": (now + timedelta(minutes=30)).isoformat(),
        "time_context": TimeContext(analyzed_at=now, reference_date="2026-10-18", time_zone="UTC", reference_source="user_supplied").model_dump(mode="json")}
    control = Control()
    a = VerificationContext(job, "post", control)
    b = VerificationContext(job, "post", control)
    assert a.analysis_id == b.analysis_id
    assert a.time_context.reference_date.isoformat() == "2026-10-18"
    a.before_fred()
    a.before_fred()
    assert control.charges == [("fred_requests", 1), ("fred_requests", 1)]
    control.cancel = True
    with pytest.raises(RuntimeError):
        a.before_fred()
    assert len(control.charges) == 2


def test_calculated_decline_magnitude_is_not_new_arithmetic():
    from decimal import Decimal

    from antagonist_api.discussion.generation import (
        cited_change_magnitude,
        numeric_values,
    )
    calculation = SimpleNamespace(result="-2.2")
    # Actual first integrated arbiter phrasing; its cited delta stores the sign.
    assert cited_change_magnitude(calculation) == {Decimal("2.2")}
    for wording in ("fell by 2.2", "a drop of 2.2", "a 2.2 percentage-point decline"):
        assert numeric_values(wording) <= cited_change_magnitude(calculation)
    assert Decimal("3.2") not in cited_change_magnitude(calculation)
    assert cited_change_magnitude(None) == set()
    assert cited_change_magnitude(SimpleNamespace(result="2.2")) == set()
    assert numeric_values("11.0 percent") == numeric_values("11 percent")


def test_bound_unresolved_assertion_numbers_can_be_attributed_but_not_invented():
    from types import SimpleNamespace as Obj

    from antagonist_api.discussion.generation import (
        GenerationError,
        semantic_safeguards,
    )
    source = Obj(source=Obj(id="c1"), mentions=[Obj(binding_status="bound", statement_id="C1", text="Unemployment fell from 13.2% to 11%.")],
                 analysis=Obj(claim_results=[], executions=[Obj(statement_id="C1", reason="Needs dates and geography.")]))
    record = Obj(sources=[source], citations=[Obj(id="claim:c1:C1", kind="claim", source_id="c1", statement_id="C1")])
    narrative = Obj(text="The reported fall from 13.2% to 11% remains unverified.", citation_ids=["claim:c1:C1"])
    role = Obj(summary=[narrative], conclusion=[], contributions=[])
    semantic_safeguards(record, role)
    narrative.text = "The reported fall from 13.2% to 9% remains unverified."
    with pytest.raises(GenerationError, match="uncited_number_rejected"):
        semantic_safeguards(record, role)


def test_explicit_ere_display_rounding_does_not_allow_new_numbers():
    from decimal import Decimal

    from antagonist_api.discussion.generation import cited_roundings
    values = {Decimal("0.48475")}
    assert cited_roundings("approximately 0.48 percent", values) == {Decimal("0.48")}
    assert cited_roundings("approximately 0.485 percent", values) == {Decimal("0.485")}
    assert cited_roundings("approximately 0.49 percent", values) == set()
    assert cited_roundings("0.48 percent", values) == set()
    assert cited_roundings("approximately 0.48 percent", set()) == set()


@pytest.mark.parametrize("prose,accepted", [
    ("CPIAUCSL rose by 0.48 percent.", True),
    ("CPIAUCSL rose by 0.49 percent.", False),
    ("CPIAUCSL rose by 0.480 percent.", False),
    ("CPIAUCSL rose by exactly 0.48 percent.", False),
    ("CPIAUCSL rose by precisely 0.48 percent.", False),
])
def test_two_decimal_calculation_display_only(prose, accepted):
    from decimal import Decimal

    from antagonist_api.discussion.generation import cited_calculation_displays
    expected = {Decimal("0.48")} if accepted else set()
    assert cited_calculation_displays(prose, {Decimal("0.48475")}) == expected
    assert cited_calculation_displays(prose, set()) == set()


def without_frozen_ere_exchange(record):
    """Drop a recorded job's removed frozen-report ERE exchange (the v1 report service).

    The current contract no longer has those fields; the relationship keeps its
    gate and becomes 'no statistical context'. The fixture file stays unchanged.
    """
    record = deepcopy(record)
    for source in record["sources"]:
        for relationship in (source.get("analysis") or {}).get("relationships", []):
            removed = [relationship.pop(key, None) for key in ("ere_request", "ere_response")]
            if any(value is not None for value in removed):
                relationship.update(ere_status="unavailable", ere_code=None, ere_message=None)
    return record


def test_actual_v5_support_numeric_rejection_regression_and_typed_relation():
    from antagonist_contracts.discussion import DiscussionResult
    path = Path(__file__).resolve().parents[1] / "fixtures/discussion/generation-rounding-v5.json"
    fixture = json.loads(path.read_text(encoding="utf-8"))
    assert fixture["original_error_code"] == "uncited_number_rejected"
    record = DiscussionResult.model_validate(without_frozen_ere_exchange(fixture["record"]))
    before = record.model_dump(mode="json")
    output = generate_role(record, "support", Generator(fixture["raw"]), Control())
    assert output.status == "completed", output
    # Component numeric regression only: historical raw prose still contains the
    # separately documented 'led to' attribution issue. No whole-job acceptance.
    assert record.model_dump(mode="json") == before
    relation = evidence_view(record)["sources"][0]["relationships"][0]
    assert relation["relation"] == "asserted_inference"
    assert relation["inference_kind"] == "unspecified"
    assert relation["premise_ids"] == ["C1"] and relation["conclusion_id"] == "C2"
    assert relation["assessment_status"] == "not_assessed"
    for text in ("0.49 percent", "exactly 0.48 percent", "precisely 0.48 percent"):
        bad = deepcopy(fixture["raw"])
        bad["contributions"][0]["assessment"]["text"] = bad["contributions"][0]["assessment"]["text"].replace("0.48 percent", text)
        assert generate_role(record, "support", Generator(bad), Control()).error_code == "uncited_number_rejected"
    # Even the same decimal in an observation is insufficient: the new allowance
    # requires the actual cited calculation.result, not arbitrary cited numbers.
    altered = record.model_copy(deep=True)
    altered.sources[0].analysis.claim_results[0].calculation.result = "1.23456"
    altered.sources[0].analysis.claim_results[0].observations[0].value = "0.48475"
    assert generate_role(altered, "support", Generator(fixture["raw"]), Control()).error_code == "uncited_number_rejected"


def test_known_normative_factual_status_regression_is_withheld(record):
    from antagonist_api.discussion.generation import (
        GenerationError,
        semantic_safeguards,
    )
    text = role_text(record)
    text["contributions"][0]["assessment"]["text"] = "This remains an unverified value preference."
    role = DiscussionRole(role="oppose", status="completed", **text, model="fixture", prompt_version="fixture",
                          evidence_revision=record.evidence_revision)
    with pytest.raises(GenerationError, match="normative_factual_status_rejected"):
        semantic_safeguards(record, role)


@pytest.mark.parametrize("prose", [
    "Participant D provides an unverified conversational reaction.",
    "The affirmation and anecdotal report of local job search difficulties remain ungrounded or unverified.",
])
def test_observed_nonfactual_verification_conflations_are_withheld(record, prose):
    text = role_text(record)
    text["conclusion"][0]["text"] = prose
    result = generate_role(record, "support", Generator(text), Control())
    assert result.status == "rejected" and result.error_code == "nonfactual_status_rejected"


@pytest.mark.parametrize("prose", [
    "The reported numerical assertion remains unverified; the anecdote describes a personal experience.",
    "The reaction endorses the post without adding a factual claim.",
    "This is not an unverified conversational reaction; it is an endorsement with no new factual claim.",
    "The anecdotal report concerns only the speaker's social circle.",
])
def test_nonfactual_guard_does_not_reject_proper_scope_or_unresolved_numeric_assertions(record, prose):
    text = role_text(record)
    text["conclusion"][0]["text"] = prose
    assert generate_role(record, "support", Generator(text), Control()).status == "completed"


@pytest.mark.parametrize("gate,category", [
    ("unresolved", "review_required"), ("unsupported", "unsupported_engine_structure"),
    ("passed", "required_facts_passed"), ("failed", "required_fact_failed"), (None, "withheld"),
])
def test_gate_interpretations_keep_review_and_engine_capability_separate(gate, category):
    from antagonist_api.discussion.generation import gate_interpretation
    assert gate_interpretation(gate)["category"] == category


@pytest.mark.parametrize("prose", [
    "The link was not assessed due to structural engine limits.",
    "The gate was unresolved due to an engine capability limit.",
])
def test_unresolved_gate_does_not_become_unsupported_capability(prose):
    from types import SimpleNamespace as Obj

    from antagonist_api.discussion.generation import semantic_safeguards
    relation = Obj(link_id="L1", gate="unresolved", model_dump=lambda **_: {"gate": "unresolved"})
    source = Obj(source=Obj(id="post"), analysis=Obj(relationships=[relation]))
    record = Obj(sources=[source], citations=[Obj(id="relationship:post:L1", kind="relationship", source_id="post", relationship_id="L1")])
    narrative = Obj(text=prose, citation_ids=["relationship:post:L1"])
    role = Obj(summary=[], conclusion=[narrative], contributions=[])
    with pytest.raises(GenerationError, match="relationship_gate_reason_rejected"):
        semantic_safeguards(record, role)
    narrative.text = "The gate remains unresolved because extraction requires review; reasoning validity is not assessed."
    semantic_safeguards(record, role)
    relation.gate = "unsupported"
    narrative.text = prose
    semantic_safeguards(record, role)


@pytest.mark.parametrize("prose", [
    "The supplied figures are consistent with official series data.",
    "These figures mirror the observed change, although this source remains unresolved.",
])
def test_observed_authority_comparison_requires_the_actual_checked_citation(prose):
    from types import SimpleNamespace as Obj

    from antagonist_api.discussion.generation import (
        GenerationError,
        semantic_safeguards,
    )
    source = Obj(source=Obj(id="c1"), mentions=[Obj(binding_status="bound", statement_id="C1", text="Unemployment fell.")],
                 analysis=Obj(claim_results=[], executions=[Obj(statement_id="C1", reason="Needs clarification.")]))
    record = Obj(sources=[source], citations=[Obj(id="claim:c1:C1", kind="claim", source_id="c1", statement_id="C1")])
    narrative = Obj(text=prose, citation_ids=["claim:c1:C1"])
    role = Obj(summary=[], conclusion=[narrative], contributions=[])
    with pytest.raises(GenerationError, match="uncited_observation_authority_rejected"):
        semantic_safeguards(record, role)
    source.analysis.claim_results = [Obj(claim=Obj(claim_id="C1", verification_check=None), verdict="REFUTED",
        observations=[1], calculation=None, model_dump=lambda **_: {})]
    semantic_safeguards(record, role)


def test_assemble_retains_missing_and_nonfactual_sources(submission):
    output = assemble_records(submission, {})
    assert [s.source for s in output.sources] == submission.sources
    assert all(s.error_code == "verification_unavailable" for s in output.sources)
    assert len(output.citations) == 3


def test_failed_checkpoints_preserve_sources_and_error_codes(submission):
    output = assemble_records(submission, {"classify:post": {"error_code": "STAGE_FAILED"},
                                          "verify:post": {"error_code": "BUDGET_EXCEEDED"}})
    assert len(output.sources) == 3
    assert output.sources[0].error_code == "BUDGET_EXCEEDED"
    assert output.sources[0].classification.status == "unavailable"


def test_verified_source_handoff_uses_exact_bound_spans(monkeypatch):
    from antagonist_ml.inference.time_resolution import time_context
    from tests.argument_helpers import NOW, RECORDINGS, replay_pipeline
    actual, _ = replay_pipeline("ARG-006", monkeypatch)
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    submission = DiscussionRequest(main_post={"id": "post", "author": "A", "text": text}, reference_date="2026-10-18")
    graph = RECORDINGS["graphs"]["ARG-006"]["prediction"]
    mentions = [{"id": f"post:{s['id']}", "source_id": "post", **{k: s[k] for k in ("text", "start", "end")},
        "attribution": "self", "attributed_source_id": "post", "endorsement": "asserted", "stance": "supports"}
        for s in graph["statements"]]
    job = {"id": "job", "input_revision": "revision", "deadline_at": (datetime.now(UTC)+timedelta(minutes=20)).isoformat(),
           "request": submission.model_dump(mode="json"), "time_context": time_context("2026-10-18", "UTC", NOW).model_dump(mode="json"),
           "checkpoints": {"classify:post": {"classification": {"status": "complete"}, "mentions": mentions}}}
    result = DiscussionEngine(pipeline=actual).run_stage(job, "verify:post", Control())
    assert [m["binding_status"] for m in result["mentions"]] == ["bound", "bound"]
    assert [r["verdict"] for r in result["analysis"]["claim_results"]] == ["REFUTED", "SUPPORTED"]
    assert result["analysis"]["relationships"][0]["gate"] == "failed"
    # A second, unverified source must not inherit either checked observation.
    extended = submission.model_copy(update={"comments": [DiscussionRequest(
        main_post={"id": "unresolved", "author": "B", "text": "Those figures look right."}
    ).main_post]})
    record = assemble_records(extended, {"verify:post": result})
    view = evidence_view(record)
    assert view["global_checked_observation_citation_ids"] == ["claim:post:C1", "claim:post:C2"]
    assert view["sources"][0]["writing_scope"]["checked_observation_citation_ids"] == ["claim:post:C1", "claim:post:C2"]
    assert view["sources"][1]["writing_scope"]["checked_observation_citation_ids"] == []
    assert view["sources"][1]["writing_scope"]["allowed_citation_ids"] == ["source:unresolved"]
    assert view["sources"][0]["relationships"][0]["assessment_status"] == "not_assessed"
