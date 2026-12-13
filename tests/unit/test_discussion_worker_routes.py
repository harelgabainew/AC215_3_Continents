# Private worker: token identity, routes and CLI.
"""Offline tests for the private stage worker: task identity, HTTP routes and the CLI.

Real RS256 tokens are signed with a throwaway key; no JWKS endpoint, Cloud Tasks,
Firestore or model provider is contacted.
"""
import logging
import sys
import time

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from antagonist_api import discussion_worker as worker
from antagonist_api.discussion_worker import TaskIdentity, create_worker_app
from antagonist_api.jobs.repository import JobError, JobRepository, iso, utcnow
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import (
    FirestoreDocuments,
    MetadataAccessToken,
    SQLiteDocuments,
    StoreUnavailable,
)
from antagonist_contracts import DiscussionRequest

WORKER_URL = "https://worker.example.run.app"
TASK_ACCOUNT = "tasks@proj.iam.gserviceaccount.com"
RECONCILER_ACCOUNT = "scheduler@proj.iam.gserviceaccount.com"

_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = _KEY.public_key()


def token(*, drop=(), key=_KEY, algorithm="RS256", **overrides):
    now = int(time.time())
    claims = {"iss": "https://accounts.google.com", "aud": WORKER_URL, "sub": "1234", "email": TASK_ACCOUNT, "email_verified": True, "iat": now - 5, "exp": now + 600}
    claims.update(overrides)
    for name in drop:
        claims.pop(name)
    return jwt.encode(claims, key, algorithm=algorithm)


def hosted(**overrides):
    values = {"enabled": True, "store": "firestore", "worker_url": WORKER_URL, "task_service_account": TASK_ACCOUNT, "reconciler_service_account": RECONCILER_ACCOUNT}
    return DiscussionSettings(**{**values, **overrides})


def identity(settings=None):
    return TaskIdentity(settings or hosted(), key_for=lambda _token: PUBLIC_KEY)


def code_of(error):
    return error.value.code, error.value.status


# --- TaskIdentity.check -------------------------------------------------------------


def test_valid_google_token_for_the_task_account_is_accepted():
    identity().check("Bearer " + token())


def test_scheme_is_case_insensitive_and_audience_ignores_a_trailing_slash():
    settings = hosted(worker_url=WORKER_URL + "/")
    identity(settings).check("bearer " + token())


def test_bare_accounts_google_com_issuer_is_accepted():
    identity().check("Bearer " + token(iss="accounts.google.com"))


@pytest.mark.parametrize("header", [None, "", "Bearer", "Bearer ", "Basic abc", "Token abc", "abc"])
def test_missing_or_non_bearer_authorization_is_rejected(header):
    with pytest.raises(JobError) as error:
        identity().check(header)
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_overlong_token_is_rejected_before_any_key_lookup():
    def key_for(_token):
        pytest.fail("an over-long token must not trigger a signing-key fetch")

    with pytest.raises(JobError) as error:
        TaskIdentity(hosted(), key_for=key_for).check("Bearer " + "a" * 8193)
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


@pytest.mark.parametrize("overrides", [
    {"exp": int(time.time()) - 3600},
    {"aud": "https://other.example.run.app"},
    {"email_verified": False},
    {"email_verified": "true"},
    {"email": "attacker@evil.example"},
    {"iss": "https://evil.example"},
], ids=["expired", "wrong-audience", "unverified-email", "string-verified-email", "wrong-email", "wrong-issuer"])
def test_bad_claims_are_rejected(overrides):
    with pytest.raises(JobError) as error:
        identity().check("Bearer " + token(**overrides))
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


@pytest.mark.parametrize("claim", ["exp", "iat", "aud", "iss", "sub", "email"])
def test_required_claims_must_be_present(claim):
    with pytest.raises(JobError) as error:
        identity().check("Bearer " + token(drop=[claim]))
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_missing_email_verified_claim_is_rejected():
    with pytest.raises(JobError) as error:
        identity().check("Bearer " + token(drop=["email_verified"]))
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_token_signed_by_another_key_is_rejected():
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(JobError) as error:
        identity().check("Bearer " + token(key=other))
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_token_with_a_non_rs256_algorithm_is_rejected_even_if_its_signature_verifies():
    secret = "shared-secret-of-sufficient-length-0123456789"
    forged = token(key=secret, algorithm="HS256")
    with pytest.raises(JobError) as error:
        TaskIdentity(hosted(), key_for=lambda _token: secret).check("Bearer " + forged)
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_unreachable_signing_keys_fail_closed_as_unauthorized():
    def key_for(_token):
        raise jwt.PyJWKClientError("jwks unavailable")

    with pytest.raises(JobError) as error:
        TaskIdentity(hosted(), key_for=key_for).check("Bearer " + token())
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


