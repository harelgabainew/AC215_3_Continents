"""Publish all HIGH/CRITICAL findings; block every finding with an available fix.

Unfixed advisories remain visible for the dated deployment risk review. This is
not a zero-vulnerability assertion and does not weaken the stricter web gate.
"""

import argparse
import json
import subprocess
from pathlib import Path

SCANNER = "aquasec/trivy:0.76.0@sha256:2416d1f74045b57274df1a340eee6b510cacd73c66a6ccb8da092b117eb7d222"


def findings(report):
    if "Results" not in report or "Metadata" not in report:
        raise ValueError("Scanner report is incomplete")
    rows = [v for result in report["Results"] for v in result.get("Vulnerabilities", [])
        if v["Severity"] in {"HIGH", "CRITICAL"}]
    return rows, [v for v in rows if v.get("FixedVersion")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["docker", "run", "--rm", "-v", "/var/run/docker.sock:/var/run/docker.sock",
        "-v", f"{output.parent}:/scan", "-v", "antagonist-trivy-cache:/root/.cache/trivy",
        SCANNER, "image", "--scanners", "vuln", "--severity", "HIGH,CRITICAL",
        "--format", "json", "--output", "/scan/" + output.name, args.image], check=True)
    rows, fixable = findings(json.loads(output.read_text(encoding="utf-8")))
    print(f"{args.image}: {len(rows)} HIGH/CRITICAL findings; {len(fixable)} with an available fix")
    for row in fixable:
        print(row["VulnerabilityID"], row["PkgName"], "fixed in", row["FixedVersion"])
    return int(bool(fixable))


if __name__ == "__main__":
    raise SystemExit(main())
