"""Live new-calculation checks against an independent rational reference."""

import argparse
import json
from pathlib import Path
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_UP, localcontext
import httpx

CLAIMS = [
    "UNRATE increased by 5.13% from May 2024 to June 2024.",
    "UNRATE increased by 0.2 percent from May 2024 to June 2024.",
    "CPIAUCSL increased year over year in June 2024.",
    "CPIAUCSL decreased year over year in June 2024.",
    "UNRATE annual average increased from 2023 to 2024.",
    "UNRATE annual average decreased from 2023 to 2024.",
    "PAYEMS annual average increased by 2% from 2023 to 2024.",
    "The U.S. headline unemployment rate increased from May 2024 to June 2024.",
    "The U.S. all-items consumer price index decreased from May 2024 to June 2024.",
]
ABSTENTIONS = [
    "U.S. youth unemployment rate increased from May 2024 to June 2024.",
    "UNRATE annual average increased from 2025 to 2026.",
    "GDP annual average increased from 2023 to 2024.",
]


def reference(result):
    claim = result["claim"]
    obs = result["observations"]
    if claim["aggregation"].startswith("Calendar-year"):
        groups = [
            [Fraction(o["value"]) for o in obs if o["date"].startswith(claim[key][:4])]
            for key in ("period_a", "period_b")
        ]
        assert [len(g) for g in groups] == [12, 12]
        a, b = [sum(g) / 12 for g in groups]
    else:
        by_date = {o["date"]: Fraction(o["value"]) for o in obs}
        a, b = by_date[claim["period_a"]], by_date[claim["period_b"]]
    holds = {"higher": b > a, "lower": b < a, "unchanged": b == a}[claim["operator"]]
    value = b - a
    if claim["transformation"] == "relative_percent_change":
        assert a > 0
        value = value / a * 100
    if claim["claimed_quantity"] is not None:
        assert (
            claim["claimed_quantity_unit"] == "percent"
        )  # This script's amount cases.
        expected = Decimal(claim["claimed_quantity"])
        with localcontext() as context:
            context.prec = 50
            actual = (
                Decimal(abs(value).numerator) / Decimal(abs(value).denominator)
            ).quantize(
                Decimal(1).scaleb(expected.as_tuple().exponent), rounding=ROUND_HALF_UP
            )
        holds = holds and actual == expected
    return "SUPPORTED" if holds else "REFUTED"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:5175")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/milestones/ms2/evidence/calculations-model-live.json"),
    )
    args = parser.parse_args()
    responses = []
    for text in CLAIMS + ABSTENTIONS:
        response = httpx.post(
            f"{args.url}/api/v1/analyze", json={"text": text}, timeout=180
        )
        response.raise_for_status()
        body = response.json()
        result = body["claim_results"][0]
        if text in CLAIMS:
            assert result["verdict"] == reference(result), text
            assert len(result["calculation"]["evidence_ids"]) == len(
                result["observations"]
            )
        else:
            assert result["verdict"] not in ("SUPPORTED", "REFUTED"), text
            assert result["calculation"] is None
        if text.startswith("The U.S."):
            assert result["grounding"]["implementation"] == "trained_model"
        responses.append(body)
        print(f"{result['verdict'] or 'ABSTAIN'}: {text}", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps({"responses": responses}, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
