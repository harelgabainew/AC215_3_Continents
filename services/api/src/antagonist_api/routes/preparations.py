"""Owner-protected preparation endpoints; no provider work in HTTP handlers."""

import json
import os
from threading import Lock

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from antagonist_contracts.preparation import (
    ClaimRecoveryAction,
    PreparationAction,
    PreparationAnswer,
    PreparationCapabilities,
    PreparationRequest,
    PreparationSession,
)

from ..auth import AuthError
from ..jobs.settings import DiscussionSettings
from ..preparation.repository import PreparationError
from ..preparation.runtime import public, repository_from_env
from .discussions import unique_object


def install_preparation_routes(app, *, repository=None, enabled=None, settings=None):
    enabled = (
        os.getenv("CLAIM_PREPARATION_ENABLED", "false").lower() == "true"
        if enabled is None
        else enabled
    )
    settings = settings or DiscussionSettings.from_env()
    if enabled and settings.store == "firestore" and not all((settings.dispatch_enabled, settings.worker_url,
            settings.queue_project, settings.queue_location, settings.queue_name, settings.task_service_account)):
        raise ValueError("Hosted Claim preparation requires its authenticated dispatcher and worker")
    app.state.preparation_repository = repository
    store_lock = Lock()
    router = APIRouter(prefix="/api/v1/preparations", tags=["preparations"])

    def repo():
        if app.state.preparation_repository is None:
            with store_lock:
                if app.state.preparation_repository is None:
                    app.state.preparation_repository = repository_from_env()
        return app.state.preparation_repository

    def owner(request):
        if not enabled:
            raise PreparationError("DISABLED")
        auth = request.app.state.authenticator
        if auth.enabled:
            return auth.check(request.headers.get("authorization"))["sub"]
        if settings.store == "sqlite" and settings.development_uid:
            return settings.development_uid
        raise AuthError(
            503,
            "AUTH_REQUIRED",
            "Sign in to use claim preparation.",
            "preparation_auth_required",
        )

    async def body(request, model):
        data = bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data) > 100000:
                raise PreparationError("INPUT_TOO_LARGE")
        try:
            return model.model_validate(
                json.loads(data, object_pairs_hook=unique_object)
            )
        except (ValueError, TypeError, RecursionError):
            raise PreparationError("INVALID_REQUEST") from None

    @app.exception_handler(PreparationError)
    async def error(_request, exc):
        code = str(exc)
        status = (
            404
            if code == "NOT_FOUND"
            else 410
            if code == "EXPIRED"
            else 503
            if code == "DISABLED"
            else 429
            if code
            in {"CAPACITY", "DAILY_CAPACITY", "SESSION_LIMIT", "BUDGET_EXHAUSTED"}
            else 422
            if code in {"INVALID_REQUEST", "INVALID_IDEMPOTENCY_KEY", "INPUT_TOO_LARGE"}
            else 409
        )
        return JSONResponse(
            status_code=status,
            content={
                "error": {
                    "code": code,
                    "message": "The claim preparation request could not be completed.",
                }
            },
        )

    @router.get("/capabilities", response_model=PreparationCapabilities)
    def capabilities(request: Request):
        if request.app.state.authenticator.enabled:
            request.app.state.authenticator.check(request.headers.get("authorization"))
        return PreparationCapabilities(
            assessment=enabled and os.getenv("CLAIM_ASSESSMENT_ENABLED", "false").lower() == "true",
            enabled=enabled
            and bool(
                request.app.state.authenticator.enabled
                or (settings.store == "sqlite" and settings.development_uid)
            )
        )

    @router.post("", response_model=PreparationSession, status_code=202)
    async def create(request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationRequest)
        return public(await run_in_threadpool(lambda: repo().create(
            uid, parsed, request.headers.get("Idempotency-Key"))))

    @router.get("/{sid}", response_model=PreparationSession)
    def get(sid: str, request: Request):
        uid = owner(request)
        return public(repo().recover(sid, uid))

    @router.post("/{sid}/answers", response_model=PreparationSession, status_code=202)
    async def answer(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationAnswer)
        def save():
            repo().answer(sid, uid, parsed.model_dump(), request.headers.get("Idempotency-Key"))
            return repo().get(sid, uid)
        return public(await run_in_threadpool(save))

    @router.post("/{sid}/recover", response_model=PreparationSession, status_code=202)
    async def recover_claim(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, ClaimRecoveryAction)
        return public(await run_in_threadpool(lambda: repo().start_recovery(sid, uid, parsed.expected_revision,
            parsed.context, request.headers.get("Idempotency-Key"))))

    @router.post("/{sid}/assessment", response_model=PreparationSession, status_code=202)
    async def assessment(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationAction)
        return public(await run_in_threadpool(lambda: repo().start_assessment(sid, uid, parsed.expected_revision,
            request.headers.get("Idempotency-Key"))))

    @router.post("/{sid}/execute", response_model=PreparationSession, status_code=202)
    async def execute(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationAction)
        return public(await run_in_threadpool(lambda:
            repo().queue_execution(
                sid, uid, parsed.expected_revision, allow_partial=parsed.allow_partial
            )
        ))

    @router.post("/{sid}/cancel", response_model=PreparationSession)
    async def cancel(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationAction)
        return public(await run_in_threadpool(lambda: repo().cancel(sid, uid, parsed.expected_revision)))

    @router.post("/{sid}/retry", response_model=PreparationSession, status_code=202)
    async def retry(sid: str, request: Request):
        uid = await run_in_threadpool(owner, request)
        parsed = await body(request, PreparationAction)
        return public(await run_in_threadpool(lambda:
            repo().retry(
                sid,
                uid,
                parsed.expected_revision,
                request.headers.get("Idempotency-Key"),
            )
        ))

    app.include_router(router)
