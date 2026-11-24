"""Edge-case tests for ere_pipeline_steps.common (offline).

Covers the parts of the step contract that alerting and secret handling rely on:
runner error codes and exit codes, bounded runner output in logs, strict
argument validation, Secret Manager failure handling, log redaction and the JSON
log shape. urlopen and the ERE runner are stubbed; nothing touches the network.
"""

import base64
import io
import json
import logging
import sys
import types
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from ere_pipeline_steps import common

JOB = "ere-bundle-20261108120000"
SECRET = "projects/my-proj/secrets/fred-api-key/versions/latest"
KEY = "abcdef0123456789abcdef0123456789"
TOKEN = "ya29.FAKE-TOKEN"


@pytest.fixture(autouse=True)
def isolated_logging(monkeypatch):
    """Undo setup_logging's root-logger changes and registered secrets after each test."""
    root = logging.getLogger()
    level = root.level
    monkeypatch.setattr(common, "_REDACT_VALUES", set())
    yield
    root.handlers[:] = [h for h in root.handlers if not isinstance(h.formatter, common.JsonFormatter)]
    root.setLevel(level)
    logging.captureWarnings(False)


class _CurrentStdout:
    """Write to whatever sys.stdout is now (capsys swaps its stream between test phases)."""

    def write(self, text):
        return sys.stdout.write(text)

    def flush(self):
        sys.stdout.flush()


@pytest.fixture
def log():
    """A step logger writing JSON lines to the (captured) stdout."""
    logger = common.setup_logging("probe", JOB)
    (handler,) = logging.getLogger().handlers
    handler.stream = _CurrentStdout()
    return logger


def _records(capsys):
    out, err = capsys.readouterr()
    assert err == ""
    return [json.loads(line) for line in out.splitlines()]


def _event(records, message):
    matches = [r for r in records if r["message"] == message]
    assert len(matches) == 1, [r["message"] for r in records]
    return matches[0]


# --- call_runner ---------------------------------------------------------------


@pytest.fixture
def fake_runner(monkeypatch):
    """Install an antagonist_ml.ere.runner whose main prints/returns what the test sets."""
    module = types.ModuleType("antagonist_ml.ere.runner")
    module.stdout, module.stderr, module.exit_code = "", "", 0

    def main(argv):
        sys.stdout.write(module.stdout)
        sys.stderr.write(module.stderr)
        return module.exit_code

    module.main = main
    monkeypatch.setitem(sys.modules, "antagonist_ml.ere.runner", module)
    return module


@pytest.mark.parametrize("stderr, code", [
    # The first stderr JSON object with a string `code` wins.
    ([{"status": "error", "code": "provider_failure"}], "provider_failure"),
    ([{"code": "first"}, {"code": "second"}], "first"),
    # Leading non-JSON noise, JSON without a code and non-string codes are skipped.
    (["Traceback noise", {"code": "after_noise"}], "after_noise"),
    ([{"status": "error"}, {"code": "later_code"}], "later_code"),
    ([{"code": 7}, {"code": "string_wins"}], "string_wins"),
    # Nothing usable: the generic code an operator sees when the runner gave none.
    ([], "runner_failed"),
    (["plain text only"], "runner_failed"),
    ([{"status": "error", "message": "no code"}], "runner_failed"),
    ([{"code": 7}], "runner_failed"),
    ([["code", "provider_failure"]], "runner_failed"),
    ([None, "null"], "runner_failed"),
])
def test_runner_failure_error_code(fake_runner, log, capsys, stderr, code):
    fake_runner.exit_code = 2
    fake_runner.stderr = "".join(json.dumps(x) + "\n" if not isinstance(x, str) else x + "\n" for x in stderr)
    with pytest.raises(common.StepError) as raised:
        common.call_runner(log, ["select"], {"output_uri": "gs://b/o"})
    assert raised.value.code == code
    assert raised.value.exit_code == 2
    assert str(raised.value) == "The ERE runner exited with code 2."
    completed = _event(_records(capsys), "runner_completed")
    assert completed["exit_code"] == 2 and completed["severity"] == "ERROR"


