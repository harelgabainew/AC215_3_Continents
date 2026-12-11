# Discussion claims use the shared compiler without mixing authors.
"""Controlled shared-engine tests; no live provider or Discussion route activation."""

from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from antagonist_api.discussion.preparation import DiscussionPreparationAdapter
from antagonist_contracts.discussion_preparation import DiscussionSourcePreparation
from tests.unit.test_preparation import (
    TEXT,
    Control,
    Generator,
    engine,
    proposal,
    request,
)


def job():
    return {
        "job_id": "a" * 32, "input_revision": "b" * 64,
        "request": {
            "main_post": {"id": "post", "author": "A", "text": "Inflation fell in 1999."},
            "comments": [{"id": "comment", "author": "B", "text": TEXT, "reply_to": "post"}],
        },
        "time_context": {
            "analyzed_at": "2026-11-30T10:00:00Z", "reference_date": "2026-11-30",
            "time_zone": "UTC", "reference_source": "submission",
        },
    }


def adapter(seen=None, *, source_id="comment", text=TEXT):
    def factory(control):
        if seen is not None:
            seen.append(control)
        raw = proposal(text)
        for p in raw["predicates"]:
            for field in p["field_sources"]:
                p["field_sources"][field] = [source_id]
        return engine(Generator([raw]), control=control)
    return DiscussionPreparationAdapter(engine_factory=factory)


def test_claim_and_comment_share_compiler_without_other_author_context():
    single = engine(Generator([proposal()])).prepare(request())
    parent = job()
    controls = []
    control = Control()
    record = adapter(controls).prepare(parent, "comment", control, revision=3)
    result = record.preparation
    assert controls == [control]
    assert record.source.author == "B" and record.source.reply_to == "post"
    assert result.request.context == []
    assert result.request.source.text == TEXT
    assert result.request.reference_date == single.request.reference_date
    assert result.status == single.status == "ready"
    assert [p.claim for p in result.predicates] == [p.claim for p in single.predicates]
    assert [p.evidence for p in result.predicates] == [p.evidence for p in single.predicates]
    assert result.predicates[0].evidence == result.predicates[1].evidence
    assert result.id == f"discussion:{'a' * 32}:{'b' * 64}:comment" and result.revision == 3
    assert all(p.source_id == "comment" for p in result.predicates)
    assert control.calls  # Jev reservations use the supplied parent control.


@pytest.mark.parametrize("mutation", [
    lambda j: j.update(job_id="bad:id"),
    lambda j: j.update(input_revision=True),
    lambda j: j.update(input_revision=-1),
])
def test_invalid_parent_scope_rejected_before_provider(mutation):
    parent, seen = job(), []
    mutation(parent)
    with pytest.raises(ValidationError):
        adapter(seen).prepare(parent, "comment", Control())
    assert seen == []


def test_unknown_source_or_cross_author_context_rejected_before_provider():
    seen = []
    service = adapter(seen)
    with pytest.raises(ValueError):
        service.prepare(job(), "missing", Control())
    with pytest.raises(ValidationError, match="belong"):
        service.prepare(job(), "comment", Control(), context=[{
            "id": "answer1", "source_id": "post", "text": "1999",
            "origin": "user_answer",
        }])
    assert seen == []


def test_explicit_owned_context_and_frozen_date_are_preserved():
    parent = job()
    parent["request"]["reference_date"] = "2001-01-01"
    context = [{"id": "answer1", "source_id": "comment", "text": "February 2024",
                "origin": "user_answer"}]
    result = adapter().prepare(parent, "comment", Control(), context=context)
    assert str(result.preparation.request.reference_date) == "2026-11-30"
    assert result.preparation.request.context[0].model_dump() == context[0]


@pytest.mark.parametrize("field,value", [("job_id", "c" * 32), ("input_revision", "c" * 64)])
def test_contract_rejects_foreign_or_stale_result(field, value):
    record = adapter().prepare(job(), "comment", Control()).model_dump()
    record[field] = value
    with pytest.raises(ValidationError, match="scoped"):
        DiscussionSourcePreparation.model_validate(record)


