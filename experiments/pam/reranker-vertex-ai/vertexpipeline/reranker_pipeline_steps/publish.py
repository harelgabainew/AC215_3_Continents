"""Publish the gate's candidate as a RAG-service reranker release.

Runs only after gate.py writes decision ``publish``. Steps:
1. Read <runs_root>/<job_name>/gate/gate.json and check the candidate's weights
   against the SHA-256 in its manifest and in the gate record.
2. Export the run with antagonist_ml.training.export_reranker.export, the same
   exporter that produced the approved series-reranker-v1. It refuses runs whose
   catalog, document version or embedding revision do not match the current
   retrieval policy, and writes the manifest that services/rag_api validates.
   The export lands in <releases_root>/<model_version>/.
3. Write <releases_root>/published/<job_name>.json, then <releases_root>/current.json
   last.
4. With --rag-service and --rag-url, roll the RAG service onto the release:
   a. Read the Cloud Run service (Admin API v2), set its template label
      ``reranker-publish`` to this job's name and write it back (with its etag).
      A template change starts a new revision; every new instance loads
      current.json at startup. Cloud Run moves traffic once the revision passes
      its startup probe and lets in-flight requests on the old one finish.
   b. Poll the service until the new revision is the latest ready one
      (``rag_revision_failed`` if it fails or times out; current.json is restored
      because the old revision keeps serving the previous release).
   c. Option (a) verification: GET <rag-url>/ready with an ID token and compare
      reranker.release.manifest_sha256 with what was published. Traffic moves over
      a few seconds, so an older answer is asked again.
      - Error reported for the release: restore the previous current.json, start
        another revision so instances reload it, fail ``rag_release_rejected``.
      - Still another release, /ready unavailable: fail ``rag_verify_failed`` and
        keep current.json (instances already load it at startup).
   The RAG stack's Pulumi ignores changes to the label, so Pulumi does not drift.

Release layout (the contract services/rag_api/reranker_release.py reads):

    <releases_root>/<model_version>/{8 files below}
    <releases_root>/current.json = {"schema": 1, "model_version", "manifest_sha256",
        "prefix": <model_version>, "files": [...], "pipeline_job", "candidate",
        "mrr_at_5_before", "mrr_at_5_after", "published_at"}

Releases are immutable: an existing <model_version>/ is reused only when its
manifest matches the candidate's weights.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import common

POINTER_SCHEMA = 1
# export_reranker.MODEL_FILES plus the manifest; the RAG service accepts exactly these.
RELEASE_FILES = (
    "config.json", "config_sentence_transformers.json", "model.safetensors",
    "modules.json", "sentence_bert_config.json", "tokenizer.json",
    "tokenizer_config.json", "manifest.json",
)


TOKEN_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token"
IDENTITY_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"
RUN_API = "https://run.googleapis.com/v2/"
REVISION_LABEL = "reranker-publish"
_RAG_SERVICE = re.compile(r"projects/[a-z0-9-]{1,63}/locations/[a-z0-9-]{1,63}/services/[a-z0-9-]{1,63}")
_RAG_URL = re.compile(r"https://[a-z0-9][a-z0-9.-]{0,253}(:[0-9]{1,5})?")
# A revision start was measured at 50-62 s; allow image pull, the release load and
# Cloud Run's own rollout time with a wide margin.
ROLLOUT_TIMEOUT_SECONDS = 15 * 60
ROLLOUT_POLL_SECONDS = 10
# /ready checks after the rollout: traffic shifts over a few seconds.
READY_ATTEMPTS = 6
READY_RETRY_SECONDS = 10
READY_TIMEOUT_SECONDS = 120


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def existing_release(path, version, weights):
    """Manifest of an earlier export of the same weights, or a StepError if it is not one."""
    manifest_path = path / "manifest.json"
    if not manifest_path.is_file():
        raise common.StepError(f"{version}/ exists without a manifest (an interrupted export); remove it and rerun.",
                               code="release_incomplete")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = manifest.get("files", {})
    if manifest.get("model_version") != version or files.get("model.safetensors") != weights:
        raise common.StepError(f"{version}/ holds a different model.", code="release_conflict")
    if any(sha256(path / name) != expected for name, expected in files.items()):
        raise common.StepError(f"{version}/ files do not match their manifest.", code="release_corrupt")
    return manifest


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def metadata(url, what):
    request = urllib.request.Request(url, headers={"Metadata-Flavor": "Google"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except (OSError, ValueError):
        raise common.StepError(f"Could not get {what} from the metadata server.", code="rag_revision_failed") from None


def access_token():
    token = json.loads(metadata(TOKEN_URL, "an access token"))["access_token"]
    common.redact_value(token)
    return token


def identity_token(audience):
    """ID token for `audience` (the RAG origin), as the step's service account."""
    url = IDENTITY_URL + "?" + urllib.parse.urlencode({"audience": audience, "format": "full"})
    token = metadata(url, "an ID token").strip()
    common.redact_value(token)
    return token


