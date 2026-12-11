# ERE service edge cases.
"""Edges of the ERE serving app that tests/ere/test_service.py leaves open.

Lane: ere (needs antagonist_ere, FastAPI and the ml artifact loader from services/ere's
lock). Offline: synthetic verified bundle, hand-driven ASGI, no network.
"""

import asyncio
import copy
import dataclasses
import json
import logging

import pytest

pytest.importorskip("antagonist_ere")

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from pydantic import ValidationError  # noqa: E402

from antagonist_contracts import EREResponse  # noqa: E402
from antagonist_ere import main as service  # noqa: E402
from antagonist_ml.ere.artifacts import BundleError, load_bundle  # noqa: E402
from tests.ere.test_service import request_payload  # noqa: E402
from tests.ml.test_ere_artifacts import synthetic_bundle  # noqa: E402, F401

LOGGER_NAME = "antagonist_ere.main"


@pytest.fixture
def bundle(synthetic_bundle):  # noqa: F811
    directory, profile, _, _ = synthetic_bundle
    return directory, profile, load_bundle(directory)


# --- finite estimates ------------------------------------------------------------

@pytest.mark.parametrize(("value", "text"), [
    (489.2, "489.2"), (40, "40"), (-3, "-3"), (1e-7, "0.0000001"), (2.5e21, "2500000000000000000000"),
])
def test_estimates_are_plain_decimal_strings_the_contract_accepts(value, text):
    """Scientific notation would fail the response contract's Estimate pattern downstream."""
    assert service._decimal(value) == text


@pytest.mark.parametrize("value", [float("nan"), float("inf"), float("-inf"), "NaN", "Infinity"])
def test_non_finite_estimates_are_rejected(value):
    with pytest.raises(ValueError, match="Non-finite"):
        service._decimal(value)


# --- loader failure -> readiness code --------------------------------------------

def tampered(loaded, mutate):
    report = copy.deepcopy(loaded.report)
    profile = copy.deepcopy(loaded.profile)
    mutate(report, profile)
    return dataclasses.replace(loaded, report=report, profile=profile)


def make_loader(exception):
    def loader(_path):
        raise exception
    return loader


def row(report, variable):
    return next(item for item in report["adf"] if item["variable"] == variable)


@pytest.mark.parametrize("failure", [
    "pilot_target_became_a_change", "pilot_predictor_became_a_level", "target_maps_to_another_series",
    "nan_bic", "infinite_history_bic", "missing_field", "malformed_sample", "lags_out_of_contract",
])
def test_a_loaded_report_that_is_not_the_pilot_keeps_the_service_unready(bundle, failure, caplog):
    """`_result` runs on whatever the loader returns; any mismatch must degrade, never serve."""
    directory, profile, loaded = bundle

    def mutate(report, prof):
        if failure == "pilot_target_became_a_change":
            row(report, report["target"])["transformation"] = "monthly_percentage_change"
        elif failure == "pilot_predictor_became_a_level":
            row(report, report["claim_predictor"])["transformation"] = "level"
        elif failure == "target_maps_to_another_series":
            prof["series"][report["target"]] = "PAYEMS"
        elif failure == "nan_bic":
            report["bic"] = float("nan")
        elif failure == "infinite_history_bic":
            report["selection_history"][1]["bic"] = float("inf")
        elif failure == "missing_field":
            del report["data_vintage"]
        elif failure == "malformed_sample":
            report["sample"] = None
        else:
            report["selected_lags"] = 0

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        client = TestClient(service.create_app(artifact_dir=directory, loader=lambda _: tampered(loaded, mutate)))
    ready = client.get("/api/v1/ready")
    assert (ready.status_code, ready.json()) == (503, {"ready": False, "code": "invalid_artifact"})
    assert client.get("/api/v1/capabilities").json()["profiles"] == []
    response = client.post("/api/v1/relationships/analyze", json=request_payload(profile))
    parsed = EREResponse.model_validate(response.json())
    assert response.status_code == 503
    assert (parsed.status, parsed.code, parsed.result) == ("unavailable", "invalid_artifact", None)
    [record] = [r for r in caplog.records if r.name == LOGGER_NAME and r.message == "ere_bundle_unavailable"]
    assert (record.levelno, record.code) == (logging.ERROR, "invalid_artifact")
    assert str(directory) not in caplog.text and "PAYEMS" not in caplog.text


