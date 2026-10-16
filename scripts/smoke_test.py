"""Verify live web -> API -> index -> FRED -> verifier. No keys on this client."""

import argparse
import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

EXAMPLE = "The U.S. unemployment rate increased from May 2024 to June 2024."


def request(base_url, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = Request(
        base_url.rstrip("/") + path,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=120) as response:
        return json.load(response)


def check_response(response, series_id, operator):
    assert response["execution_mode"] == "live" and response["snapshot_id"] is None
    result = response["claim_results"][0]
    assert result["grounding"]["implementation"] in ("rule_baseline", "trained_model")
    assert result["selected_series"]["series_id"] == series_id
    assert result["claim"]["operator"] == operator
    assert len(result["observations"]) == 2, (series_id, result["explanation"])
    a, b = result["observations"]
    for observation in (a, b):
        assert observation["source"] == "FRED series/observations API"
        assert observation["series_id"] == series_id
        assert (
            observation["realtime_start"]
            and observation["realtime_end"]
            and observation["acquired_at"]
        )
    first, second = Decimal(a["value"]), Decimal(b["value"])
    holds = {
        "higher": second > first,
        "lower": second < first,
        "unchanged": second == first,
    }[operator]
    assert result["verdict"] == ("SUPPORTED" if holds else "REFUTED")
    assert Decimal(result["calculation"]["result"]) == second - first
    assert result["calculation"]["evidence_ids"] == [
        a["observation_id"],
        b["observation_id"],
    ]
    return result


def run(base_url="http://127.0.0.1:5175"):
    assert request(base_url, "/api/v1/health")["status"] == "ok"
    ready = request(base_url, "/api/v1/ready")
    assert ready["ready"] and ready["mode"] == "live" and ready["series_count"] == 1000
    catalog = request(base_url, "/api/v1/examples")["series"]
    assert len(catalog) == 1000 and len({row["series_id"] for row in catalog}) == 1000
    responses = []
    for series_id, subject in [
        ("UNRATE", "The U.S. unemployment rate"),
        ("PAYEMS", "The U.S. total nonfarm payroll employment"),
        ("CPIAUCSL", "The U.S. consumer price index"),
    ]:
        for verb, operator in [
            ("increased", "higher"),
            ("decreased", "lower"),
            ("was unchanged", "unchanged"),
        ]:
            text = f"{subject} {verb} from May 2024 to June 2024."
            response = request(base_url, "/api/v1/analyze", {"text": text})
            check_response(response, series_id, operator)
            responses.append(response)
    # Representative daily/weekly/quarterly/annual exact-date examples, no full histories.
    for series_id, a, b in [
        ("DGS10", "2024-05-01", "2024-06-03"),
        ("ICSA", "2024-05-04", "2024-06-01"),
        ("GDPC1", "2024-01-01", "2024-04-01"),
        (
            "FYFSD",
            next(row["period_a"] for row in catalog if row["series_id"] == "FYFSD"),
            next(row["period_b"] for row in catalog if row["series_id"] == "FYFSD"),
        ),
    ]:
        response = request(
            base_url,
            "/api/v1/analyze",
            {"text": f"{series_id} increased from {a} to {b}."},
        )
        check_response(response, series_id, "higher")
        responses.append(response)
    # Derive two amount claims from this run's evidence; do not hard-code revised values.
    amounts = []
    for original in responses[:9:3]:
        result = original["claim_results"][0]
        delta = Decimal(result["calculation"]["result"])
        if delta == 0:
            continue
        verb = "increased" if delta > 0 else "decreased"
        series_id = result["claim"]["series_id"]
        unit = {
            "UNRATE": "percentage points",
            "PAYEMS": "thousand persons",
            "CPIAUCSL": "index points",
        }[series_id]
        for amount, verdict in [
            (abs(delta), "SUPPORTED"),
            (abs(delta) + Decimal("1"), "REFUTED"),
        ]:
            response = request(
                base_url,
                "/api/v1/analyze",
                {
                    "text": f"{series_id} {verb} by {amount} {unit} from May 2024 to June 2024."
                },
            )
            assert response["claim_results"][0]["verdict"] == verdict
            amounts.append(response)
    abstentions = []
    for text in [
        "Unemployment improved last year.",
        "The U.S. inflation rate increased from May 2024 to June 2024.",
        "PAYEMS increased by 2 percentage points from May 2024 to June 2024.",
    ]:
        response = request(base_url, "/api/v1/analyze", {"text": text})
        result = response["claim_results"][0]
        assert (
            result["verdict"] is None
            and result["reasons"]
            and result["calculation"] is None
        )
        assert result["observations"] == []
        abstentions.append(response)
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base_url,
        "readiness": ready,
        "comparisons": responses,
        "amount_claims": amounts,
        "abstentions": abstentions,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5175")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    evidence = run(args.base_url)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    for response in evidence["comparisons"]:
        result = response["claim_results"][0]
        print(
            result["claim"]["series_id"],
            result["claim"]["operator"],
            result["verdict"],
            result["calculation"]["result"],
            result["calculation"]["unit"],
        )
    print(
        f"PASS: {len(evidence['comparisons'])} comparisons, {len(evidence['amount_claims'])} amount claims, 3 abstentions."
    )
