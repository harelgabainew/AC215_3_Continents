"""Load gated reranker weights from a Cloud Storage release pointer.

The training pipeline publishes an exported checkpoint under
`<RERANKER_RELEASE_URI>/<prefix>/` and then writes `<RERANKER_RELEASE_URI>/current.json`
last. This module reads that pointer with the Cloud Storage JSON API and the
Cloud Run metadata-server token (no listing, stdlib only), downloads the release
into a fresh temporary directory, checks the manifest hash and loads it through
`SeriesReranker.load`, which runs `validate_artifact`. The current scorer (the
image's baked model, a previous release or none) stays in use until a new
release has loaded completely. Status and logs carry error codes only: no
exception text, tokens, bucket names or filesystem paths.

There is no background poll and no refresh endpoint, so an idle instance can
scale to zero. The API lifespan runs one check before the port opens, retrying
transient failures a few times within the check's time budget. The release
pipeline starts a new Cloud Run revision after it publishes; each new instance
loads the current release once, at startup.
"""

import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import time
from http.client import HTTPException
from pathlib import Path
from time import monotonic
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from services.rag_api.reranker import SeriesReranker

LOGGER = logging.getLogger("uvicorn.error.reranker")

POINTER_NAME = "current.json"
RELEASE_FILES = frozenset({
    "config.json", "config_sentence_transformers.json", "model.safetensors",
    "modules.json", "sentence_bert_config.json", "tokenizer.json",
    "tokenizer_config.json", "manifest.json",
})
URI_PATTERN = re.compile(
    r"gs://(?P<bucket>[a-z0-9][a-z0-9_.-]{1,61}[a-z0-9])(?:/(?P<prefix>[A-Za-z0-9_.=/-]+))?"
)
MODEL_VERSION = re.compile(r"cross-encoder-[0-9a-f]{16}")
SHA256 = re.compile(r"[0-9a-f]{64}")
# Only the job's own ID (last path segment): no project number in /ready.
PIPELINE_JOB = re.compile(r"[A-Za-z0-9_.@-]{1,128}")
TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
OBJECT_URL = "https://storage.googleapis.com/storage/v1/b/{bucket}/o/{name}?alt=media"
TIMEOUT_SECONDS = 30
# Budget for one check's reads, checked before each connection and between body
# chunks; TIMEOUT_SECONDS bounds each socket operation (connect, one receive).
# Not a hard bound: a connection, headers or chunk framing that trickles in can
# run past it. Loading the downloaded model comes on top.
CHECK_DEADLINE_SECONDS = 60
MAX_POINTER_BYTES = 64 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_WEIGHTS_BYTES = 1024 ** 3  # Cloud Run's /tmp counts against instance memory
CHUNK_BYTES = 1024 * 1024
# The check runs once per instance, so transient failures are retried inside it:
# at most STARTUP_ATTEMPTS attempts, pausing RETRY_DELAYS_SECONDS between them, and
# only while the CHECK_DEADLINE_SECONDS budget has time left. Not retried:
# not_found (normal before the first release), timeout (budget spent),
# unexpected_error and every rejection of the pointer or release.
STARTUP_ATTEMPTS = 3
RETRY_DELAYS_SECONDS = (2, 5)
RETRYABLE = frozenset({"token_unavailable", "network_error", "http_error"})


class ReleaseError(Exception):
    """A release check failed; `code` is the only detail that is reported."""

    def __init__(self, code, exception_type=None):
        super().__init__(code)
        self.code = code
        self.exception_type = exception_type


def parse_release_uri(uri):
    """Return (bucket, prefix) for `gs://bucket` or `gs://bucket/prefix`."""
    match = URI_PATTERN.fullmatch(uri or "")
    prefix = match and match.group("prefix")
    if not match or (prefix and (prefix.endswith("/") or "//" in prefix
            or any(part in {".", ".."} for part in prefix.split("/")))):
        raise ValueError("RERANKER_RELEASE_URI must be gs://BUCKET or gs://BUCKET/PREFIX")
    return match.group("bucket"), prefix or ""


