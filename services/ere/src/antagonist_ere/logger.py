"""JSON logs with a per-request correlation ID.

Keep identical across services/api, services/rag_api and services/ere; the images
share no package.
Never log submitted claim text (REQ-NFR-004): log `text_fields(...)` instead.
"""

import hashlib
import logging
import os
import re
import time
import uuid
from contextvars import ContextVar
from typing import Any

from fastapi import FastAPI, Request
from pythonjsonlogger import json as jsonlogger

REQUEST_ID_HEADER = "X-Request-ID"
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")

correlation_id_ctx: ContextVar[str | None] = ContextVar(
    "correlation_id", default=None
)


class SafeJsonFormatter(jsonlogger.JsonFormatter):  # type: ignore
    def __init__(self, *args: Any, service: str | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.service = service

    def add_fields(
        self,
        log_data: dict[str, Any],
        record: logging.LogRecord,
        message_dict: dict[str, Any],
    ) -> None:
        super().add_fields(log_data, record, message_dict)
        # Cloud Logging reads `severity` from JSON lines (stderr here); `levelname` stays for
        # existing queries.
        log_data["severity"] = record.levelname
        if self.service is not None:
            log_data["service"] = self.service
        cor_id = correlation_id_ctx.get()
        if cor_id is not None:
            log_data["correlation_id"] = cor_id


def setup_logging(service: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        SafeJsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s", service=service
        )
    )
    root = logging.getLogger()
    root.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    root.handlers.clear()
    root.addHandler(handler)
    # Uvicorn installs text handlers before importing the app; route them through ours.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    # httpx logs each request URL at INFO, and FRED URLs carry the API key.
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)


def text_fields(prefix: str, text: str) -> dict[str, Any]:
    """Loggable stand-ins for user text: a hash to correlate and a length."""
    return {
        f"{prefix}_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        f"{prefix}_chars": len(text),
    }


def elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


def add_request_logging(app: FastAPI, quiet_paths: frozenset[str] = frozenset()) -> None:
    """One `request_completed` line per request; probes in quiet_paths log only on failure."""
    logger = logging.getLogger("request")

    @app.middleware("http")
    async def log_request(request: Request, call_next):
        incoming = request.headers.get(REQUEST_ID_HEADER, "")
        request_id = (
            incoming if _SAFE_REQUEST_ID.fullmatch(incoming) else uuid.uuid4().hex
        )
        token = correlation_id_ctx.set(request_id)
        started = time.perf_counter()
        fields = {"method": request.method, "path": request.url.path}
        try:
            try:
                response = await call_next(request)
            except Exception as error:
                # Logged here so the traceback carries the correlation ID; the
                # framework still turns it into its usual 500.
                logger.exception(
                    "request_failed",
                    extra={
                        **fields,
                        "status_code": 500,
                        "duration_ms": elapsed_ms(started),
                        "error_type": type(error).__name__,
                    },
                )
                raise
            status = response.status_code
            if status >= 500 and status != 501:
                level = logging.ERROR
            elif status >= 400:
                level = logging.WARNING
            elif request.url.path in quiet_paths:
                level = logging.DEBUG
            else:
                level = logging.INFO
            logger.log(
                level,
                "request_completed",
                extra={**fields, "status_code": status, "duration_ms": elapsed_ms(started)},
            )
            response.headers[REQUEST_ID_HEADER] = request_id
            return response
        finally:
            correlation_id_ctx.reset(token)
