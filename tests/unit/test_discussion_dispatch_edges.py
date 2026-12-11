# Cloud Tasks dispatcher and reconciler edge cases.
"""Offline edge cases for the Cloud Tasks outbox dispatcher and reconcile().

Task identity, payload secrecy and the enqueue/ack gap are covered by
test_discussion_cloud_adapters.py and tests/integration/test_discussion_jobs.py.
Cloud Tasks is replaced by httpx.MockTransport; nothing touches the network.
"""
import json

import httpx
import pytest

from antagonist_api.jobs.dispatch import CloudTasksDispatcher, reconcile
from antagonist_api.jobs.repository import JobError, JobRepository
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments, StoreUnavailable
from antagonist_contracts import DiscussionRequest

CLOUD = {
    "store": "firestore",
    "queue_project": "proj",
    "queue_location": "us-central1",
    "queue_name": "stages",
    "worker_url": "https://worker.example.run.app",
    "task_service_account": "tasks@proj.iam.gserviceaccount.com",
}


def cloud_settings(**overrides):
    return DiscussionSettings(**{**CLOUD, **overrides})


def pending_job(**overrides):
    job = {"job_id": "a" * 32, "input_revision": "b" * 64, "dispatch_token": "c" * 32,
           "stages": [{"id": "classify:post", "status": "completed"}, {"id": "verify:post", "status": "pending"}],
           "outbox": {"generation": 3}}
    return {**job, **overrides}


# --- constructor configuration ------------------------------------------------------


@pytest.mark.parametrize("blank", [None, ""])
@pytest.mark.parametrize("missing", ["queue_project", "queue_location", "queue_name", "worker_url", "task_service_account"])
def test_incomplete_queue_configuration_is_rejected(missing, blank):
    with pytest.raises(ValueError, match="must be configured"):
        CloudTasksDispatcher(cloud_settings(**{missing: blank}), token=lambda: "t")


@pytest.mark.parametrize("url", ["http://worker.example.run.app", "worker.example.run.app", "ftp://worker.example"])
def test_non_https_worker_url_is_rejected(url):
    with pytest.raises(ValueError, match="HTTPS"):
        CloudTasksDispatcher(cloud_settings(worker_url=url), token=lambda: "t")


def test_queue_path_components_are_percent_encoded():
    dispatcher = CloudTasksDispatcher(cloud_settings(queue_name="a/b", queue_location="x y"), token=lambda: "t")
    assert dispatcher.parent == "projects/proj/locations/x%20y/queues/a%2Fb"


# --- send ---------------------------------------------------------------------------


def make_dispatcher(handler, **settings):
    return CloudTasksDispatcher(cloud_settings(**settings), token=lambda: "access", transport=httpx.MockTransport(handler))


def test_send_posts_one_task_to_the_queue_with_bearer_and_worker_target():
    seen = []

    def serve(request):
        seen.append(request)
        return httpx.Response(200, json={})

    make_dispatcher(serve, worker_url="https://worker.example.run.app/", stage_timeout=300).send(pending_job())
    assert len(seen) == 1
    request = seen[0]
    assert request.method == "POST"
    assert str(request.url) == "https://cloudtasks.googleapis.com/v2/projects/proj/locations/us-central1/queues/stages/tasks"
    assert request.headers["Authorization"] == "Bearer access"
    task = json.loads(request.content)["task"]
    assert task["dispatchDeadline"] == "330s"
    assert task["httpRequest"]["url"] == "https://worker.example.run.app/internal/discussions/run"
    assert task["httpRequest"]["oidcToken"]["audience"] == "https://worker.example.run.app"
    assert task["httpRequest"]["headers"]["X-Request-ID"] == "a" * 32
    assert task["name"].startswith("projects/proj/locations/us-central1/queues/stages/tasks/")


def test_task_name_is_stable_per_generation_and_changes_with_generation_or_stage():
    names = []

    def serve(request):
        names.append(json.loads(request.content)["task"]["name"])
        return httpx.Response(200, json={})

    dispatcher = make_dispatcher(serve)
    dispatcher.send(pending_job())
    dispatcher.send(pending_job())
    dispatcher.send(pending_job(outbox={"generation": 4}))
    dispatcher.send(pending_job(stages=[{"id": "classify:post", "status": "pending"}]))
    assert names[0] == names[1]
    assert len(set(names)) == 3


