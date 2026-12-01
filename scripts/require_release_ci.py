"""Fail closed unless the current main SHA has a successful full Tests run.

Used before cloud authentication and again immediately before Pulumi applies.
Pull-request checks cannot satisfy this gate because their area filters differ.
"""

import argparse
import json
import os
import re
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def readiness(fetch, repository, sha):
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("A full release commit SHA is required")
    prefix = f"/repos/{repository}"
    if fetch(prefix + "/git/ref/heads/main")["object"]["sha"] != sha:
        raise ValueError("Release SHA is not current main; refusing a stale deployment")
    query = urlencode({"head_sha": sha, "branch": "main", "per_page": 100})
    runs = fetch(prefix + "/actions/workflows/test.yml/runs?" + query)["workflow_runs"]
    eligible = [run for run in runs if run["head_sha"] == sha and run["head_branch"] == "main"
        and run["event"] in {"push", "workflow_dispatch"}]
    if not eligible:
        return False
    latest = max(eligible, key=lambda run: (run["id"], run.get("run_attempt", 1)))
    if latest["status"] != "completed":
        return False
    if latest["conclusion"] != "success":
        raise ValueError("The latest full Tests run did not pass: " + str(latest["conclusion"]))
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wait-seconds", type=int, default=0)
    args = parser.parse_args()
    token, repository, sha = (os.environ[key] for key in ("GH_TOKEN", "GITHUB_REPOSITORY", "GITHUB_SHA"))
    if os.environ.get("GITHUB_REF") != "refs/heads/main":
        raise SystemExit("Deployments must run from main")

    def fetch(path):
        request = Request("https://api.github.com" + path, headers={
            "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"})
        with urlopen(request, timeout=30) as response:
            return json.load(response)

    deadline = time.monotonic() + args.wait_seconds
    while not readiness(fetch, repository, sha):
        if time.monotonic() >= deadline:
            raise SystemExit("No completed successful full Tests run for the release SHA")
        print("Waiting for full Tests on " + sha, flush=True)
        time.sleep(min(20, max(0, deadline - time.monotonic())))
    print("Verified full Tests and current main for " + sha)


if __name__ == "__main__":
    main()
