"""Release boundaries: exact dependencies, rejected candidates and loaded models."""

import base64
import io
import json
import subprocess
from copy import deepcopy

import pytest

from scripts.run_reranker_pipeline import pipeline_request
from scripts.sync_gke_reranker import confirmed, synchronize
from scripts.wait_release_deployments import (
    changes_since,
    dependencies_ready,
    expected_workflows,
    missing_dispatches,
    release_base,
    selected,
)
from tests.unit.test_ci_workflows import select_areas, workflow

SHA = "a" * 40
POINTER = {"schema": 1, "manifest_sha256": "b" * 64, "model_version": "cross-encoder-" + "c" * 16, "pipeline_job": "1234"}
PUBLICATION = {**POINTER, "status": "confirmed"}
READY = {"ready": True, "reranker": {"available": True, "model_version": POINTER["model_version"],
         "release": {"manifest_sha256": POINTER["manifest_sha256"], "error_type": None}}}


def test_filter_order_and_nested_paths():
    assert selected("services/api/src/routes/example.py", ["services/api/**", "!**/*.md"])
    assert not selected("services/api/README.md", ["services/api/**", "!**/*.md"])
    assert not selected("services/rag_api/pulumi/example.py", ["services/rag_api/*.py"])
    assert not selected("README.md", ["**", "!**/*.md"])
    assert selected("README.md", ["**", "!**/*.md", "README.md"])


def test_current_deployment_filters_select_actual_dependencies():
    assert expected_workflows(["README.md"]) == set()
    assert expected_workflows(["services/api/src/antagonist_api/main.py"]) == {"deploy-api.yml"}
    assert expected_workflows(["configs/fred_catalog.json"]) == {"deploy-api.yml", "deploy-ere.yml", "deploy-data.yml"}


def release_run(name="deploy-api.yml", **changes):
    return {"id": 1, "path": ".github/workflows/" + name, "head_sha": SHA, "head_branch": "main",
            "event": "push", "status": "completed", "conclusion": "success", **changes}


def test_missing_stale_or_running_dependency_does_not_authorize_rollout():
    expected = {"deploy-api.yml"}
    assert dependencies_ready([], expected, SHA) == ["deploy-api.yml"]
    assert dependencies_ready([release_run(head_sha="c" * 40)], expected, SHA) == ["deploy-api.yml"]
    assert dependencies_ready([release_run(status="in_progress")], expected, SHA) == ["deploy-api.yml"]
    assert not dependencies_ready([release_run()], expected, SHA)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "skipped", "timed_out"])
def test_failed_new_attempt_overrides_old_success(conclusion):
    with pytest.raises(ValueError, match="did not succeed"):
        dependencies_ready([release_run(), release_run(id=2, conclusion=conclusion)], {"deploy-api.yml"}, SHA)


def test_actual_extra_deployment_is_also_waited_for():
    assert dependencies_ready([release_run("deploy-ere.yml", status="queued")], set(), SHA) == ["deploy-ere.yml"]


@pytest.mark.parametrize("status", ["pending", "rejected", "unconfirmed", "revision_failed"])
def test_unconfirmed_publication_never_rolls_gke(status):
    with pytest.raises(ValueError, match="not been confirmed"):
        confirmed(POINTER, {**PUBLICATION, "status": status})


def test_publication_mismatch_is_rejected():
    with pytest.raises(ValueError, match="different releases"):
        confirmed(POINTER, {**PUBLICATION, "manifest_sha256": "d" * 64})


def test_same_manifest_is_a_noop():
    result = synchronize(lambda: POINTER, lambda job: PUBLICATION, lambda: READY,
                         lambda digest: pytest.fail("Already loaded model must not restart"))
    assert result["status"] == "already_current"


def test_new_manifest_rolls_once_and_requires_observed_readiness():
    readings = iter([{}, {}, READY])
    rolls = []
    result = synchronize(lambda: POINTER, lambda job: PUBLICATION, lambda: next(readings), rolls.append, lambda delay: None)
    assert rolls == [POINTER["manifest_sha256"]] and result["status"] == "updated"


