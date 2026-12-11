# Deploy gate: only a passing run on the current main commit can deploy.
"""Exact-SHA deployment gate: stale, failed and scoped PR checks fail closed."""

from copy import deepcopy

import pytest

from scripts.require_release_ci import readiness
from tests.unit.test_ci_workflows import WORKFLOWS, workflow

SHA = "a" * 40
RUN = dict(id=4, run_attempt=1, head_sha=SHA, head_branch="main", event="push", status="completed", conclusion="success")


def fetch(runs, main=SHA):
    def read(path):
        return {"object": {"sha": main}} if path.endswith("/git/ref/heads/main") else {"workflow_runs": runs}
    return read


def test_full_success_for_current_main_passes():
    assert readiness(fetch([RUN]), "team/project", SHA)


@pytest.mark.parametrize("changes", [{"event": "pull_request"}, {"head_sha": "b" * 40},
    {"head_branch": "feature"}, {"status": "in_progress", "conclusion": None}])
def test_wrong_or_incomplete_run_cannot_release(changes):
    assert not readiness(fetch([{**RUN, **changes}]), "team/project", SHA)


@pytest.mark.parametrize("conclusion", ["failure", "cancelled", "skipped", "timed_out", "neutral"])
def test_latest_failed_run_cannot_be_overridden_by_an_old_success(conclusion):
    with pytest.raises(ValueError, match="did not pass"):
        readiness(fetch([RUN, {**RUN, "id": 5, "conclusion": conclusion}]), "team/project", SHA)


def test_stale_main_and_bad_sha_fail_closed():
    with pytest.raises(ValueError, match="current main"):
        readiness(fetch([RUN], "b" * 40), "team/project", SHA)
    with pytest.raises(ValueError, match="full release commit"):
        readiness(fetch([RUN]), "team/project", "a" * 7)


def test_deployments_check_before_auth_and_immediately_before_apply():
    config = workflow("_pulumi-up.yml")
    steps = deepcopy(config["jobs"]["up"]["steps"])
    gates = [i for i, step in enumerate(steps) if "require_release_ci.py" in step.get("run", "")]
    auth = next(i for i, step in enumerate(steps) if step.get("uses", "").startswith("google-github-actions/auth@"))
    apply = next(i for i, step in enumerate(steps) if step.get("uses", "").startswith("pulumi/actions@"))
    assert len(gates) == 2 and gates[0] < auth and gates[1] == apply - 1
    assert steps[0]["with"]["ref"] == "${{ github.sha }}"
    for path in WORKFLOWS.glob("deploy-*.yml"):
        assert workflow(path.name)["permissions"]["actions"] == "read"
