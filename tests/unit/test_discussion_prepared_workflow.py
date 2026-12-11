# Discussion v2: wait, partial, restart, reuse.
"""Offline durable v2 workflow; controlled inference and real repository/worker."""

import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest

from antagonist_api.discussion.engine import DiscussionEngine
from antagonist_api.discussion.preparation import DiscussionPreparationAdapter
from antagonist_api.jobs.repository import JobError, JobRepository
from antagonist_api.jobs.runtime import StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_contracts import Observation
from antagonist_contracts.preparation import PreparationRequest, PreparationResult
from tests.unit.test_preparation import TEXT


class FixturePreparation:
    def prepare(self, request):
        request = PreparationRequest.model_validate(request)
        state = "partial_ready" if request.source.id == "unclear" and not request.context else "ready"
        value = json.loads(Path(f"packages/contracts/examples/preparation_result.{state}.json").read_text())
        def source_ids(v):
            if isinstance(v, dict):
                return {k: source_ids(x) for k, x in v.items()}
            if isinstance(v, list):
                return [source_ids(x) for x in v]
            return request.source.id if v == "claim" else v
        value = source_ids(value)
        value["request"] = request.model_dump(mode="json")
        return PreparationResult.model_validate(value)


class ControlledEngine(DiscussionEngine):
    def run_stage(self, job, stage, control):
        if stage.startswith("classify:"):
            sid = stage.split(":")[1]
            source = next(s for s in job["request"]["comments"] if s["id"] == sid)
            text = source["text"]
            return {"classification": {"status": "complete", "stance": "unclear", "content_types": ["factual_assertion"]},
                "mentions": [{"id": sid + "-m1", "source_id": sid, "text": text, "start": 0, "end": len(text),
                    "attribution": "self", "attributed_source_id": sid, "endorsement": "asserted", "binding_status": "not_attempted"}]}
        return super().run_stage(job, stage, control)


def setup(tmp_path):
    settings = DiscussionSettings(enabled=True, preparation_enabled=True, sqlite_path=str(tmp_path / "jobs.db"))
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    request = {"schema_version": "discussion-2.0", "facts_only": True,
        "comments": [{"id": "ready", "author": "A", "text": TEXT}, {"id": "unclear", "author": "B", "text": TEXT}],
        "reference_date": "2026-11-30"}
    job = repo.create("owner", request, "prepared-test-001")
    reads = []
    def observations(control, policy):
        def fetch(claim):
            from antagonist_ml.catalog import CATALOG
            meta = CATALOG["series"]["UNRATE"]
            reads.append(claim.claim_id)
            control.charge("fred_requests", 1)
            return [Observation(observation_id=month, series_id="UNRATE", date=month, value=value,
                units=meta["units"], frequency=meta["frequency"], seasonal_adjustment=meta["seasonal_adjustment"],
                geography=meta["geography"], source="controlled", provider="fixture", acquired_at="2026-11-30T10:00:00Z",
                realtime_start="2026-11-30", realtime_end="2026-11-30")
                for month, value in [("2024-01-01", "3.7"), ("2024-02-01", "3.9")] if month in {claim.period_a, claim.period_b}]
        return SimpleNamespace(observations=fetch)
    engine = ControlledEngine(preparation_adapter=DiscussionPreparationAdapter(engine_factory=lambda c: FixturePreparation()),
        observations_factory=observations)
    return repo, StageRunner(repo, engine), job.job_id, reads, engine


def advance(repo, runner, jid):
    for _ in range(30):
        job = repo.get(jid)
        if job["status"] in {"waiting", "completed", "partial", "failed", "cancelled"}:
            return job
        assert runner.run(jid)
    raise AssertionError("Workflow did not settle")


def execute(repo, jid, revision=0):
    return repo.preparation_action(jid, "owner", {"kind": "execute", "expected_revision": revision, "allow_partial": True}, f"execute-{revision:08}")


def answer(job):
    p = job["checkpoints"]["prepare:unclear"]["preparation"]
    q = p["questions"][0]
    return {"kind": "answer", "expected_revision": job["evidence_revision"], "source_id": "unclear",
        "answer": {"preparation_id": p["id"], "expected_revision": p["revision"], "question_id": q["id"],
                   "text": "January to February 2024", "unknown": False}}