def test_contract_rejects_changed_source_and_nested_cross_source_provenance():
    base = adapter().prepare(job(), "comment", Control()).model_dump()
    for mutate in (
        lambda r: r["source"].update(text="Changed text"),
        lambda r: r["preparation"]["predicates"][0].update(source_id="post"),
    ):
        record = deepcopy(base)
        mutate(record)
        with pytest.raises(ValidationError):
            DiscussionSourcePreparation.model_validate(record)


def test_engine_cannot_return_stale_request():
    stale = adapter().prepare(job(), "comment", Control()).preparation
    service = DiscussionPreparationAdapter(
        engine_factory=lambda c: SimpleNamespace(prepare=lambda r: stale),
    )
    changed = job()
    changed["time_context"]["reference_date"] = "2025-01-01"
    with pytest.raises(ValueError, match="stale"):
        service.prepare(changed, "comment", Control())


@pytest.mark.parametrize("cancel_after_engine", [False, True])
def test_cancellation_prevents_provider_or_publication(cancel_after_engine):
    control = Control()
    control.cancelled = not cancel_after_engine

    def check():
        if control.cancelled:
            raise RuntimeError("cancelled")

    control.check = check
    calls = []
    result = adapter().prepare(job(), "comment", Control()).preparation

    def factory(c):
        calls.append(c)

        def prepare(r):
            control.cancelled = True
            return result
        return SimpleNamespace(prepare=prepare)

    with pytest.raises(RuntimeError, match="cancelled"):
        DiscussionPreparationAdapter(engine_factory=factory).prepare(job(), "comment", control)
    assert len(calls) == int(cancel_after_engine)


def test_multiple_sources_share_control_but_keep_scoped_identity():
    parent, control, seen = job(), Control(), []
    service = adapter(seen)
    first = service.prepare(parent, "comment", control)
    parent["job_id"] = "c" * 32
    second = service.prepare(parent, "comment", control)
    assert seen == [control, control]
    assert first.preparation.id != second.preparation.id
    assert first.preparation.predicates[0].id == second.preparation.predicates[0].id


def test_two_comments_with_identical_wording_have_distinct_scoped_predicates():
    parent, control, seen = job(), Control(), []
    parent["request"]["comments"].append({
        "id": "reply", "author": "C", "text": TEXT, "reply_to": "comment",
    })
    first = adapter(seen).prepare(parent, "comment", control)
    second = adapter(seen, source_id="reply").prepare(parent, "reply", control)
    assert seen == [control, control]
    assert first.preparation.id != second.preparation.id
    assert first.preparation.predicates[0].id == second.preparation.predicates[0].id
    assert second.preparation.predicates[0].source_id == "reply"
    assert second.source.author == "C" and second.source.reply_to == "comment"


def test_unicode_source_quotes_preserve_exact_offsets():
    parent = job()
    text = "📊 — " + TEXT
    parent["request"]["comments"][0]["text"] = text
    result = adapter(text=text).prepare(parent, "comment", Control()).preparation
    assert result.status == "ready"
    for predicate in result.predicates:
        span = predicate.evidence
        assert text[span.start:span.end] == span.text == text


def test_exported_source_preparation_schema_matches_model():
    import json
    from pathlib import Path

    exported = Path("packages/contracts/schemas/discussion_source_preparation.json")
    assert json.loads(exported.read_text(encoding="utf-8")) == DiscussionSourcePreparation.model_json_schema()


def test_real_job_snapshot_and_durable_parent_control(tmp_path):
    from antagonist_api.jobs.repository import JobRepository
    from antagonist_api.jobs.runtime import StageControl
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.jobs.storage import SQLiteDocuments

    settings = DiscussionSettings(enabled=True, sqlite_path=str(tmp_path / "jobs.sqlite3"))
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    created = repo.create("owner", job()["request"], "adapter-test-001").model_dump()
    claimed = repo.claim(created["job_id"])
    control = StageControl(repo, claimed)
    before = repo.get(created["job_id"])["usage"].copy()
    result = adapter().prepare(claimed, "comment", control)
    after = repo.get(created["job_id"])
    assert result.input_revision == claimed["input_revision"]
    assert result.job_id == created["job_id"]
    assert after["calls"] and after["usage"] != before
    assert all(call["provider"] == "jev" for call in after["calls"].values())
    assert after["revision"] >= claimed["revision"]
    assert after["checkpoints"] == {}  # Adapter does not publish a factual result.