def test_runner_success_logs_info_and_returns_none(fake_runner, log, capsys):
    fake_runner.stdout = json.dumps({"ok": True}) + "\n"
    assert common.call_runner(log, ["snapshot"], {"output_uri": "gs://b/o"}) is None
    records = _records(capsys)
    assert [r["message"] for r in records] == ["runner_started", "runner_completed"]
    started, completed = records
    assert started["command"] == "snapshot" and started["output_uri"] == "gs://b/o"
    assert completed["severity"] == "INFO" and completed["exit_code"] == 0
    assert completed["runner_output"] == [{"ok": True}] and completed["runner_errors"] == []


def test_runner_streams_are_captured_not_leaked(fake_runner, log, capsys):
    fake_runner.stdout, fake_runner.stderr = "to stdout\n", "to stderr\n"
    common.call_runner(log, ["select"], {})
    # Only JSON log lines reach the real stdout; the runner's own output is inside them.
    completed = _event(_records(capsys), "runner_completed")
    assert completed["runner_output"] == ["to stdout"] and completed["runner_errors"] == ["to stderr"]


def test_runner_output_is_bounded_and_skips_blank_lines(fake_runner, log, capsys):
    lines = [json.dumps({"n": n}) for n in range(30)]
    fake_runner.stdout = "\n".join(lines) + "\n"
    common.call_runner(log, ["select"], {})
    output = _event(_records(capsys), "runner_completed")["runner_output"]
    assert output == [{"n": n} for n in range(common._RUNNER_LINES)]

    # Blank and whitespace-only lines are dropped but still count toward the line cap.
    fake_runner.stdout = "\n   \n" + "\n".join(f"line {n}" for n in range(30)) + "\n"
    common.call_runner(log, ["select"], {})
    output = _event(_records(capsys), "runner_completed")["runner_output"]
    assert output == [f"line {n}" for n in range(common._RUNNER_LINES - 2)]


def test_runner_non_json_lines_are_truncated(fake_runner, log, capsys):
    fake_runner.stderr = "x" * (common._RUNNER_CHARS * 5) + "\n  padded text  \n"
    fake_runner.exit_code = 1
    with pytest.raises(common.StepError):
        common.call_runner(log, ["select"], {})
    errors = _event(_records(capsys), "runner_completed")["runner_errors"]
    assert errors == ["x" * common._RUNNER_CHARS, "padded text"]


def test_runner_output_is_redacted_in_logs(fake_runner, log, capsys):
    common.redact_value(KEY)
    fake_runner.stdout = f"debug {KEY}\nGET https://x/?api_key=other-value&a=1\n"
    fake_runner.stderr = f"Authorization: Bearer {TOKEN}\n"
    fake_runner.exit_code = 1
    with pytest.raises(common.StepError):
        common.call_runner(log, ["snapshot"], {})
    out = capsys.readouterr().out
    assert KEY not in out and TOKEN not in out and "other-value" not in out
    completed = _event([json.loads(line) for line in out.splitlines()], "runner_completed")
    assert completed["runner_output"] == ["debug [REDACTED]", "GET https://x/?api_key=[REDACTED]&a=1"]
    assert completed["runner_errors"] == ["Authorization: Bearer [REDACTED]"]


# --- run_step ------------------------------------------------------------------


@pytest.mark.parametrize("error, exit_code", [
    (common.StepError("bad input", code="invalid_vintage"), 1),
    (common.StepError("runner said no", code="provider_failure", exit_code=2), 2),
    (common.StepError("custom", code="custom_code", exit_code=75), 75),
])
def test_run_step_propagates_step_error_exit_code(log, capsys, error, exit_code):
    def body():
        raise error

    assert common.run_step(log, {"bundle_root": "gs://b/r"}, body) == exit_code
    records = _records(capsys)
    assert [r["message"] for r in records] == ["step_started", "step_failed"]
    failed = records[-1]
    assert failed["severity"] == "ERROR"
    assert (failed["error_code"], failed["error_message"], failed["exit_code"]) == (
        error.code, str(error), exit_code)
    # A StepError is an expected failure: no traceback is logged.
    assert "traceback" not in failed and "error_type" not in failed
    assert records[0]["bundle_root"] == "gs://b/r"


