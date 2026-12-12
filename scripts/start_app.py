"""Credential-free demo by default; ANTAGONIST_MODE=live selects real providers."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE_FILES = ["compose.yaml", "compose.discussion.yaml", "compose.vertex.yaml",
    "compose.preparation.yaml", "compose.preparation.vertex.yaml", "compose.live.yaml"]


def mode():
    selected = os.environ.get("ANTAGONIST_MODE")
    if selected is None and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            name, sep, value = line.strip().partition("=")
            if sep and name == "ANTAGONIST_MODE":
                selected = value.strip().strip("\"'")
    selected = selected or "offline"
    if selected not in {"offline", "live"}:
        raise ValueError("ANTAGONIST_MODE must be offline or live")
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["offline", "live"], help="Override environment/file mode explicitly")
    parser.add_argument("--scope", choices=["base", "full"], default="full")
    parser.add_argument("--action", choices=["up", "down", "status", "logs", "smoke"], default="up")
    args = parser.parse_args()
    selected = args.mode or mode()
    files = ["compose.offline.yaml"] if selected == "offline" else LIVE_FILES if args.scope == "full" else ["compose.yaml"]
    command = ["docker", "compose", *[part for file in files for part in ("-f", file)]]
    if selected == "live" and args.scope == "full":
        command += ["--profile", "discussion", "--profile", "preparation", "--profile", "ere"]
    def run(*extra):
        subprocess.run([*command, *extra], cwd=ROOT, check=True)
    if args.action == "up":
        services = ["api", "web"] if selected == "offline" else ["api", "web", "discussion_worker", "ere"] if args.scope == "full" else []
        build = ["--build"] if os.getenv("ANTAGONIST_BUILD", "true") == "true" else ["--no-build"]
        # Always boot the selected demo images, including after a cached rebuild.
        # Named-volume history survives container replacement.
        recreate = ["--force-recreate"] if selected == "offline" else []
        run("up", *build, *recreate, "-d", "--wait", "--wait-timeout", "600", *services)
        if selected == "live" and args.scope == "full":
            run("up", *build, "-d", "--no-deps", "claim_preparation_worker")
        if selected == "offline":
            run("exec", "-T", "api", "python", "-m", "offline.smoke")
            print(f"Offline demonstration: http://127.0.0.1:{os.getenv('OFFLINE_PORT', '5175')}/app")
    elif args.action == "smoke":
        if selected == "offline":
            run("exec", "-T", "api", "python", "-m", "offline.smoke")
        else:
            subprocess.run([sys.executable, str(ROOT / "scripts/smoke_test.py")], cwd=ROOT, check=True)
    elif args.action == "status":
        run("ps", "-a")
    elif args.action == "logs":
        run("logs", "--tail", "50")
    else:
        run("down")  # Deliberately preserves saved analyses and named volumes.


if __name__ == "__main__":
    main()