def test_pilot_transformation_mismatch_is_named_at_the_source(bundle):
    _, _, loaded = bundle
    with pytest.raises(ValueError, match="Pilot transformation mismatch"):
        service._result(tampered(loaded, lambda report, _: row(report, report["target"]).update(transformation="yoy")))


def test_the_unmodified_report_is_served_as_a_control(bundle):
    directory, profile, loaded = bundle
    client = TestClient(service.create_app(artifact_dir=directory, loader=lambda _: tampered(loaded, lambda *_: None)))
    assert client.get("/api/v1/ready").status_code == 200
    assert client.post("/api/v1/relationships/analyze", json=request_payload(profile)).json()["status"] == "completed"


@pytest.mark.parametrize("exception", [
    ValueError("private-path-marker"), TypeError("private-path-marker"),
    KeyError("private-path-marker"),
    ValidationError.from_exception_data("ERESelectionResult", []),
], ids=lambda e: type(e).__name__)
def test_loader_value_type_key_and_validation_errors_are_invalid_artifact(exception, caplog):
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        client = TestClient(service.create_app(artifact_dir="/mounted/bundle", loader=make_loader(exception)))
    ready = client.get("/api/v1/ready")
    assert (ready.status_code, ready.json()) == (503, {"ready": False, "code": "invalid_artifact"})
    assert "private-path-marker" not in ready.text + caplog.text and "/mounted/bundle" not in caplog.text


def test_a_bundle_error_keeps_its_own_code_even_though_it_is_a_value_error():
    """BundleError subclasses ValueError; the broader handler must not downgrade its code."""
    error = BundleError("artifact_unavailable", "private-path-marker")
    client = TestClient(service.create_app(artifact_dir="/mounted/bundle", loader=make_loader(error)))
    ready = client.get("/api/v1/ready")
    assert (ready.status_code, ready.json()) == (503, {"ready": False, "code": "artifact_unavailable"})
    assert "private-path-marker" not in ready.text
    response = client.post("/api/v1/relationships/analyze", json=request_payload({"profile_id": "p"}))
    assert (response.status_code, response.json()["code"]) == (503, "artifact_unavailable")


# --- request body bounds ----------------------------------------------------------

class Recorder:
    """Inner ASGI app: records whether it ran and what body it received."""

    def __init__(self):
        self.called, self.body, self.after = False, None, None

    async def __call__(self, scope, receive, send):
        self.called = True
        first = await receive()
        self.body = first["body"]
        self.more_body = first["more_body"]
        self.after = await receive()
        await send({"type": "http.response.start", "status": 204, "headers": []})
        await send({"type": "http.response.body", "body": b""})


def body_messages(*chunks):
    return [{"type": "http.request", "body": chunk, "more_body": index < len(chunks) - 1}
            for index, chunk in enumerate(chunks)]


def drive(app, receive, scope=None):
    sent = []

    async def send(message):
        sent.append(message)

    async def run():
        await app(scope or {"type": "http", "method": "POST", "path": "/x", "headers": []}, receive, send)

    asyncio.run(run())
    return sent


def scripted(messages, then=None):
    queue = list(messages)

    async def receive():
        if queue:
            return queue.pop(0)
        if then is not None:
            return await then()
        return {"type": "http.disconnect"}

    return receive, queue


def status_and_body(sent):
    start = next(m for m in sent if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], json.loads(body)


def test_chunks_that_together_exceed_the_limit_are_refused_without_reading_further():
    inner = Recorder()
    half = service.MAX_BODY_BYTES // 2
    receive, remaining = scripted(body_messages(b"a" * half, b"b" * half, b"c", b"d" * 1000))
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (413, "request_too_large")
    assert not inner.called
    assert len(remaining) == 1  # the final chunk was never pulled
    assert "aaaa" not in json.dumps(body)


