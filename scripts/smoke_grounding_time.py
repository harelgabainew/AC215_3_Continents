"""Opt-in real retrieval/FRED checks. No fixtures or cached numerical fallback.

Use --in-process to validate new backend code before updating the running app.
Otherwise test the supplied HTTP endpoint, including the production web proxy.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
import httpx

CASES = [
    (
        "The 30-year Treasury yield was lower on October 19, 2023 than on October 19, 2022.",
        None,
        ("2022-10-19", "2023-10-19"),
    ),
    (
        "DGS30 rose from 18 Oct. 2023 to today.",
        "2023-10-19",
        ("2023-10-18", "2023-10-19"),
    ),
    (
        "DGS30 is lower today than yesterday.",
        "2023-10-19",
        ("2023-10-18", "2023-10-19"),
    ),
    (
        "The U.S. unemployment rate went up from May 2024 to last month.",
        "2024-07-15",
        ("2024-05-01", "2024-06-01"),
    ),
    (
        "UNRATE annual average rose from 2023 to last year.",
        "2025-02-01",
        ("2023-01-01", "2024-01-01"),
    ),
    ("UNRATE is higher today than last month.", None, None),
    ("DGS30 rose last week.", None, None),
    ("DGS30 went up over the last seven days.", None, None),
    ("DGS30 rose from 2023-10-13 to 2023-10-14.", None, ("2023-10-13", "2023-10-14")),
]


def check(body, periods):
    assert body["schema_version"] == "0.6.0" and body["time_context"]
    result = body["claim_results"][0]
    claim, observations = result["claim"], result["observations"]
    if periods is None:
        assert (
            result["verdict"] is None and not observations and claim["temporal_issue"]
        )
        return
    assert (claim["period_a"], claim["period_b"]) == periods
    if periods[1] == "2023-10-14":  # Saturday: never substitute Friday's yield.
        assert result["verdict"] == "INSUFFICIENT_EVIDENCE"
        assert not any(o["date"] not in periods for o in observations)
        return
    assert result["calculation"] and all(o["value"] is not None for o in observations)
    annual = claim["aggregation"].startswith("Calendar-year")
    groups = (
        [[o for o in observations if o["date"][:4] == p[:4]] for p in periods]
        if annual
        else [[next(o for o in observations if o["date"] == p)] for p in periods]
    )
    assert all(len(group) == (12 if annual else 1) for group in groups)
    a, b = [sum(Fraction(o["value"]) for o in group) / len(group) for group in groups]
    holds = {"higher": b > a, "lower": b < a, "unchanged": a == b}[claim["operator"]]
    assert result["verdict"] == ("SUPPORTED" if holds else "REFUTED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:5175")
    parser.add_argument("--in-process", action="store_true")
    parser.add_argument(
        "--output", type=Path, default=Path("artifacts/grounding-time/live.json")
    )
    args = parser.parse_args()
    if args.in_process:
        sys.path.insert(
            0, str(Path(__file__).resolve().parents[1] / "services/api/src")
        )
        # Process-local isolation: do not modify the deployed service or model artifacts.
        os.environ.pop("GROUNDING_MODEL_PATH", None)
        os.environ.pop("VERDICT_MODEL_PATH", None)
        os.environ["RAG_API_URL"] = "http://127.0.0.1:8001"
        from fastapi.testclient import TestClient
        from antagonist_api.main import create_app

        client = TestClient(create_app())
    else:
        client = httpx.Client(base_url=args.api_url, timeout=180)
    results = []
    with client:
        for text, reference, periods in CASES:
            request = {"text": text, "time_zone": "Asia/Jerusalem"}
            if reference:
                request["reference_date"] = reference
            response = client.post("/api/v1/analyze", json=request)
            if response.status_code != 200:
                raise RuntimeError(
                    f"Analysis failed: HTTP {response.status_code}: {response.text}"
                )
            body = response.json()
            check(body, periods)
            results.append({"request": request, "response": body})
            print(
                f"PASS {body['claim_results'][0]['verdict'] or 'NEEDS_CLARIFICATION'}: {text}",
                flush=True,
            )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "checked_at": datetime.now(timezone.utc).isoformat(),
                "sources": "Live metadata retrieval and FRED; reference_date anchors wording, not data vintage",
                "checks": results,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"{len(results)} real-data checks passed; report: {args.output}")


if __name__ == "__main__":
    main()