def test_run_step_unexpected_exception_hides_message_and_returns_one(log, capsys):
    common.redact_value(KEY)

    def body():
        raise ValueError(f"boom {KEY}")

    assert common.run_step(log, {}, body) == 1
    failed = _event(_records(capsys), "step_failed")
    assert failed["error_code"] == "unexpected_error" and failed["exit_code"] == 1
    assert failed["error_message"] == "Unexpected step failure."  # never the exception text
    assert failed["error_type"] == "ValueError"
    assert KEY not in json.dumps(failed) and "[REDACTED]" in failed["traceback"]


@pytest.mark.parametrize("code", [0, 4])
def test_run_step_returns_body_code_and_logs_completion(log, capsys, code):
    assert common.run_step(log, {}, lambda: code) == code
    records = _records(capsys)
    assert [r["message"] for r in records] == ["step_started", "step_completed"]
    assert records[-1]["exit_code"] == code and records[-1]["severity"] == "INFO"


def test_run_step_does_not_swallow_base_exceptions(log):
    def body():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        common.run_step(log, {}, body)


# --- fuse_path, run_dirs, check_vintage ----------------------------------------


@pytest.fixture
def fuse_root(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "FUSE_ROOT", str(tmp_path))
    return tmp_path


@pytest.mark.parametrize("uri", [
    "gs://ere-bucket/a/./b",
    "gs://ere-bucket/./a",
    "gs://ere-bucket/a/..",
    "gs://ere-bucket/a/../b",
    "gs://ere-bucket/..",
    "gs://ere..bucket/a",  # '..' inside the bucket name is a traversal risk
    "gs://googbucket/a",
    "gs://goog-bucket/a",
    "gs://ab/a",  # bucket shorter than 3 characters
    "gs://ere-bucket./a",
    "gs://-ere-bucket/a",
    "gs://ere_Bucket/a",
    "gs://" + "b" * 64 + "/a",
    "gs://ere-bucket/" + "s" * 256,
    "gs://ere-bucket/a/" + "s" * 256 + "/c",
    "gs://ere-bucket/with space",
    "gs://ere-bucket/percent%2e%2e",
    "gs://ere-bucket/semi;colon",
    "gs://ere-bucket/back\\slash",
    "gs://ere-bucket/new\nline",
    "gs://ere-bucket/a/",
    "gs://ere-bucket/",
    "gs://ere-bucket//a",
    "gs:/ere-bucket/a",
    "GS://ere-bucket/a",
    "/gcs/ere-bucket/a",
    "",
    None,
    42,
    b"gs://ere-bucket/a",
])
def test_fuse_path_rejects_unsafe_locations(fuse_root, uri):
    with pytest.raises(common.StepError) as raised:
        common.fuse_path(uri)
    assert raised.value.code == "invalid_bundle_root" and raised.value.exit_code == 1


@pytest.mark.parametrize("uri, expected", [
    ("gs://ere-bucket", ["ere-bucket"]),
    ("gs://ere-bucket/a/b", ["ere-bucket", "a", "b"]),
    ("gs://ere.bucket_1-x/dt=2026-11.05/v1", ["ere.bucket_1-x", "dt=2026-11.05", "v1"]),
    ("gs://abc/a", ["abc", "a"]),  # shortest legal bucket name
    ("gs://" + "b" * 63 + "/a", ["b" * 63, "a"]),
    ("gs://ere-bucket/" + "s" * 255, ["ere-bucket", "s" * 255]),
    ("gs://ere-bucket/a.b/c..d/...", ["ere-bucket", "a.b", "c..d", "..."]),  # dots inside names are fine
])
def test_fuse_path_accepts_legal_locations(fuse_root, uri, expected):
    assert common.fuse_path(uri) == "/".join([str(fuse_root), *expected])


