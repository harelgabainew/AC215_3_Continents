"""Explicit local fixture app; absent from production images.

Uses the real HTTP routes, contracts, durable stores and workers. Provider outputs
are cached demonstration receipts, never a fallback from a failed live request.
Only exact bundled source text matches; arbitrary inputs abstain.
"""
import json
import os
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from threading import Event, Thread
from uuid import uuid4

from antagonist_api.auth import Authenticator, AuthSettings
from antagonist_api.jobs.dispatch import reconcile
from antagonist_api.jobs.repository import JobRepository
from antagonist_api.jobs.runtime import StageRunner
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.main import create_app
from antagonist_api.preparation.repository import PreparationRepository
from antagonist_api.preparation.runtime import PreparationWorker, run_local
from antagonist_api.verification.quantitative_verifier import QuantitativeVerifier
from antagonist_contracts import (
    AnalysisResponse,
    DiscussionClassification,
    DiscussionRequest,
    DiscussionResult,
    DiscussionRole,
    DiscussionSourceRecord,
)
from antagonist_ml.inference.argument_prompts import limited

NOTICE = "Offline demonstration: cached example evidence and reports; no live providers or new model inference. Edited or unrecognized inputs are not verified."
FIXTURES = Path(__file__).parent / "fixtures"


def fixture(value):
    value = deepcopy(value)
    if isinstance(value, dict):
        if "execution_mode" in value:
            value["execution_mode"] = "fixture"
            value["warnings"] = [NOTICE, *value.get("warnings", [])]
        for key, child in value.items():
            value[key] = fixture(child)
    elif isinstance(value, list):
        value = [fixture(child) for child in value]
    return value


CLAIM = fixture(json.loads((FIXTURES / "claim.json").read_text(encoding="utf-8")))
DISCUSSION = fixture(json.loads((FIXTURES / "discussion.json").read_text(encoding="utf-8")))


class OfflinePipeline:
    def analyze(self, text, **_options):
        known = [CLAIM, *[s["analysis"] for s in DISCUSSION["result"]["sources"] if s.get("analysis")]]
        value = next((deepcopy(a) for a in known if a["submitted_text"].strip() == text.strip()), None)
        if value is None:
            return AnalysisResponse(
                schema_version="0.10.0", analysis_id=str(uuid4()), execution_mode="fixture",
                submitted_text=text, claim_results=[], warnings=[NOTICE, "No exact bundled example matches this input. Load an example or explicitly start live mode."],
                argument=limited(text, "No matching offline example; no factual assessment performed.", "fixture"),
            )
        response = AnalysisResponse.model_validate(value)
        # Recompute numerical results over the cached observations. Extraction,
        # candidate retrieval and model context remain explicitly recorded data.
        verifier = QuantitativeVerifier()
        for fact in response.claim_results:
            if fact.observations and fact.verdict in {"SUPPORTED", "REFUTED"}:
                checked = verifier.verify(fact.claim, fact.observations)
                if checked.verdict != fact.verdict:
                    raise ValueError("Cached demonstration no longer matches the numerical verifier")
        return response


class OfflineAssessment:
    def generate(self, messages, _schema, _control):
        packet = json.loads(messages[-1]["content"])
        known = packet["source"]["text"].strip() == CLAIM["submitted_text"].strip()
        title = "Recorded facts and their limits" if known else "This input has no offline evidence"
        body = "This demonstration replays cached source evidence for the bundled example." if known else "Load a bundled example or use live mode to analyze this input."
        return {
            "headline": {"text": title, "citation_ids": ["source"]},
            "sentences": [
                {"text": body, "citation_ids": ["source"]},
                {"text": "No new model inference or live source acquisition took place.", "citation_ids": ["analysis"]},
            ],
        }, {"model": "offline-fixture", "input_tokens": 0, "output_tokens": 0}


