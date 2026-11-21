"""Run one locked backend test lane and retain coverage even when tests fail.

Run from the repository root, normally inside the component's test image.
No provider credentials or live requests are needed by these selected tests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "api": ["services/api/src/antagonist_api", "packages/contracts/src/antagonist_contracts", "ml/src/antagonist_ml"],
    "rag": ["services/rag_api"],
    "ere": ["services/ere/src/antagonist_ere", "packages/contracts/src/antagonist_contracts", "ml/src/antagonist_ml"],
}
# Only offline training/research and infrastructure are omitted. All executable
# API/RAG/ERE serving files, including unimported Discussion modules, count.
OMIT = ["*/pulumi/*", "*/.venv/*", "*/ml/src/antagonist_ml/training/*",
        "*/ml/src/antagonist_ml/ere/selection.py", "*/ml/src/antagonist_ml/ere/runner.py",
        "*/ml/src/antagonist_ml/ere/history.py", "*/ml/src/antagonist_ml/ere/features.py"]
TESTS = {
    "api": ["tests/unit", "--ignore=tests/unit/test_chroma_store.py", "--ignore=tests/unit/test_rag_api.py",
            "--ignore=tests/unit/test_reranker.py", "--ignore=tests/unit/test_ingest.py", "--ignore=tests/unit/test_rag_logging.py",
            "tests/contracts", "tests/integration/test_analysis_pipeline.py", "tests/integration/test_argument_pipeline.py",
            "tests/integration/test_argument_ere.py", "golden_dataset/test_application.py"],
    "rag": ["tests/unit/test_fred.py", "tests/unit/test_cleaning.py", "tests/unit/test_chroma_store.py",
            "tests/unit/test_rag_api.py", "tests/unit/test_reranker.py", "tests/unit/test_ingest.py",
            "tests/unit/test_rag_logging.py", "tests/integration/test_chunked_store.py", "tests/integration/test_reranker_runtime.py"],
    "ere": ["tests/ere", "tests/ml/test_ere_artifacts.py", "tests/contracts/test_ere_contracts.py", "tests/unit/test_ere_client.py"],
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("component", choices=SOURCES)
    parser.add_argument("--output", type=Path, default=Path("artifacts/backend-coverage"))
    args = parser.parse_args()
    os.chdir(ROOT)
    import coverage
    import pytest

    output = args.output / args.component
    output.mkdir(parents=True, exist_ok=True)
    cov = coverage.Coverage(source=SOURCES[args.component], omit=OMIT, branch=True, data_file=str(output / ".coverage"), config_file=False)
    cov.set_option("run:relative_files", True)
    tests = list(TESTS[args.component])
    if args.component == "api":
        tests.extend(path.relative_to(ROOT).as_posix()
                     for path in sorted((ROOT / "tests/integration").glob("test_discussion_*.py")))
        if (ROOT / "tests/discussion").is_dir():
            tests.append("tests/discussion")
    cov.start()
    result = 1
    try:
        result = int(pytest.main(["-q", *tests]))
    finally:
        cov.stop()
        cov.save()
        cov.json_report(outfile=str(output / "coverage.json"))
        cov.xml_report(outfile=str(output / "coverage.xml"))
        with (output / "coverage.txt").open("w", encoding="utf-8") as stream:
            cov.report(file=stream, show_missing=True)
        measured = json.loads((output / "coverage.json").read_text(encoding="utf-8"))
        manifest = {
            "component": args.component, "test_exit_code": result,
            "candidate_revision": os.environ.get("SOURCE_REVISION", "unrecorded"),
            "coverage_version": coverage.__version__, "sources": SOURCES[args.component], "omit": OMIT,
            "source_sha256": {name.replace("\\", "/"): hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in measured["files"]},
        }
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    sys.exit(main())
