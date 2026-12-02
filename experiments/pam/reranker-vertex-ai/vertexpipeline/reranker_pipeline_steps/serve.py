"""Vertex AI custom prediction container for a trained reranker cross-encoder.

deploy.py starts it in the CPU image as ``python -m reranker_pipeline_steps.serve``
with MODEL_GCS_URI, MODEL_SHA256 and MODEL_VERSION. At start-up it copies the
weights from the runs bucket, checks their SHA-256, loads the cross-encoder and
then serves Vertex AI's routes on AIP_HTTP_PORT:

    GET  AIP_HEALTH_ROUTE   {"status": "ok", "model_version": "..."}
    POST AIP_PREDICT_ROUTE  {"instances": [{"query": "...", "document": "..."}, ...]}
                         -> {"predictions": [{"score": 1.23}, ...]}

Scores are raw cross-encoder logits, one per (query, document) pair in request
order. Higher means more relevant; sort a query's candidates by score. They are
ranking scores, not probabilities. Documents should be built the same way as in
training (catalog chunks from retrieval.Corpus); other text is out of distribution.
"""

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

from . import common

STORAGE_API = "https://storage.googleapis.com/storage/v1/b"
MAX_BODY_BYTES = 1_500_000  # Vertex AI's online prediction request limit
MAX_INSTANCES = 256
MAX_QUERY_CHARS = 2_000
MAX_DOCUMENT_CHARS = 8_000
MAX_LENGTH = 256  # tokens, as in training


def parse_instances(body):
    """Return [(query, document), ...] from a predict request body, or raise ValueError."""
    try:
        payload = json.loads(body)
    except ValueError:
        raise ValueError("Request body is not JSON.") from None
    instances = payload.get("instances") if isinstance(payload, dict) else None
    if not isinstance(instances, list) or not instances:
        raise ValueError("Request needs a non-empty 'instances' list.")
    if len(instances) > MAX_INSTANCES:
        raise ValueError(f"At most {MAX_INSTANCES} instances per request.")
    pairs = []
    for index, instance in enumerate(instances):
        query = instance.get("query") if isinstance(instance, dict) else None
        document = instance.get("document") if isinstance(instance, dict) else None
        if not isinstance(query, str) or not query.strip() or not isinstance(document, str) or not document.strip():
            raise ValueError(f"Instance {index} needs non-empty string 'query' and 'document'.")
        if len(query) > MAX_QUERY_CHARS or len(document) > MAX_DOCUMENT_CHARS:
            raise ValueError(f"Instance {index} exceeds {MAX_QUERY_CHARS} query or {MAX_DOCUMENT_CHARS} document characters.")
        pairs.append((query, document))
    return pairs


def split_gcs_uri(uri):
    if not isinstance(uri, str) or not uri.startswith("gs://") or uri.endswith("/"):
        raise common.StepError("MODEL_GCS_URI must look like gs://BUCKET/path with no trailing slash.",
                               code="invalid_model_uri")
    bucket, _, prefix = uri[len("gs://"):].partition("/")
    if not bucket or not prefix:
        raise common.StepError("MODEL_GCS_URI needs a bucket and an object prefix.", code="invalid_model_uri")
    return bucket, prefix


