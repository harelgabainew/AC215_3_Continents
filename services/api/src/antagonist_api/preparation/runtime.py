"""Separate durable Claim worker. Waiting for a user occupies no worker lease."""

import hashlib
import logging
import os
from datetime import datetime
from pathlib import Path
from threading import Event, Thread
from time import monotonic

from antagonist_contracts import ClaimResult
from antagonist_contracts.preparation import (
    PreparationEvidence,
    PreparationResult,
    PreparationSession,
)
from antagonist_ml.inference.preparation import VERSION

from ..catalog import CATALOG
from ..ere_client import EREClient, timeout_from_env
from ..jobs.settings import DiscussionSettings
from ..jobs.storage import FirestoreDocuments, SQLiteDocuments, StoreUnavailable
from ..logger import correlation_id_ctx, setup_logging
from ..observations import ObservationClient, fred_vintage
from ..orchestration.argument_gate import assess_relationships
from ..orchestration.ere_adapter import enrich_relationships
from ..orchestration.preparation import PreparationEngine
from ..verification.quantitative_verifier import QuantitativeVerifier
from .repository import PreparationError, PreparationRepository

LOGGER = logging.getLogger(__name__)


def configuration():
    from antagonist_contracts import assessment as assessment_contracts
    from antagonist_contracts import models
    from antagonist_contracts import preparation as contracts
    from antagonist_ml.inference import check_periods, confidence, preparation

    from .. import observations
    from ..orchestration import (
        argument_gate,
        argument_pipeline,
        ere_adapter,
        verification_context,
    )
    from ..orchestration import preparation as orchestration
    from ..verification import compositional_verifier
    from . import assessment, evidence_first, repository

    modules = [
        Path(preparation.__file__),
        Path(contracts.__file__),
        Path(compositional_verifier.__file__),
        Path(__file__),
        *[
            Path(m.__file__)
            for m in (
                models,
                check_periods,
                confidence,
                orchestration,
                argument_gate,
                argument_pipeline,
                verification_context,
                ere_adapter,
                observations,
                repository,
                evidence_first,
                assessment,
                assessment_contracts,
            )
        ],
    ]
    material = (
        b"".join(p.read_bytes() for p in modules) + str(CATALOG["fingerprint"]).encode()
    )
    material += repr(
        tuple(
            os.getenv(k)
            for k in (
                "DISCUSSION_GENERATION_PROVIDER",
                "DISCUSSION_GENERATION_MODEL",
                "JEV_MODEL",
                "JEV_MIN_PROBABILITY",
                "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS",
                "DISCUSSION_GENERATION_CONTEXT_TOKENS",
                "ERE_API_URL",
                "ERE_ON_DEMAND",
                "ERE_MODEL_CONTEXT",
                "ERE_TIMEOUT_SECONDS",
                "LOCAL_UNLIMITED_DAILY_USAGE",
                "DISCUSSION_DAILY_BUDGET_MULTIPLIER",
                "CLAIM_ASSESSMENT_ENABLED",
            )
        )
    ).encode()
    return hashlib.sha256(material).hexdigest()


def repository_from_env():
    settings = DiscussionSettings.from_env()
    documents = (
        SQLiteDocuments(settings.sqlite_path)
        if settings.store == "sqlite"
        else FirestoreDocuments(
            settings.project_id, settings.database, settings.collection
        )
    )
    return PreparationRepository(
        documents,
        max_active=settings.max_active_jobs,
        max_daily=settings.max_daily_jobs,
        configuration=configuration(),
        daily_budget_multiplier=settings.daily_budget_multiplier,
        unlimited_daily_owner=settings.development_uid if settings.unlimited_local_daily_usage else None,
    )


def public(value):
    assessment = value.get("assessment")
    if assessment and assessment["status"] == "pending" and value["status"] not in {"queued", "running"}:
        assessment = {**assessment, "status": "unavailable", "error_code": value.get("error") or "ASSESSMENT_INTERRUPTED"}
    prepared = (
        PreparationResult.model_validate(value["result"]) if value["result"] else None
    )
    evidence = []
    for predicate in prepared.predicates if prepared else []:
        fp = value["usable_receipts"].get(predicate.id)
        if fp:
            stored = value["receipts"][fp]
            receipt = ClaimResult.model_validate(
                {**stored["result"], "claim": predicate.claim.model_dump(mode="json")}
            )
            evidence.append(
                PreparationEvidence(
                    predicate_id=predicate.id,
                    receipt_id=stored["id"],
                    result=receipt,
                    reused=stored["revision"] != value["revision"],
                )
            )
    return PreparationSession(
        id=value["id"],
        revision=value["revision"],
        status=value["status"],
        work=value["work"],
        request=value["request"],
        preparation=prepared,
        evidence=evidence,
        relationships=value.get("assessments") or [],
        error=value.get("error"),
        expires_at=value["expires_at"],
        usage=value["usage"],
        analysis=value.get("analysis"),
        recovery_attempted=value.get("recovery_attempted", False),
        assessment=assessment,
        assessment_enabled=value.get("assessment_enabled", False),
    )