def test_wait_partial_answer_restart_duplicate_and_selective_reuse(tmp_path):
    repo, runner, jid, reads, engine = setup(tmp_path)
    waiting = advance(repo, runner, jid)
    assert waiting["status"] == "waiting" and waiting["lease"] is None
    assert not runner.run(jid) and not reads
    execute(repo, jid)
    partial = advance(repo, runner, jid)
    assert partial["status"] == "partial" and len(reads) == 3
    assert len(partial["result"]["sources"][0]["mentions"]) == 2
    untouched = deepcopy(partial["checkpoints"]["verify:ready"])
    action = answer(partial)
    repo.preparation_action(jid, "owner", action, "answer-00001")
    repo.preparation_action(jid, "owner", action, "answer-00001")
    assert repo.get(jid)["evidence_revision"] == 1
    reopened = JobRepository(SQLiteDocuments(repo.settings.sqlite_path), repo.settings)
    resumed = StageRunner(reopened, engine)
    waiting = advance(reopened, resumed, jid)
    assert waiting["checkpoints"]["verify:ready"] == untouched
    execute(reopened, jid, 1)
    final = advance(reopened, resumed, jid)
    assert final["status"] == "completed" and len(reads) == 4
    assert all(r["verdict"] == "SUPPORTED" for source in final["result"]["sources"] for r in source["analysis"]["claim_results"])
    assert final["result"]["sources"][1]["reused_statement_ids"] == ["C2"]
    assert final["usage"]["fred_requests"] == 4
    assert not any(s["id"] in {"support", "oppose", "arbiter"} for s in final["stages"])


def test_owner_stale_unknown_and_cancel_boundaries(tmp_path):
    repo, runner, jid, reads, _ = setup(tmp_path)
    waiting = advance(repo, runner, jid)
    action = answer(waiting)
    with pytest.raises(JobError, match="NOT_FOUND"):
        repo.preparation_action(jid, "other", action, "answer-00001")
    wrong = {**action, "expected_revision": 99}
    with pytest.raises(JobError, match="STALE_REVISION"):
        repo.preparation_action(jid, "owner", wrong, "answer-00001")
    action["answer"]["unknown"] = True
    repo.preparation_action(jid, "owner", action, "answer-00001")
    assert repo.get(jid)["status"] == "waiting"
    assert not repo.get(jid)["checkpoints"]["prepare:unclear"]["preparation"]["questions"]
    repo.cancel(jid, "owner")
    assert not runner.run(jid) and not reads


def test_focus_change_retains_receipts_but_discards_classification_and_cases(tmp_path):
    repo, runner, jid, reads, _ = setup(tmp_path)
    advance(repo, runner, jid)
    execute(repo, jid)
    final = advance(repo, runner, jid)
    receipts = deepcopy(final["receipts"])
    repo.preparation_action(jid, "owner", {"kind": "focus", "expected_revision": 0,
        "focus": {"text": "Does unemployment reflect household wellbeing?", "source_id": None, "kind": "mixed"}}, "focus-000001")
    changed = repo.get(jid)
    assert changed["receipts"] == receipts and changed["result"]["target"]["author"] is None
    assert not any(k.startswith("classify:") for k in changed["checkpoints"])
    assert all(r["status"] == "pending" for r in changed["result"]["roles"].values())


def test_preparation_budget_cannot_spend_report_reserve(tmp_path):
    repo, runner, jid, _, _ = setup(tmp_path)
    assert runner.run(jid)  # classify first source
    claimed = repo.claim(jid)
    attempt = claimed["lease"]["attempt_id"]
    repo.account(jid, attempt, {"generation_calls": 8}, provider="generation")
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        repo.account(jid, attempt, {"generation_calls": 1}, provider="generation")
    assert repo.get(jid)["usage"]["generation_calls"] == 8


def test_topic_is_inferred_from_all_comments_then_reviewed_without_fake_author(tmp_path):
    repo, _, _, _, engine = setup(tmp_path)
    def generate(messages, schema, control):
        sources = json.loads(messages[1]["content"])
        assert [s["author"] for s in sources] == ["A", "B"]
        control.begin_call("generation", {"generation_calls": 1})
        return {"text": "How did unemployment change?"}, {}
    engine.generator = SimpleNamespace(generate=generate)
    value = repo.create("other-owner", {"schema_version":"discussion-2.0", "suggest_focus":True,
        "comments":[{"id":"ready","author":"A","text":TEXT},{"id":"unclear","author":"B","text":TEXT}]}, "inferred-topic-001")
    jid = value.job_id
    waiting = advance(repo, StageRunner(repo,engine), jid)
    assert waiting["status"] == "waiting" and waiting["suggested_focus"]["source_id"] is None
    assert waiting["usage"]["generation_calls"] == 1
    assert "classify:ready" not in waiting["checkpoints"]
    repo.preparation_action(jid, "other-owner", {"kind":"focus","expected_revision":0,
        "focus":waiting["suggested_focus"]}, "confirm-topic-001")
    next_job = advance(repo,StageRunner(repo,engine),jid)
    assert next_job["status"] == "waiting" and not next_job["request"]["suggest_focus"]
    assert next_job["request"]["main_post"] is None and len(next_job["request"]["comments"]) == 2


