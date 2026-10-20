"""FastAPI entry point. Importing creates no network activity or training jobs."""

import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from antagonist_contracts import AnalyzeRequest, AnalysisResponse
from antagonist_ml.inference.grounding import EXAMPLE
from antagonist_ml.examples import series_examples
from .catalog import CATALOG
from .errors import DependencyUnavailable
from .logger import add_request_logging, setup_logging
from .orchestration.analysis_pipeline import AnalysisPipeline

LOGGER = logging.getLogger(__name__)


def create_app(pipeline: AnalysisPipeline | None = None) -> FastAPI:
    app = FastAPI(title="The Antagonist", version="0.1.0")
    app.state.pipeline = pipeline if pipeline is not None else AnalysisPipeline()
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
        result = app.state.pipeline.analyze(EXAMPLE).claim_results[0]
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
    def analyze(request: AnalyzeRequest):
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
                        "message": "Only one claim at a time is supported.",
                    }
                },
            )
        return app.state.pipeline.analyze(
            request.text,
            reference_date=request.reference_date,
            time_zone=request.time_zone,
        )

    return app


setup_logging("api")
app = create_app()