class Control:
    def __init__(self, repo, value, lease):
        self.repo, self.sid, self.owner, self.revision = (
            repo,
            value["id"],
            value["owner"],
            value["revision"],
        )
        self.token, self.deadline_at = lease["token"], lease["deadline"]
        self.cancel_event = Event()

    def check(self):
        self.repo.check(self.sid, self.owner, self.revision, self.token)

    def begin_call(self, provider, reservation):
        return self.repo.account(
            self.sid,
            self.owner,
            self.revision,
            self.token,
            reservation,
            provider=provider,
        )

    def finish_call(self, call_id, usage):
        self.repo.account(
            self.sid, self.owner, self.revision, self.token, usage, call_id=call_id
        )

    def charge(self, metric, count):
        self.begin_call("fred", {metric: count})


class PreparationWorker:
    def __init__(self, repository, *, engine_factory=None, observations_factory=None, ere_client=None, pipeline=None, generator=None):
        self.repo = repository
        self.pipeline = pipeline
        self.generator = generator
        self.engine_factory = engine_factory or (
            lambda control: PreparationEngine(control=control, enabled=True)
        )
        self.observations_factory = observations_factory
        self.ere_client = ere_client if ere_client is not None else EREClient(
            os.getenv("ERE_API_URL"), auth=os.getenv("ERE_AUTH"),
            on_demand=os.getenv("ERE_ON_DEMAND", "false").lower() == "true",
            model_context=os.getenv("ERE_MODEL_CONTEXT", "false").lower() == "true",
            timeout=timeout_from_env(os.getenv("ERE_TIMEOUT_SECONDS")),
        )

    def run(self, sid, owner, *, expected_revision=None, expected_work=None):
        value = self.repo.recover(sid, owner)
        if ((expected_revision is not None and value["revision"] != expected_revision)
                or (expected_work is not None and value["work"] != expected_work)):
            return False
        if value["status"] != "queued":
            return False
        revision = value["revision"]
        try:
            lease = self.repo.claim(sid, owner, revision)
        except PreparationError:
            return False
        control = Control(self.repo, value, lease)
        started = monotonic()
        context_token = correlation_id_ctx.set(sid)
        log_fields = dict(session_id=sid, revision=revision, work=value["work"],
                          recovery_attempted=value.get("recovery_attempted", False))
        LOGGER.info("claim_stage_started", extra=log_fields)
        stop = Event()

        def watch():
            while not stop.wait(1):
                try:
                    control.check()
                except PreparationError:
                    control.cancel_event.set()
                    return

        watcher = Thread(target=watch, daemon=True)
        watcher.start()
        try:
            if value["work"] == "assess":
                from ..discussion.generation import GenerationClient
                from .assessment import generate
                result = generate(value, self.generator or GenerationClient.from_env(), control)
                self.repo.publish_assessment(sid, owner, revision, lease["token"], result)
                return True
            if value["request"].get("evidence_first") and not value.get("recovery_attempted"):
                from antagonist_ml.inference.time_resolution import time_context

                from ..orchestration.argument_pipeline import ArgumentPipeline
                from ..orchestration.verification_context import VerificationContext
                request = value["request"]
                scope = dict(id=sid, input_revision="initial", deadline_at=lease["deadline"],
                    time_context=time_context(request["reference_date"], request["time_zone"],
                        datetime.fromisoformat(value["created_at"])).model_dump(mode="json"))
                analysis = (self.pipeline or ArgumentPipeline()).analyze(request["source"]["text"],
                    execution_context=VerificationContext(scope, request["source"]["id"], control))
                self.repo.publish_initial(sid, owner, revision, lease["token"], analysis)
                return True
            policy = dict(
                catalog=CATALOG["fingerprint"],
                compiler=VERSION,
                verifier=self.repo.configuration,
                vintage=fred_vintage(datetime.fromisoformat(value["created_at"])),
                acquisition="fred-pinned-date-v1",
            )
            if value["work"] == "prepare":
                engine = self.engine_factory(control)
                if value.get("recovery_attempted"):
                    engine.max_attempts = 1
                prepared = engine.prepare(value["request"])
                prepared = PreparationResult.model_validate(
                    {**prepared.model_dump(), "id": sid, "revision": revision}
                )
                self.repo.publish(
                    sid, owner, revision, lease["token"], prepared, policy
                )
            else:
                prepared = PreparationResult.model_validate(value["result"])
                if prepared.status not in {"ready", "partial_ready"}:
                    raise PreparationError("NOT_READY")
                observations = (
                    self.observations_factory(control, value["policy"])
                    if self.observations_factory
                    else ObservationClient(
                        vintage=value["policy"]["vintage"],
                        deadline=monotonic() + 290,
                        max_requests=256,
                        cancel_event=control.cancel_event,
                        before_request=lambda: control.charge("fred_requests", 1),
                    )
                )
                for p in prepared.predicates:
                    control.check()
                    if value.get("recovery_attempted"):
                        from .evidence_first import retained_predicates
                        if p.id in retained_predicates(value, prepared):
                            continue
                    if p.status != "ready" or p.id in value["usable_receipts"]:
                        continue
                    facts = QuantitativeVerifier().verify(
                        p.claim, observations.observations(p.claim)
                    )
                    self.repo.save_receipt(
                        sid, owner, revision, lease["token"], p.id, facts
                    )
                current = public(self.repo.get(sid, owner))
                assessments = (
                    assess_relationships(
                        prepared.argument, [e.result for e in current.evidence]
                    )
                    if prepared.argument
                    else []
                )
                recovering_original = value.get("recovery_attempted") and value.get("initial_analysis")
                if prepared.argument and assessments and not recovering_original:
                    assessments = enrich_relationships(
                        analysis_id=sid, graph=prepared.argument,
                        results=[e.result for e in current.evidence],
                        assessments=assessments, client=self.ere_client,
                        deadline=monotonic() + max(
                            0, (datetime.fromisoformat(lease["deadline"]) - self.repo.clock()).total_seconds()
                        ),
                        cancel_event=control.cancel_event,
                    )
                recovered_analysis = None
                if recovering_original:
                    from ..orchestration.ere_recovery import (
                        refresh_recovered_relationships,
                    )
                    from .evidence_first import merge_recovery
                    saved = self.repo.get(sid, owner)
                    merged = merge_recovery(saved)
                    if merged:
                        recovered_analysis = refresh_recovered_relationships(saved["initial_analysis"], merged,
                            client=self.ere_client,
                            deadline=monotonic() + max(0, (datetime.fromisoformat(lease["deadline"]) - self.repo.clock()).total_seconds()),
                            cancel_event=control.cancel_event).model_dump(mode="json")
                    control.check()
                self.repo.finish_execution(
                    sid,
                    owner,
                    revision,
                    lease["token"],
                    assessments=[a.model_dump(mode="json") for a in assessments],
                    recovered_analysis=recovered_analysis,
                )
        except Exception as error:
            code = (
                str(error)
                if isinstance(error, PreparationError)
                else "PROVIDER_OR_PROCESSING_UNAVAILABLE"
            )
            try:
                self.repo.fail(sid, owner, revision, lease["token"], code)
            except PreparationError:
                try:
                    self.repo.recover(sid, owner)
                except PreparationError:
                    pass  # Expired/deleted sessions cannot accept late output.
        finally:
            stop.set()
            watcher.join(timeout=2)
            try:
                current = self.repo.get(sid, owner)
                LOGGER.info("claim_stage_finished", extra={**log_fields,
                    "status": current["status"], "reason_code": current.get("error"),
                    "usage": current["usage"], "duration_ms": round((monotonic()-started)*1000)})
            except (PreparationError, StoreUnavailable):
                LOGGER.warning("claim_stage_status_unavailable", extra=log_fields)
            finally:
                correlation_id_ctx.reset(context_token)
        return True


def run_local(repo, worker, stop):
    """One pass per queued session, sleeping only after no work was claimed."""
    while not stop.is_set():
        processed = 0
        for sid, entry in repo.pending().items():
            if entry["status"] in {"queued", "running"}:
                processed += int(worker.run(sid, entry["owner"]))
        if not processed:
            stop.wait(2)


def main():
    if os.getenv("CLAIM_PREPARATION_ENABLED", "false").lower() != "true":
        raise SystemExit("Claim preparation is disabled")
    setup_logging("claim-worker")
    repo = repository_from_env()
    run_local(repo, PreparationWorker(repo), Event())


if __name__ == "__main__":
    main()