def test_garbage_token_is_unauthorized_not_a_server_error():
    with pytest.raises(JobError) as error:
        identity().check("Bearer not.a.jwt")
    assert code_of(error) == ("INVALID_TASK_IDENTITY", 401)


@pytest.mark.parametrize("overrides", [
    {"store": "sqlite"},
    {"worker_url": None},
    {"task_service_account": None},
], ids=["sqlite-store", "no-worker-url", "no-task-account"])
def test_unconfigured_worker_identity_fails_closed_with_403(overrides):
    with pytest.raises(JobError) as error:
        identity(hosted(**overrides)).check("Bearer " + token())
    assert code_of(error) == ("WORKER_IDENTITY_REQUIRED", 403)


def test_reconciler_check_requires_a_configured_reconciler_account():
    with pytest.raises(JobError) as error:
        identity(hosted(reconciler_service_account=None)).check("Bearer " + token(), reconciler=True)
    assert code_of(error) == ("WORKER_IDENTITY_REQUIRED", 403)


def test_task_and_reconciler_accounts_are_not_interchangeable():
    ident = identity()
    with pytest.raises(JobError):
        ident.check("Bearer " + token(), reconciler=True)
    with pytest.raises(JobError):
        ident.check("Bearer " + token(email=RECONCILER_ACCOUNT))
    ident.check("Bearer " + token(email=RECONCILER_ACCOUNT), reconciler=True)


# --- Routes -------------------------------------------------------------------------


class Identity:
    """Records each check and optionally rejects."""

    def __init__(self, error=None):
        self.error, self.calls = error, []

    def check(self, authorization, *, reconciler=False):
        self.calls.append((authorization, reconciler))
        if self.error:
            raise self.error


class Engine:
    def __init__(self):
        self.calls = []

    def run_stage(self, job, stage, control):
        self.calls.append(stage)
        return {"classification": {"status": "complete", "stance": "neutral", "relevance": "relevant", "content_types": ["opinion"]}, "mentions": []}


class Dispatcher:
    def __init__(self, error=None):
        self.sent, self.error = [], error

    def send(self, job):
        if self.error:
            raise self.error
        self.sent.append(job["job_id"])


def make_repo(tmp_path, **overrides):
    settings = DiscussionSettings(enabled=True, development_uid="dev", sqlite_path=str(tmp_path / "jobs.sqlite"), **overrides)
    return JobRepository(SQLiteDocuments(settings.sqlite_path), settings)


def admit(repo, owner="u1"):
    return repo.create(owner, DiscussionRequest(main_post={"id": "post", "author": "A", "text": "Invest in education."}), "request-0001")


def body(repo, job, **overrides):
    saved = repo.get(job.job_id)
    return {"job_id": job.job_id, "stage_id": "classify:post", "input_revision": saved["input_revision"], "generation": saved["outbox"]["generation"], "dispatch_token": saved["dispatch_token"], **overrides}


def client_for(repo, *, ident=None, engine=None, dispatcher=None):
    return TestClient(create_worker_app(repo.settings, repository=repo, engine=engine or Engine(), identity=ident or Identity(), dispatcher=dispatcher))


