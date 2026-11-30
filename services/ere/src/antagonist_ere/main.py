"""Serve on-demand ERE predictor selection fitted from fresh FRED histories."""

import asyncio
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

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


def create_app(*, fred_api_key=None, fred_transport=None, today=None):
    """Without a FRED key the service stays live but not ready."""
    app = FastAPI(title="Antagonist ERE diagnostic", version="0.2.0")
    app.add_middleware(BoundedBody)

    @app.middleware("http")
    async def no_store(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    # Outermost: accepts a safe caller X-Request-ID (the API forwards its own) or
    # generates one, and logs one line per request, including 408/413 refusals.
    add_request_logging(app, frozenset({"/api/v1/health", "/api/v2/ready"}))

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

    add_live_routes(app, api_key=fred_api_key, transport=fred_transport, today=today)
    return app


# Before create_app so any import-time log line is JSON.
setup_logging("ere")
app = create_app()