def test_changed_pointer_aborts_before_mutation():
    pointers = iter([POINTER, {**POINTER, "manifest_sha256": "d" * 64}])
    with pytest.raises(ValueError, match="changed before"):
        synchronize(lambda: next(pointers), lambda job: PUBLICATION, lambda: {},
                    lambda digest: pytest.fail("Concurrent publication must not be overwritten"))


def test_wrong_served_model_cannot_report_success():
    with pytest.raises(ValueError, match="did not load"):
        synchronize(lambda: POINTER, lambda job: PUBLICATION, lambda: {}, lambda digest: None, lambda delay: None)


def test_training_submission_reuses_deployed_full_spec_and_keeps_threshold():
    body = {"pipelineSpec": {"example": "pinned"}, "runtimeConfig": {"parameterValues": {
        "run_kind": "full", "rag_service": "projects/p/locations/r/services/rag", "min_mrr_gain": 0}}}
    scheduler = {"httpTarget": {"uri": "https://us-central1-aiplatform.googleapis.com/v1/projects/p/locations/us-central1/pipelineJobs",
                               "body": base64.b64encode(json.dumps(body).encode()).decode()}}
    _, result = pipeline_request(scheduler, "p", "us-central1", SHA)
    assert result["runtimeConfig"] == body["runtimeConfig"]
    assert result["labels"]["source-commit"] == SHA
    wrong = deepcopy(scheduler)
    wrong["httpTarget"]["uri"] = "https://other.invalid"
    with pytest.raises(ValueError, match="does not target"):
        pipeline_request(wrong, "p", "us-central1", SHA)


def test_training_paths_select_ci_and_every_pr_keeps_http_integration(tmp_path, monkeypatch):
    values, _ = select_areas("pull_request", ["training-source"], tmp_path, monkeypatch)
    assert values["training"] == "true"
    config = workflow("test.yml")["jobs"]
    assert "github.event_name == 'pull_request'" in config["frontend-integration"]["if"]
    assert "reranker-pipeline" in config["tests-passed"]["needs"]
    assert "--network none" in config["reranker-pipeline"]["steps"][-1]["run"]


def test_gke_deploy_waits_before_pulumi_and_training_does_not_run_on_prs():
    gke = workflow("deploy-gke-apps.yml")
    assert gke["on"]["push"]["branches"] == ["main"]
    assert gke["jobs"]["apps"]["needs"] == "dependencies"
    training = workflow("deploy-reranker.yml")
    assert "pull_request" not in training["on"]
    assert training["jobs"]["train"]["needs"] == "pipeline"
    assert workflow("sync-gke-reranker.yml")["on"]["schedule"]


def test_training_triggers_include_transitive_catalog_code_without_retraining_for_evidence():
    paths = workflow("deploy-reranker.yml")["on"]["push"]["paths"]
    for changed in ("configs/fred_catalog_schema.py", "configs/fred_catalog.json",
                    "experiments/harel/semantic-grounding-2026-10/data/development.jsonl",
                    "experiments/pam/reranker-vertex-ai/train_reranker.py"):
        assert selected(changed, paths), changed
    for changed in (".github/workflows/deploy-reranker.yml", "docs/milestones/ms5/README.md",
                    "experiments/pam/reranker-vertex-ai/tests/test_training.py",
                    "experiments/pam/reranker-vertex-ai/evidence/vertex/receipt.json"):
        assert not selected(changed, paths), changed