def download_model(uri, target):
    """Copy every object under gs://bucket/prefix/ into target/, keeping relative paths."""
    bucket, prefix = split_gcs_uri(uri)
    names, page = [], None
    while True:
        query = {"prefix": prefix + "/", "fields": "items(name),nextPageToken"}
        if page:
            query["pageToken"] = page
        listing = common.api_request("GET", f"{STORAGE_API}/{bucket}/o?{urllib.parse.urlencode(query)}",
                                     code="model_list_failed")
        names += [item["name"] for item in listing.get("items", [])]
        page = listing.get("nextPageToken")
        if not page:
            break
    if not names:
        raise common.StepError(f"No model files under {uri}.", code="model_missing")
    for name in names:
        relative = Path(name[len(prefix) + 1:])
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise common.StepError("A model object has an unsafe name.", code="model_unsafe_name")
        destination = Path(target, relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = f"{STORAGE_API}/{bucket}/o/{urllib.parse.quote(name, safe='')}?alt=media"
        request = urllib.request.Request(url, headers={"Authorization": "Bearer " + common.access_token()})
        try:
            with urllib.request.urlopen(request, timeout=300) as response, open(destination, "wb") as handle:
                while block := response.read(1 << 20):
                    handle.write(block)
        except OSError:
            raise common.StepError(f"Downloading {relative} failed.", code="model_download_failed") from None
    return len(names)


def file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Scorer:
    """Thread-safe wrapper: one predict at a time on the shared model."""

    def __init__(self, model, version):
        self.model, self.version, self.lock = model, version, threading.Lock()

    def score(self, pairs):
        with self.lock:
            scores = self.model.predict(pairs, batch_size=32, show_progress_bar=False)
        return [{"score": float(value)} for value in list(scores)]


def make_handler(scorer, log, health_route, predict_route):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, payload):
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == health_route:
                self.send_json(200, {"status": "ok", "model_version": scorer.version})
            else:
                self.send_json(404, {"error": "Not found."})

        def do_POST(self):
            if self.path != predict_route:
                self.send_json(404, {"error": "Not found."})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY_BYTES:
                self.send_json(413 if length > 0 else 400, {"error": "Request body is empty or too large."})
                return
            started = time.perf_counter()
            try:
                pairs = parse_instances(self.rfile.read(length))
            except ValueError as exc:
                log.warning("predict_rejected", extra={"error_message": str(exc)})
                self.send_json(400, {"error": str(exc)})
                return
            try:
                predictions = scorer.score(pairs)
            except Exception:
                log.exception("predict_failed", extra={"instances": len(pairs)})
                self.send_json(500, {"error": "Scoring failed."})
                return
            log.info("predict_completed", extra={"instances": len(pairs), "duration_ms": common.elapsed_ms(started)})
            self.send_json(200, {"predictions": predictions})

        def log_message(self, format, *args):
            pass  # requests are logged as JSON above; health checks would flood the log

    return Handler


def load_scorer(log):
    uri, expected, version = (os.environ.get(k, "") for k in ("MODEL_GCS_URI", "MODEL_SHA256", "MODEL_VERSION"))
    target = Path(tempfile.mkdtemp(prefix="reranker-model-"))
    started = time.perf_counter()
    files = download_model(uri, target)
    actual = file_sha256(target / "model.safetensors")
    if actual != expected:
        raise common.StepError("Downloaded weights do not match MODEL_SHA256.", code="weights_mismatch")
    from sentence_transformers import CrossEncoder

    model = CrossEncoder(str(target), device="cpu", max_length=MAX_LENGTH, local_files_only=True)
    log.info("model_loaded", extra={"model_uri": uri, "model_version": version, "weights_sha256": actual,
                                    "files": files, "duration_ms": common.elapsed_ms(started)})
    return Scorer(model, version)


def main():
    log = common.setup_logging("serve", os.environ.get("MODEL_VERSION", "unknown"))
    try:
        scorer = load_scorer(log)
    except common.StepError as exc:
        log.error("serve_start_failed", extra={"error_code": exc.code, "error_message": str(exc)})
        return 1
    except Exception:
        log.exception("serve_start_failed", extra={"error_code": "unexpected_error"})
        return 1
    port = int(os.environ.get("AIP_HTTP_PORT", "8080"))
    handler = make_handler(scorer, log, os.environ.get("AIP_HEALTH_ROUTE", "/health"),
                           os.environ.get("AIP_PREDICT_ROUTE", "/predict"))
    server = ThreadingHTTPServer(("0.0.0.0", port), handler)
    log.info("serve_started", extra={"port": port, "model_version": scorer.version})
    server.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