def test_actual_classifier_accepts_independent_topic_and_unlinked_comments():
    from antagonist_ml.inference.discussion_classification import classify_source
    body = {"main_post":None,"comments":[{"id":"one","author":"A","text":"I prefer stable prices.","reply_to":None},
        {"id":"two","author":"B","text":"I disagree.","reply_to":None}], "reference_date":"2026-11-30", "time_zone":"UTC",
        "comparison_focus":{"text":"Price stability", "source_id":None, "kind":"normative"}, "facts_only":False}
    def choose(payload, stage):
        assert payload["state"]["main_target"]["source_id"] is None
        assert "MAIN POST" not in payload["state"]["task"]
        assert "For the main post itself" not in payload["questions"]["stance"]["instructions"]
        choices = {"stance":"unclear","relevance":"relevant","count":"0","inflammatory":"none", "target_kind":"normative",
            **{f"type_{t}":"yes" if t == "opinion" else "no" for t in ("argument","factual_assertion","opinion","question","reaction")}}
        return {"answers":{key:{"type":"choice","choice":choices[key],"probabilities":{c:float(c==choices[key]) for c in q["criteria"]}}
            for key,q in payload["questions"].items()}}
    value = classify_source(body, 1, choose)
    assert value["id"] == "two" and value["reply_to"] is None


@pytest.mark.parametrize("failure", ["provider", "unsupported", "quoted", "false"])
def test_mixed_source_failure_never_promotes_or_erases_independent_fact(tmp_path, failure):
    from antagonist_api.errors import DependencyUnavailable
    from tests.unit.test_preparation import prepare, proposal
    repo, runner, jid, reads, engine = setup(tmp_path)
    original_stage = engine.run_stage
    class MixedPreparation:
        def prepare(self, request):
            request = PreparationRequest.model_validate(request)
            if request.source.id == "unclear":
                if failure == "provider":
                    raise DependencyUnavailable("controlled failure")
                raw = proposal()
                for p in raw["predicates"]:
                    p["field_sources"] = {k:[request.source.id] for k in p["field_sources"]}
                    if failure == "unsupported":
                        p["interpretation"]["operation"] = "annualized"
                return prepare(raw, request)
            return FixturePreparation().prepare(request)
    engine.preparation_adapter = DiscussionPreparationAdapter(engine_factory=lambda c: MixedPreparation())
    def stage(job, name, control):
        result = original_stage(job, name, control)
        if failure == "quoted" and name == "classify:unclear":
            result["mentions"][0].update(attribution="quoted_other", attributed_source_id="ready", endorsement="reported", binding_status="withheld")
        return result
    engine.run_stage = stage
    if failure == "false":
        # Same literal assertions, deliberately contradictory observations.
        original_observations = engine.observations_factory
        def observations(control, policy):
            client = original_observations(control, policy)
            fetch = client.observations
            client.observations = lambda claim: [o.model_copy(update={"value":"10" if o.date == "2024-01-01" else "20"}) for o in fetch(claim)]
            return client
        engine.observations_factory = observations
    advance(repo, runner, jid)
    execute(repo, jid)
    final = advance(repo, runner, jid)
    first, second = final["result"]["sources"]
    assert len(first["analysis"]["claim_results"]) == 2
    if failure == "false":
        assert all(r["verdict"] == "REFUTED" for r in second["analysis"]["claim_results"]), [(r["verdict"], r["explanation"], r["reasons"]) for r in second["analysis"]["claim_results"]]
    else:
        assert not second["analysis"] or not second["analysis"]["claim_results"]
    assert final["receipts"]["ready"]


def test_measured_overage_persists_actual_usage_and_stops_further_spending(tmp_path):
    repo, runner, jid, _, _ = setup(tmp_path)
    runner.run(jid)
    claimed = repo.claim(jid)
    attempt = claimed["lease"]["attempt_id"]
    call = repo.account(jid, attempt, {"generation_calls":1, "output_tokens":10}, provider="generation")
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        repo.account(jid, attempt, {"output_tokens":40000}, call_id=call, finish=True)
    assert repo.get(jid)["usage"]["output_tokens"] == 40000
    assert repo.get(jid)["calls"][call]["status"] == "finished"
    with pytest.raises(JobError, match="BUDGET_EXHAUSTED"):
        repo.account(jid, attempt, {"generation_calls":1}, provider="generation")

