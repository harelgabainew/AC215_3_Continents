"""Opt-in live checks for the four-class shadow verdict model."""

import argparse
import json
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

import httpx


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:5175/api/v1")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    cases = [
        ("UNRATE increased from May 2024 to June 2024.", None),
        ("UNRATE decreased from May 2024 to June 2024.", None),
        ("UNRATE increased from May 2098 to June 2098.", "NO_CONCLUSION"),
        ("Unemployment increased recently.", "NO_CONCLUSION"),
        ("Policy caused unemployment to rise.", "OUT_OF_SCOPE"),
        ("GDP annual average increased from 2023 to 2024.", "OUT_OF_SCOPE"),
    ]
    responses, labels = [], set()
    for text, expected in cases:
        response = httpx.post(
            f"{args.base_url}/analyze", json={"text": text}, timeout=90
        )
        response.raise_for_status()
        body = response.json()
        result = body["claim_results"][0]
        prediction = result["verdict_model"]
        assert prediction["mode"] == "shadow"
        if expected is None:
            values = {o["date"]: Fraction(o["value"]) for o in result["observations"]}
            claim = result["claim"]
            a, b = values[claim["period_a"]], values[claim["period_b"]]
            holds = b > a if claim["operator"] == "higher" else b < a
            expected = "SUPPORTED" if holds else "REFUTED"
            assert result["verdict"] == expected and result["calculation"] is not None
        else:
            assert result["verdict"] not in ("SUPPORTED", "REFUTED")
        assert prediction["verdict"] == expected, (text, prediction, expected)
        labels.add(prediction["verdict"])
        responses.append(body)
        print(f"{expected}: {text}")
    assert labels == {"SUPPORTED", "REFUTED", "NO_CONCLUSION", "OUT_OF_SCOPE"}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(
                {
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    "responses": responses,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
