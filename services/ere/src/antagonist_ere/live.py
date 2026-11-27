"""On-demand ERE API; the argument adapter opts into the default window."""

import asyncio
import logging
from datetime import date, datetime
from os import environ
from time import perf_counter
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
from starlette.concurrency import run_in_threadpool

LOGGER = logging.getLogger(__name__)
SeriesID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,80}$")]


class LiveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target: SeriesID
    predictor: SeriesID
    start: date = date(2000, 1, 1)
    end: date | None = None

    @model_validator(mode="after")
    def validate_interval(self):
        if self.end is not None and self.end < self.start:
            raise ValueError("The end date cannot precede the start date.")
        return self


class LiveResponse(BaseModel):
    status: Literal["completed", "unsupported", "unavailable", "error"]
    code: str
    message: str
    result: dict | None = None


DEFAULT_ACQUISITION_SECONDS = 8
# The caller's ERE_TIMEOUT_SECONDS (API side, at most 120) should exceed this.
MAX_ACQUISITION_SECONDS = 110


def acquisition_timeout_from_env(value):
    """Parse ERE_ACQUISITION_TIMEOUT_SECONDS; blank or unset keeps the default."""
    if value is None or not value.strip():
        return DEFAULT_ACQUISITION_SECONDS
    try:
        seconds = float(value)
    except ValueError:
        raise ValueError("ERE_ACQUISITION_TIMEOUT_SECONDS must be a number of seconds") from None
    if not 0 < seconds <= MAX_ACQUISITION_SECONDS:
        raise ValueError(
            f"ERE_ACQUISITION_TIMEOUT_SECONDS must be greater than zero and at most {MAX_ACQUISITION_SECONDS}"
        )
    return seconds


def add_live_routes(app, *, api_key=None, transport=None, today=None, acquisition_timeout=None):
    key = (environ.get("FRED_API_KEY", "") if api_key is None else api_key).strip()
    acquisition_timeout = (
        acquisition_timeout_from_env(environ.get("ERE_ACQUISITION_TIMEOUT_SECONDS"))
        if acquisition_timeout is None else acquisition_timeout
    )
    if key:
        from antagonist_ml.catalog import CATALOG
        from antagonist_ml.ere.errors import EREDataError
        from antagonist_ml.ere.history import SnapshotError
        from antagonist_ml.ere.live import (
            complete_window,
            fetch_histories,
            fit_histories,
            resolve_variables,
        )

        fred_tz = ZoneInfo("America/Chicago")
        today = today or (lambda: datetime.now(fred_tz).date())
    slots = asyncio.Semaphore(2)

    @app.get("/api/v2/ready")
    def ready():
        return JSONResponse(
            status_code=200 if key else 503,
            content={"ready": bool(key), "mode": "on_demand", **(
                {} if key else {"code": "fred_unconfigured"}
            )},
        )

    @app.post("/api/v2/relationships/analyze", response_model=LiveResponse)
    async def analyze(request: LiveRequest):
        def respond(status, code, message, *, result=None, http_status=200):
            LOGGER.info("ere_live_analysis_completed", extra={
                "status": status, "code": code, "target": request.target,
                "predictor": request.predictor, "elapsed_ms": round((perf_counter() - started) * 1000, 1),
            })
            envelope = LiveResponse(status=status, code=code, message=message, result=result)
            return JSONResponse(status_code=http_status, content=envelope.model_dump(mode="json"))

        started = perf_counter()
        if not key:
            return respond("unavailable", "fred_unconfigured", "On-demand ERE requires a FRED credential.", http_status=503)
        if slots.locked():
            return respond("unavailable", "busy", "On-demand ERE is at capacity.", http_status=503)
        async with slots:
            try:
                variables, frequency = resolve_variables(CATALOG["series"], request.target, request.predictor)
                vintage = today()
                start, end = complete_window(request.start, request.end, vintage, frequency)
                histories = await fetch_histories(
                    variables, start=start, end=end, vintage=vintage, api_key=key, transport=transport,
                    timeout=acquisition_timeout,
                )
                report = await run_in_threadpool(fit_histories, histories, variables, frequency=frequency)
            except EREDataError as exc:
                return respond("unsupported", exc.code, str(exc))
            except SnapshotError as exc:
                timeout = exc.code == "acquisition_timeout"
                return respond("error", exc.code, str(exc), http_status=504 if timeout else 502)

        return respond(
            "completed", "diagnostic_completed",
            "In-sample predictor selection; predictor retention does not establish a causal effect.",
            result={
                **report, "frequency": frequency, "data_vintage": vintage.isoformat(),
                "requested_window": request.model_dump(mode="json", include={"start", "end"}),
                "acquisition_window": {"start": start.isoformat(), "end": end.isoformat()},
                "variables": [
                    {"variable": name, **variable._asdict()} for name, variable in variables.items()
                ],
            },
        )