def test_http_preparation_actions_and_completed_roles_invalidate_on_focus_change(tmp_path):
    from dataclasses import replace

    from fastapi.testclient import TestClient

    from antagonist_api.main import create_app
    from tests.integration.test_discussion_pipeline import GeneratorRecording
    repo, _, _, reads, engine = setup(tmp_path)
    repo.settings = replace(repo.settings, synthesis_enabled=True, development_uid="http-owner")
    client = TestClient(create_app(discussion_settings=repo.settings, discussion_repository=repo))
    payload = {"schema_version":"discussion-2.0", "focus":{"text":"Employment matters", "kind":"normative"},
        "comments":[{"id":"ready","author":"A","text":TEXT}], "reference_date":"2026-11-30"}
    created = client.post("/api/v1/discussions", json=payload, headers={"Idempotency-Key":"http-prepared-01"})
    assert created.status_code == 202, created.text
    jid = created.json()["job_id"]
    engine.generator = GeneratorRecording()
    runner = StageRunner(repo,engine)
    advance(repo,runner,jid)
    url = f"/api/v1/discussions/{jid}/preparation"
    headers = {"Idempotency-Key":"http-execute-01"}
    assert client.post(url, json={"kind":"execute","expected_revision":99}, headers=headers).status_code == 409
    assert client.post(url, content=b"x"*32001, headers=headers).status_code == 413
    action = {"kind":"execute","expected_revision":0,"allow_partial":True}
    accepted = client.post(url,json=action,headers=headers)
    assert accepted.status_code == 202, accepted.text
    final = advance(repo,runner,jid)
    assert all(r["status"] == "completed" for r in final["result"]["roles"].values())
    receipts = deepcopy(final["receipts"])
    request = {"kind":"focus","expected_revision":0,"focus":{"text":"Household wellbeing", "kind":"normative"}}
    changed = client.post(url,json=request,headers={"Idempotency-Key":"http-focus-0001"})
    assert changed.status_code == 202, changed.text
    assert all(r["status"] == "pending" for r in changed.json()["result"]["roles"].values())
    assert repo.get(jid)["receipts"] == receipts
    advance(repo,runner,jid)
    accepted = client.post(url,json={**action,"expected_revision":1},headers={"Idempotency-Key":"http-execute-02"})
    assert accepted.status_code == 202
    final = advance(repo,runner,jid)
    assert final["result"]["sources"][0]["reused_statement_ids"] == ["C1","C2"]
    assert len(reads) == 2
    other = TestClient(create_app(discussion_settings=replace(repo.settings,development_uid="foreign"),discussion_repository=repo))
    assert other.post(url,json=request,headers={"Idempotency-Key":"foreign-action"}).status_code == 404

def test_late_budget_failure_preserves_completed_other_source(tmp_path):
    repo, runner, jid, reads, engine = setup(tmp_path)
    original = engine.observations_factory
    def observations(control, policy):
        client = original(control, policy)
        def fetch(claim):
            if control.repository.get(control.job_id)["lease"]["stage"] == "verify:unclear":
                raise JobError("BUDGET_EXHAUSTED")
            return client.observations(claim)
        return SimpleNamespace(observations=fetch)
    engine.observations_factory = observations
    advance(repo,runner,jid)
    execute(repo,jid)
    final = advance(repo,runner,jid)
    assert final["status"] == "partial"
    assert [r["verdict"] for r in final["result"]["sources"][0]["analysis"]["claim_results"]] == ["SUPPORTED", "SUPPORTED"]
    assert len(reads) == 2
    assert any(e["status"] == "provider_error" for e in final["result"]["sources"][1]["analysis"]["executions"])

def test_claim_and_discussion_workers_return_same_facts_for_matching_preparation(tmp_path):
    from antagonist_api.preparation.repository import PreparationRepository
    from antagonist_api.preparation.runtime import PreparationWorker, public
    repo, runner, jid, reads, engine = setup(tmp_path)
    advance(repo,runner,jid)
    execute(repo,jid)
    discussion = advance(repo,runner,jid)["result"]["sources"][0]
    single = PreparationRepository(SQLiteDocuments(str(tmp_path / "claim.db")))
    sid = single.create("owner", {"source":{"id":"ready","text":TEXT},"reference_date":"2026-11-30", "time_zone":"UTC"}, "matching-claim-01")["id"]
    worker = PreparationWorker(single,engine_factory=lambda _: FixturePreparation(),observations_factory=engine.observations_factory)
    assert worker.run(sid,"owner")
    assert single.get(sid,"owner")["result"]["predicates"] == discussion["preparation"]["predicates"]
    single.queue_execution(sid,"owner",0)
    assert worker.run(sid,"owner")
    results = [e.result.model_dump(mode="json") for e in public(single.get(sid,"owner")).evidence]
    assert len(results) == 2
    assert results == discussion["analysis"]["claim_results"]