class OfflineDiscussion:
    def __init__(self, pipeline):
        self.pipeline = pipeline

    def run_stage(self, job, stage, control):
        control.check()
        request = DiscussionRequest.model_validate(job["request"])
        originals = {s["source"]["id"]: s for s in DISCUSSION["result"]["sources"]}
        matching = all(s.id in originals and s.text == originals[s.id]["source"]["text"]
            and s.author == originals[s.id]["source"]["author"] for s in request.sources)
        matching = matching and len(request.sources) == len(originals)
        source = next((s for s in request.sources if stage.endswith(":" + s.id)), None)
        if stage == "focus":
            return {"text": "What does this offline example establish?", "source_id": None, "kind": "unclear"}
        if stage.startswith("classify:"):
            if matching:
                record = deepcopy(originals[source.id])
                return {"classification": record["classification"], "mentions": record["mentions"]}
            return {"classification": DiscussionClassification(status="partial", stance="unclear",
                relevance="unclear", uncertainties=["No matching offline example."]).model_dump(mode="json"), "mentions": []}
        if stage.startswith("verify:"):
            if matching:
                record = deepcopy(originals[source.id])
                record["source"] = source.model_dump(mode="json")
                return record
            return DiscussionSourceRecord(source=source, status="partial",
                classification=DiscussionClassification(status="partial", stance="unclear", relevance="unclear",
                    uncertainties=["No matching offline example."]),
                analysis=self.pipeline.analyze(source.text)).model_dump(mode="json")
        if stage == "assemble":
            result = deepcopy(DISCUSSION["result"]) if matching else deepcopy(job["result"])
            result["warnings"] = [NOTICE, *result.get("warnings", [])]
            result["roles"] = {role: DiscussionRole(role=role, status="pending").model_dump(mode="json")
                for role in ("support", "oppose", "arbiter")}
            return DiscussionResult.model_validate(result).model_dump(mode="json")
        if stage in {"support", "oppose", "arbiter"}:
            if not matching:
                return DiscussionRole(role=stage, status="unavailable", error_code="OFFLINE_EXAMPLE_REQUIRED").model_dump(mode="json")
            role = deepcopy(DISCUSSION["result"]["roles"][stage])
            role["model"] = "offline-recorded-example"
            return DiscussionRole.model_validate(role).model_dump(mode="json")
        raise ValueError("This action is unavailable in the offline demonstration")


def offline_app():
    if os.getenv("ANTAGONIST_MODE") != "offline" or os.getenv("K_SERVICE") or os.getenv("FUNCTION_TARGET") or os.getenv("AUTH_MODE"):
        raise ValueError("Offline fixtures require explicit local ANTAGONIST_MODE=offline without hosted authentication")
    path = os.getenv("OFFLINE_SQLITE_PATH", "/data/offline.sqlite3")
    settings = DiscussionSettings(enabled=True, synthesis_enabled=True, preparation_enabled=True, development_uid="offline-demo",
        sqlite_path=path, max_daily_jobs=1000, max_active_jobs=8)
    documents = SQLiteDocuments(path)
    jobs = JobRepository(documents, settings)
    preparations = PreparationRepository(documents, max_active=8, max_daily=1000, configuration="offline-example-v1")
    pipeline = OfflinePipeline()
    application = create_app(pipeline, authenticator=Authenticator(AuthSettings()),
        discussion_settings=settings, discussion_repository=jobs,
        preparation_enabled=True, preparation_repository=preparations)
    worker = PreparationWorker(preparations, pipeline=pipeline, generator=OfflineAssessment(),
        engine_factory=lambda _control: (_ for _ in ()).throw(ValueError("Offline recovery requires a bundled example")))
    runner = StageRunner(jobs, OfflineDiscussion(pipeline))
    application.router.routes = [r for r in application.router.routes if getattr(r, "path", None) != "/api/v1/ready"]

    @application.get("/api/v1/ready")
    def ready():
        AnalysisResponse.model_validate(CLAIM)
        DiscussionResult.model_validate(DISCUSSION["result"])
        documents.read("offline_readiness")
        return {"ready": True, "mode": "fixture", "notice": NOTICE}

    @application.middleware("http")
    async def label(request, next_handler):
        response = await next_handler(request)
        response.headers["X-Antagonist-Mode"] = "offline"
        return response

    @application.get("/api/v1/offline")
    def status():
        return {"mode": "offline", "notice": NOTICE, "claim": CLAIM["submitted_text"], "discussion": DISCUSSION["request"]}

    original = application.router.lifespan_context
    @asynccontextmanager
    async def lifespan(app):
        stop = Event()
        def discussions():
            while not stop.is_set():
                reconcile(jobs, runner=runner)
                stop.wait(0.05)
        threads = [Thread(target=discussions, daemon=True),
            Thread(target=run_local, args=(preparations, worker, stop), daemon=True)]
        async with original(app):
            for thread in threads:
                thread.start()
            try:
                yield
            finally:
                stop.set()
                for thread in threads:
                    thread.join(timeout=5)
    application.router.lifespan_context = lifespan
    return application


app = offline_app()
