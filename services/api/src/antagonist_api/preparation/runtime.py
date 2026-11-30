"""Separate durable Claim worker. Waiting for a user occupies no worker lease."""

import hashlib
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
from ..jobs.storage import FirestoreDocuments, SQLiteDocuments
from ..observations import ObservationClient, fred_vintage
from ..orchestration.argument_gate import assess_relationships
from ..orchestration.ere_adapter import enrich_relationships
from ..orchestration.preparation import PreparationEngine
from ..verification.quantitative_verifier import QuantitativeVerifier
from .repository import PreparationError, PreparationRepository


def configuration():
    from antagonist_contracts import models
    from antagonist_contracts import preparation as contracts
    from antagonist_ml.inference import check_periods, preparation

    from .. import observations
    from ..orchestration import argument_gate, ere_adapter
    from ..orchestration import preparation as orchestration
    from ..verification import compositional_verifier
    from . import repository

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
                orchestration,
                argument_gate,
                ere_adapter,
                observations,
                repository,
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
                "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS",
                "DISCUSSION_GENERATION_CONTEXT_TOKENS",
                "ERE_API_URL",
                "ERE_ON_DEMAND",
                "ERE_TIMEOUT_SECONDS",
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
    )


def public(value):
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
    def __init__(self, repository, *, engine_factory=None, observations_factory=None, ere_client=None):
        self.repo = repository
        self.engine_factory = engine_factory or (
            lambda control: PreparationEngine(control=control, enabled=True)
        )
        self.observations_factory = observations_factory
        self.ere_client = ere_client if ere_client is not None else EREClient(
            os.getenv("ERE_API_URL"), auth=os.getenv("ERE_AUTH"),
            on_demand=os.getenv("ERE_ON_DEMAND", "false").lower() == "true",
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
            policy = dict(
                catalog=CATALOG["fingerprint"],
                compiler=VERSION,
                verifier=self.repo.configuration,
                vintage=fred_vintage(datetime.fromisoformat(value["created_at"])),
                acquisition="fred-pinned-date-v1",
            )
            if value["work"] == "prepare":
                prepared = self.engine_factory(control).prepare(value["request"])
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
                if prepared.argument and assessments:
                    assessments = enrich_relationships(
                        analysis_id=sid, graph=prepared.argument,
                        results=[e.result for e in current.evidence],
                        assessments=assessments, client=self.ere_client,
                        deadline=monotonic() + max(
                            0, (datetime.fromisoformat(lease["deadline"]) - self.repo.clock()).total_seconds()
                        ),
                        cancel_event=control.cancel_event,
                    )
                self.repo.finish_execution(
                    sid,
                    owner,
                    revision,
                    lease["token"],
                    assessments=[a.model_dump(mode="json") for a in assessments],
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
        return True


def main():
    if os.getenv("CLAIM_PREPARATION_ENABLED", "false").lower() != "true":
        raise SystemExit("Claim preparation is disabled")
    repo = repository_from_env()
    worker = PreparationWorker(repo)
    stop = Event()
    while not stop.wait(2):
        for sid, entry in repo.pending().items():
            if entry["status"] in {"queued", "running"}:
                worker.run(sid, entry["owner"])


if __name__ == "__main__":
    main()
