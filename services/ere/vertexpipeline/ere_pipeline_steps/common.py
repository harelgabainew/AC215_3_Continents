"""Shared argument checks, Cloud Storage FUSE paths, Secret Manager access and JSON logs."""

import base64
import contextlib
import io
import json
import logging
import os
import re
import sys
import time
import traceback
import urllib.error
import urllib.request
from datetime import UTC, date, datetime
from typing import NamedTuple

# Vertex AI mounts Cloud Storage with FUSE: gs://BUCKET/path -> /gcs/BUCKET/path.
FUSE_ROOT = "/gcs"
# The ml/Dockerfile image copies the pilot profile here (WORKDIR /app).
CONFIG = "/app/configs/ere_pilot.yaml"
TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
SECRET_ACCESS_URL = "https://secretmanager.googleapis.com/v1/{}:access"

_BUCKET = re.compile(r"[a-z0-9][a-z0-9_.-]{1,61}[a-z0-9]")
_SEGMENT = re.compile(r"[A-Za-z0-9_.=-]{1,255}")
_JOB = re.compile(r"[a-z0-9][a-z0-9-]{0,127}")
_SECRET = re.compile(
    r"projects/[a-z0-9][a-z0-9-]{0,62}/secrets/[A-Za-z0-9_-]{1,255}/versions/(latest|[1-9][0-9]*)"
)


SERVICE = "ere-pipeline"

