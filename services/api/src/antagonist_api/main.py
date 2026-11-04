"""FastAPI entry point. Importing creates no network activity or training jobs."""

import logging
import asyncio
from threading import Event

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from antagonist_contracts import AnalyzeRequest, AnalysisResponse

EXAMPLE = "The U.S. unemployment rate increased from May 2024 to June 2024."
from antagonist_ml.examples import series_examples
from .catalog import CATALOG
from .errors import DependencyUnavailable
from .logger import add_request_logging, setup_logging
from .orchestration.argument_pipeline import ArgumentPipeline

LOGGER = logging.getLogger(__name__)


def create_app(pipeline: ArgumentPipeline | None = None) -> FastAPI:
    app = FastAPI(title="The Antagonist", version="0.1.0")
    app.state.pipeline = pipeline if pipeline is not None else ArgumentPipeline()
    add_request_logging(app, frozenset({"/api/v1/health", "/api/v1/ready"}))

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

    @app.get("/api/v1/ready")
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

    @app.get("/api/v1/examples")
    def examples():
        return {
            "catalog_version": CATALOG["metadata_version"],
            "series": series_examples(),
        }

    @app.post("/api/v1/analyze", response_model=AnalysisResponse)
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

    return app


setup_logging("api")
app = create_app()
