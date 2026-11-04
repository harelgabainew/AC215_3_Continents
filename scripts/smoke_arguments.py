"""Opt-in live Jev/RAG/FRED smoke; never runs in default CI or reads golden labels.

uv run --env-file .env --project services/api --locked python scripts/smoke_arguments.py --output <new-directory>
Requires a running RAG service and backend JEV_API_KEY/FRED_API_KEY.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from time import monotonic

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services/api/src"))
from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline

CASES = [
    ("single", "UNRATE increased from May 2024 to June 2024.", 1),
    (
        "linked",
        "Inflation rose from January 2020 to January 2021; therefore, unemployment rose from March 2020 to March 2021.",
        2,
    ),
    (
        "three",
        "UNRATE rose from May 2024 to June 2024. PAYEMS rose from May 2024 to June 2024. CPIAUCSL rose from May 2024 to June 2024.",
        3,
    ),
    (
        "amount",
        "UNRATE increased by 0.2 percentage points from May 2024 to June 2024.",
        1,
    ),
    ("annual", "UNRATE annual average increased from 2022 to 2023.", 1),
    ("cross", "UNRATE was below FEDFUNDS in June 2018.", 1),
]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    report = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "Live production argument integration smoke; selected examples, not an accuracy benchmark.",
        "cases": [],
    }
    for name, text, count in CASES:
        start = monotonic()
        try:
            response = ArgumentPipeline().analyze(text)
            result = response.model_dump(mode="json")
            (args.output / (name + ".json")).write_text(
                json.dumps(result, indent=2) + "\n", encoding="utf-8"
            )
            item = {
                "name": name,
                "expected_statement_count": count,
                "statement_count": len(response.argument.statements),
                "executions": [e.status for e in response.executions],
                "verdicts": [r.verdict for r in response.claim_results],
                "gates": [a.gate for a in response.relationships],
                "duration_seconds": round(monotonic() - start, 2),
            }
        except Exception as error:
            item = {
                "name": name,
                "error_type": type(error).__name__,
                "duration_seconds": round(monotonic() - start, 2),
            }
        report["cases"].append(item)
        (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(item), flush=True)
    return (
        1
        if any(
            "error_type" in c
            or c["statement_count"] != c["expected_statement_count"]
            or any(status != "verified" for status in c["executions"])
            for c in report["cases"]
        )
        else 0
    )


if __name__ == "__main__":
    raise SystemExit(main())
