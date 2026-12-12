"""Submit the deployed, digest-pinned full pipeline once and retain its result.

Uses the existing Scheduler request as the source of pipeline configuration.
Credentials stay in memory; repeated workflow attempts resume the same job.
"""

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def command_json(*args):
    return json.loads(subprocess.check_output([shutil.which(args[0]) or args[0], *args[1:]], text=True))


def pipeline_request(scheduler, project, region, sha):
    endpoint = f"https://{region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{region}/pipelineJobs"
    if scheduler["httpTarget"]["uri"] != endpoint:
        raise ValueError("Scheduler does not target this project's Vertex pipeline endpoint")
    body = json.loads(base64.b64decode(scheduler["httpTarget"]["body"], validate=True))
    parameters = body["runtimeConfig"]["parameterValues"]
    if parameters.get("run_kind") != "full" or not parameters.get("rag_service"):
        raise ValueError("Automatic releases require the full pipeline and a RAG publication target")
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("A full source commit is required")
    body["labels"] = {**body.get("labels", {}), "source-commit": sha, "trigger": "code-or-data-update"}
    return endpoint, body


def request(method, url, body=None):
    token = subprocess.check_output([shutil.which("gcloud") or "gcloud", "auth", "print-access-token"], text=True).strip()
    req = Request(url, data=json.dumps(body).encode() if body is not None else None,
                  headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"}, method=method)
    with urlopen(req, timeout=60) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--region", default="us-central1")
    parser.add_argument("--scheduler", default="reranker-vertex-ai-run")
    parser.add_argument("--output", type=Path, default=Path("artifacts/reranker-release.json"))
    parser.add_argument("--wait-seconds", type=int, default=10800)
    args = parser.parse_args()
    sha, run_id = os.environ["GITHUB_SHA"], os.environ["GITHUB_RUN_ID"]
    if not run_id.isdigit():
        raise ValueError("Invalid GitHub run identity")
    scheduler = command_json("gcloud", "scheduler", "jobs", "describe", args.scheduler,
                             "--project", args.project, "--location", args.region, "--format=json")
    endpoint, body = pipeline_request(scheduler, args.project, args.region, sha)
    job_id = f"reranker-{sha[:12]}-{run_id}"
    job_url = endpoint + "/" + job_id
    try:
        job = request("GET", job_url)
    except HTTPError as exc:
        if exc.code != 404:
            raise
        try:
            job = request("POST", endpoint + "?pipelineJobId=" + job_id, body)
        except HTTPError as conflict:
            if conflict.code != 409:
                raise
            job = request("GET", job_url)
    if job.get("labels", {}).get("source-commit") != sha:
        raise ValueError("Existing pipeline job belongs to a different source commit")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + args.wait_seconds
    previous = None
    while True:
        state = job["state"]
        receipt = {"source_sha": sha, "pipeline_job": job_id, "resource_name": job["name"], "state": state,
                   "start_time": job.get("startTime"), "end_time": job.get("endTime")}
        args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        if state != previous:
            print(json.dumps(receipt), flush=True)
            previous = state
        if state == "PIPELINE_STATE_SUCCEEDED":
            return 0
        if state in {"PIPELINE_STATE_FAILED", "PIPELINE_STATE_CANCELLED", "PIPELINE_STATE_PAUSED"}:
            raise SystemExit("Pipeline did not succeed; no GKE promotion: " + state)
        if time.monotonic() >= deadline:
            raise SystemExit("Pipeline observation timed out; cloud job retained for investigation")
        time.sleep(30)
        job = request("GET", job_url)


if __name__ == "__main__":
    raise SystemExit(main())
