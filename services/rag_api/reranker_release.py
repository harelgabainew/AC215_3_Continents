"""Poll a Cloud Storage release pointer and swap in gated reranker weights.

The training pipeline publishes an exported checkpoint under
`<RERANKER_RELEASE_URI>/<prefix>/` and then writes `<RERANKER_RELEASE_URI>/current.json`
last. This module reads that pointer with the Cloud Storage JSON API and the
Cloud Run metadata-server token (no listing, stdlib only), downloads the release
into a fresh temporary directory, checks the manifest hash and loads it through
`SeriesReranker.load`, which runs `validate_artifact`. The current scorer (the
image's baked model, a previous release or none) stays in use until a new
release has loaded completely. Status and logs carry error codes only: no
exception text, tokens, bucket names or filesystem paths.
"""

import hashlib
import json
import logging
import os
import re
import shutil
import tempfile
import threading
from http.client import HTTPException
from pathlib import Path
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
DEFAULT_POLL_SECONDS = 300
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
MAX_POINTER_BYTES = 64 * 1024
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_WEIGHTS_BYTES = 1024 ** 3  # Cloud Run's /tmp counts against instance memory
CHUNK_BYTES = 1024 * 1024
# Failures that a later poll can fix without a new pointer; others mark the
# pointer document as rejected until its content changes.
RETRYABLE = frozenset({
    "token_unavailable", "network_error", "http_error", "not_found", "unexpected_error",
    "stopped",
})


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


def parse_poll_seconds(value):
    text = (value or "").strip()
    if not text:
        return DEFAULT_POLL_SECONDS
    if not (text.isascii() and text.isdigit()) or int(text) > 86400:
        raise ValueError("RERANKER_RELEASE_POLL_SECONDS must be an integer from 0 to 86400")
    return int(text)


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

    def _open(self, request):
        try:
            return self._opener.open(request, timeout=self.timeout)
        except HTTPError as error:
            error.close()
            raise ReleaseError("not_found" if error.code == 404 else "http_error") from None
        except (URLError, OSError, HTTPException, ValueError):
            raise ReleaseError("network_error") from None

    def _token(self):
        request = Request(TOKEN_URL, headers={"Metadata-Flavor": "Google"})
        try:
            with self._open(request) as response:
                token = json.loads(response.read(MAX_POINTER_BYTES)).get("access_token")
        except (ReleaseError, ValueError, AttributeError, OSError, HTTPException):
            raise ReleaseError("token_unavailable") from None
        if not isinstance(token, str) or not token:
            raise ReleaseError("token_unavailable")
        return token

    def _object(self, name):
        url = OBJECT_URL.format(bucket=quote(self.bucket, safe=""), name=quote(name, safe=""))
        request = Request(url)
        # Unredirected: never copied to another request.
        request.add_unredirected_header("Authorization", f"Bearer {self._token()}")
        return self._open(request)

    def read(self, name, limit):
        with self._object(name) as response:
            try:
                data = response.read(limit + 1)
            except (OSError, HTTPException):
                raise ReleaseError("network_error") from None
        if len(data) > limit:
            raise ReleaseError("release_too_large")
        return data

    def download(self, name, destination, limit):
        size = 0
        with self._object(name) as response, open(destination, "xb") as file:
            while True:
                try:
                    chunk = response.read(CHUNK_BYTES)
                except (OSError, HTTPException):
                    raise ReleaseError("network_error") from None
                if not chunk:
                    return
                size += len(chunk)
                if size > limit:
                    raise ReleaseError("release_too_large")
                file.write(chunk)


class ReleaseWatcher:
    """Check the pointer at start and every `poll_seconds` (0: once) in a daemon thread."""

    def __init__(self, reranker, uri, embedding_revision, poll_seconds=DEFAULT_POLL_SECONDS,
                 *, reader=None, loader=None, workdir=None):
        bucket, self.prefix = parse_release_uri(uri)
        self.reranker = reranker
        self.embedding_revision = embedding_revision
        self.poll_seconds = poll_seconds
        self.reader = reader or GcsReader(bucket)
        self.loader = loader or SeriesReranker.load
        self.workdir = workdir
        self._release_dir = None  # only directories this watcher created
        self._rejected_pointer = self._rejected_code = None
        self._stop = threading.Event()
        self._thread = None
        reranker.configure_release()

    @classmethod
    def from_env(cls, reranker, embedding_revision):
        """Start a watcher if a release URI is configured and reranking is on."""
        uri = os.getenv("RERANKER_RELEASE_URI", "").strip()
        if reranker.mode == "off" or not uri:
            return None
        watcher = cls(reranker, uri, embedding_revision,
                      parse_poll_seconds(os.getenv("RERANKER_RELEASE_POLL_SECONDS")))
        watcher.start()
        return watcher

    def _name(self, *parts):
        return "/".join(part for part in (self.prefix, *parts) if part)

    def check_once(self):
        """Return True when a new release was installed; never raises."""
        pointer_sha = None
        try:
            raw = self.reader.read(self._name(POINTER_NAME), MAX_POINTER_BYTES)
            pointer_sha = hashlib.sha256(raw).hexdigest()
            if pointer_sha == self._rejected_pointer:
                # Keep the earlier error; do not download again until the pointer changes.
                self.reranker.record_release_check(self._rejected_code)
                return False
            pointer = parse_pointer(raw)
            if pointer["manifest_sha256"] == self.reranker.release_manifest_sha256():
                self.reranker.record_release_check(None)
                return False
            self._install(pointer)
            return True
        except ReleaseError as error:
            self._reject(error.code, pointer_sha, error.exception_type)
        except Exception as error:  # a background thread must never die
            self._reject("unexpected_error", pointer_sha, type(error).__name__)
        return False

    def _install(self, pointer):
        directory = Path(tempfile.mkdtemp(prefix="reranker-release-", dir=self.workdir))
        try:
            manifest_name = self._name(pointer["prefix"], "manifest.json")
            manifest_bytes = self.reader.read(manifest_name, MAX_MANIFEST_BYTES)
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
                if self._stop.is_set():
                    raise ReleaseError("stopped")
                limit = MAX_WEIGHTS_BYTES if name == "model.safetensors" else MAX_FILE_BYTES
                self.reader.download(self._name(pointer["prefix"], name), directory / name, limit)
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
        self._rejected_pointer = self._rejected_code = None
        LOGGER.info("reranker_release_loaded", extra={
            "model_version": pointer["model_version"],
            "manifest_sha256": pointer["manifest_sha256"],
        })
        # In-flight requests may still hold the old scorer; its weights are in
        # memory and unlinking open files is safe on Linux.
        if previous is not None:
            shutil.rmtree(previous, ignore_errors=True)

    def _reject(self, code, pointer_sha, exception_type=None):
        if code not in RETRYABLE and pointer_sha is not None:
            self._rejected_pointer, self._rejected_code = pointer_sha, code
        self.reranker.record_release_check(code)
        extra = {"error_type": code}
        if exception_type:
            extra["exception_type"] = exception_type
        LOGGER.warning("reranker_release_unavailable", extra=extra)

    def _run(self):
        while not self._stop.is_set():
            self.check_once()
            if self.poll_seconds == 0 or self._stop.wait(self.poll_seconds):
                return

    def start(self):
        self._thread = threading.Thread(target=self._run, name="reranker-release", daemon=True)
        self._thread.start()
        return self._thread

    def stop(self, timeout=None):
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout)
