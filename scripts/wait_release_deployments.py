"""Wait for exact-commit service deployments before GKE copies their images.

Read the existing push filters and changes since the last successful GKE release.
Dispatch missing current-main dependencies; failed or stale runs never authorize rollout.
"""

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import yaml

from scripts.require_release_ci import readiness

ROOT = Path(__file__).resolve().parents[1]
DEPENDENCIES = ("deploy-api.yml", "deploy-auth.yml", "deploy-data.yml", "deploy-rag.yml", "deploy-ere.yml", "deploy-web.yml")
INDEX_INPUTS = {
    "configs/chunking_policy.yaml", "configs/fred_catalog.json",
    *("services/rag_api/" + name for name in ("chroma_store.py", "chunking.py", "cleaning.py", "catalog.py", "ingest.py", "pyproject.toml", "uv.lock")),
}


def matches(path, pattern):
    """The *, ** and ? subset used by our deployment filters; reject new syntax."""
    if any(char in pattern for char in "[]{}+\\"):
        raise ValueError("Unsupported deployment filter: " + pattern)
    regex = ""
    while pattern:
        if pattern.startswith("**/"):
            regex += "(?:.*/)?"
            pattern = pattern[3:]
        elif pattern.startswith("**"):
            regex += ".*"
            pattern = pattern[2:]
        else:
            char, pattern = pattern[0], pattern[1:]
            regex += "[^/]*" if char == "*" else "[^/]" if char == "?" else re.escape(char)
    return re.fullmatch(regex, path) is not None


def selected(path, patterns):
    include = False
    for pattern in patterns:
        negative = pattern.startswith("!")
        if matches(path, pattern[1:] if negative else pattern):
            include = not negative
    return include


def expected_workflows(changed, root=ROOT):
    expected = set()
    for filename in DEPENDENCIES:
        config = yaml.load((root / ".github/workflows" / filename).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        push = config["on"].get("push")
        if push is None or push.get("branches") != ["main"]:
            raise ValueError("Dependency must explicitly deploy main on push: " + filename)
        if "paths-ignore" in push:
            raise ValueError("Use ordered paths in deployment filters: " + filename)
        if "paths" not in push or any(selected(path, push["paths"]) for path in changed):
            expected.add(filename)
    return expected


def latest_service_runs(runs, sha):
    latest = {}
    for run in runs:
        filename = run.get("path", "").split("@", 1)[0].rsplit("/", 1)[-1]
        if filename not in DEPENDENCIES or run.get("head_sha") != sha or run.get("head_branch") != "main":
            continue
        if run.get("event") not in {"push", "workflow_dispatch"}:
            continue
        if filename not in latest or (run["id"], run.get("run_attempt", 1)) > (latest[filename]["id"], latest[filename].get("run_attempt", 1)):
            latest[filename] = run
    return latest


def dependencies_ready(runs, expected, sha):
    latest = latest_service_runs(runs, sha)
    # Also wait for actual same-SHA manual/extra deployments, even if not predicted.
    waiting = set(expected) - latest.keys()
    for filename, run in latest.items():
        if run["status"] != "completed":
            waiting.add(filename)
        elif run["conclusion"] != "success":
            raise ValueError(filename + " did not succeed: " + str(run["conclusion"]))
    return sorted(waiting)


def release_base(runs, is_ancestor):
    """A superseded, failed or unrelated run cannot advance the release baseline."""
    for run in sorted(runs, key=lambda row: (row.get("updated_at", ""), row["id"]), reverse=True):
        sha = run.get("head_sha", "")
        if (run.get("head_branch") == "main" and run.get("event") in {"push", "workflow_dispatch"}
                and run.get("status") == "completed" and run.get("conclusion") == "success"
                and re.fullmatch(r"[a-f0-9]{40}", sha) and is_ancestor(sha)):
            return sha
    return None


def missing_dispatches(runs, expected, sha, dispatched):
    # The caller checks current-main CI before dispatching this fixed allowlist.
    if not expected <= set(DEPENDENCIES):
        raise ValueError("Unexpected deployment workflow")
    dependencies_ready(runs, expected, sha)  # Existing failures require investigation, not blind retries.
    return sorted(expected - latest_service_runs(runs, sha).keys() - dispatched)


def changes_since(before, sha, root=ROOT):
    command = ["git", "diff", "--name-only", "--no-renames", before, sha] if before else ["git", "ls-files"]
    return subprocess.check_output(command, cwd=root, text=True).splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-seconds", type=int, default=7200)
    args = parser.parse_args()
    sha, repository, token = (os.environ[key] for key in ("GITHUB_SHA", "GITHUB_REPOSITORY", "GH_TOKEN"))
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise SystemExit("GKE releases must run on main")
    def fetch(path, body=None):
        request = Request("https://api.github.com" + path,
                          data=json.dumps(body).encode() if body is not None else None,
                          headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                                   "Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            raw = response.read()
            return json.loads(raw) if raw else {}

    def is_ancestor(candidate):
        return subprocess.run(["git", "merge-base", "--is-ancestor", candidate, sha], cwd=ROOT,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0

    history = fetch(f"/repos/{repository}/actions/workflows/deploy-gke-apps.yml/runs?branch=main&status=success&per_page=100")
    before = release_base(history["workflow_runs"], is_ancestor)
    # No known deployed ancestor: reconcile all tracked inputs instead of silently
    # assuming the parent commit was deployed. This also covers rewritten history.
    changed = changes_since(before, sha)
    expected = expected_workflows(changed)
    print("Release baseline: " + (before or "none; reconcile all tracked inputs"), flush=True)
    print("Required service deployments: " + ", ".join(sorted(expected)), flush=True)

    deadline = time.monotonic() + args.wait_seconds
    dispatched = set()
    while True:
        ci_ready = readiness(fetch, repository, sha)
        query = urlencode({"head_sha": sha, "branch": "main", "per_page": 100})
        result = fetch(f"/repos/{repository}/actions/runs?{query}")
        if result.get("total_count", 0) > 100:
            raise ValueError("Too many release runs to safely evaluate one page")
        waiting = dependencies_ready(result["workflow_runs"], expected, sha)
        if ci_ready:
            for workflow in missing_dispatches(result["workflow_runs"], expected, sha, dispatched):
                # Refuse a newly superseded coordinator before dispatching a main release.
                if not readiness(fetch, repository, sha):
                    break
                fetch(f"/repos/{repository}/actions/workflows/{workflow}/dispatches", {"ref": "main"})
                dispatched.add(workflow)
                print("Dispatched missing current-main dependency: " + workflow, flush=True)
        if ci_ready and not waiting:
            break
        if time.monotonic() >= deadline:
            raise SystemExit("Timed out waiting for Tests/service deployments: " + ", ".join(waiting))
        print("Waiting for Tests and service deployments: " + ", ".join(waiting), flush=True)
        time.sleep(20)
    ingest = bool(set(changed) & INDEX_INPUTS) or os.environ.get("FORCE_INGEST") == "true"
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
        stream.write("ingest=" + str(ingest).lower() + "\n")
    print("All required deployments succeeded; GKE ingest=" + str(ingest).lower())


if __name__ == "__main__":
    main()
