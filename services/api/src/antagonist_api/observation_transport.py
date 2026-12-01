"""FRED response adapter for the shared absolute-deadline HTTP transport."""

from time import monotonic

import httpx

from .bounded_http import HTTPInterrupted, HTTPStatusFailure, exchange
from .errors import DependencyUnavailable


def get(url, *, params, timeout, cancel_event=None):
    try:
        result = exchange("GET", url, params=params, deadline=monotonic() + timeout,
            cancel_event=cancel_event, max_bytes=2_000_000, error_body_limit=65536)
        status, content, headers = result.status, result.data, result.headers
    except HTTPStatusFailure as exc:
        # The narrowly recognized ALFRED error needs its bounded JSON body.
        status, content, headers = exc.status, exc.data, {}
    except HTTPInterrupted as exc:
        reasons = {"cancelled": "cancelled", "deadline": "deadline exceeded",
            "response_size": "response size exceeded"}
        raise DependencyUnavailable("Observation acquisition " + reasons[exc.code] + ".") from None
    # exchange() returns decoded bytes. Keeping the wire encoding would make
    # httpx decode gzip a second time when adapting the response for FRED.
    headers = {k: v for k, v in headers.items()
        if k.lower() not in {"content-encoding", "content-length", "transfer-encoding"}}
    return httpx.Response(status, content=content, headers=headers,
        request=httpx.Request("GET", url))
