"""Explicit HTTP smoke for the frozen ERE report service, without FRED or Jev."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen

from antagonist_contracts import ERERequest, EREResponse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8003")
    parser.add_argument("--output")
    args = parser.parse_args()
    base = args.url.rstrip("/")

    def call(path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        request = Request(base + path, data=body, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=10) as response:
            return json.load(response)

    ready = call("/api/v1/ready")
    capabilities = call("/api/v1/capabilities")
    assert ready["ready"] and len(capabilities["profiles"]) == 1
    assert not capabilities["forecast_available"] and not capabilities["causal_identification_available"]
    request = ERERequest(
        analysis_id="ere-service-smoke", link_id="L1", premise_statement_id="C1",
        conclusion_statement_id="C2", profile_id=ready["profile_id"],
        target={"series_id": "UNRATE", "transform": "level"},
        predictor={"series_id": "CPIAUCSL", "transform": "monthly_percentage_change"},
        claim_window={"start": "2020-01-01", "end": "2021-01-01"},
    )
    payload = request.model_dump(mode="json")
    completed = EREResponse.model_validate(call("/api/v1/relationships/analyze", payload))
    assert completed.status == "completed" and completed.result.run_id == ready["run_id"]
    assert completed.result.context_only and completed.result.causal_status == "not_established"
    payload["predictor"]["transform"] = "yoy"
    refused = EREResponse.model_validate(call("/api/v1/relationships/analyze", payload))
    assert refused.status == "unsupported" and refused.code == "metric_mismatch" and refused.result is None
    receipt = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "scope": "real HTTP to frozen report service; supplied metric request, not application factual gating",
        "ready": ready, "capabilities": capabilities,
        "request": request.model_dump(mode="json"),
        "completed": completed.model_dump(mode="json"),
        "yoy_refusal": refused.model_dump(mode="json"),
    }
    if args.output:
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as output:
            output.write(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"status": "passed", "run_id": ready["run_id"], "selected_lags": completed.result.selected_lags,
                      "predictor_retained": completed.result.predictor_retained, "yoy": refused.code}))


if __name__ == "__main__":
    main()