# Defense in depth for log lines: the FRED key travels as an `api_key` query
# parameter and the metadata token as a bearer header. Known secret values are
# also replaced literally (see `redact_value`).
_REDACT_PATTERNS = (
    (re.compile(r"(api_key=)[^&\s\"'\\]+", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1[REDACTED]"),
)
_REDACT_VALUES = set()
# LogRecord attributes that are not `extra` fields.
_RECORD_ATTRS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime"}
_RUNNER_LINES = 20
_RUNNER_CHARS = 1000


class StepError(Exception):
    """A safe, user-facing failure; the message never contains credentials."""

    def __init__(self, message, code="invalid_argument", exit_code=1):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


class RunDirs(NamedTuple):
    history: str
    selection: str
    history_uri: str
    selection_uri: str


def redact_value(value):
    """Never write this value in a log line (also matched in its JSON-escaped form)."""
    if isinstance(value, str) and len(value) >= 8:
        _REDACT_VALUES.add(value)


def redact(text):
    for pattern, replacement in _REDACT_PATTERNS:
        text = pattern.sub(replacement, text)
    for value in _REDACT_VALUES:
        text = text.replace(value, "[REDACTED]")
        # The formatter redacts after json.dumps, so also match the value as JSON
        # escapes it (quote, backslash, control and non-ASCII characters).
        for ensure_ascii in (True, False):
            escaped = json.dumps(value, ensure_ascii=ensure_ascii)[1:-1]
            if escaped != value:
                text = text.replace(escaped, "[REDACTED]")
    return text


class JsonFormatter(logging.Formatter):
    """One JSON object per line in the services' shape, plus pipeline context.

    `pipeline_job` is the correlation key for a run and is repeated as
    `correlation_id` so the services' Cloud Logging queries carry over.
    """

    def __init__(self, step, pipeline_job):
        super().__init__()
        self.step = step
        self.pipeline_job = pipeline_job

    def format(self, record):
        created = datetime.fromtimestamp(record.created, UTC)
        data = {
            "timestamp": created.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "asctime": self.formatTime(record),
            "severity": record.levelname,
            "levelname": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
            "service": SERVICE,
            "step": self.step,
            "pipeline_job": self.pipeline_job,
            "correlation_id": self.pipeline_job,
        }
        data.update((k, v) for k, v in vars(record).items() if k not in _RECORD_ATTRS and k not in data)
        if record.exc_info:
            data["error_type"] = record.exc_info[0].__name__
            data["traceback"] = "".join(traceback.format_exception(*record.exc_info))
        return redact(json.dumps(data, default=str))


def setup_logging(step, pipeline_job):
    """Route all logging to JSON lines on stdout; call before any other work.

    stdout is used so that a line Cloud Logging fails to parse is not shown as
    ERROR; parsed lines take their level from `severity`.
    """
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(step, str(pipeline_job)[:256]))
    root = logging.getLogger()
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    root.setLevel(level if level in logging.getLevelNamesMapping() else logging.INFO)
    root.handlers.clear()
    root.addHandler(handler)
    # Library warnings (for example statsmodels) become structured WARNING lines.
    logging.captureWarnings(True)
    # httpx logs each request URL at INFO, and FRED URLs carry the API key.
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    return logging.getLogger("ere_pipeline." + step)


def elapsed_ms(started):
    return round((time.perf_counter() - started) * 1000, 1)


def secret_name_field(name):
    """The Secret Manager resource name if well formed; never an arbitrary value."""
    return name if isinstance(name, str) and _SECRET.fullmatch(name) else "<invalid>"


def run_step(log, started_fields, body):
    """Log step_started, run body() -> exit code, then step_completed or step_failed.

    Exit codes: body's code; StepError.exit_code (1 unless a runner code); 1 for
    an unexpected exception, as an uncaught exception would give.
    """
    started = time.perf_counter()
    log.info("step_started", extra=started_fields)
    try:
        code = body()
    except StepError as exc:
        log.error("step_failed", extra={"error_code": exc.code, "error_message": str(exc),
                                        "exit_code": exc.exit_code, "duration_ms": elapsed_ms(started)})
        return exc.exit_code
    except Exception:
        # The traceback is redacted like every other line.
        log.exception("step_failed", extra={"error_code": "unexpected_error",
                                            "error_message": "Unexpected step failure.",
                                            "exit_code": 1, "duration_ms": elapsed_ms(started)})
        return 1
    log.info("step_completed", extra={"exit_code": code, "duration_ms": elapsed_ms(started)})
    return code


def _runner_lines(text):
    parsed = []
    for line in text.splitlines()[:_RUNNER_LINES]:
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except ValueError:
            value = line[:_RUNNER_CHARS]
        parsed.append(value)
    return parsed


def call_runner(log, argv, fields):
    """Run antagonist_ml.ere.runner with its stdout/stderr captured into one log line.

    `fields` must use gs:// URIs; argv (with /gcs paths) is not logged. A non-zero
    runner exit raises StepError carrying the runner's exit code and error code.
    """
    from antagonist_ml.ere.runner import main as runner_main

    log.info("runner_started", extra={"command": argv[0], **fields})
    started = time.perf_counter()
    out, err = io.StringIO(), io.StringIO()
    code = None
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = runner_main(argv)
    finally:
        output, errors = _runner_lines(out.getvalue()), _runner_lines(err.getvalue())
        log.log(logging.INFO if code == 0 else logging.ERROR, "runner_completed", extra={
            "command": argv[0], **fields, "exit_code": code, "duration_ms": elapsed_ms(started),
            "runner_output": output, "runner_errors": errors,
        })
    if code != 0:
        runner_error = next((e for e in errors if isinstance(e, dict) and isinstance(e.get("code"), str)), {})
        raise StepError(f"The ERE runner exited with code {code}.",
                        code=runner_error.get("code", "runner_failed"), exit_code=code)


def fuse_path(uri):
    """Map gs://bucket/path (no trailing slash) to the Vertex FUSE mount."""
    if not isinstance(uri, str) or not uri.startswith("gs://") or uri.endswith("/"):
        raise StepError("bundle_root must look like gs://BUCKET/path with no trailing slash.",
                        code="invalid_bundle_root")
    bucket, _, rest = uri[len("gs://"):].partition("/")
    if not _BUCKET.fullmatch(bucket) or ".." in bucket or bucket.startswith("goog"):
        raise StepError("bundle_root has an invalid bucket name.", code="invalid_bundle_root")
    segments = rest.split("/") if rest else []
    if any(not _SEGMENT.fullmatch(s) or s in (".", "..") for s in segments):
        raise StepError("bundle_root has an invalid object path.", code="invalid_bundle_root")
    return "/".join([FUSE_ROOT, bucket, *segments])


def run_dirs(bundle_root, job_name):
    """Local FUSE paths and gs:// URIs of <bundle_root>/<job_name>/{history,selection}."""
    if not isinstance(job_name, str) or not _JOB.fullmatch(job_name):
        raise StepError("The pipeline job name is not a valid run directory name.", code="invalid_job_name")
    base = fuse_path(bundle_root) + "/" + job_name
    uri = bundle_root + "/" + job_name
    return RunDirs(base + "/history", base + "/selection", uri + "/history", uri + "/selection")


def check_vintage(vintage):
    try:
        if date.fromisoformat(vintage).isoformat() == vintage:
            return vintage
    except (TypeError, ValueError):
        pass
    raise StepError("vintage must be an ISO date (YYYY-MM-DD).", code="invalid_vintage")


def _get_json(request):
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def read_secret(name):
    """Return a Secret Manager version's text using the metadata-server token.

    Neither the token nor the secret is logged or included in errors; both are
    registered with `redact_value` as soon as they are read.
    """
    if not isinstance(name, str) or not _SECRET.fullmatch(name):
        raise StepError("fred_secret must look like projects/P/secrets/S/versions/latest.",
                        code="invalid_secret_name")
    try:
        token = _get_json(urllib.request.Request(TOKEN_URL, headers={"Metadata-Flavor": "Google"}))
        access_token = token["access_token"]
        redact_value(access_token)
        access = urllib.request.Request(
            SECRET_ACCESS_URL.format(name), headers={"Authorization": "Bearer " + access_token}
        )
        data = _get_json(access)["payload"]["data"]
        value = base64.b64decode(data, validate=True).decode("utf-8").strip()
        redact_value(value)
    except urllib.error.HTTPError as exc:
        raise StepError(f"Secret lookup failed with HTTP {exc.code}.", code="secret_lookup_failed") from None
    except (OSError, ValueError, KeyError, TypeError):
        raise StepError("Secret lookup failed.", code="secret_lookup_failed") from None
    if not value:
        raise StepError("The secret is empty.", code="secret_empty")
    return value
