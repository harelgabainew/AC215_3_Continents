"""Inspect first-party runtime image files for accidental evaluation payloads.

Run as a read-only mounted script inside a runtime image with --network none.
Installed third-party dependency trees are outside this first-party audit.
No provider, application or cloud request is made and file contents are not read.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

FORBIDDEN_PARTS = {"tests", "test", "fixtures", "experiments", "golden_dataset", "evaluation", "node_modules", "pulumi"}


def audit(root):
    root = Path(root)
    violations, files = [], []
    for directory, children, names in os.walk(root):
        # Dependencies may contain their own tests; this checks repository data.
        children[:] = sorted(name for name in children if name not in {".venv", "__pycache__"})
        for filename in sorted(names):
            path = Path(directory) / filename
            relative = path.relative_to(root)
            name = relative.as_posix()
            files.append(name)
            if (FORBIDDEN_PARTS.intersection(relative.parts) or name.startswith("ml/data/")
                    or path.name.startswith("test_") or path.suffix == ".ipynb"
                    or path.name == ".env" or path.name.startswith(".env.")
                    or path.name in {"application_default_credentials.json", "google-adc.json"}):
                violations.append(name)
    return {"scope": "first-party application files; third-party .venv excluded",
            "file_count": len(files), "violations": violations, "passed": not violations}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("/app"))
    parser.add_argument("--component", required=True, choices=["api", "rag", "ere", "ml"])
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print("Runtime artifact audit failed: application root is missing.", file=sys.stderr)
        return 2
    result = audit(args.root)
    result["component"] = args.component
    # Empty or wrong images must not receive a meaningful 'clean image' receipt.
    expected = {"api": "services/api/src/antagonist_api/main.py", "rag": "services/rag_api/api.py",
                "ere": "services/ere/src/antagonist_ere/main.py", "ml": "ml/src/antagonist_ml/__init__.py"}
    result["expected_entrypoint_present"] = (args.root / expected[args.component]).is_file()
    result["passed"] = result["passed"] and result["expected_entrypoint_present"]
    print(json.dumps(result, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
