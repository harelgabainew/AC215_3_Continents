"""Private HTTP stage worker, local durable runner and outbox reconciler.

Run local worker: python -m antagonist_api.discussion_worker --local
Run one cloud outbox pass: python -m antagonist_api.discussion_worker --reconcile
HTTP: uvicorn antagonist_api.discussion_worker:app --host 0.0.0.0 --port 8004
"""
import argparse
import asyncio
import logging
import os
from datetime import UTC, datetime
from threading import Event, Lock, Thread
from time import sleep
from typing import Literal

import jwt
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .jobs.dispatch import CloudTasksDispatcher, reconcile
from .jobs.repository import JobError, iso
from .jobs.runtime import StageRunner, repository_from_settings
from .jobs.settings import DiscussionSettings
from .jobs.storage import StoreUnavailable
from .logger import add_request_logging, setup_logging

LOGGER = logging.getLogger(__name__)


class TaskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    stage_id: str = Field(min_length=1, max_length=100)
    input_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    generation: int = Field(ge=1)
    dispatch_token: str = Field(pattern=r"^[a-f0-9]{32}$")


class PreparationTask(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    revision: int = Field(ge=0)
    work: Literal["prepare", "execute", "assess"]
    configuration: str = Field(min_length=1, max_length=128)


class TaskIdentity:
    def __init__(self, settings, key_for=None):
        self.settings = settings
        if key_for is None:
            client = jwt.PyJWKClient("https://www.googleapis.com/oauth2/v3/certs", cache_jwk_set=True, lifespan=3600, timeout=5)

            def key_for(token):
                return client.get_signing_key_from_jwt(token).key

        self.key_for = key_for

    def check(self, authorization, *, reconciler=False):
        expected = self.settings.reconciler_service_account if reconciler else self.settings.task_service_account
        if self.settings.store != "firestore" or not self.settings.worker_url or not expected:
            raise JobError("WORKER_IDENTITY_REQUIRED", 403)
        scheme, _, token = (authorization or "").partition(" ")
        if scheme.lower() != "bearer" or not token or len(token) > 8192:
            raise JobError("INVALID_TASK_IDENTITY", 401)
        try:
            claims = jwt.decode(token, self.key_for(token), algorithms=["RS256"], audience=self.settings.worker_url.rstrip("/"), options={"require": ["exp", "iat", "aud", "iss", "sub", "email"]}, leeway=30)
            if claims.get("iss") not in {"https://accounts.google.com", "accounts.google.com"} or claims.get("email") != expected or claims.get("email_verified") is not True:
                raise ValueError("Wrong task principal")
        except (jwt.PyJWTError, ValueError, TypeError):
            raise JobError("INVALID_TASK_IDENTITY", 401) from None


def create_worker_app(settings=None, repository=None, engine=None, identity=None, dispatcher=None,
                      preparation_repository=None, preparation_worker=None, preparation_enabled=None):
    settings = settings or DiscussionSettings.from_env()
    app = FastAPI(title="Discussion stage worker", docs_url=None, redoc_url=None, openapi_url=None)
    add_request_logging(app, frozenset({"/health"}))
    lock = Lock()
    runtime = {"repository": repository, "engine": engine, "dispatcher": dispatcher}
    identity = identity or TaskIdentity(settings)
    prep_enabled = os.getenv("CLAIM_PREPARATION_ENABLED", "false").lower() == "true" if preparation_enabled is None else preparation_enabled
    prep = {"repo":preparation_repository, "worker":preparation_worker}

    def preparation_components():
        from .preparation.runtime import PreparationWorker, repository_from_env
        with lock:
            if prep["repo"] is None:
                prep["repo"] = repository_from_env()
            if prep["worker"] is None:
                prep["worker"] = PreparationWorker(prep["repo"])
        return prep["repo"], prep["worker"]

    def components():
        with lock:
            if runtime["repository"] is None:
                runtime["repository"] = repository_from_settings(settings)
            if runtime["engine"] is None:
                from .discussion.engine import DiscussionEngine
                runtime["engine"] = DiscussionEngine()
            if runtime["dispatcher"] is None and settings.store == "firestore":
                runtime["dispatcher"] = CloudTasksDispatcher(settings)
        return runtime["repository"], StageRunner(runtime["repository"], runtime["engine"]), runtime["dispatcher"]

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.exception_handler(JobError)
    async def job_error(_request, exc):
        return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code}})

    @app.exception_handler(StoreUnavailable)
    async def unavailable(_request, _exc):
        return JSONResponse(status_code=503, content={"error": {"code": "DISCUSSION_UNAVAILABLE"}})

    @app.post("/internal/discussions/run")
    async def run(body: TaskRequest, request: Request):
        identity.check(request.headers.get("authorization"))
        if not settings.enabled or not settings.dispatch_enabled:
            raise JobError("DISCUSSION_DISPATCH_DISABLED", 503)
        repository, runner, dispatcher = components()
        try:
            ran = await asyncio.to_thread(runner.run, body.job_id, body.stage_id, body.input_revision, body.dispatch_token)
        except JobError as exc:
            if exc.status == 404:
                return {"accepted": False, "reason": "expired_or_removed"}
            raise
        # A failed enqueue leaves the existing outbox pending for the reconciler.
        if dispatcher:
            try:
                await asyncio.to_thread(reconcile, repository, dispatcher)
            except StoreUnavailable:
                LOGGER.warning("discussion_next_dispatch_pending")
        return {"accepted": ran}

    @app.post("/internal/discussions/reconcile")
    async def recover(request: Request):
        identity.check(request.headers.get("authorization"), reconciler=True)
        if not (settings.enabled or prep_enabled) or not settings.dispatch_enabled:
            return {"dispatched": 0, "enabled": False}
        repository, _, dispatcher = components()
        count = await asyncio.to_thread(reconcile, repository, dispatcher) if settings.enabled else 0
        if prep_enabled:
            from .preparation.dispatch import reconcile_preparations
            prep_repo, _ = preparation_components()
            count += await asyncio.to_thread(reconcile_preparations, prep_repo, dispatcher)
        return {"dispatched": count}

    @app.post("/internal/preparations/run")
    async def run_preparation(body: PreparationTask, request: Request):
        identity.check(request.headers.get("authorization"))
        if not prep_enabled or not settings.dispatch_enabled:
            raise JobError("PREPARATION_DISPATCH_DISABLED", 503)
        from .preparation.repository import PreparationError
        repo, worker = preparation_components()
        entry = repo.pending().get(body.session_id)
        if not entry:
            return {"accepted": False}
        try:
            value = repo.get(body.session_id, entry["owner"])
            if (value["revision"] != body.revision or value["work"] != body.work
                    or value["configuration"] != body.configuration or value["status"] != "queued"):
                return {"accepted": False}
            ran = await asyncio.to_thread(worker.run, body.session_id, entry["owner"],
                expected_revision=body.revision, expected_work=body.work)
        except PreparationError:
            return {"accepted": False}
        return {"accepted": ran}

    return app