@pytest.mark.parametrize("job", [
    "j" * 129, "-leading-hyphen", "under_score", "Upper", "dotted.name", "has space", "job\n", "job/..", None, 7,
])
def test_run_dirs_rejects_invalid_job_names(fuse_root, job):
    with pytest.raises(common.StepError) as raised:
        common.run_dirs("gs://ere-bucket/runs", job)
    assert raised.value.code == "invalid_job_name" and raised.value.exit_code == 1


@pytest.mark.parametrize("job", ["a", "0", "trailing-", "j" * 128, "ere-bundle-20261108120000"])
def test_run_dirs_accepts_valid_job_names(fuse_root, job):
    dirs = common.run_dirs("gs://ere-bucket/runs", job)
    base = f"{fuse_root}/ere-bucket/runs/{job}"
    assert (dirs.history, dirs.selection) == (base + "/history", base + "/selection")
    assert dirs.history_uri == f"gs://ere-bucket/runs/{job}/history"
    assert dirs.selection_uri == f"gs://ere-bucket/runs/{job}/selection"


@pytest.mark.parametrize("vintage", [
    "2026-1-05",  # not zero-padded
    "2026-11-5",
    "26-11-05",
    "20261105",  # basic ISO format parses, but is not the canonical text
    "2026-W45-3",  # ISO week date parses, but is not the canonical text
    "2026-11-05T00:00:00",
    " 2026-11-05",
    "2026-11-05\n",
    "2025-02-29",  # not a leap year
    "2026-13-01",
    "2026-00-10",
    "",
    "latest",
    None,  # TypeError path
    20261105,
    ["2026-11-05"],
    b"2026-11-05",
])
def test_check_vintage_rejects_non_canonical_values(vintage):
    with pytest.raises(common.StepError) as raised:
        common.check_vintage(vintage)
    assert raised.value.code == "invalid_vintage" and raised.value.exit_code == 1


@pytest.mark.parametrize("vintage", ["2026-11-05", "2024-02-29", "0001-01-01", "9999-12-31"])
def test_check_vintage_returns_canonical_dates_unchanged(vintage):
    assert common.check_vintage(vintage) == vintage


# --- read_secret ---------------------------------------------------------------


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _install_urlopen(monkeypatch, secret_response=None, token_response=None):
    """Stub urlopen. Each response is bytes, or an exception instance to raise."""
    requests = []
    timeouts = []

    def urlopen(request, timeout=None):
        requests.append(request.full_url)
        timeouts.append(timeout)
        if request.full_url == common.TOKEN_URL:
            result = token_response if token_response is not None else json.dumps(
                {"access_token": TOKEN, "expires_in": 3599}).encode()
        else:
            result = secret_response
        if isinstance(result, BaseException):
            raise result
        return _Response(result)

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    return types.SimpleNamespace(requests=requests, timeouts=timeouts)


def _secret_body(data):
    return json.dumps({"name": SECRET, "payload": {"data": data}}).encode()


def _b64(raw):
    return base64.b64encode(raw).decode()


def _http_error(status):
    return urllib.error.HTTPError("https://example.invalid", status, "msg", {}, None)


def test_read_secret_returns_stripped_text_and_bounds_each_request(monkeypatch):
    stub = _install_urlopen(monkeypatch, secret_response=_secret_body(_b64(f"\n {KEY} \r\n".encode())))
    assert common.read_secret(SECRET) == KEY
    assert stub.requests == [common.TOKEN_URL, f"https://secretmanager.googleapis.com/v1/{SECRET}:access"]
    assert stub.timeouts == [30, 30]  # a hung metadata server must not hang the pipeline


