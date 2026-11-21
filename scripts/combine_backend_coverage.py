"""Validate all component receipts and gate the union of executable backend lines."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

PREFIXES = {"api": "services/api/src/antagonist_api/", "rag": "services/rag_api/", "ere": "services/ere/src/antagonist_ere/"}


def normalize_path(value: str) -> str:
    name = value.replace("\\", "/")
    for prefix in ("/app/",):
        if name.startswith(prefix):
            name = name[len(prefix):]
    if name.startswith("./"):
        name = name[2:]
    if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or ":" in name:
        raise ValueError(f"Coverage source is not repository-relative: {value}")
    return name


def combine(directory: Path, floor: float = 50) -> dict:
    files: dict[str, dict] = {}
    revisions = set()
    for component in PREFIXES:
        report_path, manifest_path = directory / component / "coverage.json", directory / component / "manifest.json"
        if not report_path.is_file() or not manifest_path.is_file():
            raise ValueError(f"Missing {component} coverage report or manifest")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("component") != component or manifest.get("test_exit_code") != 0:
            raise ValueError(f"{component} tests did not pass or manifest identity differs")
        revisions.add(manifest.get("candidate_revision", "unrecorded"))
        found = False
        for raw_name, data in report["files"].items():
            name = normalize_path(raw_name)
            found |= name.startswith(PREFIXES[component])
            executed, missing = set(data["executed_lines"]), set(data["missing_lines"])
            if executed & missing or any(not isinstance(line, int) or line < 1 for line in executed | missing):
                raise ValueError(f"Invalid executable-line sets: {name}")
            digest = manifest["source_sha256"].get(name)
            if not isinstance(digest, str) or len(digest) != 64:
                raise ValueError(f"Missing source hash: {name}")
            if name in files:
                previous = files[name]
                if previous["sha256"] != digest or previous["executable"] != executed | missing:
                    raise ValueError(f"Components measured different source contents: {name}")
                previous["covered"] |= executed
            else:
                files[name] = {"sha256": digest, "covered": executed, "executable": executed | missing}
        if not found:
            raise ValueError(f"{component} report contains no required runtime sources")
    if len(revisions) != 1:
        raise ValueError("Coverage reports are from different candidate revisions")

    def totals(names):
        executable = sum(len(files[name]["executable"]) for name in names)
        covered = sum(len(files[name]["covered"]) for name in names)
        return {"covered_lines": covered, "executable_lines": executable, "percent": 100 * covered / executable if executable else 0}

    components = {component: totals([name for name in files if name.startswith(prefix)]) for component, prefix in PREFIXES.items()}
    if any(item["executable_lines"] == 0 for item in components.values()):
        raise ValueError("A required component has an empty executable-line denominator")
    backend_names = [name for name in files if any(name.startswith(prefix) for prefix in PREFIXES.values())]
    backend = totals(backend_names)
    return {"candidate_revision": next(iter(revisions)), "required_floor": floor, "backend": backend,
            "components": components, "shared": totals([name for name in files if name not in backend_names]),
            "extended_runtime": totals(files), "passed": backend["percent"] >= floor}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--floor", type=float, default=50)
    args = parser.parse_args()
    if not 50 <= args.floor <= 100:
        parser.error("The required backend coverage floor must be between 50 and 100.")
    try:
        summary = combine(args.directory, args.floor)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Coverage gate failed: {exc}", file=sys.stderr)
        return 1
    (args.directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