setup_logging("discussion-worker")
app = create_worker_app()


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--local", action="store_true")
    group.add_argument("--reconcile", action="store_true")
    group.add_argument("--healthcheck", action="store_true")
    args = parser.parse_args()
    settings = DiscussionSettings.from_env()
    if not settings.enabled:
        raise SystemExit("DISCUSSION_ENABLED must be explicitly true")
    repository = repository_from_settings(settings)
    if args.healthcheck:
        health = repository.documents.read("local_health") or {}
        try:
            age = (datetime.now(UTC) - datetime.fromisoformat(health["updated_at"].replace("Z", "+00:00"))).total_seconds()
            if 0 <= age < 60:
                return
        except (KeyError, ValueError, TypeError):
            pass
        raise SystemExit("Local discussion worker heartbeat is absent or stale")
    if args.reconcile:
        reconcile(repository, CloudTasksDispatcher(settings))
        return
    if settings.store != "sqlite" or not settings.development_uid:
        raise SystemExit("Local worker requires SQLite and an explicit development identity")
    from .discussion.engine import DiscussionEngine
    runner = StageRunner(repository, DiscussionEngine())
    stop = Event()
    def healthbeat():
        while not stop.is_set():
            try:
                repository.documents.transact(["local_health"], lambda _: ({"local_health": {"updated_at": iso(repository.clock())}}, None))
            except StoreUnavailable:
                LOGGER.warning("discussion_local_heartbeat_failed")
            stop.wait(15)
    Thread(target=healthbeat, daemon=True).start()
    try:
        while True:
            processed = 0
            try:
                processed = reconcile(repository, runner=runner)
                repository.documents.purge(iso(repository.clock()))
            except StoreUnavailable:
                processed = 0
                LOGGER.warning("discussion_local_store_unavailable")
            # One stage per admitted job per pass retains fairness and leases.
            # Ready work need not wait for the next idle polling interval.
            if not processed:
                sleep(1)
    finally:
        stop.set()


if __name__ == "__main__":
    main()
