"""Run existing offline browser suites in an isolated, temporary Compose project."""
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    project = f"antagonist-e2e-{os.getpid()}"
    image = f"{project}-browser"
    compose = ["docker", "compose", "--env-file", ".env.example", "-p", project,
               "-f", "tests/frontend_integration/compose.yaml"]
    try:
        subprocess.run(["docker", "build", "--target", "browser-tests", "-f",
                        "apps/web/Dockerfile", "-t", image, "."], cwd=ROOT, check=True)
        subprocess.run(["docker", "run", "--rm", "--init", "--ipc=host", image],
                       cwd=ROOT, check=True)
        subprocess.run([*compose, "up", "--build", "--abort-on-container-exit",
                        "--exit-code-from", "browser"], cwd=ROOT, check=True)
    finally:
        # Only this invocation's project; no user stack or named volume is removed.
        subprocess.run([*compose, "down"], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
