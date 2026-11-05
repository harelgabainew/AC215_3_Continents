"""Opt-in real Jev/RAG/FRED argument check through the web proxy and ERE service.

No synthetic responses or expected historical values are substituted. The
compatible example must pass current factual verification before a diagnostic
can be attached. Run only with an enabled ERE service and valid backend keys.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from smoke_test import request


EXAMPLE = (
    "CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; "
    "therefore, UNRATE fell from May 2020 to June 2020."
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
    result = relation["ere_response"]["result"]
    assert result["predictor"] == {"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"}
    assert result["target"] == {"series_id": "UNRATE", "transform": "level"}
    assert result["context_only"] is True
    assert result["evaluation_mode"] == "in_sample"
    assert result["causal_status"] == "not_established"
    assert result["uncertainty_status"] == "not_evaluated"
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "scope": "Live Jev, RAG, FRED, deterministic verification and HTTP ERE report; no causal validation.",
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
