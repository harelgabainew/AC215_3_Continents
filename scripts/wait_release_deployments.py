"""Wait for exact-commit service deployments before GKE copies their images.

Read the existing push filters instead of maintaining a second path list.
Missing, failed, cancelled or stale dependencies never authorize a rollout.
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


def dependencies_ready(runs, expected, sha):
    latest = {}
    for run in runs:
        filename = run.get("path", "").split("@", 1)[0].rsplit("/", 1)[-1]
        if filename not in DEPENDENCIES or run.get("head_sha") != sha or run.get("head_branch") != "main":
            continue
        if run.get("event") not in {"push", "workflow_dispatch"}:
            continue
        if filename not in latest or (run["id"], run.get("run_attempt", 1)) > (latest[filename]["id"], latest[filename].get("run_attempt", 1)):
            latest[filename] = run
    # Also wait for actual same-SHA manual/extra deployments, even if not predicted.
    waiting = set(expected) - latest.keys()
    for filename, run in latest.items():
        if run["status"] != "completed":
            waiting.add(filename)
        elif run["conclusion"] != "success":
            raise ValueError(filename + " did not succeed: " + str(run["conclusion"]))
    return sorted(waiting)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-seconds", type=int, default=7200)
    parser.add_argument("--before", default=os.environ.get("BEFORE", ""))
    args = parser.parse_args()
    sha, repository, token = (os.environ[key] for key in ("GITHUB_SHA", "GITHUB_REPOSITORY", "GH_TOKEN"))
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise SystemExit("GKE releases must run on main")
    before = args.before
    if not before or before == "0" * 40:
        before = subprocess.check_output(["git", "rev-parse", sha + "^"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}", before):
        raise ValueError("Invalid before SHA")
    changed = subprocess.check_output(["git", "diff", "--name-only", "--no-renames", before, sha], cwd=ROOT, text=True).splitlines()
    expected = expected_workflows(changed)
    print("Required service deployments: " + ", ".join(sorted(expected)), flush=True)

    def fetch(path):
        request = Request("https://api.github.com" + path, headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"})
        with urlopen(request, timeout=30) as response:
            return json.load(response)

    deadline = time.monotonic() + args.wait_seconds
    while True:
        ci_ready = readiness(fetch, repository, sha)
        query = urlencode({"head_sha": sha, "branch": "main", "per_page": 100})
        result = fetch(f"/repos/{repository}/actions/runs?{query}")
        if result.get("total_count", 0) > 100:
            raise ValueError("Too many release runs to safely evaluate one page")
        waiting = dependencies_ready(result["workflow_runs"], expected, sha)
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
