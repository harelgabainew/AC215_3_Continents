"""Authenticated discussion job endpoints, independent of the analysis route."""
import json
import logging
from threading import Lock

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from antagonist_contracts import (
    DiscussionCapabilities,
    DiscussionJob,
    DiscussionRequest,
)

from ..auth import AuthError
from ..jobs.repository import JobError, public
from ..jobs.runtime import repository_from_settings
from ..jobs.settings import DiscussionSettings
from ..jobs.storage import StoreUnavailable

LOGGER = logging.getLogger(__name__)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def install_discussion_routes(app, *, settings=None, repository=None):
    settings = settings or DiscussionSettings.from_env()
    app.state.discussion_settings = settings
    app.state.discussion_repository = repository
    store_lock = Lock()
    router = APIRouter(prefix="/api/v1/discussions", tags=["discussions"])

    def repo():
        if app.state.discussion_repository is None:
            with store_lock:
                if app.state.discussion_repository is None:
                    app.state.discussion_repository = repository_from_settings(settings)
        return app.state.discussion_repository

    def owner(request):
        if not settings.enabled:
            raise JobError("DISCUSSION_DISABLED", 503)
        authenticator = request.app.state.authenticator
        if authenticator.enabled:
            claims = authenticator.check(request.headers.get("authorization"))
            return claims["sub"]
        if settings.store == "sqlite" and settings.development_uid:
            return settings.development_uid
        raise AuthError(503, "AUTH_REQUIRED", "Discussion authentication is not configured.", "discussion_auth_required")

    @app.exception_handler(JobError)
    async def job_error(_request, exc):
        return JSONResponse(status_code=exc.status, content={"error": {"code": exc.code, "message": "The discussion request could not be completed."}}, headers={"Retry-After": "30"} if exc.status == 429 else None)

    @app.exception_handler(StoreUnavailable)
    async def store_error(_request, _exc):
        return JSONResponse(status_code=503, content={"error": {"code": "DISCUSSION_UNAVAILABLE", "message": "Discussion storage or dispatch is unavailable."}})

    @router.get("/capabilities", response_model=DiscussionCapabilities)
    def capabilities(request: Request):
        if request.app.state.authenticator.enabled:
            request.app.state.authenticator.check(request.headers.get("authorization"))
        configured = request.app.state.authenticator.enabled or (settings.store == "sqlite" and bool(settings.development_uid))
        enabled = settings.enabled and configured
        return DiscussionCapabilities(enabled=enabled, synthesis_enabled=enabled and settings.synthesis_enabled, reason=None if enabled else "disabled" if not settings.enabled else "authentication_required")

    @router.post("", response_model=DiscussionJob, status_code=202)
    async def create(request: Request):
        uid = owner(request)
        declared = request.headers.get("content-length")
        if declared is not None:
            try:
                length = int(declared)
            except ValueError:
                raise JobError("INVALID_CONTENT_LENGTH", 422) from None
            if length < 0 or length > 100000:
                raise JobError("INPUT_TOO_LARGE", 413)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 100000:
                raise JobError("INPUT_TOO_LARGE", 413)
            body.extend(chunk)
        try:
            payload = json.loads(body, object_pairs_hook=unique_object, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
            parsed = DiscussionRequest.model_validate(payload)
        except (ValueError, ValidationError, UnicodeDecodeError, RecursionError):
            raise JobError("INVALID_DISCUSSION", 422) from None
        # Outbox persists atomically with creation. The dispatcher may be temporarily offline.
        job = repo().create(uid, parsed, request.headers.get("Idempotency-Key"))
        LOGGER.info("discussion_submission_accepted", extra={"job_id": job.job_id, "input_revision": job.input_revision, "status": job.status, "source_count": len(parsed.sources)})
        return job

    @router.get("/{job_id}", response_model=DiscussionJob)
    def get(job_id: str, request: Request):
        uid = owner(request)
        return public(repo().get(job_id, uid))

    @router.post("/{job_id}/cancel", response_model=DiscussionJob)
    def cancel(job_id: str, request: Request):
        uid = owner(request)
        return repo().cancel(job_id, uid)

    app.include_router(router)
