"""Reproducible four-label pilot from recorded FRED pairs and marked mutations.

Each source pair and all of its counterfactuals stay in the original date-family
split. Reference labels are assigned here, never copied from the live verifier.
"""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict
from antagonist_contracts import ClaimSpec, Observation
from antagonist_ml.catalog import CATALOG, ROOT
from antagonist_ml.data.dataset import read_dataset
from antagonist_ml.verdict import LABELS

DATASET_VERSION = "verdict-pilot-v1"
DEFAULT_SOURCE = ROOT / "ml/data/training/series_selector_v1.jsonl"
DEFAULT_DATASET = ROOT / "ml/data/training/verdict_v1.jsonl"


class VerdictExample(BaseModel):
    model_config = ConfigDict(extra="forbid")
    example_id: str
    family_id: str
    split: Literal["train", "validation", "test"]
    origin: Literal["synthetic"] = "synthetic"
    evidence_origin: Literal["recorded_fred", "modified_recorded", "synthetic"]
    source_pair: str
    scenario: str
    claim: ClaimSpec
    observations: list[Observation]
    label: Literal["SUPPORTED", "REFUTED", "NO_CONCLUSION", "OUT_OF_SCOPE"]
    generator_version: str = DATASET_VERSION


def generate(source=DEFAULT_SOURCE):
    rows, seen = [], set()
    for base in read_dataset(source):
        if base.expected_claim is None:
            continue
        claim = base.expected_claim
        pair = f"{claim.series_id}:{claim.period_a}:{claim.period_b}"
        if pair in seen:
            continue
        seen.add(pair)
        evidence = base.observations
        meta = CATALOG["series"][claim.series_id]
        values = {o.date: Fraction(o.value) for o in evidence}
        a, b = values[claim.period_a], values[claim.period_b]

        def add(scenario, spec, observations, label, evidence_origin="recorded_fred"):
            rows.append(
                VerdictExample(
                    example_id=f"{pair}:{scenario}",
                    family_id=base.family_id,
                    split=base.split,
                    source_pair=pair,
                    scenario=scenario,
                    claim=spec,
                    observations=observations,
                    label=label,
                    evidence_origin=evidence_origin,
                )
            )

        def direction_cases(prefix, points, origin):
            amounts = {o.date: Fraction(o.value) for o in points}
            left, right = amounts[claim.period_a], amounts[claim.period_b]
            for operator, verb, holds in (
                ("higher", "increased", right > left),
                ("lower", "decreased", right < left),
                ("unchanged", "was unchanged", right == left),
            ):
                text = (
                    f"{base.subject} {verb} from {claim.period_a} to {claim.period_b}."
                )
                spec = claim.model_copy(
                    update={"claim_text": text, "operator": operator}
                )
                add(
                    f"{prefix}-{operator}",
                    spec,
                    points,
                    "SUPPORTED" if holds else "REFUTED",
                    origin,
                )

        direction_cases("recorded", evidence, "recorded_fred")
        # Include all directions, equality and tiny changes in every split without
        # representing invented observations as FRED measurements.
        for suffix, end in (
            ("rise", "4.2"),
            ("fall", "3.8"),
            ("equal", "4"),
            ("tiny", "4.000000001"),
        ):
            points = [
                o.model_copy(
                    update={
                        "value": "4" if o.date == claim.period_a else end,
                        "source": "Synthetic verdict-training evidence",
                        "provider": "Synthetic",
                        "source_url": None,
                        "observation_id": f"synthetic:{pair}:{suffix}:{o.date}",
                    }
                )
                for o in evidence
            ]
            direction_cases(suffix, points, "synthetic")

        if b != a:
            operator, verb = (
                ("higher", "increased") if b > a else ("lower", "decreased")
            )
            unit = next(
                unit
                for unit, factor in meta["quantity_units"].items()
                if Fraction(factor) == 1
            )
            with localcontext() as context:
                context.prec = 60
                absolute = Decimal(abs(b - a).numerator) / Decimal(
                    abs(b - a).denominator
                )
                start = Decimal(a.numerator) / Decimal(a.denominator)
                percent = (absolute / start * 100).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
            for kind, amount, quantity_unit in (
                ("absolute", absolute, unit),
                ("percent", percent, "percent"),
            ):
                if amount <= 0:
                    continue
                for name, quantity, label in (
                    ("correct", amount, "SUPPORTED"),
                    ("overstated", amount + 1, "REFUTED"),
                    ("understated", amount / 10, "REFUTED"),
                ):
                    spec = claim.model_copy(
                        update={
                            "claim_text": f"{base.subject} {verb} by {quantity:f} {quantity_unit} from {claim.period_a} to {claim.period_b}.",
                            "operator": operator,
                            "claimed_quantity": f"{quantity:f}",
                            "claimed_quantity_unit": quantity_unit,
                            "transformation": "relative_percent_change"
                            if kind == "percent"
                            else "absolute_change",
                        }
                    )
                    add(f"amount-{kind}-{name}", spec, evidence, label)

        for scenario, points in (
            ("missing-all", []),
            ("missing-one", evidence[:1]),
            (
                "missing-value",
                [evidence[0], evidence[1].model_copy(update={"value": None})],
            ),
            (
                "wrong-units",
                [
                    o.model_copy(update={"units": "Incompatible units"})
                    for o in evidence
                ],
            ),
            (
                "wrong-vintage",
                [
                    evidence[0],
                    evidence[1].model_copy(update={"realtime_start": "1900-01-01"}),
                ],
            ),
        ):
            add(scenario, claim, points, "NO_CONCLUSION", "modified_recorded")
        unresolved = claim.model_copy(
            update={
                "claim_text": f"{base.subject} increased recently in {claim.period_b[:4]}.",
                "period_a": None,
                "period_b": None,
                "unresolved_fields": ["period_a", "period_b"],
            }
        )
        add("ambiguous-period", unresolved, [], "NO_CONCLUSION", "modified_recorded")
        # Do not equate all unknown subjects with being outside the project's scope.
        unknown = ClaimSpec(
            claim_text=f"An unspecified economic series increased in {claim.period_b[:4]}.",
            parser_version="synthetic-reference-v1",
            unresolved_fields=["series_id"],
        )
        add("ambiguous-series", unknown, [], "NO_CONCLUSION", "synthetic")
        for scenario, text in (
            (
                "causal",
                f"Policy caused {base.subject} to increase in {claim.period_b[:4]}.",
            ),
            ("forecast", f"{base.subject} will increase after {claim.period_b}."),
        ):
            spec = ClaimSpec(
                claim_text=text,
                parser_version="synthetic-reference-v1",
                unresolved_fields=["interpretation"],
            )
            add(scenario, spec, [], "OUT_OF_SCOPE", "synthetic")
        for scenario, changes in (
            (
                "unsupported-operator",
                {
                    "operator": "correlation",
                    "claim_text": f"{base.subject} correlated with prices in {claim.period_b[:4]}.",
                },
            ),
            (
                "unsupported-aggregation",
                {
                    "aggregation": "Annual median",
                    "claim_text": f"{base.subject} annual median increased from {claim.period_a[:4]} to {claim.period_b[:4]}.",
                },
            ),
            (
                "unsupported-unit",
                {
                    "claimed_quantity": "1",
                    "claimed_quantity_unit": "bananas",
                    "claim_text": f"{base.subject} increased by 1 bananas from {claim.period_a} to {claim.period_b}.",
                },
            ),
            (
                "outside-catalog",
                {
                    "series_id": "NOT_A_FRED_SERIES",
                    "claim_text": f"NOT_A_FRED_SERIES increased from {claim.period_a} to {claim.period_b}.",
                },
            ),
        ):
            add(
                scenario,
                claim.model_copy(update=changes),
                [],
                "OUT_OF_SCOPE",
                "synthetic",
            )
    audit(rows)
    return rows


