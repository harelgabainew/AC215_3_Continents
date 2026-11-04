"""Bounded System One adapter, matching the tested SDK 0.7.5 wire protocol.

No credentials or raw requests/responses are logged. A session belongs to one
analysis; no mutable question state is shared between requests.
"""

from contextlib import contextmanager
import json
import logging
import os
from threading import BoundedSemaphore
from time import monotonic
import httpx
from antagonist_ml.inference.argument_prompts import MODEL, picked
from ..errors import DependencyUnavailable

LOGGER = logging.getLogger(__name__)
SLOTS = BoundedSemaphore(3)
MAX_RESPONSE_BYTES = 2_000_000


class JevClient:
    def __init__(self, api_key=None, transport=None, budget_seconds=180):
        self.api_key = api_key if api_key is not None else os.getenv("JEV_API_KEY", "")
        self.transport = transport
        self.budget_seconds = budget_seconds

    @contextmanager
    def session(self):
        if not self.api_key:
            raise DependencyUnavailable(
                "JEV_API_KEY is missing from the server environment."
            )
        if not SLOTS.acquire(blocking=False):
            raise DependencyUnavailable(
                "Argument extraction is busy. Please retry shortly."
            )
        try:
            with httpx.Client(
                transport=self.transport, follow_redirects=False
            ) as client:
                yield JevSession(
                    client, self.api_key, monotonic() + self.budget_seconds
                )
        finally:
            SLOTS.release()


class JevSession:
    def __init__(self, client, key, deadline):
        self.client, self.key, self.deadline = client, key, deadline
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def __call__(self, request, stage):
        started = monotonic()
        remaining = self.deadline - started
        if remaining <= 0 or self.calls >= 64:
            raise DependencyUnavailable(
                "The argument extraction budget was exceeded. Try a shorter argument."
            )
        self.calls += 1
        try:
            # No retries: repeated inference can incur cost and change decisions.
            with self.client.stream(
                "POST",
                "https://api.typesafe.ai/v1/systemone",
                headers={
                    "Authorization": "Bearer " + self.key,
                    "Accept": "application/json",
                },
                json={"model": MODEL, **request},
                timeout=httpx.Timeout(min(30, remaining), connect=min(5, remaining)),
            ) as response:
                response.raise_for_status()
                content = bytearray()
                for chunk in response.iter_bytes():
                    if (
                        monotonic() > self.deadline
                        or len(content) + len(chunk) > MAX_RESPONSE_BYTES
                    ):
                        raise ValueError("Response bound exceeded")
                    content.extend(chunk)
            body = json.loads(content)
            if body.get("model") != MODEL:
                raise ValueError("Model identity mismatch")
            picked(body, request)
            usage = body.get("usage", {})
            if not isinstance(usage, dict):
                raise ValueError("Invalid usage")
            for field in ("input_tokens", "output_tokens"):
                amount = usage.get(field, 0)
                if type(amount) is not int or amount < 0:
                    raise ValueError("Invalid usage count")
                setattr(self, field, getattr(self, field) + amount)
            LOGGER.info(
                "jev_stage_completed",
                extra={
                    "stage": stage,
                    "model": MODEL,
                    "duration_ms": round((monotonic() - started) * 1000),
                    "call_count": self.calls,
                    "input_tokens": self.input_tokens,
                    "output_tokens": self.output_tokens,
                },
            )
            return body
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            LOGGER.warning("jev_stage_failed", extra={"stage": stage, "model": MODEL})
            raise DependencyUnavailable(
                "Structured argument extraction failed or returned an incompatible response. Please retry."
            ) from None
