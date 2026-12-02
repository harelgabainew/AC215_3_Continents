"""Offline tests for the guard step: no GCP or network."""

import io
import json
import urllib.error
import urllib.parse

import pytest

from reranker_pipeline_steps import guard

PARENT = "projects/123/locations/us-central1"
OWN = "reranker-vertex-ai-20261201060001"
RESOURCE = f"{PARENT}/pipelineJobs/{OWN}"
API = "https://us-central1-aiplatform.googleapis.com/v1/"


def job(job_id, created, state="PIPELINE_STATE_RUNNING"):
    return {"name": f"{PARENT}/pipelineJobs/{job_id}", "createTime": created, "state": state,
            "pipelineSpec": {"pipelineInfo": {"name": "reranker-vertex-ai"}}}


OWN_JOB = job(OWN, "2026-12-01T06:00:01.500Z")


class FakeVertex:
    """GET on the own job returns OWN_JOB; list calls return `pages` in order. `errors`: raised first."""

    def __init__(self, pages, errors=()):
        self.pages, self.errors, self.urls = list(pages), list(errors), []

    def __call__(self, request, timeout):
        self.urls.append(request.full_url)
        assert request.headers["Authorization"] == "Bearer token-0123456789"
        if self.errors:
            raise self.errors.pop(0)
        if request.full_url == API + RESOURCE:
            body = OWN_JOB
        else:
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(request.full_url).query)
            assert query["filter"] == ['pipeline_name="reranker-vertex-ai"']
            body = self.pages.pop(0)
        return io.BytesIO(json.dumps(body).encode())


@pytest.fixture
def vertex(monkeypatch):
    sleeps = []
    monkeypatch.setattr(guard, "access_token", lambda: "token-0123456789")
    monkeypatch.setattr(guard.time, "sleep", sleeps.append)

    def install(pages, errors=()):
        fake = FakeVertex(pages, errors)
        monkeypatch.setattr(guard.urllib.request, "urlopen", fake)
        fake.sleeps = sleeps
        return fake

    return install


def log_lines(capsys):
    return [json.loads(line) for line in capsys.readouterr().out.splitlines()]


def run_guard(resource=RESOURCE):
    return guard.main(["--job-resource", resource])


def test_guard_passes_when_no_other_job_is_active(vertex, capsys):
    fake = vertex([{"pipelineJobs": [
        OWN_JOB,
        job("older-succeeded", "2026-11-01T06:00:00Z", "PIPELINE_STATE_SUCCEEDED"),
        job("older-failed", "2026-11-15T06:00:00Z", "PIPELINE_STATE_FAILED"),
        job("older-cancelled", "2026-11-20T06:00:00Z", "PIPELINE_STATE_CANCELLED"),
    ]}])
    assert run_guard() == 0
    assert fake.urls[0] == API + RESOURCE and fake.urls[1].startswith(API + PARENT + "/pipelineJobs?")
    passed = [line for line in log_lines(capsys) if line["message"] == "guard_passed"][0]
    assert passed["older_active"] == [] and passed["newer_active"] == 0


@pytest.mark.parametrize("state", ["PIPELINE_STATE_RUNNING", "PIPELINE_STATE_PENDING", "PIPELINE_STATE_QUEUED",
                                   "PIPELINE_STATE_CANCELLING", "PIPELINE_STATE_PAUSED"])
def test_an_older_active_job_stops_this_one(vertex, capsys, state):
    vertex([{"pipelineJobs": [OWN_JOB, job("scheduled-run", "2026-12-01T06:00:00.250Z", state)]}])
    assert run_guard() == 1
    lines = log_lines(capsys)
    assert [(l["message"], l["severity"]) for l in lines[-2:]] == [
        ("pipeline_already_running", "ERROR"), ("step_failed", "ERROR")]
    assert lines[-2]["older_active"] == [{"job": "scheduled-run", "state": state,
                                          "created_at": "2026-12-01T06:00:00.250Z"}]
    assert lines[-1]["error_code"] == "pipeline_already_running" and "scheduled-run" in lines[-1]["error_message"]


def test_a_newer_active_job_does_not_stop_the_older_one(vertex, capsys):
    vertex([{"pipelineJobs": [OWN_JOB, job("manual-run", "2026-12-01T06:00:02Z")]}])
    assert run_guard() == 0
    assert [l for l in log_lines(capsys) if l["message"] == "guard_passed"][0]["newer_active"] == 1


def test_create_times_compare_to_the_nanosecond_and_ties_go_to_the_lower_id(vertex):
    # 06:00:01.5 (own) vs 06:00:01.499999999: the other job is older despite the longer fraction.
    vertex([{"pipelineJobs": [OWN_JOB, job("zzz-later-id", "2026-12-01T06:00:01.499999999Z")]}])
    assert run_guard() == 1
    vertex([{"pipelineJobs": [OWN_JOB, job("aaa-lower-id", "2026-12-01T06:00:01.500000000Z")]}])
    assert run_guard() == 1
    vertex([{"pipelineJobs": [OWN_JOB, job("zzz-higher-id", "2026-12-01T06:00:01.5Z")]}])
    assert run_guard() == 0


def test_every_page_is_checked(vertex):
    fake = vertex([{"pipelineJobs": [OWN_JOB], "nextPageToken": "page-2"},
                   {"pipelineJobs": [job("older", "2026-11-30T06:00:00Z")]}])
    assert run_guard() == 1
    assert "pageToken=page-2" in fake.urls[-1]


def test_transient_api_errors_are_retried(vertex):
    busy = urllib.error.HTTPError(API, 503, "unavailable", {}, io.BytesIO(b"{}"))
    fake = vertex([{"pipelineJobs": [OWN_JOB]}], errors=[busy, OSError("reset")])
    assert run_guard() == 0
    assert fake.sleeps == [guard.API_RETRY_SECONDS] * 2


@pytest.mark.parametrize("errors", [
    [urllib.error.HTTPError(API, 403, "forbidden", {}, io.BytesIO(b"{}"))],
    [OSError("down")] * guard.API_ATTEMPTS,
])
def test_the_guard_fails_closed_when_jobs_cannot_be_read(vertex, capsys, errors):
    vertex([], errors=errors)
    assert run_guard() == 1
    assert log_lines(capsys)[-1]["error_code"] == "guard_unavailable"


def test_a_job_without_a_create_time_fails_closed(vertex, capsys):
    vertex([{"pipelineJobs": [OWN_JOB, {"name": f"{PARENT}/pipelineJobs/odd", "state": "PIPELINE_STATE_RUNNING"}]}])
    assert run_guard() == 1
    assert log_lines(capsys)[-1]["error_code"] == "guard_unavailable"


def test_a_bad_job_resource_is_refused_before_any_request(vertex, capsys):
    fake = vertex([])
    assert run_guard("projects/p/pipelineJobs/x") == 1 and fake.urls == []
    assert log_lines(capsys)[-1]["error_code"] == "invalid_job_resource"