def audit(rows):
    ids, families, pairs, texts, observations = set(), {}, {}, {}, {}
    for row in rows:
        if row.example_id in ids:
            raise ValueError("Duplicate verdict example ID")
        ids.add(row.example_id)
        keys = [
            (families, row.family_id),
            (pairs, row.source_pair),
            (texts, " ".join(row.claim.claim_text.lower().split())),
        ]
        keys.extend((observations, (o.series_id, o.date)) for o in row.observations)
        for mapping, key in keys:
            if mapping.setdefault(key, row.split) != row.split:
                raise ValueError("Verdict source family leaks across splits")
    report = {}
    for split in ("train", "validation", "test"):
        members = [r for r in rows if r.split == split]
        counts = dict(Counter(r.label for r in members))
        if set(counts) != set(LABELS):
            raise ValueError("Each verdict split must contain all four labels")
        report[split] = {
            "count": len(members),
            "labels": counts,
            "source_pairs": len({r.source_pair for r in members}),
            "families": len({r.family_id for r in members}),
        }
    return report


def read_verdict_dataset(path=DEFAULT_DATASET):
    return [
        VerdictExample.model_validate_json(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main():
    rows = generate()
    DEFAULT_DATASET.write_text(
        "".join(row.model_dump_json() + "\n" for row in rows), encoding="utf-8"
    )
    print(audit(rows))


if __name__ == "__main__":
    main()
