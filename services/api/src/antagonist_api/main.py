"""FastAPI entry point. Importing creates no network activity or training jobs."""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from antagonist_contracts import AnalyzeRequest, AnalysisResponse
from antagonist_ml.inference.grounding import EXAMPLE
from antagonist_ml.examples import series_examples
from .catalog import CATALOG
from .errors import DependencyUnavailable
from .orchestration.analysis_pipeline import AnalysisPipeline


def create_app(pipeline: AnalysisPipeline | None = None) -> FastAPI:
    app = FastAPI(title="The Antagonist", version="0.1.0")
    app.state.pipeline = pipeline if pipeline is not None else AnalysisPipeline()

    @app.exception_handler(DependencyUnavailable)
    async def unavailable(_request, exc):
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


app = create_app()
