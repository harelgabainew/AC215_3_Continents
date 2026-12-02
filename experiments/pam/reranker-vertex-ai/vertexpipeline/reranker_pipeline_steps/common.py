"""Shared argument checks, Cloud Storage FUSE paths, Google API calls, Secret Manager access and JSON logs.

Trimmed from services/ere/vertexpipeline/ere_pipeline_steps/common.py: the same
logging shape, redaction, run_step, fuse_path and read_secret behavior.
"""

import base64
from datetime import datetime, timezone
import json
import logging
import os
import re
import sys
import time
import traceback
import urllib.error
import urllib.request


# Vertex AI mounts Cloud Storage with FUSE: gs://BUCKET/path -> /gcs/BUCKET/path.
FUSE_ROOT = "/gcs"
TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
SECRET_ACCESS_URL = "https://secretmanager.googleapis.com/v1/{}:access"

_BUCKET = re.compile(r"[a-z0-9][a-z0-9_.-]{1,61}[a-z0-9]")
_SEGMENT = re.compile(r"[A-Za-z0-9_.=-]{1,255}")
_JOB = re.compile(r"[a-z0-9][a-z0-9-]{0,127}")
_SECRET = re.compile(
    r"projects/[a-z0-9][a-z0-9-]{0,62}/secrets/[A-Za-z0-9_-]{1,255}/versions/(latest|[1-9][0-9]*)"
)

SERVICE = "reranker-pipeline"

# Defense in depth for log lines: the metadata token travels as a bearer header.
# Known secret values (the W&B key) are also replaced literally (see `redact_value`).
_REDACT_PATTERNS = ((re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1[REDACTED]"),)
_REDACT_VALUES = set()
# LogRecord attributes that are not `extra` fields.
_RECORD_ATTRS = frozenset(vars(logging.LogRecord("", 0, "", 0, "", None, None))) | {"message", "asctime"}


class StepError(Exception):
    """A safe, user-facing failure; the message never contains credentials."""

    def __init__(self, message, code="invalid_argument", exit_code=1):
        super().__init__(message)
        self.code = code
        self.exit_code = exit_code


def redact_value(value):
    """Never write this value in a log line (applied after JSON encoding)."""
    if isinstance(value, str) and len(value) >= 8:
        _REDACT_VALUES.add(value)


def redact(text):
    for pattern, replacement in _REDACT_PATTERNS:
        text = pattern.sub(replacement, text)
    for value in _REDACT_VALUES:
        text = text.replace(value, "[REDACTED]")
    return text


class JsonFormatter(logging.Formatter):
    """One JSON object per line in the services' shape, plus pipeline context."""

    def __init__(self, step, pipeline_job):
        super().__init__()
        self.step = step
        self.pipeline_job = pipeline_job

    def format(self, record):
        created = datetime.fromtimestamp(record.created, timezone.utc)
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
    """Route all logging to JSON lines on stdout; call before any other work."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(step, str(pipeline_job)[:256]))
    root = logging.getLogger()
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    root.setLevel(level if level in logging.getLevelNamesMapping() else logging.INFO)
    root.handlers.clear()
    root.addHandler(handler)
    logging.captureWarnings(True)
    return logging.getLogger("reranker_pipeline." + step)


def elapsed_ms(started):
    return round((time.perf_counter() - started) * 1000, 1)


def secret_name_field(name):
    """The Secret Manager resource name if well formed; never an arbitrary value."""
    return name if isinstance(name, str) and _SECRET.fullmatch(name) else "<invalid>"


def run_step(log, started_fields, body):
    """Log step_started, run body() -> exit code, then step_completed or step_failed."""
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


def fuse_path(uri):
    """Map gs://bucket/path (no trailing slash) to the Vertex FUSE mount."""
    if not isinstance(uri, str) or not uri.startswith("gs://") or uri.endswith("/"):
        raise StepError("runs_root must look like gs://BUCKET/path with no trailing slash.",
                        code="invalid_runs_root")
    bucket, _, rest = uri[len("gs://"):].partition("/")
    if not _BUCKET.fullmatch(bucket) or ".." in bucket or bucket.startswith("goog"):
        raise StepError("runs_root has an invalid bucket name.", code="invalid_runs_root")
    segments = rest.split("/") if rest else []
    if any(not _SEGMENT.fullmatch(s) or s in (".", "..") for s in segments):
        raise StepError("runs_root has an invalid object path.", code="invalid_runs_root")
    return "/".join([FUSE_ROOT, bucket, *segments])


def job_dir(runs_root, job_name):
    """(FUSE path, gs:// URI) of <runs_root>/<job_name>."""
    if not isinstance(job_name, str) or not _JOB.fullmatch(job_name):
        raise StepError("The pipeline job name is not a valid run directory name.", code="invalid_job_name")
    return fuse_path(runs_root) + "/" + job_name, runs_root + "/" + job_name


def _get_json(request):
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def access_token():
    """The step's service-account access token from the metadata server; registered for redaction."""
    token = _get_json(urllib.request.Request(TOKEN_URL, headers={"Metadata-Flavor": "Google"}))["access_token"]
    redact_value(token)
    return token


def api_request(method, url, body=None, *, code="api_request_failed"):
    """JSON call to a Google API with the step's token. Errors carry the HTTP status, never the token."""
    data = None if body is None else json.dumps(body).encode("utf-8")
    try:
        request = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": "Bearer " + access_token(), "Content-Type": "application/json",
        })
        return _get_json(request)
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = json.loads(exc.read())["error"]["message"][:500]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        raise StepError(redact(f"{method} {url.split('?')[0]} failed with HTTP {exc.code}. {detail}".strip()),
                        code=code) from None
    except (OSError, ValueError, KeyError, TypeError):
        raise StepError(f"{method} {url.split('?')[0]} failed.", code=code) from None


def read_secret(name):
    """Return a Secret Manager version's text using the metadata-server token.

    Neither the token nor the secret is logged or included in errors; both are
    registered with `redact_value` as soon as they are read.
    """
    if not isinstance(name, str) or not _SECRET.fullmatch(name):
        raise StepError("wandb_secret must look like projects/P/secrets/S/versions/latest.",
                        code="invalid_secret_name")
    try:
        access = urllib.request.Request(
            SECRET_ACCESS_URL.format(name), headers={"Authorization": "Bearer " + access_token()}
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
