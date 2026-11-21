"""Stage runner and durable provider accounting. No automatic inference replay."""
from threading import Event, Thread
from time import perf_counter
import logging
from .repository import JobError
from .settings import DiscussionSettings
from .storage import SQLiteDocuments, FirestoreDocuments, StoreUnavailable
from .repository import JobRepository
from ..logger import correlation_id_ctx

LOGGER = logging.getLogger(__name__)


def repository_from_settings(settings, *, budget_policy=None):
    documents = SQLiteDocuments(settings.sqlite_path) if settings.store == "sqlite" else FirestoreDocuments(settings.project_id, settings.database, settings.collection)
    return JobRepository(documents, settings, budget_policy=budget_policy)


class StageControl:
    def __init__(self, repository, job):
        self.repository, self.job_id = repository, job["job_id"]
        self.attempt_id = job["lease"]["attempt_id"]
        self.deadline_at = job["lease"]["deadline_at"]
        self.cancel_event = Event()

    def check(self):
        if self.cancel_event.is_set():
            raise JobError("CANCELLED")
        self.repository.check(self.job_id, self.attempt_id)

    def cancelled(self):
        try:
            self.check()
            return False
        except JobError:
            return True

    def heartbeat(self):
        self.repository.heartbeat(self.job_id, self.attempt_id)

    def charge(self, metric, amount):
        self.repository.account(self.job_id, self.attempt_id, {metric: amount})

    def begin_call(self, provider, reservations):
        if provider not in {"jev", "fred", "vertex", "ollama", "openai_compatible", "generation", "rag", "ere"}:
            raise ValueError("Unknown provider")
        return self.repository.account(self.job_id, self.attempt_id, reservations, provider=provider)

    def finish_call(self, call_id, usage):
        self.repository.account(self.job_id, self.attempt_id, usage, call_id=call_id, finish=True)


class StageRunner:
    def __init__(self, repository, engine):
        self.repository, self.engine = repository, engine

    def run(self, job_id, stage_id=None, input_revision=None, dispatch_token=None):
        self.repository.recover(job_id)
        current = self.repository.get(job_id)
        if dispatch_token is not None and current["dispatch_token"] != dispatch_token:
            return False
        if input_revision is not None and current["input_revision"] != input_revision:
            raise JobError("INPUT_REVISION_MISMATCH")
        job = self.repository.claim(job_id, stage_id)
        if job is None:
            return False
        stage = job["lease"]["stage"]
        control = StageControl(self.repository, job)
        started = perf_counter()
        context_token = correlation_id_ctx.set(job_id)
        log_fields = {"job_id": job_id, "stage": stage, "source_id": stage.split(":", 1)[1] if ":" in stage else None,
                      "attempt_id": control.attempt_id, "input_revision": job["input_revision"],
                      "configuration_revision": job["configuration_revision"]}
        LOGGER.info("discussion_stage_started", extra=log_fields)
        stop = Event()

        def heartbeat():
            while not stop.wait(min(20, self.repository.settings.lease_seconds / 3)):
                try:
                    control.heartbeat()
                except (JobError, StoreUnavailable):
                    control.cancel_event.set()
                    return

        thread = Thread(target=heartbeat, daemon=True)
        thread.start()
        try:
            control.check()
            if stage in {"support", "oppose", "arbiter"} and not job["synthesis_enabled"]:
                from antagonist_contracts import DiscussionRole
                output = DiscussionRole(role=stage, status="unavailable", error_code="SYNTHESIS_DISABLED").model_dump(mode="json")
            else:
                output = self.engine.run_stage(job, stage, control)
            self.repository.complete(job_id, control.attempt_id, output=output)
        except StoreUnavailable:
            # The lease and provider reservation remain durable for reconciliation.
            LOGGER.warning("discussion_stage_checkpoint_unavailable", extra={**log_fields, "reason_code": "STORAGE_UNAVAILABLE"})
            raise
        except Exception as exc:
            code = exc.code if isinstance(exc, JobError) else "STAGE_FAILED"
            try:
                self.repository.complete(job_id, control.attempt_id, error_code=code)
            except JobError as completion_error:
                if completion_error.code != "STALE_LEASE":
                    raise
        finally:
            stop.set()
            thread.join(timeout=1)
            try:
                current = self.repository.get(job_id)
                current_stage = next(s for s in current["stages"] if s["id"] == stage)
                LOGGER.info("discussion_stage_finished", extra={**log_fields, "status": current_stage["status"],
                    "reason_code": current_stage["error_code"], "job_status": current["status"],
                    "usage": current["usage"], "duration_ms": round((perf_counter() - started) * 1000)})
            except (JobError, StoreUnavailable):
                LOGGER.warning("discussion_stage_status_unavailable", extra=log_fields)
            finally:
                correlation_id_ctx.reset(context_token)
        return True
