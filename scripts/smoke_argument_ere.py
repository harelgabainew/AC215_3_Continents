"""Opt-in real Jev/RAG/FRED argument check through the web proxy and ERE service.

No synthetic responses or expected historical values are substituted. The
compatible example must pass current factual verification before a diagnostic
can be attached. Run only with an enabled ERE service and valid backend keys.
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from smoke_test import request

# The web app's default argument; the CPI/UNRATE example currently hits a FRED gap.
EXAMPLE = (
    "Personal consumption expenditures fell by more than 10 percent from March 2020 "
    "to April 2020; therefore, industrial production fell from March 2020 to April 2020."
)


def run(base_url):
    assert request(base_url, "/api/v1/health")["status"] == "ok"
    body = request(base_url, "/api/v1/analyze", {
        "text": EXAMPLE, "input_type": "single_claim", "time_zone": "UTC",
    })
    assert body["schema_version"] == "0.10.0"
    assert body["submitted_text"] == EXAMPLE
    assert len(body["claim_results"]) == 2
    assert all(row["verdict"] == "SUPPORTED" for row in body["claim_results"]), body["executions"]
    assert len(body["relationships"]) == 1
    relation = body["relationships"][0]
    assert relation["gate"] == "passed", relation
    assert relation["assessment_status"] == "not_assessed", relation
    assert relation["ere_status"] == "completed", relation
    live = relation["ere_live"]
    assert (live["request"]["predictors"], live["request"]["target"]) == (["PCE"], "INDPRO")
    result = live["response"]["result"]
    assert result["equation"]["target"]["series_id"] == "INDPRO"
    assert [item["series_id"] for item in result["explanatory"]] == ["PCE"]
    return {
        "checked_at": datetime.now(UTC).isoformat(),
        "base_url": base_url,
        "scope": "Live Jev, RAG, FRED, deterministic verification and on-demand HTTP ERE fit; no causal validation.",
        "response": body,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5175")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.base_url)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2)
            stream.write("\n")
    print("Live argument -> factual gates -> ERE diagnostic smoke passed.")


if __name__ == "__main__":
    main()
