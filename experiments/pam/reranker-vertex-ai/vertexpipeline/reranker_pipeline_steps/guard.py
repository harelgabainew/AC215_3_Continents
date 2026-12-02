"""First step: stop this job if an older job of the same pipeline is still active.

Every other task waits for this one. It reads this job (Vertex AI API v1) for its
pipeline name and create time, lists the project's jobs of that pipeline in the
same region (pipelineJobs.list, filter ``pipeline_name``), and fails with
``pipeline_already_running`` when another job that has not finished (succeeded,
failed or cancelled) was created earlier. Equal create times go to the lower job
ID. Of any jobs that overlap, only the oldest trains and publishes, however they
were started: the Cloud Scheduler job, runCommand or a manual submission.

Every job exists in Vertex before its first task runs, so of two jobs started at
the same moment the later one always sees the earlier one, and they cannot stop
each other. There is no lock to release: a crashed or cancelled job stops
counting once Vertex marks it finished. A job stuck in a non-final state blocks
later runs until it is cancelled; each blocked run logs it at ERROR.

Fails closed: if the jobs cannot be read after retries, the step fails with
``guard_unavailable`` rather than risk two publish steps.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from . import common
from .publish import TransientError, access_token

_JOB_RESOURCE = re.compile(
    r"projects/(?P<project>[a-z0-9-]{1,63})/locations/(?P<region>[a-z0-9-]{1,63})/pipelineJobs/(?P<job>[a-z0-9][a-z0-9-]{0,127})"
)
_TIMESTAMP = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?Z")
FINISHED = frozenset({"PIPELINE_STATE_SUCCEEDED", "PIPELINE_STATE_FAILED", "PIPELINE_STATE_CANCELLED"})
API_ATTEMPTS = 3
API_RETRY_SECONDS = 5
PAGE_SIZE = 100
MAX_PAGES = 50


def created_key(job):
    """Sortable (seconds, nanoseconds, job ID) for a job's RFC 3339 createTime."""
    match = _TIMESTAMP.fullmatch(str(job.get("createTime") or ""))
    if not match:
        raise common.StepError("A pipeline job has no valid createTime.", code="guard_unavailable")
    return match.group(1), int((match.group(2) or "0").ljust(9, "0")), job["name"].rsplit("/", 1)[-1]


def api_get(url, log):
    """GET a Vertex AI API URL as the step's service account, retrying transient errors."""
    for attempt in range(1, API_ATTEMPTS + 1):
        try:
            request = urllib.request.Request(url, headers={"Authorization": "Bearer " + access_token()})
            with urllib.request.urlopen(request, timeout=60) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            message = f"Vertex AI GET failed with HTTP {exc.code}."
            if exc.code != 429 and exc.code < 500:
                raise common.StepError(message, code="guard_unavailable") from None
        except TransientError as exc:
            message = str(exc)
        except (OSError, ValueError):
            message = "Vertex AI GET failed."
        if attempt == API_ATTEMPTS:
            raise common.StepError(message, code="guard_unavailable")
        log.warning("guard_retry", extra={"attempt": attempt, "error_message": message})
        time.sleep(API_RETRY_SECONDS)


def pipeline_jobs(api, parent, pipeline_name, log):
    """All jobs of `pipeline_name` under `parent`, following page tokens."""
    jobs, token = [], ""
    for _ in range(MAX_PAGES):
        query = {"filter": f'pipeline_name="{pipeline_name}"', "pageSize": PAGE_SIZE}
        if token:
            query["pageToken"] = token
        page = api_get(f"{api}{parent}/pipelineJobs?{urllib.parse.urlencode(query)}", log)
        jobs.extend(page.get("pipelineJobs") or [])
        token = page.get("nextPageToken")
        if not token:
            return jobs
    raise common.StepError(f"More than {MAX_PAGES * PAGE_SIZE} pipeline jobs to check.", code="guard_unavailable")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m reranker_pipeline_steps.guard", description=__doc__.splitlines()[0])
    parser.add_argument("--job-resource", required=True, help="projects/P/locations/R/pipelineJobs/ID of this job")
    args = parser.parse_args(argv)
    match = _JOB_RESOURCE.fullmatch(args.job_resource)
    log = common.setup_logging("guard", match.group("job") if match else "unknown")

    def body():
        if not match:
            raise common.StepError("job_resource must be projects/P/locations/R/pipelineJobs/ID.",
                                   code="invalid_job_resource")
        api = f"https://{match.group('region')}-aiplatform.googleapis.com/v1/"
        parent = f"projects/{match.group('project')}/locations/{match.group('region')}"
        own = api_get(api + args.job_resource, log)
        pipeline_name = ((own.get("pipelineSpec") or {}).get("pipelineInfo") or {}).get("name")
        if not isinstance(pipeline_name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,127}", pipeline_name):
            raise common.StepError("This job has no valid pipeline name.", code="guard_unavailable")
        mine = created_key(own)
        older, newer = [], []
        for job in pipeline_jobs(api, parent, pipeline_name, log):
            job_id = str(job.get("name", "")).rsplit("/", 1)[-1]
            if job_id == match.group("job") or job.get("state") in FINISHED:
                continue
            (older if created_key(job) < mine else newer).append(
                {"job": job_id, "state": job.get("state"), "created_at": job.get("createTime")})
        fields = {"pipeline_name": pipeline_name, "created_at": own.get("createTime"),
                  "older_active": older, "newer_active": len(newer)}
        if older:
            log.error("pipeline_already_running", extra=fields)
            raise common.StepError(
                f"An older {pipeline_name} job is still active ({', '.join(j['job'] for j in older)}); "
                "this job stops before training.",
                code="pipeline_already_running",
            )
        log.info("guard_passed", extra=fields)
        return 0

    return common.run_step(log, {"job_resource": args.job_resource[:256]}, body)


if __name__ == "__main__":
    sys.exit(main())