@pytest.mark.parametrize("chunk_sizes", [(service.MAX_BODY_BYTES,), (20_000, 12_768), (1,) * 5])
def test_a_body_at_the_limit_is_replayed_once_as_a_single_message(chunk_sizes):
    inner = Recorder()
    chunks = [bytes([65 + i]) * n for i, n in enumerate(chunk_sizes)]
    receive, _ = scripted(body_messages(*chunks))
    drive(service.BoundedBody(inner), receive)
    assert inner.called and inner.body == b"".join(chunks) and inner.more_body is False
    assert inner.after == {"type": "http.disconnect"}  # later reads fall through to the real channel


def test_one_byte_over_the_limit_is_refused():
    inner = Recorder()
    receive, _ = scripted(body_messages(b"x" * (service.MAX_BODY_BYTES + 1)))
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (413, "request_too_large") and not inner.called


def test_client_disconnect_during_the_body_read_sends_nothing_and_runs_no_handler():
    inner = Recorder()
    partial = [{"type": "http.request", "body": chunk, "more_body": True} for chunk in (b"{", b'"a":')]
    receive, _ = scripted(partial + [{"type": "http.disconnect"}])
    sent = drive(service.BoundedBody(inner), receive)
    assert sent == [] and not inner.called


@pytest.mark.parametrize("peer", ["silent", "trickle"])
def test_a_slow_body_gets_408_within_the_total_read_budget(monkeypatch, peer):
    monkeypatch.setattr(service, "BODY_READ_SECONDS", 0.05)
    inner = Recorder()

    async def forever():
        await asyncio.Event().wait()

    async def trickle():
        await asyncio.sleep(0.01)
        return {"type": "http.request", "body": b" ", "more_body": True}

    receive, _ = scripted([{"type": "http.request", "body": b"{", "more_body": True}],
                          then=forever if peer == "silent" else trickle)
    status, body = status_and_body(drive(service.BoundedBody(inner), receive))
    assert (status, body["error"]["code"]) == (408, "request_timeout") and not inner.called


@pytest.mark.parametrize("scope", [
    {"type": "http", "method": "GET", "path": "/api/v1/health", "headers": []},
    {"type": "lifespan"},
])
def test_requests_that_cannot_carry_a_json_body_bypass_the_bound(scope):
    seen = []

    async def inner(scope_, receive_, send_):
        seen.append(receive_)

    async def receive():
        pytest.fail("The middleware must not consume anything for this scope")

    asyncio.run(service.BoundedBody(inner)(scope, receive, None))
    assert seen == [receive]


# --- the same bounds through the whole app ---------------------------------------

def post_through_app(app, content, headers=None):
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://ere") as client:
            return await client.post("/api/v1/relationships/analyze", content=content,
                                     headers={"Content-Type": "application/json", **(headers or {})})

    return asyncio.run(run())


def test_a_chunked_oversize_upload_is_413_with_service_headers_and_no_analysis(bundle, caplog):
    directory, _, _ = bundle

    async def chunks():
        for _ in range(8):
            yield b"private-input-marker" + b"x" * (service.MAX_BODY_BYTES // 4)

    with caplog.at_level(logging.INFO):
        response = post_through_app(service.create_app(artifact_dir=directory), chunks(), {"X-Request-ID": "api-req-9"})
    assert response.status_code == 413 and response.json()["error"]["code"] == "request_too_large"
    assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"] == "api-req-9"
    assert "private-input-marker" not in response.text + caplog.text
    assert not [r for r in caplog.records if r.message == "ere_analysis_completed"]


def test_a_stalled_upload_is_408_with_service_headers_and_no_analysis(bundle, monkeypatch, caplog):
    directory, _, _ = bundle
    monkeypatch.setattr(service, "BODY_READ_SECONDS", 0.05)

    async def stalls():
        yield b'{"analysis_id": '
        await asyncio.Event().wait()

    with caplog.at_level(logging.INFO):
        response = post_through_app(service.create_app(artifact_dir=directory), stalls())
    assert response.status_code == 408 and response.json()["error"]["code"] == "request_timeout"
    assert response.headers["cache-control"] == "no-store" and response.headers["x-request-id"]
    assert not [r for r in caplog.records if r.message == "ere_analysis_completed"]