@pytest.mark.parametrize("name", [
    None,
    42,
    "",
    "projects/p/secrets/s",
    "projects/P/secrets/s/versions/latest",  # uppercase project id
    "projects/p/secrets/s/versions/01",
    "projects/p/secrets/s/versions/latest\n",
    "projects/p/secrets/s/versions/latest/../../x",
    "projects/p/secrets/s/versions/latest?alt=media",
    "projects/p/secrets/" + "s" * 256 + "/versions/1",
])
def test_read_secret_rejects_bad_names_before_any_request(monkeypatch, name):
    stub = _install_urlopen(monkeypatch, secret_response=_secret_body(_b64(KEY.encode())))
    with pytest.raises(common.StepError) as raised:
        common.read_secret(name)
    assert raised.value.code == "invalid_secret_name" and raised.value.exit_code == 1
    assert stub.requests == []


@pytest.mark.parametrize("secret_response, token_response", [
    (_secret_body(_b64(b"\xff\xfe\x00 not utf-8")), None),  # non-UTF-8 payload
    (_secret_body("%%% not base64 %%%"), None),  # invalid base64 alphabet
    (_secret_body(_b64(KEY.encode())[:-1]), None),  # bad padding
    (_secret_body(_b64(KEY.encode()) + "\n"), None),  # base64 validate=True rejects whitespace
    (_secret_body(12345), None),  # data is not a string
    (_secret_body(None), None),
    (json.dumps({"payload": {}}).encode(), None),  # no data
    (json.dumps({"name": SECRET}).encode(), None),  # no payload
    (json.dumps(["not", "an", "object"]).encode(), None),
    (b"<html>gateway error</html>", None),  # response is not JSON
    (b"", None),
    (_secret_body(_b64(KEY.encode())), json.dumps({"expires_in": 3599}).encode()),  # token without access_token
    (_secret_body(_b64(KEY.encode())), json.dumps({"access_token": None}).encode()),
    (_secret_body(_b64(KEY.encode())), b"not json"),
    (_secret_body(_b64(KEY.encode())), urllib.error.URLError("metadata server unreachable")),
    (_secret_body(_b64(KEY.encode())), TimeoutError("timed out")),
    (urllib.error.URLError("secretmanager unreachable"), None),
    (ConnectionResetError("reset"), None),
])
def test_read_secret_lookup_failures_are_generic(monkeypatch, secret_response, token_response):
    _install_urlopen(monkeypatch, secret_response=secret_response, token_response=token_response)
    with pytest.raises(common.StepError) as raised:
        common.read_secret(SECRET)
    error = raised.value
    assert error.code == "secret_lookup_failed" and error.exit_code == 1
    assert str(error) == "Secret lookup failed."
    # The underlying exception (which may embed payload bytes or URLs) is not chained.
    assert error.__cause__ is None and error.__suppress_context__


@pytest.mark.parametrize("status", [400, 401, 403, 404, 429, 500, 503])
def test_read_secret_http_status_is_reported_without_details(monkeypatch, status):
    _install_urlopen(monkeypatch, secret_response=_http_error(status))
    with pytest.raises(common.StepError) as raised:
        common.read_secret(SECRET)
    assert str(raised.value) == f"Secret lookup failed with HTTP {status}."
    assert raised.value.code == "secret_lookup_failed"
    assert raised.value.__cause__ is None and raised.value.__suppress_context__


def test_read_secret_token_endpoint_http_error_uses_the_same_code(monkeypatch):
    stub = _install_urlopen(monkeypatch, token_response=_http_error(500),
                            secret_response=_secret_body(_b64(KEY.encode())))
    with pytest.raises(common.StepError) as raised:
        common.read_secret(SECRET)
    assert (raised.value.code, str(raised.value)) == ("secret_lookup_failed", "Secret lookup failed with HTTP 500.")
    assert stub.requests == [common.TOKEN_URL]  # the secret endpoint is never called without a token


@pytest.mark.parametrize("payload", [b"", b"  \n\t"])
def test_read_secret_empty_values_use_a_distinct_code(monkeypatch, payload):
    _install_urlopen(monkeypatch, secret_response=_secret_body(_b64(payload)))
    with pytest.raises(common.StepError) as raised:
        common.read_secret(SECRET)
    assert raised.value.code == "secret_empty"


