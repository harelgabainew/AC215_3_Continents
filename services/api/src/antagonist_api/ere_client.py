"""Bounded report client used after factual gates and exact metric mapping."""

import asyncio
import logging
from time import monotonic
from urllib.parse import urlsplit

import httpx
from pydantic import ValidationError

from antagonist_contracts import ERERequest, EREResponse
from antagonist_contracts.ere import (
    EREHistoricalAssessment,
    EREHistoricalRequest,
    EREHistoricalResponse,
)
from antagonist_contracts.ere_model import (
    EREModelAssessment,
    EREModelRequest,
    EREModelResponse,
)

from .id_tokens import (
    AUTH_MODES,
    METADATA_IDENTITY_URL,
    CredentialsUnavailable,
    accept_token,
    cache_seconds,
)
from .logger import REQUEST_ID_HEADER, correlation_id_ctx

LOGGER = logging.getLogger(__name__)
REFERENCE_FIELDS = ("analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id")
DEFAULT_TIMEOUT_SECONDS = 10
# Cloud Run cold starts and fresh FRED acquisition can exceed the local default.
# The ceiling keeps the optional ERE stage well inside the analysis deadline.
MAX_TIMEOUT_SECONDS = 120


def timeout_from_env(value):
    """Parse ERE_TIMEOUT_SECONDS; blank or unset keeps the default."""
    if value is None or not value.strip():
        return DEFAULT_TIMEOUT_SECONDS
    try:
        return float(value)
    except ValueError:
        raise ValueError("ERE_TIMEOUT_SECONDS must be a number of seconds") from None


def _outcome(request, status, code, message):
    if isinstance(request, EREModelRequest):
        return EREModelResponse(status=status, code=code, message=message)
    if isinstance(request, EREHistoricalRequest):
        return EREHistoricalResponse(status=status, code=code, message=message)
    return EREResponse(**{field: getattr(request, field) for field in REFERENCE_FIELDS},
                       status=status, code=code, message=message)