def parse_pointer(raw):
    """Validate the untrusted pointer; return only the fields the loader uses."""
    try:
        pointer = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ReleaseError("invalid_pointer") from None
    if not isinstance(pointer, dict):
        raise ReleaseError("invalid_pointer")
    schema, files = pointer.get("schema"), pointer.get("files")
    texts = [pointer.get(key) for key in ("model_version", "manifest_sha256", "prefix")]
    if (
        type(schema) is not int or schema != 1
        or not all(isinstance(text, str) for text in texts)
        or not MODEL_VERSION.fullmatch(texts[0])
        or not SHA256.fullmatch(texts[1])
        or not MODEL_VERSION.fullmatch(texts[2])
        or not isinstance(files, list) or len(files) != len(RELEASE_FILES)
        or not all(isinstance(name, str) for name in files)
        or set(files) != RELEASE_FILES
    ):
        raise ReleaseError("invalid_pointer")
    job = pointer.get("pipeline_job")
    job = job.rsplit("/", 1)[-1] if isinstance(job, str) else None
    return {
        "model_version": texts[0], "manifest_sha256": texts[1], "prefix": texts[2],
        "pipeline_job": job if job and PIPELINE_JOB.fullmatch(job) else None,
    }


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # a 3xx becomes an HTTPError; the token never follows it


class GcsReader:
    """Minimal Cloud Storage JSON API reader authenticated by the metadata server."""

    def __init__(self, bucket, timeout=TIMEOUT_SECONDS):
        self.bucket = bucket
        self.timeout = timeout
        # No environment proxies: the metadata token response is plain HTTP.
        self._opener = build_opener(ProxyHandler({}), _NoRedirect)

    def _open(self, request, deadline=None):
        timeout = self.timeout
        if deadline is not None:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise ReleaseError("timeout")
            timeout = min(timeout, remaining)
        try:
            return self._opener.open(request, timeout=timeout)
        except HTTPError as error:
            error.close()
            raise ReleaseError("not_found" if error.code == 404 else "http_error") from None
        except (URLError, OSError, HTTPException, ValueError):
            raise ReleaseError("network_error") from None

    def _token(self, deadline):
        request = Request(TOKEN_URL, headers={"Metadata-Flavor": "Google"})
        try:
            with self._open(request, deadline) as response:
                token = json.loads(response.read(MAX_POINTER_BYTES)).get("access_token")
        except ReleaseError as error:
            raise ReleaseError("timeout" if error.code == "timeout" else "token_unavailable") from None
        except (ValueError, AttributeError, OSError, HTTPException):
            raise ReleaseError("token_unavailable") from None
        if not isinstance(token, str) or not token:
            raise ReleaseError("token_unavailable")
        return token

    def _object(self, name, deadline):
        url = OBJECT_URL.format(bucket=quote(self.bucket, safe=""), name=quote(name, safe=""))
        request = Request(url)
        # Unredirected: never copied to another request.
        request.add_unredirected_header("Authorization", f"Bearer {self._token(deadline)}")
        return self._open(request, deadline)

    @staticmethod
    def _declared_length(response):
        """Content-Length as a non-negative int; None if absent or unusable (chunked)."""
        headers = getattr(response, "headers", None)
        value = headers.get("Content-Length") if headers is not None else None
        try:
            length = int(value)
        except (TypeError, ValueError):
            return None
        return length if length >= 0 else None

    def _copy(self, name, write, limit, deadline):
        size = 0
        with self._object(name, deadline) as response:
            declared = self._declared_length(response)
            while True:
                if deadline is not None and monotonic() > deadline:
                    raise ReleaseError("timeout")
                try:
                    # At most one socket read per call, so the deadline is checked often.
                    chunk = response.read1(CHUNK_BYTES)
                except (OSError, HTTPException):
                    raise ReleaseError("network_error") from None
                if not chunk:
                    # read1() returns b"" at an early EOF without raising.
                    if declared is not None and size < declared:
                        raise ReleaseError("network_error")
                    return
                size += len(chunk)
                if size > limit:
                    raise ReleaseError("release_too_large")
                write(chunk)

    def read(self, name, limit, deadline=None):
        chunks = []
        self._copy(name, chunks.append, limit, deadline)
        return b"".join(chunks)

    def download(self, name, destination, limit, deadline=None):
        with open(destination, "xb") as file:
            self._copy(name, file.write, limit, deadline)


