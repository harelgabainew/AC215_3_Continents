# Compressed or slow FRED responses do not hang.
"""Failure-boundary regressions found in the merge audit; no live providers."""

import asyncio
import gzip
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.jobs.repository import JobError
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.observation_transport import get
from antagonist_api.preparation.repository import PreparationError
from antagonist_api.routes.discussions import install_discussion_routes
from antagonist_api.routes.preparations import install_preparation_routes
from tests.unit.test_preparation import request as claim_request


@pytest.mark.parametrize("status", [200, 400])
def test_compressed_fred_body_is_decoded_once_including_alfred_errors(status):
    content = gzip.compress(b'{"error_message":"The series does not exist in ALFRED but may exist in FRED.","error_code":400}')

    class Compressed(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(status)
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Compressed)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        response = get(f"http://127.0.0.1:{server.server_port}", params={}, timeout=2)
        assert response.status_code == status
        assert response.json()["error_code"] == 400
        if status == 400:
            from antagonist_api.observations import _vintage_unavailable
            assert _vintage_unavailable(response)
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("kind", ["discussion", "claim", "execute"])
def test_storage_wait_does_not_block_other_requests(kind):
    entered, release = threading.Event(), threading.Event()
    error = JobError("CONTROLLED_STOP", 503) if kind == "discussion" else PreparationError("DISABLED")

    class Store:
        def create(self, *args):
            entered.set()
            assert release.wait(2), "The event loop was blocked by synchronous storage"
            raise error

        def queue_execution(self, *args, **kwargs):
            return self.create()

    app = FastAPI()
    app.state.authenticator = SimpleNamespace(enabled=False)
    settings = DiscussionSettings(enabled=True, development_uid="audit")
    install_discussion_routes(app, settings=settings, repository=Store())
    install_preparation_routes(app, settings=settings, repository=Store(), enabled=True)

    async def exercise():
        async def other_request():
            while not entered.is_set():
                await asyncio.sleep(0.001)
            release.set()

        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            path, payload = ("/api/v1/discussions", {"main_post": {"id": "post", "author": "A", "text": "A preference."}})
            if kind == "claim":
                path, payload = "/api/v1/preparations", claim_request().model_dump(mode="json")
            elif kind == "execute":
                path, payload = "/api/v1/preparations/session/execute", {"expected_revision": 0}
            response, _ = await asyncio.gather(client.post(path, json=payload), other_request())
            assert response.status_code == 503

    asyncio.run(exercise())


@pytest.mark.parametrize("cancel", [False, True])
def test_observation_transport_stops_a_continuously_dripping_body(cancel):
    closed = threading.Event()
    started_body = threading.Event()
    cancelled = threading.Event()

    class Slow(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "10000")
            self.end_headers()
            started_body.set()
            if cancel:
                cancelled.set()
            try:
                for _ in range(100):
                    self.wfile.write(b" " * 100)
                    self.wfile.flush()
                    time.sleep(0.02)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                closed.set()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    started = time.monotonic()
    try:
        with pytest.raises(DependencyUnavailable, match="cancelled" if cancel else "deadline"):
            get(f"http://127.0.0.1:{server.server_port}", params={},
                timeout=1, cancel_event=cancelled)
        assert time.monotonic() - started < 1.75, "Read activity extended the absolute deadline"
        assert started_body.is_set(), "The test must exercise an active response body"
        assert closed.wait(1), "Timed-out I/O continued in the background"
    finally:
        server.shutdown()
        server.server_close()
