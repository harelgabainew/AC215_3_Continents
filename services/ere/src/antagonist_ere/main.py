"""Serve frozen v1 and standalone on-demand v2 ERE diagnostics."""

import asyncio
import logging
import os
from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from antagonist_contracts.ere import ERERequest, EREResponse, ERESelectionResult
from antagonist_ml.ere.artifacts import BundleError, load_bundle

from .live import add_live_routes
from .logger import add_request_logging, setup_logging

# No raw input, query strings, caller headers, credentials or file paths in logs.
LOGGER = logging.getLogger(__name__)
MAX_BODY_BYTES = 32_768
BODY_READ_SECONDS = 10


class BoundedBody:
    """Bound JSON acquisition before FastAPI buffers/validates the request."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        body = bytearray()
        try:
            async with asyncio.timeout(BODY_READ_SECONDS):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > MAX_BODY_BYTES:
                        response = JSONResponse(
                            status_code=413,
                            content={"error": {"code": "request_too_large", "message": "The diagnostic request exceeds its size limit."}},
                        )
                        return await response(scope, receive, send)
                    body.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            response = JSONResponse(
                status_code=408,
                content={"error": {"code": "request_timeout", "message": "The diagnostic request body was not received in time."}},
            )
            return await response(scope, receive, send)
        delivered = False

        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        return await self.app(scope, replay, send)


def _decimal(value):
    """Finite model estimates travel as decimal strings, not exact observations."""
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError("Non-finite diagnostic estimate")
    return format(number, "f")


def _result(bundle):
    report, profile = bundle.report, bundle.profile
    transforms = {row["variable"]: row["transformation"] for row in report["adf"]}

    def metric(variable):
        return {"series_id": profile["series"][variable], "transform": transforms[variable]}

    target, predictor = report["target"], report["claim_predictor"]
    if metric(target) != {"series_id": "UNRATE", "transform": "level"} or metric(predictor) != {
        "series_id": "CPIAUCSL", "transform": "monthly_percentage_change"
    }:
        raise ValueError("Pilot transformation mismatch")
    return ERESelectionResult(
        profile_id=report["profile_id"],
        run_id=bundle.manifest["run_id"],
        snapshot_id=report["snapshot_id"],
        report_sha256=bundle.report_sha256,
        data_vintage=report["data_vintage"],
        method_version=report["method_version"],
        target=metric(target),
        predictor=metric(predictor),
        target_variable=target,
        predictor_variable=predictor,
        sample={key: report["sample"][key] for key in ("start", "end", "nobs")},
        selected_lags=report["selected_lags"],
        predictor_retained=report["claim_predictor_retained"],
        controls=[
            {"variable": variable, "metric": metric(variable)}
            for variable in report["variables"] if variable not in (target, predictor)
        ],
        retained_predictors=report["retained_predictors"],
        selection_history=[
            {"removed": step["removed"], "bic": _decimal(step["bic"]), "nobs": step["nobs"]}
            for step in report["selection_history"]
        ],
        bic=_decimal(report["bic"]),
        limitations=report["limitations"],
    )


def create_app(*, artifact_dir=None, loader=load_bundle, fred_api_key=None, fred_transport=None, today=None):
    """Load one approved directory once; invalid bundles keep readiness false.

    Directory paths come only from deployment configuration, never requests.
    Replacing the mounted bundle requires a service restart and revalidation.
    """
    app = FastAPI(title="Antagonist ERE diagnostic", version="0.1.0")
    app.add_middleware(BoundedBody)
    configured = artifact_dir if artifact_dir is not None else os.environ.get("ERE_ARTIFACT_DIR", "")
    result = None
    unavailable_code = "artifact_unconfigured"
    if configured:
        try:
            result = _result(loader(configured))
        except BundleError as exc:
            unavailable_code = exc.code
        except (ValueError, TypeError, KeyError, ValidationError):
            unavailable_code = "invalid_artifact"
    app.state.result = result
    app.state.unavailable_code = unavailable_code
    if result is not None:
        LOGGER.info("ere_bundle_loaded", extra={
            "profile_id": result.profile_id, "run_id": result.run_id,
            "report_sha256": result.report_sha256,
        })
    else:
        # The code only: the configured directory is deployment detail.
        LOGGER.log(logging.WARNING if not configured else logging.ERROR,
                   "ere_bundle_unavailable", extra={"code": unavailable_code})

    @app.middleware("http")
    async def no_store(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    # Outermost: accepts a safe caller X-Request-ID (the API forwards its own) or
    # generates one, and logs one line per request, including 408/413 refusals.
    add_request_logging(app, frozenset({"/api/v1/health", "/api/v1/ready"}))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request, exc):
        # Error count only; validation details echo submitted values.
        LOGGER.warning("ere_request_invalid", extra={"error_count": len(exc.errors())})
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "invalid_request", "message": "Provide a valid typed diagnostic request; see the service schema."}},
        )

    @app.get("/api/v1/health")
    def health():
        return {"status": "ok", "service": "ere"}

    @app.get("/api/v1/ready")
    def ready():
        if result is None:
            return JSONResponse(status_code=503, content={"ready": False, "code": unavailable_code})
        return {"ready": True, "profile_id": result.profile_id, "run_id": result.run_id,
                "report_sha256": result.report_sha256, "mode": "frozen_diagnostic"}

    @app.get("/api/v1/capabilities")
    def capabilities():
        return {
            "schema_version": "ere-service-1.0",
            "ready": result is not None,
            "operations": ["predictor_selection"],
            "forecast_available": False,
            "causal_identification_available": False,
            "profiles": [] if result is None else [{
                "profile_id": result.profile_id,
                "target": result.target.model_dump(mode="json"),
                "predictor": result.predictor.model_dump(mode="json"),
                "sample": result.sample.model_dump(mode="json"),
                "report_sha256": result.report_sha256,
                "evaluation_mode": "in_sample",
                "context_only": True,
                "experimental": True,
            }],
        }

    @app.post("/api/v1/relationships/analyze", response_model=EREResponse)
    def analyze(request: ERERequest):
        identity = {key: getattr(request, key) for key in (
            "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id"
        )}

        def respond(status, code, message, *, payload=None, http_status=200):
            LOGGER.log(
                logging.WARNING if status == "unavailable" else logging.INFO,
                "ere_analysis_completed",
                extra={"analysis_id": request.analysis_id, "link_id": request.link_id,
                       "profile_id": request.profile_id, "status": status, "code": code},
            )
            envelope = EREResponse(**identity, status=status, code=code, message=message, result=payload)
            return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))

        if result is None:
            return respond("unavailable", unavailable_code, "No validated diagnostic artifact is available.", http_status=503)
        if request.profile_id != result.profile_id:
            return respond("unsupported", "profile_not_available", "This profile has no loaded diagnostic report.")
        if request.target != result.target or request.predictor != result.predictor:
            return respond("unsupported", "metric_mismatch", "This report requires monthly CPI percentage change predicting the unemployment-rate level, in that direction.")
        if request.claim_window.start < result.sample.start or request.claim_window.end > result.sample.end:
            return respond("unsupported", "period_out_of_scope", "The claim window lies outside the fitted diagnostic sample.")
        return respond(
            "completed", "diagnostic_completed",
            "Frozen in-sample statistical context; this does not establish causation or an effect in the submitted period.",
            payload=result,
        )

    add_live_routes(app, api_key=fred_api_key, transport=fred_transport, today=today)
    from .model import add_model_routes
    add_model_routes(app, api_key=fred_api_key, transport=fred_transport, today=today)
    return app


# Before create_app so the import-time bundle line is JSON.
setup_logging("ere")
app = create_app()
