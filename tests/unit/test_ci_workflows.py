# CI: every push runs everything; PR filters stay scoped.
"""Run the real CI area selector and guard automatic push/merge validation."""

import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"


def workflow(name):
    # GitHub uses YAML 1.2; BaseLoader keeps `on` a string rather than a YAML 1.1 bool.
    return yaml.load((WORKFLOWS / name).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)


def select_areas(event, matched, tmp_path, monkeypatch, **extra):
    output, summary = tmp_path / "outputs", tmp_path / "summary"
    for key, value in {
        "EVENT": event,
        "MATCHED": json.dumps(matched),
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(summary),
        **extra,
    }.items():
        monkeypatch.setenv(key, value)
    steps = workflow("test.yml")["jobs"]["changes"]["steps"]
    selector = next(step for step in steps if step.get("id") == "decide")
    exec(compile(selector["run"], str(WORKFLOWS / "test.yml"), "exec"), {})
    values = dict(line.split("=", 1) for line in output.read_text(encoding="utf-8").splitlines())
    values["pulumi-matrix"] = json.loads(values["pulumi-matrix"])["include"]
    return values, summary.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", ["test.yml", "reranker-training.yml"])
def test_push_triggers_are_not_restricted_to_main_or_pr_branches(name):
    events = workflow(name)["on"]
    assert {"push", "pull_request", "workflow_dispatch"} <= events.keys()
    assert not {"branches", "branches-ignore", "tags", "tags-ignore"} & events["push"].keys()


def test_main_ci_pushes_have_no_path_filter():
    assert workflow("test.yml")["on"]["push"] == {}


@pytest.mark.parametrize("event,extra", [
    ("push", {"GITHUB_REF": "refs/heads/feature/no-pr"}),
    ("push", {"GITHUB_REF": "refs/heads/main"}),
    ("push", {"GITHUB_REF": "refs/heads/main", "TESTED_BY": "#26"}),
    ("push", {"GITHUB_REF": "refs/tags/ms4"}),
    ("workflow_dispatch", {}),
])
def test_pushes_and_manual_runs_select_every_area(event, extra, tmp_path, monkeypatch):
    values, summary = select_areas(event, [], tmp_path, monkeypatch, **extra)
    assert all(values[area] == "true" for area in ("backend", "data", "frontend", "lint", "infrastructure"))
    assert len(values["pulumi-matrix"]) == 10
    assert values["skipped"] == ""
    assert "skipped" not in summary


@pytest.mark.parametrize("matched,enabled,programs", [
    (["backend-services", "lint-python"], {"backend", "lint"}, []),
    (["frontend-web"], {"frontend"}, []),
    (["pulumi-data"], {"infrastructure"}, ["services/data/pulumi"]),
    (["pulumi-gke"], {"infrastructure"}, ["infra/gke/pulumi"]),
    (["pulumi-gke-apps"], {"infrastructure"}, ["infra/gke-apps/pulumi"]),
    (["pulumi-reranker"], {"infrastructure"}, ["experiments/pam/reranker-vertex-ai/pulumi"]),
    ([], set(), []),  # Markdown-only PR; its push still runs everything.
])
def test_pr_area_filters_remain_scoped(matched, enabled, programs, tmp_path, monkeypatch):
    values, _ = select_areas("pull_request", matched, tmp_path, monkeypatch)
    assert {area for area in ("backend", "data", "frontend", "lint", "infrastructure")
            if values[area] == "true"} == enabled
    assert [program["dir"] for program in values["pulumi-matrix"]] == programs


def test_shared_wiring_pr_selects_every_area(tmp_path, monkeypatch):
    values, _ = select_areas("pull_request", ["shared-root"], tmp_path, monkeypatch)
    assert all(values[area] == "true" for area in ("backend", "data", "frontend", "lint", "infrastructure"))
    assert len(values["pulumi-matrix"]) == 10


def test_reranker_environment_checks_run_without_a_merged_pr_gate():
    config = workflow("reranker-training.yml")
    assert config["on"]["push"]["paths"] == config["on"]["pull_request"]["paths"]
    training = config["jobs"]["training"]
    assert "needs" not in training
    assert "if" not in training
    assert "--network none" in training["steps"][-1]["run"]


def test_coverage_and_browser_checks_still_feed_the_final_gate():
    jobs = workflow("test.yml")["jobs"]
    assert {"lint", "offline", "ere-offline", "backend-coverage",
            "frontend-browser", "frontend-integration"} <= set(jobs["tests-passed"]["needs"])
    assert any("--floor 70" in step.get("run", "") for step in jobs["backend-coverage"]["steps"])
    assert "reranker-pipeline" in jobs["tests-passed"]["needs"]
    assert "github.event_name == 'pull_request'" in jobs["frontend-integration"]["if"]
    assert "always()" in jobs["tests-passed"]["if"]