class ReleaseLoader:
    """Check the release pointer once, at startup (a new revision loads a new release)."""

    def __init__(self, reranker, uri, embedding_revision, *, reader=None, loader=None, workdir=None,
                 sleep=time.sleep):
        bucket, self.prefix = parse_release_uri(uri)
        self.reranker = reranker
        self.embedding_revision = embedding_revision
        self.reader = reader or GcsReader(bucket)
        self.loader = loader or SeriesReranker.load
        self.workdir = workdir
        self._release_dir = None  # only directories this loader created
        self._sleep = sleep
        reranker.configure_release()

    @classmethod
    def from_env(cls, reranker, embedding_revision):
        """Return a loader if a release URI is configured and reranking is on.

        Makes no request; the caller runs `check_once()`.
        """
        uri = os.getenv("RERANKER_RELEASE_URI", "").strip()
        if reranker.mode == "off" or not uri:
            return None
        return cls(reranker, uri, embedding_revision)

    def _name(self, *parts):
        return "/".join(part for part in (self.prefix, *parts) if part)

    def check_once(self):
        """Return True when a new release was installed; never raises (except
        BaseException such as KeyboardInterrupt). Not thread-safe: the lifespan is
        the only caller and runs it once, before the port opens. Transient errors
        are retried (see STARTUP_ATTEMPTS) within the one CHECK_DEADLINE_SECONDS
        budget; any other failure is recorded and keeps the current scorer."""
        deadline = monotonic() + CHECK_DEADLINE_SECONDS
        for attempt in range(1, STARTUP_ATTEMPTS + 1):
            try:
                return self._check(deadline)
            except ReleaseError as error:
                code, exception_type = error.code, error.exception_type
            except Exception as error:  # startup must not fail
                code, exception_type = "unexpected_error", type(error).__name__
            if code in RETRYABLE and attempt < STARTUP_ATTEMPTS:
                delay = RETRY_DELAYS_SECONDS[min(attempt - 1, len(RETRY_DELAYS_SECONDS) - 1)]
                if monotonic() + delay < deadline:
                    LOGGER.info("reranker_release_retry", extra={"error_type": code, "attempt": attempt})
                    self._sleep(delay)
                    continue
            self._reject(code, exception_type)
            return False
        return False  # unreachable: the last attempt returns above

    def _check(self, deadline):
        raw = self.reader.read(self._name(POINTER_NAME), MAX_POINTER_BYTES, deadline=deadline)
        pointer = parse_pointer(raw)
        if pointer["manifest_sha256"] == self.reranker.release_manifest_sha256():
            self.reranker.record_release_check(None)
            return False
        self._install(pointer, deadline)
        return True

    @staticmethod
    def _check_deadline(deadline):
        if monotonic() > deadline:
            raise ReleaseError("timeout")

    def _install(self, pointer, deadline):
        directory = Path(tempfile.mkdtemp(prefix="reranker-release-", dir=self.workdir))
        try:
            self._check_deadline(deadline)
            manifest_name = self._name(pointer["prefix"], "manifest.json")
            manifest_bytes = self.reader.read(manifest_name, MAX_MANIFEST_BYTES, deadline=deadline)
            # Check before downloading the weights; validate_artifact checks the rest.
            if hashlib.sha256(manifest_bytes).hexdigest() != pointer["manifest_sha256"]:
                raise ReleaseError("manifest_hash_mismatch")
            try:
                manifest = json.loads(manifest_bytes.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                raise ReleaseError("artifact_rejected") from None
            if not isinstance(manifest, dict) or manifest.get("model_version") != pointer["model_version"]:
                raise ReleaseError("pointer_mismatch")
            (directory / "manifest.json").write_bytes(manifest_bytes)
            for name in sorted(RELEASE_FILES - {"manifest.json"}):
                self._check_deadline(deadline)
                limit = MAX_WEIGHTS_BYTES if name == "model.safetensors" else MAX_FILE_BYTES
                self.reader.download(self._name(pointer["prefix"], name), directory / name, limit,
                                     deadline=deadline)
            self._check_deadline(deadline)
            try:
                scorer = self.loader(directory, self.embedding_revision)
            except Exception as error:
                raise ReleaseError("artifact_rejected", type(error).__name__) from None
            if getattr(scorer, "version", None) != pointer["model_version"]:
                raise ReleaseError("pointer_mismatch")
            self.reranker.install_release(scorer, {
                "model_version": pointer["model_version"],
                "manifest_sha256": pointer["manifest_sha256"],
                "pipeline_job": pointer["pipeline_job"],
            })
        except BaseException:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        previous, self._release_dir = self._release_dir, directory
        LOGGER.info("reranker_release_loaded", extra={
            "model_version": pointer["model_version"],
            "manifest_sha256": pointer["manifest_sha256"],
        })
        # In-flight requests may still hold the old scorer; its weights are in
        # memory and unlinking open files is safe on Linux.
        if previous is not None:
            shutil.rmtree(previous, ignore_errors=True)

    def _reject(self, code, exception_type=None):
        self.reranker.record_release_check(code)
        extra = {"error_type": code}
        if exception_type:
            extra["exception_type"] = exception_type
        LOGGER.warning("reranker_release_unavailable", extra=extra)