def test_rejected_task_identity_returns_the_error_envelope_and_runs_nothing(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    engine = Engine()
    client = client_for(repo, ident=Identity(JobError("INVALID_TASK_IDENTITY", 401)), engine=engine)
    response = client.post("/internal/discussions/run", json=body(repo, job))
    assert response.status_code == 401
    assert response.json() == {"error": {"code": "INVALID_TASK_IDENTITY"}}
    assert engine.calls == []
    assert repo.get(job.job_id)["stages"][0]["status"] == "pending"


@pytest.mark.parametrize("overrides", [{"enabled": False}, {"dispatch_enabled": False}])
def test_run_is_503_when_discussions_or_dispatch_are_disabled(tmp_path, overrides):
    repo = make_repo(tmp_path)
    job = admit(repo)
    settings = DiscussionSettings(**{**{"enabled": True, "development_uid": "dev", "sqlite_path": repo.settings.sqlite_path}, **overrides})
    engine, ident = Engine(), Identity()
    app = create_worker_app(settings, repository=repo, engine=engine, identity=ident)
    response = TestClient(app).post("/internal/discussions/run", json=body(repo, job))
    assert response.status_code == 503
    assert response.json() == {"error": {"code": "DISCUSSION_DISPATCH_DISABLED"}}
    assert len(ident.calls) == 1  # identity is verified before the switch is revealed
    assert engine.calls == [] and repo.get(job.job_id)["stages"][0]["status"] == "pending"


@pytest.mark.parametrize("change", [
    {"extra": 1},
    {"job_id": "not-hex"},
    {"stage_id": ""},
    {"input_revision": "abc"},
    {"generation": 0},
    {"dispatch_token": "short"},
], ids=["extra-field", "bad-job-id", "empty-stage", "bad-revision", "zero-generation", "short-token"])
def test_malformed_task_body_is_a_validation_error_after_no_work(tmp_path, change):
    repo = make_repo(tmp_path)
    job = admit(repo)
    engine = Engine()
    response = client_for(repo, engine=engine).post("/internal/discussions/run", json={**body(repo, job), **change})
    assert response.status_code == 422
    assert engine.calls == [] and repo.get(job.job_id)["stages"][0]["status"] == "pending"


def test_run_for_a_missing_or_expired_job_is_acknowledged_as_not_accepted(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    payload = body(repo, job, job_id="f" * 32)
    response = client_for(repo).post("/internal/discussions/run", json=payload)
    assert response.status_code == 200
    assert response.json() == {"accepted": False, "reason": "expired_or_removed"}


def test_run_with_a_stale_input_revision_is_a_409_error(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    engine = Engine()
    response = client_for(repo, engine=engine).post("/internal/discussions/run", json=body(repo, job, input_revision="0" * 64))
    assert response.status_code == 409
    assert response.json() == {"error": {"code": "INPUT_REVISION_MISMATCH"}}
    assert engine.calls == []


def test_run_with_a_superseded_dispatch_token_is_not_accepted_and_does_nothing(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    engine = Engine()
    response = client_for(repo, engine=engine).post("/internal/discussions/run", json=body(repo, job, dispatch_token="0" * 32))
    assert response.json() == {"accepted": False}
    assert engine.calls == []


def test_run_executes_the_stage_then_dispatches_the_next_one(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    engine, dispatcher = Engine(), Dispatcher()
    response = client_for(repo, engine=engine, dispatcher=dispatcher).post("/internal/discussions/run", json=body(repo, job))
    assert response.status_code == 200 and response.json() == {"accepted": True}
    assert engine.calls == ["classify:post"]
    saved = repo.get(job.job_id)
    assert saved["stages"][0]["status"] == "completed"
    # The follow-up stage was handed to the dispatcher in the same request and acknowledged.
    assert dispatcher.sent == [job.job_id]
    assert saved["outbox"]["pending"] is False


def test_run_without_a_dispatcher_leaves_the_next_stage_in_the_outbox(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    response = client_for(repo).post("/internal/discussions/run", json=body(repo, job))
    assert response.json() == {"accepted": True}
    assert repo.get(job.job_id)["outbox"]["pending"] is True


def test_failed_follow_up_enqueue_is_logged_and_does_not_fail_the_completed_stage(tmp_path, caplog):
    repo = make_repo(tmp_path)
    job = admit(repo)
    dispatcher = Dispatcher(error=StoreUnavailable("queue down"))
    with caplog.at_level(logging.WARNING, logger="antagonist_api.discussion_worker"):
        response = client_for(repo, dispatcher=dispatcher).post("/internal/discussions/run", json=body(repo, job))
    assert response.status_code == 200 and response.json() == {"accepted": True}
    assert "discussion_next_dispatch_pending" in [r.message for r in caplog.records]
    saved = repo.get(job.job_id)
    assert saved["stages"][0]["status"] == "completed"
    assert saved["outbox"]["pending"] is True  # left for the scheduled reconciler


def test_storage_outage_during_run_is_a_503_with_a_generic_code(tmp_path):
    class Down(JobRepository):
        def recover(self, job_id):
            raise StoreUnavailable("firestore: sensitive-detail")

    repo = make_repo(tmp_path)
    down = Down(repo.documents, repo.settings)
    job = admit(repo)
    response = client_for(down).post("/internal/discussions/run", json=body(repo, job))
    assert response.status_code == 503
    assert response.json() == {"error": {"code": "DISCUSSION_UNAVAILABLE"}}


def test_reconcile_requires_the_reconciler_identity_and_reports_when_disabled(tmp_path):
    repo = make_repo(tmp_path)
    admit(repo)
    settings = DiscussionSettings(enabled=True, dispatch_enabled=False, development_uid="dev", sqlite_path=repo.settings.sqlite_path)
    ident, dispatcher = Identity(), Dispatcher()
    app = create_worker_app(settings, repository=repo, engine=Engine(), identity=ident, dispatcher=dispatcher)
    response = TestClient(app).post("/internal/discussions/reconcile", headers={"Authorization": "Bearer scheduler"})
    assert response.status_code == 200
    assert response.json() == {"dispatched": 0, "enabled": False}
    assert ident.calls == [("Bearer scheduler", True)]
    assert dispatcher.sent == []


def test_reconcile_is_rejected_for_an_unauthorized_caller(tmp_path):
    repo = make_repo(tmp_path)
    admit(repo)
    dispatcher = Dispatcher()
    client = client_for(repo, ident=Identity(JobError("INVALID_TASK_IDENTITY", 401)), dispatcher=dispatcher)
    response = client.post("/internal/discussions/reconcile")
    assert response.status_code == 401 and response.json() == {"error": {"code": "INVALID_TASK_IDENTITY"}}
    assert dispatcher.sent == []


def test_authorized_reconcile_dispatches_pending_jobs_and_counts_them(tmp_path):
    repo = make_repo(tmp_path)
    first, second = admit(repo, "u1"), admit(repo, "u2")
    dispatcher = Dispatcher()
    ident = Identity()
    client = client_for(repo, ident=ident, dispatcher=dispatcher)
    response = client.post("/internal/discussions/reconcile", headers={"Authorization": "Bearer scheduler"})
    assert response.status_code == 200 and response.json() == {"dispatched": 2}
    assert sorted(dispatcher.sent) == sorted([first.job_id, second.job_id])
    assert ident.calls == [("Bearer scheduler", True)]
    assert client.post("/internal/discussions/reconcile").json() == {"dispatched": 0}


@pytest.mark.parametrize("refreshed_ttl,expected_status", [(3561, 200), (60, 503)])
def test_reconcile_during_gke_metadata_refresh(refreshed_ttl, expected_status):
    # GKE can serve the old token while fetching its replacement in the background.
    metadata_calls, firestore_calls = [], []

    def metadata(request):
        assert request.headers["Metadata-Flavor"] == "Google"
        metadata_calls.append(request)
        assert len(metadata_calls) <= 2
        if len(metadata_calls) == 1:
            return httpx.Response(200, json={"access_token": "old", "expires_in": 60})
        return httpx.Response(200, json={"access_token": "replacement", "expires_in": refreshed_ttl})

    def firestore(request):
        assert request.url.path.endswith("/discussion_jobs/admission")
        firestore_calls.append(request.headers["Authorization"])
        return httpx.Response(200, json={"fields": {"payload": {"stringValue": '{"active":{}}'}}})

    settings = hosted()
    store = FirestoreDocuments("test-project", "(default)", settings.collection,
                               token=MetadataAccessToken(httpx.MockTransport(metadata)),
                               transport=httpx.MockTransport(firestore))
    dispatcher = Dispatcher()
    app = create_worker_app(settings, repository=JobRepository(store, settings), engine=Engine(),
                            dispatcher=dispatcher, identity=identity(settings), preparation_enabled=False)
    with TestClient(app) as client:
        response = client.post("/internal/discussions/reconcile",
                               headers={"Authorization": "Bearer " + token(email=RECONCILER_ACCOUNT)})
    assert response.status_code == expected_status
    assert len(metadata_calls) == 2
    assert dispatcher.sent == []
    if expected_status == 200:
        assert response.json() == {"dispatched": 0}
        assert firestore_calls == ["Bearer replacement"]
    else:
        assert response.json() == {"error": {"code": "DISCUSSION_UNAVAILABLE"}}
        assert firestore_calls == []


def test_reconcile_enqueue_outage_is_a_503(tmp_path):
    repo = make_repo(tmp_path)
    job = admit(repo)
    client = client_for(repo, dispatcher=Dispatcher(error=StoreUnavailable("queue down")))
    response = client.post("/internal/discussions/reconcile")
    assert response.status_code == 503 and response.json() == {"error": {"code": "DISCUSSION_UNAVAILABLE"}}
    assert repo.get(job.job_id)["outbox"]["pending"] is True


def test_health_is_open_but_internal_routes_demand_a_real_token_end_to_end(tmp_path):
    settings = hosted(sqlite_path=str(tmp_path / "unused.sqlite"), dispatch_enabled=False)
    app = create_worker_app(settings, repository=object(), engine=object(), dispatcher=object(), identity=identity(settings))
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}
    run_body = {"job_id": "a" * 32, "stage_id": "classify:post", "input_revision": "b" * 64, "generation": 1, "dispatch_token": "c" * 32}
    missing = client.post("/internal/discussions/run", json=run_body)
    assert missing.status_code == 401 and missing.json() == {"error": {"code": "INVALID_TASK_IDENTITY"}}
    wrong = client.post("/internal/discussions/run", json=run_body, headers={"Authorization": "Bearer " + token(email=RECONCILER_ACCOUNT)})
    assert wrong.status_code == 401
    # A valid task token passes identity and then meets the dispatch switch.
    ok = client.post("/internal/discussions/run", json=run_body, headers={"Authorization": "Bearer " + token()})
    assert ok.status_code == 503 and ok.json() == {"error": {"code": "DISCUSSION_DISPATCH_DISABLED"}}
    # The reconciler account is accepted on /reconcile only.
    sched = {"Authorization": "Bearer " + token(email=RECONCILER_ACCOUNT)}
    assert client.post("/internal/discussions/reconcile", headers=sched).json() == {"dispatched": 0, "enabled": False}
    assert client.post("/internal/discussions/reconcile", headers={"Authorization": "Bearer " + token()}).status_code == 401


def test_components_are_built_lazily_once_from_settings(tmp_path, monkeypatch):
    built = []
    repo = make_repo(tmp_path)

    def fake_repository(settings):
        built.append(settings)
        return repo

    monkeypatch.setattr(worker, "repository_from_settings", fake_repository)
    import antagonist_api.discussion.engine as engine_module
    monkeypatch.setattr(engine_module, "DiscussionEngine", Engine)
    job = admit(repo)
    app = create_worker_app(repo.settings, identity=Identity())
    assert built == []
    client = TestClient(app)
    assert client.post("/internal/discussions/run", json=body(repo, job)).json() == {"accepted": True}
    assert client.post("/internal/discussions/reconcile").status_code == 200
    assert built == [repo.settings]


def test_hosted_firestore_settings_build_a_cloud_tasks_dispatcher_lazily(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    created = []

    class FakeDispatcher(Dispatcher):
        def __init__(self, settings):
            super().__init__()
            created.append(settings)

    monkeypatch.setattr(worker, "CloudTasksDispatcher", FakeDispatcher)
    settings = hosted(sqlite_path=repo.settings.sqlite_path)
    job = admit(repo)
    app = create_worker_app(settings, repository=repo, engine=Engine(), identity=Identity())
    response = TestClient(app).post("/internal/discussions/run", json=body(repo, job))
    assert response.json() == {"accepted": True}
    assert created == [settings]


# --- main() -------------------------------------------------------------------------


@pytest.fixture
def cli(monkeypatch, tmp_path):
    """Run main() with controllable argv/settings and a SQLite repository."""
    repo = make_repo(tmp_path)

    def run(*argv, settings=None, repository=repo):
        monkeypatch.setattr(sys, "argv", ["discussion_worker", *argv])
        monkeypatch.setattr(DiscussionSettings, "from_env", classmethod(lambda cls, env=None: settings or repo.settings))
        monkeypatch.setattr(worker, "repository_from_settings", lambda _settings: repository)
        return worker.main()

    run.repo = repo
    return run


@pytest.mark.parametrize("argv", [(), ("--local", "--reconcile"), ("--reconcile", "--healthcheck")], ids=["none", "local+reconcile", "reconcile+healthcheck"])
def test_cli_requires_exactly_one_mode(cli, argv):
    with pytest.raises(SystemExit) as error:
        cli(*argv)
    assert error.value.code == 2


@pytest.mark.parametrize("mode", ["--local", "--reconcile", "--healthcheck"])
def test_cli_refuses_to_start_unless_discussions_are_explicitly_enabled(cli, mode):
    with pytest.raises(SystemExit, match="DISCUSSION_ENABLED"):
        cli(mode, settings=DiscussionSettings(enabled=False))


def write_health(repo, updated_at):
    repo.documents.transact(["local_health"], lambda _: ({"local_health": {"updated_at": updated_at}}, None))


def test_healthcheck_passes_for_a_fresh_heartbeat(cli):
    write_health(cli.repo, iso(utcnow()))
    assert cli("--healthcheck") is None


@pytest.mark.parametrize("state", ["absent", "stale", "future", "garbage", "missing-field"])
def test_healthcheck_fails_for_absent_stale_or_malformed_heartbeats(cli, state):
    from datetime import timedelta
    now = utcnow()
    if state == "stale":
        write_health(cli.repo, iso(now - timedelta(seconds=120)))
    elif state == "future":
        write_health(cli.repo, iso(now + timedelta(hours=1)))
    elif state == "garbage":
        write_health(cli.repo, "not-a-timestamp")
    elif state == "missing-field":
        cli.repo.documents.transact(["local_health"], lambda _: ({"local_health": {"other": 1}}, None))
    with pytest.raises(SystemExit, match="heartbeat is absent or stale"):
        cli("--healthcheck")


def test_reconcile_mode_runs_one_outbox_pass_with_a_cloud_tasks_dispatcher_and_returns(cli, monkeypatch):
    marker = object()
    passes = []
    monkeypatch.setattr(worker, "CloudTasksDispatcher", lambda settings: marker)
    monkeypatch.setattr(worker, "reconcile", lambda repository, dispatcher=None, runner=None: passes.append((repository, dispatcher, runner)))
    assert cli("--reconcile") is None
    assert passes == [(cli.repo, marker, None)]


@pytest.mark.parametrize("overrides", [{"development_uid": None}, {"store": "firestore"}])
def test_local_mode_requires_sqlite_and_an_explicit_development_identity(cli, monkeypatch, overrides):
    def never_loop(_seconds):
        pytest.fail("the guard must stop --local before the polling loop starts")

    monkeypatch.setattr(worker, "sleep", never_loop)
    monkeypatch.setattr(worker, "reconcile", lambda *_, **__: pytest.fail("the guard must stop --local before any reconcile pass"))
    settings = DiscussionSettings(**{"enabled": True, "development_uid": "dev", **overrides})
    with pytest.raises(SystemExit, match="SQLite and an explicit development identity"):
        cli("--local", settings=settings)


class StopLoop(Exception):
    pass


def test_local_mode_polls_through_store_outages_purges_and_publishes_a_heartbeat(cli, monkeypatch, caplog):
    import antagonist_api.discussion.engine as engine_module
    monkeypatch.setattr(engine_module, "DiscussionEngine", Engine)
    runners, sleeps, purges = [], [], []
    outcomes = [StoreUnavailable("down"), 0, 0]

    def fake_reconcile(repository, dispatcher=None, runner=None):
        runners.append(runner)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def fake_sleep(seconds):
        sleeps.append(seconds)
        if len(sleeps) == 3:
            raise StopLoop

    monkeypatch.setattr(worker, "reconcile", fake_reconcile)
    monkeypatch.setattr(worker, "sleep", fake_sleep)
    original_purge = cli.repo.documents.purge
    monkeypatch.setattr(cli.repo.documents, "purge", lambda now: (purges.append(now), original_purge(now))[1])
    with caplog.at_level(logging.WARNING, logger="antagonist_api.discussion_worker"):
        with pytest.raises(StopLoop):
            cli("--local")
    assert sleeps == [1, 1, 1]
    assert all(isinstance(r, worker.StageRunner) for r in runners) and len(runners) == 3
    assert "discussion_local_store_unavailable" in [r.message for r in caplog.records]
    assert len(purges) == 2  # the outage iteration skipped its purge
    # The background heartbeat makes a subsequent --healthcheck succeed.
    deadline = time.monotonic() + 5
    while cli.repo.documents.read("local_health") is None and time.monotonic() < deadline:
        time.sleep(0.02)
    assert cli("--healthcheck") is None


def test_local_ready_passes_do_not_sleep_but_idle_and_outage_passes_do(cli, monkeypatch):
    import antagonist_api.discussion.engine as engine_module

    monkeypatch.setattr(engine_module, "DiscussionEngine", Engine)
    outcomes = iter([1, 2, 0, StoreUnavailable("down"), 1, 0])
    events = []

    def reconcile(*args, **kwargs):
        value = next(outcomes)
        events.append("pass")
        if isinstance(value, Exception):
            raise value
        return value

    def wait(seconds):
        events.append(f"wait:{seconds}")
        if events.count("wait:1") == 3:
            raise StopLoop

    monkeypatch.setattr(worker, "reconcile", reconcile)
    monkeypatch.setattr(worker, "sleep", wait)
    with pytest.raises(StopLoop):
        cli("--local")
    assert events == ["pass", "pass", "pass", "wait:1", "pass", "wait:1", "pass", "pass", "wait:1"]
