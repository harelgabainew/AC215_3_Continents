"""FastAPI entry point. Importing creates no network activity or training jobs."""

import asyncio
import logging
import os
from threading import Event

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from antagonist_contracts import AnalysisResponse, AnalyzeRequest
from antagonist_ml.examples import series_examples

from .auth import Authenticator, AuthError, AuthSettings
from .catalog import CATALOG
from .errors import DependencyUnavailable
from .logger import REQUEST_ID_HEADER, add_request_logging, setup_logging
from .orchestration.argument_pipeline import ArgumentPipeline

EXAMPLE = "The U.S. unemployment rate increased from May 2024 to June 2024."
LOGGER = logging.getLogger(__name__)


def cors_origins(env=None):
    """CORS_ALLOWED_ORIGINS: comma-separated browser origins allowed to call the API directly."""
    env = os.environ if env is None else env
    return [origin.strip().rstrip("/") for origin in (env.get("CORS_ALLOWED_ORIGINS") or "").split(",") if origin.strip()]


def create_app(
    pipeline: ArgumentPipeline | None = None,
    *,
    authenticator: Authenticator | None = None,
    allowed_origins: list[str] | None = None,
    discussion_settings=None,
    discussion_repository=None,
    preparation_repository=None,
    preparation_enabled=None,
    rate_limiter=None,
) -> FastAPI:
    from antagonist_ml.inference.confidence import minimum_probability
    minimum_probability()  # Reject invalid policy before admitting requests.
    app = FastAPI(title="The Antagonist", version="0.1.0")
    app.state.pipeline = pipeline if pipeline is not None else ArgumentPipeline()
    # AUTH_MODE=firebase verifies Google sign-in and applies AUTH_ACCESS_POLICY.
    # Health remains public; unset AUTH_MODE preserves local development behavior.
    app.state.authenticator = (
        authenticator if authenticator is not None else Authenticator(AuthSettings.from_env())
    )
    if authenticator is None and (os.getenv("K_SERVICE") or os.getenv("FUNCTION_TARGET")) and not app.state.authenticator.settings.mode:
        raise ValueError("Hosted API requires AUTH_MODE=firebase")
    from .rate_limit import install_rate_limit
    install_rate_limit(app, limiter=rate_limiter)
    add_request_logging(app, frozenset({"/api/v1/health", "/api/v1/ready"}))
    from .routes.preparations import install_preparation_routes
    install_preparation_routes(app, repository=preparation_repository, enabled=preparation_enabled, settings=discussion_settings)
    origins = cors_origins() if allowed_origins is None else allowed_origins
    if origins:
        # Bearer tokens, not cookies, so credentials stay off.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=["GET", "POST"],
            allow_headers=["Authorization", "Content-Type", REQUEST_ID_HEADER, "Idempotency-Key"],
            expose_headers=[REQUEST_ID_HEADER, "Retry-After"],
            max_age=600,
        )

    def require_user(request: Request):
        claims = request.app.state.authenticator.check(request.headers.get("authorization"))
        if claims is not None:
            request.state.user_id = claims["sub"]
        return claims

    @app.exception_handler(AuthError)
    async def auth_failed(_request, exc):
        # The reason is a fixed code; token text and emails are never logged.
        LOGGER.warning("auth_rejected", extra={"status_code": exc.status, "reason": exc.reason})
        headers = {"WWW-Authenticate": 'Bearer error="invalid_token"'} if exc.status == 401 else None
        return JSONResponse(
            status_code=exc.status,
            content={"error": {"code": exc.code, "message": exc.message}},
            headers=headers,
        )

    @app.exception_handler(DependencyUnavailable)
    async def unavailable(_request, exc):
        # Messages are written to be safe to show and log (see errors.py).
        LOGGER.error("dependency_unavailable", extra={"reason": str(exc)})
        return JSONResponse(
            status_code=503,
            content={"error": {"code": "DEPENDENCY_UNAVAILABLE", "message": str(exc)}},
        )

    @app.get("/api/v1/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/v1/ready", dependencies=[Depends(require_user)])
    def ready():
        # A complete small probe checks the actual index, interpreter and FRED client.
        response = app.state.pipeline.analyze(EXAMPLE)
        if not response.claim_results:
            return JSONResponse(
                status_code=503,
                content={
                    "ready": False,
                    "mode": "live",
                    "reason": "No claim could be verified.",
                },
            )
        result = response.claim_results[0]
        if result.verdict not in ("SUPPORTED", "REFUTED"):
            LOGGER.warning(
                "not_ready",
                extra={"verdict": result.verdict, "reason": result.explanation},
            )
            return JSONResponse(
                status_code=503,
                content={"ready": False, "mode": "live", "reason": result.explanation},
            )
        return {
            "ready": True,
            "mode": "live",
            "series_count": len(CATALOG["series"]),
            "natural_language_series": [
                key for key, meta in CATALOG["series"].items() if meta.get("aliases")
            ],
        }

    @app.get("/api/v1/examples", dependencies=[Depends(require_user)])
    def examples():
        return {
            "catalog_version": CATALOG["metadata_version"],
            "series": series_examples(),
        }

    @app.post("/api/v1/analyze", response_model=AnalysisResponse, dependencies=[Depends(require_user)])
    async def analyze(request: AnalyzeRequest, http_request: Request):
        if request.input_type != "single_claim":
            LOGGER.info(
                "analysis_rejected",
                extra={"input_type": request.input_type, "reason": "unsupported_input"},
            )
            return JSONResponse(
                status_code=501,
                content={
                    "error": {
                        "code": "UNSUPPORTED_INPUT",
                        "message": "Submit one person's argument. Multi-person discussions are not supported.",
                    }
                },
            )
        cancel = Event()
        options = dict(
            reference_date=request.reference_date, time_zone=request.time_zone
        )
        if isinstance(app.state.pipeline, ArgumentPipeline):
            options["cancel_event"] = cancel
        task = asyncio.create_task(
            asyncio.to_thread(app.state.pipeline.analyze, request.text, **options)
        )
        try:
            async with asyncio.timeout(310):
                while True:
                    done, _ = await asyncio.wait({task}, timeout=0.2)
                    if done:
                        return task.result()
                    if await http_request.is_disconnected():
                        cancel.set()
                        return JSONResponse(
                            status_code=499,
                            content={
                                "error": {
                                    "code": "CANCELLED",
                                    "message": "Analysis cancelled.",
                                }
                            },
                        )
        except TimeoutError:
            raise DependencyUnavailable(
                "The argument analysis time budget was exceeded. Try a shorter argument."
            ) from None
        finally:
            if not task.done():
                cancel.set()
                # A running provider read has its own bounded timeout. Retrieve its
                # eventual exception; never keep issuing calls after cancellation.
                task.add_done_callback(
                    lambda completed: (
                        completed.exception() if not completed.cancelled() else None
                    )
                )

    from .routes.discussions import install_discussion_routes
    install_discussion_routes(app, settings=discussion_settings, repository=discussion_repository)
    return app


setup_logging("api")
app = create_app()
