"""Single source of truth for which test files run in which locked test image.

Every Docker test stage and ``scripts/run_backend_coverage.py`` read these lanes,
so a new test file cannot be left out of one copy of a hand-maintained list.

    python scripts/test_lanes.py list api      # print the lane's pytest paths
    python scripts/test_lanes.py run api [-- extra pytest args]
    python scripts/test_lanes.py check         # every test file has exactly one home

Specific lanes (``rag``, ``ere``, ``ml-ere``, ``ere-pipeline``) and the
``LIVE_ONLY``/``NOT_RUN`` lists claim files first. The default lanes then take
everything else they match: ``api`` takes every remaining ``tests/unit``,
``tests/contracts`` and ``tests/discussion`` file, and ``ml`` every remaining
``tests/ml`` file. Other directories (``tests/integration``, ``tests/e2e``...)
have no default, so ``check`` fails until a new file there is assigned.

Standard library only: the guard also runs outside the component images.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Directories scanned by ``check``; each test_*.py under them needs one home.
SCANNED = ("tests", "golden_dataset")
PRUNED_PARTS = {"__pycache__", ".venv", "node_modules", ".pytest_cache"}

# Files claimed before the default lanes. Entries are repository-relative files,
# globs or (for ere-pipeline) a directory passed to pytest as a whole.
SPECIFIC: dict[str, list[str]] = {
    # services/rag_api image: chromadb, sentence-transformers and the RAG service.
    "rag": [
        "tests/unit/test_fred.py",
        "tests/unit/test_cleaning.py",
        "tests/unit/test_chroma_store.py",
        "tests/unit/test_rag_api.py",
        "tests/unit/test_reranker.py",
        "tests/unit/test_ingest.py",
        "tests/unit/test_rag_logging.py",
        "tests/integration/test_chunked_store.py",
        # Skips (reported by -rs) unless reranker weights are mounted.
        "tests/integration/test_reranker_runtime.py",
        "tests/integration/test_retrieval_pipeline.py",
    ],
    # services/ere image: the frozen report service and its contracts.
    "ere": [
        "tests/ere/test_*.py",
        "tests/ml/test_ere_artifacts.py",
        # importorskip("antagonist_ere"): would always skip in the ml image.
        "tests/ml/test_ere_service_edges.py",
        "tests/contracts/test_ere_contracts.py",
    ],
    # ml image with the `ere` extra: offline snapshot and predictor selection.
    "ml-ere": [
        "tests/ml/test_ere_features.py",
        "tests/ml/test_ere_selection.py",
        "tests/ml/test_ere_multivariate.py",
        "tests/ml/test_ere_history.py",
        "tests/ml/test_ere_runner.py",
    ],
    # ml image plus the stdlib-only Vertex pipeline steps; the whole directory runs.
    "ere-pipeline": ["services/ere/vertexpipeline/tests"],
}

# Need the running Docker stack, real FRED/model providers or explicit opt-in
# (ANTAGONIST_LIVE_TESTS=1 or the `live` marker); never run by the offline lanes.
LIVE_ONLY: list[str] = [
    "tests/e2e/test_*.py",                         # full stack claim-to-verdict
    "tests/smoke/test_*.py",                       # gated by ANTAGONIST_LIVE_TESTS=1
    "tests/integration/test_catalog_retrieval.py", # real index and FRED catalog
]

# Collected by no lane on purpose, with the reason. Keep this empty unless a file
# truly cannot run offline and is not a live check.
NOT_RUN: dict[str, str] = {}

# Default lanes take whatever matches and is not claimed above.
DEFAULT: dict[str, list[str]] = {
    # services/api image: API, contracts, grounding, verifier and Discussion.
    "api": [
        "tests/unit/test_*.py",
        "tests/contracts/test_*.py",
        "tests/discussion/**/test_*.py",
        "tests/integration/test_analysis_pipeline.py",
        "tests/integration/test_argument_pipeline.py",
        "tests/integration/test_argument_ere.py",
        "tests/integration/test_discussion_*.py",
        "golden_dataset/test_application.py",
    ],
    # ml image without extras: reranker checkpoint export.
    "ml": ["tests/ml/test_*.py"],
}

LANES = (*DEFAULT, *SPECIFIC)


def _is_glob(entry: str) -> bool:
    return any(char in entry for char in "*?[")


def _expand(entry: str, root: Path) -> list[str]:
    if not _is_glob(entry):
        return [entry]
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.glob(entry)
        if path.is_file() and not PRUNED_PARTS.intersection(path.parts)
    )


def _claimed(root: Path) -> set[str]:
    entries = [entry for lane in SPECIFIC.values() for entry in lane]
    entries += LIVE_ONLY + list(NOT_RUN)
    return {path for entry in entries for path in _expand(entry, root)}


def lane_paths(lane: str, root: Path = ROOT) -> list[str]:
    """Repository-relative pytest paths for one lane, in a stable order."""
    if lane in SPECIFIC:
        paths = [path for entry in SPECIFIC[lane] for path in _expand(entry, root)]
    elif lane in DEFAULT:
        claimed = _claimed(root)
        paths = [
            path
            for entry in DEFAULT[lane]
            for path in _expand(entry, root)
            if path not in claimed
        ]
    else:
        raise KeyError(f"Unknown test lane: {lane}")
    return list(dict.fromkeys(paths))


def discover(root: Path = ROOT) -> list[str]:
    """Every test_*.py file under the scanned directories."""
    found = []
    for directory in SCANNED:
        for path in (root / directory).rglob("test_*.py"):
            if not PRUNED_PARTS.intersection(path.relative_to(root).parts):
                found.append(path.relative_to(root).as_posix())
    return sorted(found)


def problems(root: Path = ROOT) -> list[str]:
    """Assignment errors: unassigned, doubly assigned or missing test files."""
    errors = []
    homes: dict[str, list[str]] = {}
    for lane in LANES:
        for path in lane_paths(lane, root):
            homes.setdefault(path, []).append(lane)
    for path in [entry for entry in LIVE_ONLY for entry in _expand(entry, root)]:
        homes.setdefault(path, []).append("LIVE_ONLY")
    for path in NOT_RUN:
        homes.setdefault(path, []).append("NOT_RUN")

    explicit = [entry for lane in (*SPECIFIC.values(), *DEFAULT.values()) for entry in lane]
    explicit += LIVE_ONLY + list(NOT_RUN)
    for entry in explicit:
        if _is_glob(entry) or (root / entry).exists():
            continue
        # Component images copy only their own sources, so an entry outside the
        # scanned directories is checked only where its parent directory exists.
        if entry.split("/", 1)[0] in SCANNED or (root / entry).parent.is_dir():
            errors.append(f"{entry}: listed in a lane but missing")
    for path, lanes in sorted(homes.items()):
        if len(lanes) > 1:
            errors.append(f"{path}: in more than one lane ({', '.join(lanes)})")
    for path in discover(root):
        # ere-pipeline passes a directory; files under it are covered by it.
        if path not in homes and not any(path.startswith(f"{home}/") for home in homes):
            errors.append(f"{path}: not in any lane, LIVE_ONLY or NOT_RUN")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="print a lane's pytest paths").add_argument("lane", choices=LANES)
    run = commands.add_parser("run", help="run a lane with pytest from the repository root")
    run.add_argument("lane", choices=LANES)
    run.add_argument("pytest_args", nargs=argparse.REMAINDER, help="extra pytest arguments after --")
    commands.add_parser("check", help="fail unless every test file has exactly one home")
    args = parser.parse_args(argv)

    if args.command == "list":
        print("\n".join(lane_paths(args.lane)))
        return 0
    if args.command == "check":
        errors = problems()
        for error in errors:
            print(error, file=sys.stderr)
        return 1 if errors else 0
    extra = [arg for arg in args.pytest_args if arg != "--"]
    command = [sys.executable, "-m", "pytest", "-q", *lane_paths(args.lane), *extra]
    return subprocess.call(command, cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