def run_api(method, name, body=None):
    """Cloud Run Admin API v2 call; errors carry the HTTP status and API message, never the token."""
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(RUN_API + name, data=data, method=method, headers={
        "Authorization": "Bearer " + access_token(), "Content-Type": "application/json",
    })
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read())["error"]["message"][:300]
        except (OSError, ValueError, KeyError, TypeError):
            detail = ""
        raise common.StepError(common.redact(f"Cloud Run {method} failed with HTTP {exc.code}. {detail}".strip()),
                               code="rag_revision_failed") from None
    except (OSError, ValueError):
        raise common.StepError(f"Cloud Run {method} failed.", code="rag_revision_failed") from None


def start_revision(service, label_value):
    """Set the template label and write the service back; return the latest revision before it."""
    current = run_api("GET", service)
    template = current.setdefault("template", {})
    template["labels"] = {**(template.get("labels") or {}), REVISION_LABEL: label_value}
    # The whole service as read, with its etag: only the label differs, and a
    # concurrent change (e.g. pulumi up) makes this fail instead of being overwritten.
    run_api("PATCH", service, current)
    return current.get("latestCreatedRevision")


def wait_for_revision(service, before, log):
    """Poll until a revision newer than `before` is the latest ready one; return its name."""
    deadline = time.monotonic() + ROLLOUT_TIMEOUT_SECONDS
    while True:
        state = run_api("GET", service)
        created = state.get("latestCreatedRevision")
        condition = state.get("terminalCondition") or {}
        if not state.get("reconciling") and created and created != before:
            if condition.get("state") == "CONDITION_SUCCEEDED" and state.get("latestReadyRevision") == created:
                return created
            if condition.get("state") == "CONDITION_FAILED":
                message = str(condition.get("message") or condition.get("reason") or "")[:300]
                raise common.StepError(f"Revision {created.rsplit('/', 1)[-1]} failed: {message}",
                                       code="rag_revision_failed")
        if time.monotonic() > deadline:
            raise common.StepError(f"No new ready revision within {ROLLOUT_TIMEOUT_SECONDS // 60} minutes.",
                                   code="rag_revision_failed")
        log.info("rag_revision_waiting", extra={"latest_created": (created or "").rsplit("/", 1)[-1],
                                                "condition": condition.get("state")})
        time.sleep(ROLLOUT_POLL_SECONDS)


def ready_release(rag_url):
    """reranker.release from an authenticated GET /ready, or None when /ready cannot answer."""
    request = urllib.request.Request(rag_url + "/ready",
                                     headers={"Authorization": "Bearer " + identity_token(rag_url)})
    try:
        with urllib.request.urlopen(request, timeout=READY_TIMEOUT_SECONDS) as response:
            body = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 404):
            raise common.StepError(f"GET /ready answered HTTP {exc.code}.", code="rag_verify_failed") from None
        return None  # 503 (index incomplete) or a transient 5xx/429
    except (OSError, ValueError):
        return None
    release = (body.get("reranker") or {}).get("release") if isinstance(body, dict) else None
    return release if isinstance(release, dict) else {"error_type": "release_status_missing"}


def verify_release(rag_url, manifest_sha256, log):
    """Ask /ready until it reports the published release or an error for it."""
    release = None
    for attempt in range(1, READY_ATTEMPTS + 1):
        release = ready_release(rag_url)
        if release is not None and (release.get("error_type") or release.get("manifest_sha256") == manifest_sha256):
            return release
        log.warning("rag_verify_retry", extra={
            "attempt": attempt, "served_manifest_sha256": (release or {}).get("manifest_sha256"),
            "ready_answered": release is not None})
        if attempt < READY_ATTEMPTS:
            time.sleep(READY_RETRY_SECONDS)
    return release