def test_send_does_nothing_when_no_stage_is_pending():
    def serve(_request):
        pytest.fail("no Cloud Tasks call is expected without a pending stage")

    job = pending_job(stages=[{"id": "classify:post", "status": "completed"}, {"id": "assemble", "status": "running"}])
    assert make_dispatcher(serve).send(job) is None


def test_already_exists_is_treated_as_success():
    calls = []

    def serve(request):
        calls.append(request)
        return httpx.Response(409, json={"error": {"status": "ALREADY_EXISTS"}})

    make_dispatcher(serve).send(pending_job())
    assert len(calls) == 1


@pytest.mark.parametrize("status", [400, 403, 404, 429, 500, 503])
def test_other_http_errors_surface_as_sanitized_store_unavailable(status):
    def serve(_request):
        return httpx.Response(status, text="queue detail with private-sentinel")

    with pytest.raises(StoreUnavailable) as error:
        make_dispatcher(serve).send(pending_job())
    assert "private-sentinel" not in str(error.value)
    assert error.value.__cause__ is None and error.value.__suppress_context__


def test_transport_failure_surfaces_as_store_unavailable():
    def serve(request):
        raise httpx.ConnectError("no route", request=request)

    with pytest.raises(StoreUnavailable):
        make_dispatcher(serve).send(pending_job())


def test_redirects_are_not_followed_and_count_as_failure():
    calls = []

    def serve(request):
        calls.append(str(request.url))
        return httpx.Response(307, headers={"Location": "https://attacker.invalid/steal"})

    with pytest.raises(StoreUnavailable):
        make_dispatcher(serve).send(pending_job())
    assert calls == ["https://cloudtasks.googleapis.com/v2/projects/proj/locations/us-central1/queues/stages/tasks"]


# --- reconcile ----------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path):
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "jobs.sqlite"), max_active_jobs=5, max_daily_jobs=50)
    return JobRepository(SQLiteDocuments(settings.sqlite_path), settings)


def admit(repo, owner, key="request-0001"):
    return repo.create(owner, DiscussionRequest(main_post={"id": "post", "author": "A", "text": "Invest in education."}), key)


class Recorder:
    def __init__(self, error=None):
        self.sent, self.error = [], error

    def send(self, job):
        if self.error:
            raise self.error
        self.sent.append(job["job_id"])


class RecordingRunner:
    def __init__(self, result=True, error=None):
        self.ran, self.result, self.error, self.attempts = [], result, error, 0

    def run(self, job_id):
        self.attempts += 1
        if self.error:
            raise self.error
        self.ran.append(job_id)
        return self.result


def test_dispatch_disabled_sends_nothing_and_leaves_the_outbox_pending(tmp_path):
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "off.sqlite"), dispatch_enabled=False)
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    job = admit(repo, "u1")
    dispatcher, runner = Recorder(), RecordingRunner()
    assert reconcile(repo, dispatcher) == 0
    assert reconcile(repo, runner=runner) == 0
    assert dispatcher.sent == [] and runner.ran == []
    assert repo.get(job.job_id)["outbox"]["pending"] is True


def test_pending_job_is_dispatched_once_and_acknowledged(repo):
    job = admit(repo, "u1")
    dispatcher = Recorder()
    assert reconcile(repo, dispatcher) == 1
    assert dispatcher.sent == [job.job_id]
    assert repo.get(job.job_id)["outbox"]["pending"] is False
    assert reconcile(repo, dispatcher) == 0  # acknowledged work is not re-sent
    assert dispatcher.sent == [job.job_id]


class StubRepo:
    """Repository whose jobs always claim pending outbox work, so only reconcile's own guards can skip them."""

    def __init__(self, status="queued", lease=None, **settings):
        self.settings = DiscussionSettings(**settings)
        self.job = {"job_id": "j" * 32, "status": status, "lease": lease, "outbox": {"pending": True, "generation": 1}}
        self.acked = []

    def candidates(self):
        return [self.job["job_id"]]

    def recover(self, job_id):
        pass

    def get(self, job_id):
        return self.job

    def dispatched(self, job_id, generation):
        self.acked.append((job_id, generation))


SKIPPED_STATES = [
    ("running", {"stage": "classify:post", "attempt_id": "x"}),
    ("cancel_requested", None),
    *[(status, None) for status in ("completed", "partial", "failed", "cancelled", "expired")],
]


