"""Offline browser fixture using the production durable job/router/worker boundary.

Only the tests image contains this module. Narratives are controlled test data,
not evidence of a successful live classification or model generation.
"""
from contextlib import asynccontextmanager
from tempfile import TemporaryDirectory
from threading import Event, Thread

from antagonist_api.jobs.dispatch import reconcile
from antagonist_api.jobs.repository import JobRepository
from antagonist_api.jobs.runtime import StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_contracts import (
    DiscussionCitation,
    DiscussionClassification,
    DiscussionMention,
    DiscussionRequest,
    DiscussionResult,
    DiscussionRole,
    DiscussionSourceRecord,
)

directory = TemporaryDirectory(prefix="discussion-browser-fixture-")
settings = DiscussionSettings(enabled=True, synthesis_enabled=True, development_uid="offline-browser", sqlite_path=directory.name + "/jobs.sqlite", max_daily_jobs=1000)
repository = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)


class FixtureEngine:
    def __init__(self, pipeline):
        self.pipeline = pipeline

    def run_stage(self, job, stage, control):
        control.check()
        request = DiscussionRequest.model_validate(job["request"])
        source = next((s for s in request.sources if stage.endswith(":" + s.id)), None)
        if stage.startswith("classify:"):
            return {"classification": DiscussionClassification(status="complete", stance="neutral", relevance="relevant", content_types=["argument"]).model_dump(mode="json"), "mentions": []}
        if stage.startswith("verify:"):
            # Actual production argument flow with recorded/fake external providers,
            # already used by the Single claim browser integration fixture.
            analysis = self.pipeline.analyze(source.text, reference_date="2026-10-18")
            mentions = [DiscussionMention(id=source.id + ":" + s.id, source_id=source.id, text=s.text, start=s.start, end=s.end, attribution="self", attributed_source_id=source.id, endorsement="asserted", binding_status="bound", statement_id=s.id) for s in analysis.argument.statements] if analysis.argument else []
            return DiscussionSourceRecord(source=source, classification=DiscussionClassification(status="complete"), mentions=mentions, analysis=analysis, status="completed").model_dump(mode="json")
        if stage == "assemble":
            result = DiscussionResult.model_validate(job["result"])
            for record in result.sources:
                if record.analysis:
                    for mention in record.mentions:
                        result.citations.append(DiscussionCitation(id="claim:" + record.source.id + ":" + mention.statement_id, kind="claim", source_id=record.source.id, analysis_id=record.analysis.analysis_id, statement_id=mention.statement_id, label=mention.text[:300]))
            result.warnings = ["Offline browser integration fixture; external classification and generation are controlled test data."]
            return DiscussionResult.model_validate(result.model_dump()).model_dump(mode="json")
        result = DiscussionResult.model_validate(job["result"])
        def narrative(source_id):
            return {"text": "Offline fixture interpretation of the supplied contribution.", "citation_ids": ["source:" + source_id]}
        return DiscussionRole(role=stage, status="completed", summary=[narrative(request.main_post.id)], contributions=[{"source_id": s.id, "summary": narrative(s.id), "assessment": narrative(s.id)} for s in request.sources], conclusion=[narrative(request.main_post.id)], model="offline-browser-fixture", prompt_version="fixture-1", evidence_revision=result.evidence_revision).model_dump(mode="json")


def attach_worker(app):
    original = app.router.lifespan_context
    @asynccontextmanager
    async def lifespan(application):
        stop = Event()
        runner = StageRunner(repository, FixtureEngine(application.state.pipeline))
        def work():
            while not stop.is_set():
                reconcile(repository, runner=runner)
                stop.wait(0.05)
        thread = Thread(target=work, daemon=True)
        async with original(application):
            thread.start()
            try:
                yield
            finally:
                stop.set()
                thread.join(timeout=5)
    app.router.lifespan_context = lifespan