def restore_pointer(path, previous):
    """Put current.json back as it was before this publish (or remove it if there was none)."""
    if previous is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(previous)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.publish", description=__doc__.splitlines()[0])
    parser.add_argument("--runs-root", required=True, help="gs://BUCKET/path, no trailing slash")
    parser.add_argument("--job-name", required=True, help="Vertex pipeline job name (run directory)")
    parser.add_argument("--releases-root", required=True, help="gs://BUCKET[/path] the RAG service reads; no trailing slash")
    parser.add_argument("--rag-service", default="", help="projects/P/locations/R/services/S of the RAG Cloud Run service")
    parser.add_argument("--rag-url", default="", help="Its origin (https://...run.app); both empty = publish only")
    args = parser.parse_args(argv)
    log = common.setup_logging("publish", args.job_name)

    def body():
        if bool(args.rag_service) != bool(args.rag_url):
            raise common.StepError("Set both rag_service and rag_url, or neither.", code="invalid_rag_target")
        if args.rag_service and not _RAG_SERVICE.fullmatch(args.rag_service):
            raise common.StepError("rag_service must be projects/P/locations/R/services/S.", code="invalid_rag_target")
        if args.rag_url and not _RAG_URL.fullmatch(args.rag_url):
            raise common.StepError("rag_url must be an https origin with no path or trailing slash.", code="invalid_rag_target")
        job_path, _ = common.job_dir(args.runs_root, args.job_name)
        releases = Path(common.fuse_path(args.releases_root))
        gate = json.loads(Path(job_path, "gate/gate.json").read_text(encoding="utf-8"))
        candidate = gate.get("candidate")
        if not gate.get("passed") or gate.get("decision") != "publish" or not candidate:
            raise common.StepError("The gate did not approve a release.", code="gate_not_passed")
        run = Path(job_path, candidate)
        manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
        gated = {r["run"]: r for r in gate["runs"]}[candidate]
        weights = sha256(run / "crossencoder/model/model.safetensors")
        if not manifest["trained_weights_sha256"]["crossencoder"] == gated["weights_sha256"] == weights:
            raise common.StepError(f"Weights of {candidate} do not match the manifest and gate record.",
                                   code="weights_mismatch")
        version = f"cross-encoder-{weights[:16]}"
        output = releases / version

        if output.exists():
            release = existing_release(output, version, weights)
            reused = True
        else:
            from antagonist_ml.training import export_reranker

            try:
                release = export_reranker.export(run, output)
            except ValueError as exc:
                # e.g. "Experiment is incompatible with the current retrieval policy"
                raise common.StepError(f"Export refused {candidate}: {exc}", code="export_refused") from None
            reused = False
        if sorted(list(release["files"]) + ["manifest.json"]) != sorted(RELEASE_FILES):
            raise common.StepError("The export's file set is not the RAG service's allowlist.", code="release_files")

        pointer = {
            "schema": POINTER_SCHEMA,
            "model_version": version,
            "manifest_sha256": sha256(output / "manifest.json"),
            "prefix": version,
            "files": list(RELEASE_FILES),
            "pipeline_job": args.job_name,
            "candidate": candidate,
            "mrr_at_5_before": gated["before"],
            "mrr_at_5_after": gated["after"],
            "published_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        }
        write_json(releases / "published" / f"{args.job_name}.json", pointer)
        # Last: the RAG service reads only this object to decide what to load.
        current = releases / "current.json"
        previous = current.read_bytes() if current.exists() else None
        write_json(current, pointer)
        log.info("release_published", extra={
            "release_uri": f"{args.releases_root}/{version}", "model_version": version, "candidate": candidate,
            "manifest_sha256": pointer["manifest_sha256"], "reused_export": reused,
            "mrr_at_5_before": gated["before"], "mrr_at_5_after": gated["after"],
        })
        if not args.rag_service:
            log.warning("rag_revision_skipped", extra={"model_version": version,
                        "reason": "No RAG service; it loads current.json when an instance next starts."})
            return 0

        label = args.job_name[:55]  # label values: at most 63 characters
        before = start_revision(args.rag_service, label)
        log.info("rag_revision_started", extra={"model_version": version, "label": label,
                                                "previous_revision": (before or "").rsplit("/", 1)[-1]})
        try:
            revision = wait_for_revision(args.rag_service, before, log)
        except common.StepError:
            # The old revision keeps serving the previous release; keep current.json in step with it.
            restore_pointer(current, previous)
            log.error("rag_revision_not_ready", extra={"model_version": version, "pointer_restored": True})
            raise
        release = verify_release(args.rag_url, pointer["manifest_sha256"], log)
        fields = {"model_version": version, "manifest_sha256": pointer["manifest_sha256"],
                  "revision": revision.rsplit("/", 1)[-1],
                  "served_model_version": (release or {}).get("model_version"),
                  "served_manifest_sha256": (release or {}).get("manifest_sha256"),
                  "rag_error_type": (release or {}).get("error_type")}
        if release and release.get("error_type"):
            restore_pointer(current, previous)
            log.error("rag_release_rejected", extra={**fields, "pointer_restored": True})
            if previous is not None:
                # The new revision fell back to the image's model; start one that reloads the previous release.
                try:
                    wait_for_revision(args.rag_service, start_revision(args.rag_service, f"{label}-restore"), log)
                    log.info("rag_previous_release_restored", extra=fields)
                except common.StepError as exc:
                    log.error("rag_restore_revision_failed", extra={**fields, "error_message": str(exc)})
            raise common.StepError(
                f"The RAG service did not load {version} (error_type {release['error_type']}); "
                "current.json was restored.",
                code="rag_release_rejected",
            )
        if not release or release.get("manifest_sha256") != pointer["manifest_sha256"]:
            log.error("rag_release_unconfirmed", extra=fields)
            raise common.StepError(
                f"Revision {fields['revision']} is ready, but /ready did not report {version}; "
                "current.json keeps it.",
                code="rag_verify_failed",
            )
        log.info("rag_release_confirmed", extra=fields)
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512], "releases_root": args.releases_root[:512],
                                 "rag_service": args.rag_service[:256], "rag_url": args.rag_url[:256]}, body)


if __name__ == "__main__":
    sys.exit(main())
