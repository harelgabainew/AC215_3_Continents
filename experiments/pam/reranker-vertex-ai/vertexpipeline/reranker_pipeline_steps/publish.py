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
4. With --rag-url, push the release: POST <rag-url>/internal/reranker/refresh with
   an ID token for that origin. The RAG service loads current.json during the
   request and returns what it serves. A cold start from zero is expected (the
   new instance loads current.json at startup), so 429/5xx/timeouts are retried.
   If the RAG service reports an error for the release, current.json is restored
   to its previous content and the step fails (``rag_refresh_rejected``), so later
   cold starts do not keep loading a release the service refuses. An answer naming
   an older release without an error (a check that read current.json just before
   this publish) is asked again. If the RAG service cannot be reached or still
   serves another release, the step fails (``rag_refresh_failed``) and current.json
   stays: the next instance start loads it.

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


IDENTITY_URL = "http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/identity"
REFRESH_PATH = "/internal/reranker/refresh"
_RAG_URL = re.compile(r"https://[a-z0-9][a-z0-9.-]{0,253}(:[0-9]{1,5})?")
# A refresh may wake the RAG service from zero: Cloud Run start (50-62 s measured),
# the release load at startup, then the request. Retry what a cold start returns.
REFRESH_TIMEOUT_SECONDS = 300
REFRESH_BACKOFF_SECONDS = (15, 30, 60, 60, 60)
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})
# Extra refresh calls when the answer names an older release without an error.
STALE_REFRESHES = 2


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


def identity_token(audience):
    """ID token for `audience` from the metadata server, as the step's service account."""
    url = IDENTITY_URL + "?" + urllib.parse.urlencode({"audience": audience, "format": "full"})
    request = urllib.request.Request(url, headers={"Metadata-Flavor": "Google"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            token = response.read().decode("utf-8").strip()
    except (OSError, ValueError):
        raise common.StepError("Could not get an ID token for the RAG service.", code="rag_refresh_failed") from None
    common.redact_value(token)
    return token


def post_refresh(rag_url, log):
    """POST the refresh, retrying cold-start responses; return the parsed 200 body."""
    attempts = len(REFRESH_BACKOFF_SECONDS) + 1
    for attempt in range(1, attempts + 1):
        reason = None
        try:
            request = urllib.request.Request(rag_url + REFRESH_PATH, data=b"{}", method="POST", headers={
                "Authorization": "Bearer " + identity_token(rag_url), "Content-Type": "application/json",
            })
            with urllib.request.urlopen(request, timeout=REFRESH_TIMEOUT_SECONDS) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            if exc.code not in RETRYABLE_STATUS:
                raise common.StepError(f"The RAG service answered the refresh with HTTP {exc.code}.",
                                       code="rag_refresh_failed") from None
            reason = f"HTTP {exc.code}"
        except (OSError, ValueError) as exc:  # URLError, timeouts, resets, bad JSON
            reason = type(exc).__name__
        if attempt == attempts:
            raise common.StepError(f"The RAG service did not answer the refresh after {attempts} attempts ({reason}).",
                                   code="rag_refresh_failed")
        log.warning("rag_refresh_retry", extra={"attempt": attempt, "reason": reason,
                                                 "retry_in_seconds": REFRESH_BACKOFF_SECONDS[attempt - 1]})
        time.sleep(REFRESH_BACKOFF_SECONDS[attempt - 1])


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
    parser.add_argument("--rag-url", default="", help="RAG service origin (https://...run.app); empty = publish without a push")
    args = parser.parse_args(argv)
    log = common.setup_logging("publish", args.job_name)

    def body():
        if args.rag_url and not _RAG_URL.fullmatch(args.rag_url):
            raise common.StepError("rag_url must be an https origin with no path or trailing slash.", code="invalid_rag_url")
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
        if not args.rag_url:
            log.warning("rag_refresh_skipped", extra={"model_version": version,
                        "reason": "No rag_url; the RAG service loads current.json when an instance next starts."})
            return 0

        for attempt in range(STALE_REFRESHES + 1):
            answer = post_refresh(args.rag_url, log)
            release = answer.get("release") if isinstance(answer, dict) else None
            if not isinstance(release, dict):
                release = {"error_type": "invalid_response"}
            fields = {"model_version": version, "manifest_sha256": pointer["manifest_sha256"],
                      "served_model_version": release.get("model_version"),
                      "served_manifest_sha256": release.get("manifest_sha256"),
                      "rag_error_type": release.get("error_type"),
                      "changed": answer.get("changed") if isinstance(answer, dict) else None}
            if release.get("error_type") or release.get("manifest_sha256") == pointer["manifest_sha256"]:
                break
            log.warning("rag_refresh_stale", extra={**fields, "attempt": attempt + 1})
        if release.get("error_type"):
            restore_pointer(current, previous)
            log.error("rag_refresh_rejected", extra={**fields, "pointer_restored": True})
            raise common.StepError(
                f"The RAG service did not load {version} (error_type {release['error_type']}); "
                "current.json was restored.",
                code="rag_refresh_rejected",
            )
        if release.get("manifest_sha256") != pointer["manifest_sha256"]:
            log.error("rag_refresh_unconfirmed", extra=fields)
            raise common.StepError(
                f"The RAG service still serves {release.get('model_version')} after "
                f"{STALE_REFRESHES + 1} refreshes; current.json keeps {version}.",
                code="rag_refresh_failed",
            )
        log.info("rag_refresh_confirmed", extra=fields)
        return 0

    return common.run_step(log, {"runs_root": args.runs_root[:512], "releases_root": args.releases_root[:512],
                                 "rag_url": args.rag_url[:256]}, body)


if __name__ == "__main__":
    sys.exit(main())