def test_read_secret_registers_token_and_value_for_redaction(monkeypatch, log, capsys):
    _install_urlopen(monkeypatch, secret_response=_secret_body(_b64(KEY.encode())))
    assert common.read_secret(SECRET) == KEY
    log.warning("leak attempt key=%s token=%s", KEY, TOKEN, extra={"detail": f"{KEY}/{TOKEN}"})
    out = capsys.readouterr().out
    assert KEY not in out and TOKEN not in out
    record = json.loads(out)
    assert record["message"] == "leak attempt key=[REDACTED] token=[REDACTED]"
    assert record["detail"] == "[REDACTED]/[REDACTED]"


def test_read_secret_redacts_token_even_when_secret_lookup_fails(monkeypatch, log, capsys):
    _install_urlopen(monkeypatch, secret_response=_http_error(403))
    with pytest.raises(common.StepError):
        common.read_secret(SECRET)
    log.error("token was %s", TOKEN)
    out = capsys.readouterr().out
    assert TOKEN not in out and json.loads(out)["message"] == "token was [REDACTED]"


@pytest.mark.parametrize("value, registered", [
    (KEY, True),
    ("12345678", True),  # eight characters is the minimum that is tracked
    ("1234567", False),  # too short to replace literally without mangling normal text
    ("", False),
    (None, False),
    (b"abcdefghijkl", False),
    (123456789012, False),
])
def test_redact_value_only_tracks_long_strings(value, registered):
    common.redact_value(value)
    assert (value in common._REDACT_VALUES) is registered
    if not registered:
        assert common._REDACT_VALUES == set()


@pytest.mark.parametrize("text, expected", [
    ("GET /obs?api_key=abc123&file_type=json", "GET /obs?api_key=[REDACTED]&file_type=json"),
    ("GET /obs?API_KEY=abc123 HTTP/1.1", "GET /obs?API_KEY=[REDACTED] HTTP/1.1"),
    ('url="https://x/?api_key=abc123"', 'url="https://x/?api_key=[REDACTED]"'),
    ("a?api_key=one&b=2&api_key=two", "a?api_key=[REDACTED]&b=2&api_key=[REDACTED]"),
    ("Authorization: Bearer ya29.a-b_c~d+e/f==", "Authorization: Bearer [REDACTED]"),
    ("nothing sensitive here", "nothing sensitive here"),
])
def test_redact_patterns(text, expected):
    assert common.redact(text) == expected


def test_redact_replaces_registered_values_in_any_context():
    common.redact_value(KEY)
    assert common.redact(f"prefix{KEY}suffix and {KEY}") == "prefix[REDACTED]suffix and [REDACTED]"


@pytest.mark.parametrize("secret", [
    pytest.param('sec"ret-value-123', id="double-quote"),
    pytest.param("sec\\ret-value-123", id="backslash"),
    pytest.param("secret-v\u00e9lue-123", id="non-ascii"),
])
@pytest.mark.xfail(strict=True, reason="redact() runs after json.dumps, so a registered secret containing a "
                   "character that JSON escapes is not matched literally and leaks into the log line")
def test_registered_secret_with_json_escaped_character_is_redacted(log, capsys, secret):
    common.redact_value(secret)
    log.info("value is %s", secret)
    assert json.loads(capsys.readouterr().out)["message"] == "value is [REDACTED]"


# --- setup_logging and JsonFormatter -------------------------------------------


@pytest.mark.parametrize("env, level", [
    ("debug", logging.DEBUG),
    ("WARNING", logging.WARNING),
    ("error", logging.ERROR),
    ("verbose", logging.INFO),  # unknown names fall back to INFO instead of raising
    ("", logging.INFO),
    ("10", logging.INFO),
    ("TRACE", logging.INFO),
    (None, logging.INFO),
])
def test_setup_logging_level_from_environment(monkeypatch, env, level):
    if env is None:
        monkeypatch.delenv("LOG_LEVEL", raising=False)
    else:
        monkeypatch.setenv("LOG_LEVEL", env)
    common.setup_logging("probe", JOB)
    assert logging.getLogger().level == level


