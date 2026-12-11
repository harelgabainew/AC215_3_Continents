# Integration: one full Discussion job, HTTP to facts, cases, arbiter and restart.
"""One uninterrupted real job pipeline with only external inference/data recorded.

This is offline integration evidence, not a live provider or cloud assertion.
"""
import json
from contextlib import contextmanager

from fastapi.testclient import TestClient

from antagonist_api.discussion.engine import DiscussionEngine
from antagonist_api.jobs.repository import TERMINAL, JobRepository
from antagonist_api.jobs.runtime import StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.main import create_app
from antagonist_ml.inference.argument_prompts import tokens
from tests.argument_helpers import RECORDINGS, replay_pipeline


class ClassifierRecording:
    @contextmanager
    def session(self):
        yield self

    def __call__(self, question, stage):
        graph = RECORDINGS["graphs"]["ARG-006"]["prediction"]
        source = question["state"]["focus_source"]
        choices = {"stance": "supports" if source["id"] == "post" else "unclear", "relevance": "relevant",
            "count": "2" if source["id"] == "post" else "0", "inflammatory": "none", "target_kind": "descriptive",
            **{f"type_{t}": "yes" if t == ("factual_assertion" if source["id"] == "post" else "reaction") else "no"
               for t in ("argument", "factual_assertion", "opinion", "question", "reaction")}}
        ts = tokens(source["text"])
        for n, node in enumerate(graph["statements"], 1):
            if source["id"] == "post":
                choices[f"start_{n}"] = next(t["id"] for t in ts if t["start"] == node["start"])
                choices[f"end_{n}"] = next(t["id"] for t in ts if t["end"] == node["end"])
            choices.update({f"owner_{n}": "self", f"endorsement_{n}": "asserted", f"stance_{n}": "supports"})
        return {"answers": {key: {"type": "choice", "choice": choices[key],
            "probabilities": {c: float(c == choices[key]) for c in q["criteria"]}}
            for key, q in question["questions"].items()}, "usage": {"input_tokens": 100, "output_tokens": 50}}


class GeneratorRecording:
    def generate(self, messages, schema, control):
        evidence = json.loads(messages[1]["content"])["evidence"]
        def narrative(sid):
            return {"text": "The contribution and its separate factual checks remain available for review.", "citation_ids": ["source:"+sid]}
        sources = [s["source"]["id"] for s in evidence["sources"]]
        return {"summary": [narrative(sources[0])],
            "contributions": [{"source_id": sid, "summary": narrative(sid), "assessment": narrative(sid)} for sid in sources],
            "conclusion": [narrative(sources[0])]}, {"model": "recorded-external-generator", "input_tokens": 100, "output_tokens": 50}


def test_http_ingress_to_persisted_facts_cases_arbiter_and_restart(monkeypatch, tmp_path):
    pipeline, recording = replay_pipeline("ARG-006", monkeypatch)
    settings = DiscussionSettings(enabled=True, synthesis_enabled=True, development_uid="offline-owner",
                                  sqlite_path=str(tmp_path / "jobs.sqlite3"))
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    client = TestClient(create_app(discussion_settings=settings, discussion_repository=repo))
    text = RECORDINGS["graphs"]["ARG-006"]["prediction"]["submitted_text"]
    payload = {"main_post": {"id": "post", "author": "A", "text": text},
               "comments": [{"id": "reaction", "author": "B", "text": "🤔"}], "reference_date": "2026-10-18"}
    submitted = client.post("/api/v1/discussions", json=payload, headers={"Idempotency-Key": "full-pipeline-001"})
    assert submitted.status_code == 202, submitted.text
    job_id = submitted.json()["job_id"]
    engine = DiscussionEngine(classifier_provider=ClassifierRecording(), pipeline=pipeline, generator=GeneratorRecording())
    runner = StageRunner(repo, engine)
    observed = []
    while repo.get(job_id)["status"] not in TERMINAL:
        assert runner.run(job_id)
        response = client.get(f"/api/v1/discussions/{job_id}")
        assert response.status_code == 200, response.text
        observed.append(response.json())
        assert len(observed) <= 8
    final = observed[-1]
    assert final["status"] == "partial"  # emoji uncertainty is retained, not silently promoted
    assert [r["verdict"] for r in final["result"]["sources"][0]["analysis"]["claim_results"]] == ["REFUTED", "SUPPORTED"]
    assert final["result"]["sources"][0]["analysis"]["relationships"][0]["gate"] == "failed"
    assert len(final["result"]["sources"]) == 2
    assert all(r["status"] == "completed" for r in final["result"]["roles"].values())
    assert final["result"]["sources"][1]["source"]["text"] == "🤔"
    assert not recording.stages
    assert any(s["result"] and s["result"]["sources"][0]["analysis"] is not None for s in observed[:-1])
    reopened = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    assert reopened.get(job_id)["result"] == repo.get(job_id)["result"]
    again = client.post("/api/v1/discussions", json=payload, headers={"Idempotency-Key": "full-pipeline-001"})
    assert again.json()["job_id"] == job_id
    assert again.json()["revision"] == final["revision"]
