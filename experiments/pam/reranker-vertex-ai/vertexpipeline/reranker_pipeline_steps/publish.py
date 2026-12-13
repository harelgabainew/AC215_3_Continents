"""Publish the gate's candidate as a RAG-service reranker release.

Runs only after gate.py writes decision ``publish``. Steps:
1. Read <runs_root>/<job_name>/gate/gate.json and check the candidate's weights
   against the SHA-256 in its manifest and in the gate record.
2. Export the run with antagonist_ml.training.export_reranker.export, the same
   exporter that produced the approved series-reranker-v1. It refuses runs whose
   catalog, document version or embedding revision do not match the current
   retrieval policy, and writes the manifest that services/rag_api validates.
   The export lands in <releases_root>/<model_version>/.
3. Write <releases_root>/published/<job_name>.json (``status: pending``), then
   <releases_root>/current.json last. The published record's ``status`` is
   updated with the outcome below, so a rejected release is never mistaken for a
   rollback target.
4. With --rag-service and --rag-url, roll the RAG service onto the release:
   a. Read the Cloud Run service (Admin API v2), set its template label
      ``reranker-publish`` to this job's name and write it back (with its etag).
      A template change starts a new revision; every new instance loads
      current.json at startup. Cloud Run moves traffic once the revision passes
      its startup probe and lets in-flight requests on the old one finish.
      If the read or write fails (e.g. a 409 from a concurrent pulumi up),
      current.json is restored: ``rag_revision_failed``.
   b. Poll the service until the new revision is the latest ready one. A 429, a
      5xx or a network/token error on one poll is retried. Only a revision that
      Cloud Run reports failed restores current.json (the old revision keeps
      serving the previous release): ``rag_revision_failed``. After 15 minutes, or
      when the API refuses a poll, the revision may still come up and its
      instances have already read the new pointer, so current.json is kept:
      ``rag_revision_timeout`` / ``rag_revision_unknown``.
   c. Option (a) verification: GET <rag-url>/ready with an ID token. Only an
      answer whose reranker.release.revision is the new revision counts; an old
      instance's answer is asked again. Up to READY_ATTEMPTS answers:
      - The new revision serves the published manifest hash: confirmed.
      - The new revision rejected the release itself (REJECTED_ERRORS): restore
        the previous current.json, start another revision so instances reload
        it, fail ``rag_release_rejected``.
      - Anything else (a transient load error, /ready or a token unavailable, only
        old instances answering): fail ``rag_verify_failed`` and keep current.json.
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

from . import common, registry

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
# error_type values for which the RAG service found the release itself unusable
# (services/rag_api/reranker_release.py). Transient codes (token, network, HTTP,
# not_found, timeout) say nothing about the release and never cause a rollback.
REJECTED_ERRORS = frozenset({
    "invalid_pointer", "manifest_hash_mismatch", "artifact_rejected", "pointer_mismatch", "release_too_large",
})


class TransientError(common.StepError):
    """A metadata-server or Cloud Run API failure that a later attempt can get past."""

    def __init__(self, message, code="rag_revision_failed"):
        super().__init__(message, code=code)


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
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = None
    files = manifest.get("files") if isinstance(manifest, dict) else None
    if not isinstance(files, dict):
        raise common.StepError(f"{version}/manifest.json is not a valid release manifest.", code="release_corrupt")
    if manifest.get("model_version") != version or files.get("model.safetensors") != weights:
        raise common.StepError(f"{version}/ holds a different model.", code="release_conflict")
    try:
        matches = all(sha256(path / name) == expected for name, expected in files.items())
    except OSError:  # a listed file is missing or unreadable
        matches = False
    if not matches:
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
        raise TransientError(f"Could not get {what} from the metadata server.") from None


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
        message = common.redact(f"Cloud Run {method} failed with HTTP {exc.code}. {detail}".strip())
        if exc.code == 429 or exc.code >= 500:
            raise TransientError(message) from None
        raise common.StepError(message, code="rag_revision_failed") from None
    except (OSError, ValueError):
        raise TransientError(f"Cloud Run {method} failed.") from None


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
    """Poll until a revision newer than `before` is the latest ready one; return its name.

    ``rag_revision_failed`` only when Cloud Run reports the new revision failed;
    a transient poll error is retried; ``rag_revision_timeout`` when time runs out
    and ``rag_revision_unknown`` when the API refuses the poll (e.g. 403). In the
    last two cases the revision may still come up with the new pointer.
    """
    deadline = time.monotonic() + ROLLOUT_TIMEOUT_SECONDS
    while True:
        try:
            state = run_api("GET", service)
        except TransientError as exc:
            state = None
            log.warning("rag_revision_poll_retry", extra={"error_message": str(exc)})
        except common.StepError as exc:
            raise common.StepError(str(exc), code="rag_revision_unknown") from None
        created = condition = None
        if state is not None:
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
                                   code="rag_revision_timeout")
        if state is not None:
            log.info("rag_revision_waiting", extra={"latest_created": (created or "").rsplit("/", 1)[-1],
                                                    "condition": condition.get("state")})
        time.sleep(ROLLOUT_POLL_SECONDS)


def ready_release(rag_url):
    """(reranker.release, None) from an authenticated GET /ready, or (None, reason) when it cannot answer."""
    try:
        token = identity_token(rag_url)  # inside the retry: a metadata error is asked again
    except common.StepError as exc:
        return None, str(exc)
    request = urllib.request.Request(rag_url + "/ready", headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.urlopen(request, timeout=READY_TIMEOUT_SECONDS) as response:
            body = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 404):
            raise common.StepError(f"GET /ready answered HTTP {exc.code}.", code="rag_verify_failed") from None
        return None, f"HTTP {exc.code}"  # 503 (index incomplete) or a transient 5xx/429
    except (OSError, ValueError):
        return None, "GET /ready failed"
    release = (body.get("reranker") or {}).get("release") if isinstance(body, dict) else None
    if not isinstance(release, dict):
        return None, "no reranker.release in /ready"
    return release, None


def verify_release(rag_url, manifest_sha256, revision, log):
    """Ask /ready until the new revision serves the release or rejects it.

    Returns (outcome, release): ``confirmed``, ``rejected`` or ``unconfirmed``,
    with the new revision's last answer (or None). Answers from other revisions
    are asked again: /ready reports the Cloud Run revision (K_REVISION) whose
    startup check produced it.
    """
    latest = None
    for attempt in range(1, READY_ATTEMPTS + 1):
        release, reason = ready_release(rag_url)
        answered_by = (release or {}).get("revision")
        if release is not None and answered_by == revision:
            latest = release
            if release.get("manifest_sha256") == manifest_sha256:
                return "confirmed", release
            if release.get("error_type") in REJECTED_ERRORS:
                return "rejected", release
        log.warning("rag_verify_retry", extra={
            "attempt": attempt, "answered_by": answered_by, "reason": reason,
            "served_manifest_sha256": (release or {}).get("manifest_sha256"),
            "rag_error_type": (release or {}).get("error_type")})
        if attempt < READY_ATTEMPTS:
            time.sleep(READY_RETRY_SECONDS)
    return "unconfirmed", latest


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
    parser.add_argument("--job-resource", required=True, help="Vertex pipeline job resource for registry location")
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
        releases = Path(common.fuse_path(args.releases_root, "releases_root"))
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
        preflight = json.loads(Path(job_path, "check-data/inputs.json").read_text(encoding="utf-8"))
        baseline = preflight["production"]
        if preflight["decision"] != "train" or (baseline and not (gate.get("matched_comparison") or {}).get("passed")):
            raise common.StepError("Missing approved production comparison", code="gate_not_passed")
        current = releases / "current.json"
        previous = current.read_bytes() if current.exists() else None
        if (json.loads(previous) if previous is not None else None) != baseline:
            raise common.StepError("Serving release changed since data validation", code="production_changed")
        reference = registry.register(args.job_resource, f"{args.releases_root}/{version}", pointer["manifest_sha256"])
        write_json(Path(job_path, "gate/registry.json"), reference)
        if (current.read_bytes() if current.exists() else None) != previous:
            raise common.StepError("Serving release changed during registration", code="production_changed")
        validated = releases / "validated" / (pointer["manifest_sha256"] + ".json")
        if baseline and baseline["manifest_sha256"] == pointer["manifest_sha256"]:
            # Keep the confirmed job and Cloud Run revision intact. Remember the
            # latest approved inputs even when training reproduced the same model.
            write_json(validated, preflight["inputs"])
            log.info("release_already_current", extra={"model_version": version})
            return 0
        record_path = releases / "published" / f"{args.job_name}.json"

        def record(status):
            # The pointer plus the outcome; parse_pointer in the RAG service ignores `status`.
            write_json(record_path, {**pointer, "status": status})

        record("pending")
        # Last: the RAG service reads only this object to decide what to load.
        # No generation precondition (the FUSE mount has none); guard.py keeps
        # two jobs, and so two publish steps, from running at once.
        write_json(current, pointer)
        log.info("release_published", extra={
            "release_uri": f"{args.releases_root}/{version}", "model_version": version, "candidate": candidate,
            "manifest_sha256": pointer["manifest_sha256"], "reused_export": reused,
            "mrr_at_5_before": gated["before"], "mrr_at_5_after": gated["after"],
        })
        if not args.rag_service:
            record("published")
            log.warning("rag_revision_skipped", extra={"model_version": version,
                        "reason": "No RAG service; it loads current.json when an instance next starts."})
            return 0

        label = args.job_name[:55]  # label values: at most 63 characters
        try:
            before = start_revision(args.rag_service, label)
            log.info("rag_revision_started", extra={"model_version": version, "label": label,
                                                    "previous_revision": (before or "").rsplit("/", 1)[-1]})
            revision = wait_for_revision(args.rag_service, before, log)
        except common.StepError as exc:
            if exc.code in ("rag_revision_timeout", "rag_revision_unknown"):
                # The revision may still come up; its instances have read the new pointer already.
                record("revision_unknown")
                log.error("rag_revision_not_ready", extra={"model_version": version, "pointer_restored": False})
                raise
            # No new revision serves it (the write failed or Cloud Run reports the
            # revision failed); keep current.json in step with the old revision.
            restore_pointer(current, previous)
            record("revision_failed")
            log.error("rag_revision_not_ready", extra={"model_version": version, "pointer_restored": True})
            raise
        revision = revision.rsplit("/", 1)[-1]
        outcome, release = verify_release(args.rag_url, pointer["manifest_sha256"], revision, log)
        fields = {"model_version": version, "manifest_sha256": pointer["manifest_sha256"], "revision": revision,
                  "served_model_version": (release or {}).get("model_version"),
                  "served_manifest_sha256": (release or {}).get("manifest_sha256"),
                  "rag_error_type": (release or {}).get("error_type")}
        if outcome == "rejected":
            restore_pointer(current, previous)
            record("rejected")
            log.error("rag_release_rejected", extra={**fields, "pointer_restored": previous is not None,
                                                     "pointer_removed": previous is None})
            if previous is not None:
                # The new revision fell back to the image's model; start one that reloads the previous release.
                try:
                    wait_for_revision(args.rag_service, start_revision(args.rag_service, f"{label}-restore"), log)
                    log.info("rag_previous_release_restored", extra=fields)
                except common.StepError as exc:
                    log.error("rag_restore_revision_failed", extra={**fields, "error_message": str(exc)})
            restored = "current.json was restored" if previous is not None else "current.json was removed (first release)"
            raise common.StepError(
                f"The RAG service rejected {version} (error_type {release['error_type']}); {restored}.",
                code="rag_release_rejected",
            )
        if outcome == "unconfirmed":
            record("unconfirmed")
            log.error("rag_release_unconfirmed", extra=fields)
            raise common.StepError(
                f"Revision {revision} is ready, but its /ready did not report {version}; "
                "current.json keeps it.",
                code="rag_verify_failed",
            )
        record("confirmed")
        write_json(validated, preflight["inputs"])
        log.info("rag_release_confirmed", extra=fields)
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512], "releases_root": args.releases_root[:512],
                                 "rag_service": args.rag_service[:256], "rag_url": args.rag_url[:256]}, body)


if __name__ == "__main__":
    sys.exit(main())
