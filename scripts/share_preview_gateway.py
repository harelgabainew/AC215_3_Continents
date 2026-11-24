"""Bounded, authenticated bridge for a temporary Sites preview.

Run through the API's locked environment. The token arrives through hidden stdin,
never a command-line argument. This gateway exposes only four application routes.
"""

import argparse
import asyncio
import getpass
import hmac
import json
from collections import deque
from contextlib import suppress
from time import monotonic

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

ROUTES = {
    "/api/v1/health": {"GET", "HEAD"},
    "/api/v1/ready": {"GET"},
    "/api/v1/examples": {"GET"},
    "/api/v1/analyze": {"POST"},
}
MAX_BODY = 65_536
MAX_RESPONSE = 4_194_304


def create_app(token, *, transport=None, clock=monotonic, hourly_limit=20, upstream="http://127.0.0.1:5175"):
    if not isinstance(token, str) or len(token) < 32 or not token.isascii():
        raise ValueError("A preview token of at least 32 ASCII characters is required")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    requests = deque()
    state = {"inflight": 0, "ready": None, "ready_until": 0}
    ready_lock = asyncio.Lock()

    def error(status, code, message):
        return JSONResponse(
            {"error": {"code": code, "message": message}},
            status_code=status,
            headers={"Cache-Control": "no-store"},
        )

    async def fetch(method, path, body):
        async with httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(325, connect=10),
            follow_redirects=False,
            trust_env=False,
        ) as client:
            async with client.stream(
                method,
                upstream.rstrip("/") + path,
                content=body,
                headers={"Accept": "application/json", "Content-Type": "application/json"},
            ) as result:
                if 300 <= result.status_code < 400:
                    raise ValueError("Unexpected upstream redirect")
                chunks = bytearray()
                async for chunk in result.aiter_bytes():
                    chunks.extend(chunk)
                    if len(chunks) > MAX_RESPONSE:
                        raise ValueError("Upstream response exceeded its bound")
                if method != "HEAD":
                    json.loads(chunks)
                headers = {"Cache-Control": "no-store", "Content-Type": "application/json"}
                for name in ("X-Request-ID", "Retry-After"):
                    if result.headers.get(name):
                        headers[name] = result.headers[name]
                return (bytes(chunks), result.status_code, headers)

    async def acquire(method, path, body):
        if path != "/api/v1/ready":
            return await fetch(method, path, body)
        async with ready_lock:
            if state["ready"] and clock() < state["ready_until"]:
                return state["ready"]
            result = await fetch(method, path, body)
            if result[1] == 200:
                state["ready"], state["ready_until"] = result, clock() + 60
            return result

    @app.api_route("/{path:path}", methods=["GET", "HEAD", "POST", "PUT", "DELETE", "OPTIONS"])
    async def relay(request: Request, path: str):
        supplied = request.headers.get("X-Antagonist-Preview-Token", "")
        if not supplied.isascii() or not hmac.compare_digest(supplied, token):
            return error(401, "UNAUTHORIZED", "Preview access is not authorized.")
        path = "/" + path
        if request.method not in ROUTES.get(path, set()) or request.url.query:
            return error(404, "NOT_FOUND", "This route is not shared.")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_BODY:
                return error(413, "TOO_LARGE", "The request is too large.")
        analysis = path == "/api/v1/analyze"
        if analysis:
            try:
                value = json.loads(body)
                if not isinstance(value, dict) or not isinstance(value.get("text"), str):
                    raise ValueError()
                if not 1 <= len(value["text"].strip()) <= 8000:
                    raise ValueError()
            except (ValueError, UnicodeError):
                return error(422, "INVALID_INPUT", "Submit an argument of 1–8,000 characters.")
            while requests and clock() - requests[0] >= 3600:
                requests.popleft()
            if len(requests) >= hourly_limit or state["inflight"] >= 2:
                return error(429, "PREVIEW_LIMIT", "The shared preview is busy or has reached its hourly limit. Please try later.")
            requests.append(clock())
            state["inflight"] += 1
        task = asyncio.create_task(acquire(request.method, path, bytes(body)))
        try:
            async with asyncio.timeout(330):
                while True:
                    done, _ = await asyncio.wait({task}, timeout=0.1)
                    if done:
                        content, status, headers = task.result()
                        return Response(content, status_code=status, headers=headers)
                    if await request.is_disconnected():
                        return Response(status_code=499)
        except (httpx.HTTPError, ValueError, TimeoutError):
            return error(503, "PREVIEW_OFFLINE", "The shared analysis backend is unavailable. The host computer and Docker must be online.")
        finally:
            if analysis:
                state["inflight"] -= 1
            if not task.done():
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5180)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--upstream", default="http://127.0.0.1:5175")
    args = parser.parse_args()
    token = getpass.getpass("Preview token (input hidden): ").strip()
    import uvicorn
    uvicorn.run(create_app(token, upstream=args.upstream), host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()
