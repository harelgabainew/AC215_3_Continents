# Contract: Discussion schema and citation ownership.
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from antagonist_contracts import (
    DiscussionCapabilities,
    DiscussionCitation,
    DiscussionJob,
    DiscussionMention,
    DiscussionRequest,
    DiscussionResult,
    DiscussionRole,
    DiscussionSource,
    DiscussionSourceRecord,
    DiscussionTarget,
)


def request():
    return DiscussionRequest(main_post={"id": "post", "author": "Alice", "text": "Invest in education."}, comments=[{"id": "c1", "author": "Bob", "text": "I agree.", "reply_to": "post"}])


@pytest.mark.parametrize("name,model", [("discussion_request", DiscussionRequest), ("discussion_job", DiscussionJob), ("discussion_capabilities", DiscussionCapabilities)])
def test_exported_discussion_schema(name, model):
    root = Path(__file__).resolve().parents[2]
    assert json.loads((root / f"packages/contracts/schemas/{name}.json").read_text()) == model.model_json_schema()


@pytest.mark.parametrize("mutation", [
    lambda d: d["main_post"].update(reply_to="c1"),
    lambda d: d["comments"][0].update(id="post"),
    lambda d: d["comments"][0].update(reply_to="c2"),
    lambda d: d["main_post"].update(text=" padded "),
    lambda d: d["main_post"].update(id="external"),
    lambda d: d.update(reference_date="2026-02-30"),
    lambda d: d.update(time_zone="Bad/Zone"),
    lambda d: d.update(owner="victim"),
])
def test_invalid_source_graph_and_untrusted_fields_rejected(mutation):
    body = request().model_dump()
    mutation(body)
    with pytest.raises(ValidationError):
        DiscussionRequest.model_validate(body)


def test_unicode_source_offsets_and_factual_binding_are_distinct():
    source = DiscussionSource(id="post", author="A", text="😀 A claim.")
    mention = DiscussionMention(id="post:C1", source_id="post", text="A claim", start=2, end=9, attribution="self", attributed_source_id="post", endorsement="asserted")
    DiscussionSourceRecord(source=source, mentions=[mention])
    with pytest.raises(ValidationError):
        DiscussionSourceRecord(source=source, mentions=[mention.model_copy(update={"start": 3})])
    with pytest.raises(ValidationError):
        DiscussionSourceRecord(source=source, mentions=[mention.model_copy(update={"binding_status": "bound", "statement_id": "C1"})])


def result():
    req = request()
    return DiscussionResult(
        target=DiscussionTarget(source_id="post", author="Alice", text=req.main_post.text),
        sources=[DiscussionSourceRecord(source=s) for s in req.sources],
        citations=[DiscussionCitation(id="source:" + s.id, kind="source", source_id=s.id, label=s.author) for s in req.sources],
        evidence_revision="frozen-revision",
    )


def role():

    def narrative(sid):
        return {"text": "The source expresses this position.", "citation_ids": ["source:" + sid]}

    return DiscussionRole(role="support", status="completed", summary=[narrative("post")], contributions=[{"source_id": sid, "summary": narrative(sid), "assessment": narrative(sid)} for sid in ("post", "c1")], conclusion=[narrative("post")], model="test-only", prompt_version="test", evidence_revision="frozen-revision")


def test_role_citations_cannot_transfer_another_source_or_revision():
    payload = result().model_dump()
    payload["roles"]["support"] = role().model_dump()
    DiscussionResult.model_validate(payload)
    payload["roles"]["support"]["contributions"][1]["assessment"]["citation_ids"] = ["source:post"]
    with pytest.raises(ValidationError):
        DiscussionResult.model_validate(payload)
    payload["roles"]["support"] = role().model_dump()
    payload["roles"]["support"]["evidence_revision"] = "another-version"
    with pytest.raises(ValidationError):
        DiscussionResult.model_validate(payload)


def test_source_citation_cannot_invent_analysis_evidence():
    payload = result().model_dump()
    payload["citations"][0].update(kind="claim", statement_id="C1", analysis_id="invented")
    with pytest.raises(ValidationError):
        DiscussionResult.model_validate(payload)


def test_rejected_generation_cannot_publish_raw_narrative():
    payload = role().model_dump()
    payload["status"] = "rejected"
    with pytest.raises(ValidationError):
        DiscussionRole.model_validate(payload)


def job_payload():
    body = request().model_dump(mode="json")
    body.update(reference_date="2026-10-18", time_zone="Asia/Jerusalem")
    stages = [f"{kind}:{source['id']}" for source in [body["main_post"], *body["comments"]] for kind in ("classify", "verify")]
    stages += ["assemble", "support", "oppose", "arbiter"]
    record = result().model_dump(mode="json")
    for source in record["sources"]:
        source["status"] = "completed"
    for name in ("support", "oppose", "arbiter"):
        record["roles"][name] = {**role().model_dump(mode="json"), "role": name}
    return {"job_id": "a" * 32, "input_revision": "b" * 64, "revision": 1, "status": "completed",
            "created_at": "2026-11-21T23:00:00Z", "updated_at": "2026-11-21T23:01:00Z",
            "expires_at": "2026-11-28T23:00:00Z", "deadline_at": "2026-11-22T01:00:00Z",
            "time_context": {"analyzed_at": "2026-11-21T23:00:00Z", "reference_date": "2026-10-18",
                             "time_zone": "Asia/Jerusalem", "reference_source": "user_supplied"},
            "request": body, "stages": [{"id": stage, "status": "completed", "attempts": 1} for stage in stages],
            "result": record, "status_url": "/api/v1/discussions/" + "a" * 32}


@pytest.mark.parametrize("mutation", [
    lambda d: d["stages"][0].update(id="classify:unknown"),
    lambda d: d["stages"].pop(),
    lambda d: d["stages"].reverse(),
    lambda d: d["stages"][0].update(status="pending"),
    lambda d: d["stages"][0].update(status="failed"),
    lambda d: d["stages"][0].update(status="uncertain"),
    lambda d: d["result"]["sources"][0].update(status="partial"),
    lambda d: d["result"]["sources"][0].update(status="error"),
    lambda d: d["time_context"].update(time_zone="UTC"),
    lambda d: d["time_context"].update(reference_date="2026-10-19"),
    lambda d: d["time_context"].update(reference_source="submission"),
    lambda d: d["time_context"].update(analyzed_at="2026-11-22T00:00:00Z"),
])
def test_job_rejects_impossible_completed_states_and_changed_context(mutation):
    payload = job_payload()
    DiscussionJob.model_validate(payload)
    mutation(payload)
    with pytest.raises(ValidationError):
        DiscussionJob.model_validate(payload)


def test_default_reference_date_uses_submission_timezone_and_progress_is_valid():
    payload = job_payload()
    payload["request"]["reference_date"] = None
    payload["time_context"].update(reference_source="submission", reference_date="2026-11-22")
    DiscussionJob.model_validate(payload)
    payload["status"] = "running"
    payload["stages"][0]["status"] = "running"
    payload["result"] = None
    DiscussionJob.model_validate(payload)
    payload["time_context"]["reference_date"] = "2026-11-21"
    with pytest.raises(ValidationError):
        DiscussionJob.model_validate(payload)
