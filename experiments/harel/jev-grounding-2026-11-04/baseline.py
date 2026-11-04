"""Read-only adapter for the production grounder in the fixed three-series task.

The six-slot target is deliberately narrower than ClaimSpec/VerificationCheck.
It cannot express a threshold comparator, alternative readings, annual means,
year-over-year transforms, signed magnitude views or cross-series relations.
Those outputs remain visible in raw_claim but are not guessed into six slots.

Level comparisons map directly; reversed temporal operands are reordered with
their operator reversed. A compositional ``about`` relative-percent change maps
to the legacy rounded-percent amount policy, retaining the exact quantity text.
An ``about`` absolute/percentage-point change does NOT map to the legacy exact
absolute-amount policy. Likewise, ``more`` and ``less`` cannot become equality.
No observed values or gold labels are loaded here and no network is used.
"""

import argparse
from datetime import date
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[3]
for source in (ROOT / "ml/src", ROOT / "packages/contracts/src"):
    if str(source) not in sys.path:
        sys.path.insert(0, str(source))

from antagonist_contracts import SeriesCandidate
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.check_periods import observation_day, required_observations
from antagonist_ml.inference.grounding import ClaimGrounder
from antagonist_ml.inference.grounding import PARSER_VERSION


SERIES_IDS = ("UNRATE", "PAYEMS", "CPIAUCSL")
SLOT_NAMES = (
    "series_id", "period_a", "period_b", "operator",
    "claimed_quantity", "claimed_quantity_unit",
)
_GROUNDER = ClaimGrounder()


def fixed_candidates() -> list[SeriesCandidate]:
    """Identical candidate pool for every case, independent of text and labels."""
    return [
        SeriesCandidate(
            series_id=sid,
            chunk_id=sid,
            score=0,
            score_type="fixed metadata context (not retrieval)",
            embedding_revision=CATALOG["embedding_revision"],
            **{field: CATALOG["series"][sid][field] for field in (
                "title", "units", "frequency", "seasonal_adjustment", "provider",
            )},
        )
        for sid in SERIES_IDS
    ]


def _represent(claim):
    """Return equivalent six slots or an explicit representation limitation.

This is an adapter, not a second text parser. It never reparses the sentence to
repair the baseline, infer a missing quantity, or select a favorable reading.
The caller handles unresolved_fields before entering this function.
"""
    if claim.series_id not in SERIES_IDS:
        return None, "The selected series is outside the fixed candidate pool."
    check = claim.verification_check
    if check is None:
        meta = CATALOG["series"][claim.series_id]
        if claim.aggregation != meta["aggregation"] or claim.comparison_basis != "point":
            return None, "The six-slot target does not encode aggregation or a year-over-year basis."
        if claim.operator not in {"higher", "lower", "unchanged"}:
            return None, "The legacy operator is not representable."
        if not claim.period_a or not claim.period_b or date.fromisoformat(claim.period_a) >= date.fromisoformat(claim.period_b):
            return None, "Legacy slots require chronological, different observations."
        if claim.claimed_quantity is not None:
            quantity = Decimal(claim.claimed_quantity)
            if not quantity.is_finite() or quantity <= 0 or claim.operator == "unchanged":
                return None, "The amount is invalid under the legacy quantity policy."
            if claim.transformation == "relative_percent_change":
                if claim.claimed_quantity_unit != "percent":
                    return None, "Relative-percent quantities require percent units."
            elif claim.claimed_quantity_unit not in meta.get("quantity_units", {}):
                return None, "The amount unit is not reviewed for this series."
        return {key: getattr(claim, key) for key in SLOT_NAMES}, None

    required_observations(check, CATALOG["series"])
    if (
        check.kind not in {"compare", "change"}
        or check.right is not None
        or check.left.series != [claim.series_id]
        or check.left.transform != "level"
        or check.left.magnitude
        or len(check.periods) != 2
    ):
        return None, "This interpretation needs richer fields or multiple readings."
    a, b = [observation_day(claim.series_id, p, CATALOG["series"]) for p in check.periods]
    slots = {
        "series_id": claim.series_id,
        "period_a": a,
        "period_b": b,
        "operator": None,
        "claimed_quantity": None,
        "claimed_quantity_unit": None,
    }
    if check.kind == "compare":
        if check.quantity is not None:
            return None, "A direction-only comparison cannot discard a quantity."
        operator = {"higher": "higher", "lower": "lower", "same": "unchanged"}[check.operator]
        if a > b:
            slots["period_a"], slots["period_b"] = b, a
            operator = {"higher": "lower", "lower": "higher", "unchanged": "unchanged"}[operator]
        slots["operator"] = operator
        return slots, None

    if check.operator != "about" or check.measure != "percent":
        return None, "Six legacy slots cannot preserve this amount comparator or rounding policy."
    quantity = Decimal(check.quantity)
    if not quantity.is_finite() or quantity <= 0 or quantity.as_tuple().exponent < -6:
        return None, "The amount is invalid under the legacy rounded-percent policy."
    slots.update(
        operator="higher" if check.direction == 1 else "lower",
        claimed_quantity=check.quantity,
        claimed_quantity_unit="percent",
    )
    return slots, None