@pytest.mark.parametrize(("status", "lease"), SKIPPED_STATES, ids=[state[0] for state in SKIPPED_STATES])
def test_reconcile_skips_leased_cancelling_and_terminal_jobs_even_with_pending_outbox(status, lease):
    repo, dispatcher, runner = StubRepo(status, lease), Recorder(), RecordingRunner()
    assert reconcile(repo, dispatcher) == 0
    assert reconcile(repo, runner=runner) == 0
    assert dispatcher.sent == [] and runner.ran == [] and repo.acked == []


def test_reconcile_control_case_dispatches_the_same_stub_when_it_is_idle():
    repo, dispatcher = StubRepo("queued"), Recorder()
    assert reconcile(repo, dispatcher) == 1
    assert dispatcher.sent == [repo.job["job_id"]] and repo.acked == [(repo.job["job_id"], 1)]


def test_reconcile_with_dispatch_disabled_skips_even_an_idle_pending_job():
    repo, dispatcher = StubRepo("queued", dispatch_enabled=False), Recorder()
    assert reconcile(repo, dispatcher) == 0
    assert dispatcher.sent == [] and repo.acked == []


def test_only_the_idle_job_among_real_jobs_is_dispatched(repo):
    leased, cancelling, cancelled, idle = (admit(repo, owner) for owner in ("u1", "u2", "u3", "u4"))
    repo.claim(leased.job_id)
    repo.claim(cancelling.job_id)
    assert repo.cancel(cancelling.job_id, "u2").status == "cancel_requested"
    assert repo.cancel(cancelled.job_id, "u3").status == "cancelled"
    dispatcher = Recorder()
    assert reconcile(repo, dispatcher) == 1
    assert dispatcher.sent == [idle.job_id]


def test_job_without_a_dispatcher_or_runner_is_left_untouched(repo):
    job = admit(repo, "u1")
    assert reconcile(repo) == 0
    assert repo.get(job.job_id)["outbox"]["pending"] is True


def test_runner_result_is_counted_as_processed(repo):
    job = admit(repo, "u1")
    runner = RecordingRunner(result=False)
    assert reconcile(repo, runner=runner) == 0
    assert runner.ran == [job.job_id]
    assert reconcile(repo, runner=RecordingRunner(result=True)) == 1


def test_a_pass_is_bounded_by_max_active_jobs(tmp_path):
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "b.sqlite"), max_active_jobs=2)
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    # Ten ghost candidates precede the two real jobs in the candidate list.
    for owner in ("u1", "u2"):
        admit(repo, owner)
    repo.candidates = lambda: [f"{i:032x}" for i in range(10)] + list(repo.documents.read("admission")["active"])
    dispatcher = Recorder()
    # Only the first max_active_jobs (2) candidates are examined: both are ghosts, so no real job is reached.
    assert reconcile(repo, dispatcher) == 0
    assert dispatcher.sent == []


def test_a_404_for_one_candidate_is_skipped_and_does_not_block_later_candidates():
    class Repo:
        settings = DiscussionSettings(dispatch_enabled=True, max_active_jobs=5)
        acked = []

        def candidates(self):
            return ["gone", "live"]

        def recover(self, job_id):
            if job_id == "gone":
                raise JobError("NOT_FOUND", 404)

        def get(self, job_id):
            return {"job_id": job_id, "status": "queued", "lease": None, "outbox": {"pending": True, "generation": 2}}

        def dispatched(self, job_id, generation):
            self.acked.append((job_id, generation))

    dispatcher = Recorder()
    assert reconcile(Repo(), dispatcher) == 1
    assert dispatcher.sent == ["live"]
    assert Repo.acked == [("live", 2)]


@pytest.mark.parametrize("status", [409, 500])
def test_non_404_job_errors_abort_the_pass(repo, status):
    admit(repo, "u1")
    admit(repo, "u2")
    runner = RecordingRunner(error=JobError("BROKEN", status))
    with pytest.raises(JobError) as error:
        reconcile(repo, runner=runner)
    assert error.value.code == "BROKEN" and error.value.status == status
    assert runner.attempts == 1  # the second admitted job was not attempted


def test_enqueue_failure_propagates_and_keeps_the_outbox_pending(repo):
    job = admit(repo, "u1")
    with pytest.raises(StoreUnavailable):
        reconcile(repo, Recorder(error=StoreUnavailable("queue down")))
    assert repo.get(job.job_id)["outbox"]["pending"] is True
    retry = Recorder()
    assert reconcile(repo, retry) == 1 and retry.sent == [job.job_id]