def test_superseded_code_commit_is_carried_into_later_documentation_release(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-q")
    git("config", "user.name", "Release Test")
    git("config", "user.email", "release-test@example.invalid")
    source = tmp_path / "services/api/src/main.py"
    source.parent.mkdir(parents=True)
    source.write_text("version = 1\n")
    docs = tmp_path / "README.md"
    docs.write_text("Initial\n")
    git("add", ".")
    git("commit", "-qm", "Deployed baseline")
    baseline = git("rev-parse", "HEAD")
    source.write_text("version = 2\n")
    git("commit", "-qam", "Code change")
    superseded = git("rev-parse", "HEAD")
    docs.write_text("Documentation update\n")
    git("commit", "-qam", "Docs only")
    current = git("rev-parse", "HEAD")
    history = [release_run("deploy-gke-apps.yml", head_sha=baseline),
               release_run("deploy-gke-apps.yml", id=2, head_sha=superseded, conclusion="failure")]
    base = release_base(history, lambda candidate: candidate in {baseline, superseded})
    assert base == baseline
    assert expected_workflows(changes_since(superseded, current, tmp_path)) == set()
    required = expected_workflows(changes_since(base, current, tmp_path))
    assert required == {"deploy-api.yml"}
    assert missing_dispatches([release_run(head_sha=superseded)], required, current, set()) == ["deploy-api.yml"]
    assert set(changes_since(None, current, tmp_path)) == {"README.md", "services/api/src/main.py"}


def test_release_baseline_ignores_non_main_and_non_ancestor_successes():
    runs = [release_run("deploy-gke-apps.yml"),
            release_run("deploy-gke-apps.yml", id=2, head_sha="b" * 40),
            release_run("deploy-gke-apps.yml", id=3, head_branch="feature")]
    assert release_base(runs, lambda sha: sha == SHA) == SHA
    assert release_base(runs, lambda sha: False) is None


def test_missing_dispatch_does_not_duplicate_queued_or_just_dispatched_runs():
    assert missing_dispatches([release_run(status="queued")], {"deploy-api.yml"}, SHA, set()) == []
    assert missing_dispatches([], {"deploy-api.yml"}, SHA, {"deploy-api.yml"}) == []


def test_missing_dispatch_does_not_retry_failed_or_unlisted_workflows():
    with pytest.raises(ValueError, match="did not succeed"):
        missing_dispatches([release_run(conclusion="failure")], {"deploy-api.yml"}, SHA, set())
    with pytest.raises(ValueError, match="Unexpected"):
        missing_dispatches([], {"unlisted.yml"}, SHA, set())


def test_only_dependency_coordinator_can_dispatch_workflows():
    config = workflow("deploy-gke-apps.yml")
    assert config["jobs"]["dependencies"]["permissions"] == {"contents": "read", "actions": "write"}
    assert config["permissions"]["actions"] == "read"


def test_coordinator_waits_for_ci_dispatch_visibility_and_success(tmp_path, monkeypatch):
    from scripts import wait_release_deployments as coordinator

    output = tmp_path / "outputs"
    for key, value in {"GITHUB_SHA": SHA, "GITHUB_REPOSITORY": "owner/repo", "GH_TOKEN": "test-token",
                       "GITHUB_REF": "refs/heads/main", "GITHUB_OUTPUT": str(output)}.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("FORCE_INGEST", raising=False)
    monkeypatch.setattr("sys.argv", ["wait_release_deployments"])
    monkeypatch.setattr(coordinator, "release_base", lambda runs, ancestor: "b" * 40)
    monkeypatch.setattr(coordinator, "changes_since", lambda before, sha: ["services/api/src/main.py"])
    monkeypatch.setattr(coordinator.time, "sleep", lambda seconds: None)
    ci_checks, listings, dispatches = [], [], []

    def ready(*args):
        ci_checks.append(True)
        return len(ci_checks) > 1

    def response(request, **kwargs):
        if request.data is not None:
            assert len(ci_checks) >= 3  # Pending CI, passed CI, immediate current-main recheck.
            assert request.full_url.endswith("/deploy-api.yml/dispatches")
            dispatches.append(json.loads(request.data))
            return io.BytesIO(b"")  # GitHub's successful empty 204 response.
        if "/actions/workflows/deploy-gke-apps.yml/runs?" in request.full_url:
            return io.BytesIO(b'{"workflow_runs": []}')
        listings.append(True)
        runs = [] if len(listings) < 4 else [release_run()]
        return io.BytesIO(json.dumps({"total_count": len(runs), "workflow_runs": runs}).encode())

    monkeypatch.setattr(coordinator, "readiness", ready)
    monkeypatch.setattr(coordinator, "urlopen", response)
    coordinator.main()
    assert dispatches == [{"ref": "main"}]
    assert len(listings) == 4  # Includes a poll before the dispatched run becomes visible.
    assert output.read_text() == "ingest=false\n"