def evaluate_baseline(text: str) -> dict:
    """Run the existing grounder and expose its output without silent repairs.

status is grounded, abstained, unrepresentable or error. Only an explicit
grounder abstention is an abstention; adapter limitations and exceptions remain
separate outcomes. latency_ms includes candidate creation, grounding and mapping,
but excludes module import/cold startup. raw_claim retains verification_check.
"""
    started = perf_counter()
    raw_claim = None
    try:
        claim = _GROUNDER.ground(text, fixed_candidates())
        raw_claim = claim.model_dump(mode="json")
        if claim.unresolved_fields:
            prediction = None
            status = "abstained"
            reason = claim.temporal_issue or "Unresolved fields: " + ", ".join(claim.unresolved_fields)
        else:
            prediction, reason = _represent(claim)
            status = "grounded" if prediction is not None else "unrepresentable"
    except Exception as error:
        prediction, status, reason = None, "error", type(error).__name__
    return {
        "status": status,
        "prediction": prediction,
        "raw_claim": raw_claim,
        "latency_ms": (perf_counter() - started) * 1000,
        "reason": reason,
    }


def main(argv=None) -> int:
    """Export baseline results in the existing locked ML environment, without SDK.

Example from the repository root::

    uv run --project ml --locked python experiments/harel/jev-grounding-2026-11-04/baseline.py --input ml/data/evaluation/grounding_development.json --output artifacts/jev-baseline-original.json

The input may contain scoring references, but only its text enters the grounder.
Outputs never overwrite an existing run. The provider runner must not include
these baseline results in its prompts; only candidate_context and input text are
shared inference context.
"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if args.output.exists():
        parser.error("Refusing to overwrite an existing baseline output.")
    source = args.input.read_bytes()
    cases = json.loads(source)
    if not isinstance(cases, list) or not cases:
        parser.error("Input must be a nonempty JSON list of cases.")
    if any(
        not isinstance(case, dict)
        or not isinstance(case.get("id"), str)
        or not case["id"]
        or not isinstance(case.get("text"), str)
        or not case["text"].strip()
        for case in cases
    ):
        parser.error("Every case needs a nonempty string id and text.")
    if len({case["id"] for case in cases}) != len(cases):
        parser.error("Case IDs must be unique.")
    report = {
        "parser_version": PARSER_VERSION,
        "input_sha256": hashlib.sha256(source).hexdigest(),
        "adapter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "candidate_context": [candidate.model_dump(mode="json") for candidate in fixed_candidates()],
        "results": [
            {"id": case["id"], "text": case["text"], **evaluate_baseline(case["text"])}
            for case in cases
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(report, output, ensure_ascii=False, indent=2)
        output.write("\n")
    statuses = {status: sum(row["status"] == status for row in report["results"])
                for status in ("grounded", "abstained", "unrepresentable", "error")}
    print(json.dumps({"cases": len(cases), "statuses": statuses, "output": str(args.output)}))
    return 1 if statuses["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
