"""Versioned multi-predictor endpoint; v1/v2 remain available for compatibility."""
import asyncio
import hashlib
import json
import logging
from datetime import datetime
from os import environ
from time import perf_counter
from zoneinfo import ZoneInfo

from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from starlette.concurrency import run_in_threadpool

from antagonist_contracts.ere_model import EREModelResponse, SeriesID

from .live import acquisition_timeout_from_env

LOGGER = logging.getLogger(__name__)

class ModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target: SeriesID
    predictors: list[SeriesID] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def distinct(self):
        if self.target in self.predictors or len(set(self.predictors)) != len(self.predictors):
            raise ValueError("Supply distinct predictor and target series")
        return self


def add_model_routes(app, *, api_key=None, transport=None, today=None):
    key = (environ.get("FRED_API_KEY", "") if api_key is None else api_key).strip()
    acquisition_timeout = acquisition_timeout_from_env(environ.get("ERE_ACQUISITION_TIMEOUT_SECONDS"))
    slots = asyncio.Semaphore(2)
    if key:
        from antagonist_ml.catalog import CATALOG
        from antagonist_ml.ere.errors import EREDataError
        from antagonist_ml.ere.history import SnapshotError
        from antagonist_ml.ere.live import complete_window, fetch_histories
        from antagonist_ml.ere.multivariate import (
            fit_histories,
            resolve_variables,
            summarize,
        )
        today = today or (lambda: datetime.now(ZoneInfo("America/Chicago")).date())

    @app.get("/api/v3/ready")
    def ready():
        return JSONResponse(status_code=200 if key else 503, content={
            "ready": bool(key), "mode": "model_context", "schema_version": "ere-service-3.0",
            "max_predictors": 3, "code": "configured" if key else "fred_unconfigured"})

    @app.post("/api/v3/relationships/analyze", response_model=EREModelResponse)
    async def analyze(request: ModelRequest):
        started = perf_counter()
        stages = {}
        def respond(status, code, message, *, result=None, http_status=200):
            envelope = EREModelResponse(status=status, code=code, message=message, result=result)
            LOGGER.info("ere_model_completed", extra={"target": request.target,
                "predictors": request.predictors, "route": "v3", "status": status,
                "reason_code": code, "duration_ms": round((perf_counter()-started)*1000, 2),
                **stages})
            return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))
        if not key:
            return respond("unavailable", "fred_unconfigured", "ERE requires a FRED credential.", http_status=503)
        if slots.locked():
            return respond("unavailable", "busy", "ERE model capacity is busy.", http_status=503)
        async with slots:
            try:
                variables, frequency = resolve_variables(CATALOG["series"], request.target, request.predictors)
                vintage = today()
                start, end = complete_window(datetime(2000, 1, 1).date(), None, vintage, frequency)
                stage = perf_counter()
                histories = await fetch_histories(variables, start=start, end=end, vintage=vintage,
                    api_key=key, transport=transport, timeout=acquisition_timeout)
                stages["acquisition_ms"] = round((perf_counter()-stage)*1000, 2)
                stages["observations"] = sum(len(v) for v in histories.values())
                input_digest = hashlib.sha256(json.dumps(histories, sort_keys=True).encode()).hexdigest()
                stage = perf_counter()
                report = await run_in_threadpool(fit_histories, histories, variables, frequency=frequency)
                report["input_sha256"] = input_digest
                report["data_vintage"] = vintage.isoformat()
                report["series"] = {name: variable._asdict() for name, variable in variables.items()}
                stages["fit_ms"] = round((perf_counter()-stage)*1000, 2)
                stages["input_sha256"] = input_digest
                result = summarize(report, variables, frequency=frequency, vintage=vintage)
                return respond("completed", "diagnostic_completed",
                    "In-sample model context; signed quantities concern transformed model inputs, not causal effects or correlation.", result=result)
            except EREDataError as exc:
                return respond("unsupported", exc.code, str(exc))
            except SnapshotError as exc:
                return respond("error", exc.code, str(exc), http_status=504 if exc.code == "acquisition_timeout" else 502)
            except (ValueError, TypeError, KeyError, ArithmeticError):
                return respond("error", "invalid_fit", "The model result could not be validated.", http_status=502)
