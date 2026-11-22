"""Check the versioned source-data inventory without downloads or credentials.

Run --refresh only after reviewing an intentional data/pointer change. This writes
the inventory, never datasets, labels, DVC outputs, or model weights.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from configs.fred_catalog_schema import validate_stock_flow

MANIFEST = Path("data/manifest.json")
CONFIGS = {
    "configs/fred_catalog.json", "configs/metric_phrases.json",
    "configs/catalog.yaml", "configs/chunking_policy.yaml",
    "configs/verifier_policy.yaml",
}
DATA_SUFFIXES = {".json", ".jsonl", ".csv", ".parquet", ".npy", ".npz", ".gz", ".zip"}


def is_data_path(path: str) -> bool:
    """Cover versioned inputs, fixtures and scientific evidence, not build caches."""
    p = PurePosixPath(path)
    if path in CONFIGS or p.suffix == ".dvc":
        return True
    return p.suffix in DATA_SUFFIXES and path.startswith((
        "ml/data/", "golden_dataset/", "tests/fixtures/",
        "packages/contracts/examples/", "experiments/", "docs/milestones/",
    ))


def repository_paths(root: Path) -> list[str]:
    git = shutil.which("git.exe") or shutil.which("git")
    if not git:
        raise ValueError("Git is required to discover tracked/non-ignored data files")
    result = subprocess.run(
        [git, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=root, capture_output=True, check=True,
    )
    return sorted({p for p in result.stdout.decode("utf-8").split("\0") if p})


def role(path: str) -> str:
    if path.endswith(".dvc"):
        return "dvc-pointer"
    if path.startswith("configs/"):
        return "runtime-metadata-or-policy"
    if path.startswith("golden_dataset/"):
        return "frozen-golden-data-or-evidence"
    if path.startswith("ml/data/examples/"):
        return "generated-example"
    if path.startswith("ml/data/"):
        return "development-evaluation"
    if path.startswith(("tests/", "packages/contracts/")):
        return "test-or-contract-fixture"
    return "historical-experiment-or-evidence"


def describe_file(root: Path, path: str) -> dict:
    target = root / path
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Data path escapes repository: {path}")
    raw = target.read_bytes()
    suffix = target.suffix
    exact = path == "configs/fred_catalog.json" or (
        path.startswith("experiments/harel/semantic-grounding-2026-10/data/")
        and suffix == ".jsonl"
    ) or suffix in {".parquet", ".npy", ".npz", ".gz", ".zip"}
    # .gitattributes preserves exact catalog/experimental dataset bytes. Other
    # text checkouts may legitimately use CRLF on Windows and LF in CI.
    data = raw if exact else raw.replace(b"\r\n", b"\n")
    entry = {
        "path": path, "role": role(path),
        "hash_mode": "raw" if exact else "lf-normalized",
        "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
    }
    if suffix == ".jsonl":
        rows = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
        entry["records"] = len(rows)
    elif suffix == ".json":
        value = json.loads(data)
        if isinstance(value, list):
            entry["records"] = len(value)
        elif path == "configs/fred_catalog.json":
            validate_stock_flow(value["series"])
            entry["records"] = len(value["series"])
    return entry


def inventory(root: Path, paths: list[str]) -> dict:
    return {
        "schema_version": 1,
        "scope": "Git data, fixtures, scientific evidence and DVC pointers; excludes ignored bulk artifacts",
        "files": [describe_file(root, p) for p in sorted(set(paths)) if is_data_path(p)],
    }


def compare(expected: dict, actual: dict) -> list[str]:
    if expected.get("schema_version") != 1 or not isinstance(expected.get("files"), list):
        raise ValueError("Unsupported or malformed data manifest")
    rows = expected["files"]
    paths = [row["path"] for row in rows]
    if len(paths) != len(set(paths)):
        raise ValueError("Duplicate paths in data manifest")
    before = {row["path"]: row for row in rows}
    after = {row["path"]: row for row in actual["files"]}
    errors = [f"Unregistered data: {p}" for p in sorted(after.keys() - before.keys())]
    errors += [f"Missing versioned data: {p}" for p in sorted(before.keys() - after.keys())]
    errors += [f"Changed data or metadata: {p}" for p in sorted(before.keys() & after.keys())
               if before[p] != after[p]]
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Record reviewed data changes; never run automatically in CI")
    args = parser.parse_args()
    try:
        current = inventory(ROOT, repository_paths(ROOT))
        path = ROOT / MANIFEST
        if args.refresh:
            path.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
            print(f"Recorded {len(current['files'])} data/evidence/pointer files in {MANIFEST.as_posix()}; review the diff.")
            return 0
        errors = compare(json.loads(path.read_text(encoding="utf-8")), current)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            print("Review the change and provenance before using --refresh. Frozen labels must not be rewritten to improve results.", file=sys.stderr)
            return 1
        print(f"Data integrity passed: {len(current['files'])} versioned files. Bulk DVC/model availability and cloud restore require separate checks.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"Data integrity check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
