"""Compose test commands with inert interpolation values, never provider keys."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    env = dict(os.environ, FRED_API_KEY="offline-unused", JEV_API_KEY="offline-unused")
    subprocess.run(["docker", "compose", "--env-file", ".env.example", "-p",
                    "antagonist-tests", "--profile", "test", *sys.argv[1:]],
                   cwd=ROOT, env=env, check=True)


if __name__ == "__main__":
    main()
