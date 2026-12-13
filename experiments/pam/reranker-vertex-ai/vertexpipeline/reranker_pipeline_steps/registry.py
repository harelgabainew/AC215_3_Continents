"""Create reference versions in Vertex Model Registry. RAG continues to serve GCS exports."""

import json
import re
import time
import urllib.error
import urllib.request

from . import common

MODEL_ID = "antagonist-reranker"


def request(url, body=None):
    from .publish import access_token

    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + access_token(),
                                              "Content-Type": "application/json"},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and body is None:
            return None
        raise common.StepError(f"Vertex registry HTTP {exc.code}", code="registry_unavailable") from None


def register(job_resource, artifact, manifest_sha):
    match = re.fullmatch(r"(projects/[a-z0-9-]+/locations/([a-z0-9-]+))/pipelineJobs/[a-z0-9-]+", job_resource)
    if not match:
        raise common.StepError("Invalid Vertex job resource", code="invalid_job_resource")
    location, region = match.groups()
    api = f"https://{region}-aiplatform.googleapis.com/v1/"
    parent = f"{location}/models/{MODEL_ID}"
    alias = "release-" + manifest_sha[:32]
    version = f"{parent}@{alias}"
    description = f"RAG release {artifact}/manifest.json SHA256 {manifest_sha}"
    existing = request(api + version)
    if existing is None:
        # A reference model has no Vertex serving container or prediction endpoint.
        body = {"model": {"displayName": MODEL_ID, "versionAliases": [alias],
                          "versionDescription": description}}
        if request(api + parent) is None:
            body["modelId"] = MODEL_ID
        else:
            body["parentModel"] = parent
        operation = request(api + location + "/models:upload", body)
        deadline = time.monotonic() + 600
        while not operation.get("done"):
            if time.monotonic() >= deadline:
                raise common.StepError("Vertex registration timed out", code="registry_timeout")
            time.sleep(5)
            operation = request(api + operation["name"])
        if operation.get("error"):
            raise common.StepError("Vertex registration failed", code="registry_failed")
        existing = request(api + version)
    if not existing or existing.get("versionDescription") != description or not existing.get("versionId"):
        raise common.StepError("Vertex reference does not match the release", code="registry_mismatch")
    return {"name": parent, "version_id": existing["versionId"], "alias": alias,
            "artifact": artifact, "manifest_sha256": manifest_sha}