def test_setup_logging_installs_one_json_handler_and_is_idempotent(capsys):
    root = logging.getLogger()
    root.addHandler(logging.NullHandler())
    common.setup_logging("probe", JOB)
    log = common.setup_logging("probe", JOB)
    assert len(root.handlers) == 1
    assert log.name == "ere_pipeline.probe"
    log.info("once")
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_setup_logging_normalises_job_name_for_correlation(capsys):
    log = common.setup_logging("probe", "j" * 300)
    log.info("hello")
    record = json.loads(capsys.readouterr().out)
    assert record["pipeline_job"] == record["correlation_id"] == "j" * 256
    common.setup_logging("probe", 123)
    logging.getLogger("x").info("hello")
    assert json.loads(capsys.readouterr().out)["pipeline_job"] == "123"


def test_setup_logging_routes_python_warnings_to_json(log, capsys):
    import warnings

    warnings.warn("model did not converge", UserWarning, stacklevel=1)
    records = _records(capsys)
    assert records and records[0]["severity"] == "WARNING"
    assert "model did not converge" in records[0]["message"]


def test_formatter_shape_and_timestamp(log, capsys):
    log.info("hello %s", "world")
    record = _records(capsys)[0]
    assert record["message"] == "hello world" and record["name"] == "ere_pipeline.probe"
    assert record["service"] == "ere-pipeline" and record["step"] == "probe"
    assert record["severity"] == record["levelname"] == "INFO"
    assert record["timestamp"].endswith("Z") and "+" not in record["timestamp"]
    assert len(record["timestamp"].split(".")[1]) == 4  # milliseconds plus the Z
    assert "traceback" not in record and "error_type" not in record


def test_extra_fields_cannot_override_reserved_keys(log, capsys):
    log.info("hello", extra={
        "service": "spoofed", "step": "spoofed", "severity": "DEBUG", "timestamp": "never",
        "pipeline_job": "spoofed", "correlation_id": "spoofed", "custom": {"kept": True},
    })
    record = _records(capsys)[0]
    assert (record["service"], record["step"], record["severity"]) == ("ere-pipeline", "probe", "INFO")
    assert record["pipeline_job"] == record["correlation_id"] == JOB
    assert record["timestamp"] != "never" and record["custom"] == {"kept": True}


def test_extra_fields_that_are_not_json_serialisable_do_not_break_logging(log, capsys):
    log.info("hello", extra={"path": Path("/tmp/x"), "tags": {"a"}})
    record = _records(capsys)[0]
    assert record["path"] == "/tmp/x" and record["tags"] == "{'a'}"


def test_exception_logging_adds_type_and_redacted_traceback(log, capsys):
    common.redact_value(KEY)
    try:
        raise KeyError(f"missing {KEY} api_key=zzz")
    except KeyError:
        log.exception("failed")
    record = _records(capsys)[0]
    assert record["severity"] == "ERROR" and record["error_type"] == "KeyError"
    assert "Traceback" in record["traceback"] and "KeyError" in record["traceback"]
    assert KEY not in json.dumps(record) and "zzz" not in json.dumps(record)
    assert "[REDACTED]" in record["traceback"]


def test_exc_info_overrides_extra_error_type(log, capsys):
    try:
        raise ValueError("x")
    except ValueError:
        log.exception("failed", extra={"error_type": "spoofed", "traceback": "spoofed"})
    record = _records(capsys)[0]
    assert record["error_type"] == "ValueError" and record["traceback"] != "spoofed"


def test_elapsed_ms_rounds_to_one_decimal(monkeypatch):
    monkeypatch.setattr(common.time, "perf_counter", lambda: 10.123456)
    assert common.elapsed_ms(10.0) == 123.5