class EREClient:
    def __init__(self, base_url=None, *, transport=None, timeout=DEFAULT_TIMEOUT_SECONDS, clock=monotonic, auth=None, on_demand=False, model_context=False):
        if not 0 < timeout <= MAX_TIMEOUT_SECONDS:
            raise ValueError(f"ERE timeout must be greater than zero and at most {MAX_TIMEOUT_SECONDS} seconds")
        if auth and auth not in AUTH_MODES:
            raise ValueError("ERE auth must be blank or google-id-token")
        if auth and base_url and urlsplit(base_url).scheme != "https":
            raise ValueError("ERE ID-token authentication requires an HTTPS service origin")
        if base_url:
            parsed = urlsplit(base_url)
            if (parsed.scheme not in ("http", "https") or not parsed.hostname
                    or parsed.username or parsed.password or parsed.query or parsed.fragment
                    or parsed.path not in ("", "/")):
                raise ValueError("Configure an HTTP service origin without credentials, query or path")
        self.base_url = base_url.rstrip("/") if base_url else None
        self.transport, self.timeout, self.clock = transport, timeout, clock
        self.auth = auth or None
        self.on_demand = on_demand
        self.model_context = model_context
        # (token, monotonic refresh time). Replaced as one tuple, so concurrent
        # callers at worst refresh twice; no lock is bound to a single event loop.
        self._token_cache = None

    async def _identity_token(self, client, remaining):
        """Return a cached or freshly fetched Cloud Run ID token whose audience is the ERE origin."""
        cached = self._token_cache
        if cached is not None and self.clock() < cached[1]:
            return cached[0]
        try:
            response = await client.get(
                METADATA_IDENTITY_URL, params={"audience": self.base_url},
                headers={"Metadata-Flavor": "Google"}, timeout=remaining(),
            )
        except httpx.TimeoutException:
            raise
        except httpx.HTTPError as error:
            raise CredentialsUnavailable from error
        # Shared validation and refresh rules (id_tokens.py); this async fetch stays
        # here because it uses the request's AsyncClient and deadline.
        token = accept_token(response)
        self._token_cache = (token, self.clock() + cache_seconds(token))
        return token

    def analyze(self, request: ERERequest | EREHistoricalRequest | EREModelRequest, *, deadline=None, cancel_event=None):
        """Synchronous pipeline boundary; async callers must use analyze_async."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.analyze_async(request, deadline=deadline, cancel_event=cancel_event))
        raise RuntimeError("An event loop is running; await EREClient.analyze_async instead")

    async def analyze_async(self, request: ERERequest | EREHistoricalRequest | EREModelRequest, *, deadline=None, cancel_event=None):
        """Apply one wall-clock deadline and interrupt pending reads on cancellation."""
        started = self.clock()
        deadline = min(deadline, started + self.timeout) if deadline is not None else started + self.timeout
        model_context = isinstance(request, EREModelRequest)
        live = model_context or isinstance(request, EREHistoricalRequest)
        payload = request.model_dump(mode="json", include={"target", "predictors"} if model_context else {"target", "predictor"} if live else None)
        path = f"/api/{'v3' if model_context else 'v2' if live else 'v1'}/relationships/analyze"

        def check_budget():
            if cancel_event is not None and cancel_event.is_set():
                return _outcome(request, "error", "cancelled", "Statistical context was cancelled.")
            if self.clock() >= deadline:
                return _outcome(request, "error", "timeout", "Statistical context exceeded its time budget.")
            return None

        def remaining():
            return max(0.001, min(self.timeout, deadline - self.clock()))

        async def exchange():
            nonlocal http_status
            async with httpx.AsyncClient(transport=self.transport, follow_redirects=False, trust_env=False) as client:
                headers = {"Accept": "application/json"}
                # ERE adopts it as its correlation_id, so one ID spans both services.
                request_id = correlation_id_ctx.get()
                if request_id:
                    headers[REQUEST_ID_HEADER] = request_id
                if self.auth:
                    try:
                        headers["Authorization"] = "Bearer " + await self._identity_token(client, remaining)
                    except CredentialsUnavailable:
                        return _outcome(request, "error", "service_failure", "The statistical context service credentials could not be obtained.")
                    failure = check_budget()
                    if failure is not None:
                        return failure
                async with client.stream(
                    "POST", self.base_url + path,
                    json=payload,
                    headers=headers,
                    timeout=remaining(),
                ) as response:
                    http_status = response.status_code
                    if response.status_code in (401, 403) and self.auth:
                        self._token_cache = None
                    if response.status_code not in ((200, 502, 503, 504) if live else (200, 503)):
                        return _outcome(request, "error", "service_failure", "The statistical context service returned an unexpected response.")
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        failure = check_budget()
                        if failure is not None:
                            return failure
                        raw.extend(chunk)
                        if len(raw) > 262_144:
                            return _outcome(request, "error", "invalid_response", "The statistical context response exceeded its size bound.")
                    failure = check_budget()
                    if failure is not None:
                        return failure
                    if model_context:
                        fitted = EREModelResponse.model_validate_json(raw)
                        if response.status_code != 200 and fitted.status not in ("error", "unavailable"):
                            raise ValueError("Invalid model ERE failure response")
                        return EREModelAssessment(request=request, response=fitted).response
                    if isinstance(request, EREHistoricalRequest):
                        historical = EREHistoricalResponse.model_validate_json(raw)
                        if response.status_code != 200 and historical.status not in ("error", "unavailable"):
                            raise ValueError("Invalid historical ERE failure response")
                        return EREHistoricalAssessment(request=request, response=historical).response
                    response_body = EREResponse.model_validate_json(raw)
                    if any(getattr(response_body, field) != getattr(request, field) for field in REFERENCE_FIELDS):
                        raise ValueError("Response identity mismatch")
                    if response.status_code == 503 and response_body.status not in ("error", "unavailable"):
                        raise ValueError("Invalid unavailable response")
                    if response_body.result is not None:
                        report = response_body.result
                        if (report.target != request.target or report.predictor != request.predictor
                                or report.sample.start > request.claim_window.start
                                or report.sample.end < request.claim_window.end):
                            raise ValueError("Response metric or temporal mismatch")
                    return response_body

        async def wait_for_cancellation():
            while not cancel_event.is_set():
                await asyncio.sleep(0.05)

        result = http_status = None
        operation = watcher = None
        try:
            result = check_budget()
            if result is not None:
                return result
            if not self.base_url:
                result = _outcome(request, "unavailable", "not_configured", "The statistical context service is not configured.")
                return result
            # HTTPX limits individual I/O waits. asyncio.timeout separately caps
            # the entire operation, including a peer that sends occasional chunks.
            async with asyncio.timeout(max(0, deadline - self.clock())):
                operation = asyncio.create_task(exchange())
                if cancel_event is None:
                    result = await operation
                else:
                    watcher = asyncio.create_task(wait_for_cancellation())
                    done, _ = await asyncio.wait({operation, watcher}, return_when=asyncio.FIRST_COMPLETED)
                    if watcher in done:
                        result = _outcome(request, "error", "cancelled", "Statistical context was cancelled.")
                    else:
                        result = await operation
                result = check_budget() or result
        except (TimeoutError, httpx.TimeoutException):
            result = _outcome(request, "error", "timeout", "The statistical context service timed out.")
        except httpx.HTTPError:
            result = _outcome(request, "unavailable", "service_unavailable", "The statistical context service is unavailable.")
        except (ValidationError, ValueError, TypeError):
            result = _outcome(request, "error", "invalid_response", "The statistical context response could not be validated.")
        except asyncio.CancelledError:
            result = _outcome(request, "error", "cancelled", "Statistical context was cancelled.")
            raise
        finally:
            pending = [task for task in (operation, watcher) if task is not None]
            for task in pending:
                if not task.done():
                    task.cancel()
            if pending:
                await asyncio.gather(*pending, return_exceptions=True)
            LOGGER.info("ere_request_completed", extra={
                "analysis_id": request.analysis_id, "link_id": request.link_id,
                "status": result.status if result is not None else "error",
                "reason_code": result.code if result is not None else "internal_error",
                "http_status": http_status, "route": "v3" if model_context else "v2" if live else "v1",
                "duration_ms": round((self.clock() - started) * 1000),
            })
        return result
