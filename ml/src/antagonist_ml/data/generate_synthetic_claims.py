"""Controlled synthetic claims from real FRED points; no LLM-invented facts.

Reference verdicts are calculated independently and checked against production.
The authored wording families are not human-reviewed golden or natural claims.
"""

from fractions import Fraction
from antagonist_contracts import ClaimSpec
from antagonist_ml.catalog import CATALOG
from antagonist_ml.data.dataset import Example, REJECT
from antagonist_ml.data.build_splits import split_for_family, audit_splits

# Each row is a wording/date family, including all paired variants and operators.
# The final four families are reserved before training.
SUBJECTS = {
    "UNRATE": [
        ["U.S. unemployment rate", "United States unemployment rate"],
        [
            "U.S. overall unemployment rate",
            "overall unemployment rate in the United States",
        ],
        [
            "U.S. civilian unemployment rate",
            "civilian unemployment rate for the United States",
        ],
        [
            "U.S. seasonally adjusted unemployment rate",
            "seasonally adjusted unemployment rate in the United States",
        ],
        [
            "U.S. national unemployment rate",
            "national unemployment rate in the United States",
        ],
        ["U.S. jobless rate", "jobless rate for the United States"],
        [
            "U.S. headline unemployment rate",
            "headline unemployment rate in the United States",
        ],
        [
            "U.S. aggregate civilian unemployment rate",
            "overall U.S. civilian jobless rate",
        ],
        [
            "U.S. nationwide unemployment rate",
            "nationwide civilian unemployment rate in the United States",
        ],
        [
            "U.S. total civilian unemployment rate",
            "seasonally adjusted U.S. jobless rate",
        ],
        ["U.S. overall civilian jobless rate", "United States national jobless rate"],
        [
            "U.S. headline civilian unemployment rate",
            "national seasonally adjusted unemployment rate for the United States",
        ],
    ],
    "PAYEMS": [
        [
            "U.S. total nonfarm payroll employment",
            "United States total nonfarm payroll employment",
        ],
        [
            "U.S. nonfarm payroll employment",
            "total nonfarm payroll employment in the United States",
        ],
        ["U.S. total nonfarm jobs", "total nonfarm jobs in the United States"],
        ["U.S. nonfarm payroll jobs", "nonfarm payroll jobs in the United States"],
        [
            "U.S. seasonally adjusted total nonfarm employment",
            "seasonally adjusted U.S. nonfarm payroll employment",
        ],
        [
            "U.S. total nonfarm employees",
            "total nonfarm employees in the United States",
        ],
        [
            "U.S. nationwide nonfarm payroll employment",
            "national nonfarm payroll employment in the United States",
        ],
        [
            "U.S. all employees on nonfarm payrolls",
            "all employees on U.S. nonfarm payrolls",
        ],
        [
            "U.S. aggregate nonfarm payroll employment",
            "aggregate nonfarm payroll employment in the United States",
        ],
        [
            "U.S. headline nonfarm payroll employment",
            "headline nonfarm payroll employment in the United States",
        ],
        [
            "U.S. national total nonfarm payroll employment",
            "United States overall nonfarm payroll jobs",
        ],
        [
            "U.S. seasonally adjusted nonfarm payroll jobs",
            "total U.S. employees on nonfarm payrolls",
        ],
    ],
    "CPIAUCSL": [
        ["U.S. consumer price index", "United States consumer price index"],
        [
            "U.S. all-items consumer price index",
            "all-items consumer price index in the United States",
        ],
        [
            "U.S. consumer price index for all urban consumers",
            "consumer price index for all urban consumers in the United States",
        ],
        [
            "U.S. seasonally adjusted consumer price index",
            "seasonally adjusted U.S. all-items consumer price index",
        ],
        ["U.S. all-items CPI index", "all-items CPI index in the United States"],
        [
            "U.S. headline consumer price index",
            "headline consumer price index in the United States",
        ],
        [
            "U.S. urban consumer price index for all items",
            "all-items urban consumer price index in the United States",
        ],
        ["U.S. CPI index", "United States all-items CPI level"],
        [
            "U.S. overall consumer price index",
            "overall consumer price index in the United States",
        ],
        [
            "U.S. all-items CPI for urban consumers",
            "seasonally adjusted all-items urban CPI in the United States",
        ],
        [
            "U.S. headline all-items consumer price index",
            "United States urban consumer price index for all items",
        ],
        [
            "U.S. seasonally adjusted all-items CPI level",
            "overall U.S. consumer price index for all urban consumers",
        ],
    ],
    REJECT: [
        ["California unemployment rate", "U.S. youth unemployment rate"],
        ["U.S. inflation rate", "U.S. core consumer price index"],
        ["Canadian unemployment rate", "U.S. private payroll employment"],
        ["U.S. unemployment count", "U.S. manufacturing payroll employment"],
        ["U.S. employment", "U.S. unadjusted unemployment rate"],
        [
            "U.S. rural consumer price index",
            "U.S. not seasonally adjusted nonfarm employment",
        ],
        [
            "U.S. female unemployment rate",
            "U.S. consumer price index excluding food and energy",
        ],
        ["unemployment rate", "U.S. real GDP"],
        ["U.S. teenage unemployment rate", "U.S. consumer price inflation rate"],
        ["New York unemployment rate", "U.S. government payroll employment"],
        ["U.S. male unemployment rate", "U.S. nonfarm employment excluding government"],
        ["German unemployment rate", "U.S. consumer prices excluding energy"],
    ],
}
VERBS = {"higher": "increased", "lower": "decreased", "unchanged": "was unchanged"}


def generate(fetch, verify):
    examples = []
    for family_index in range(12):
        a, b = f"{2014 + family_index}-05-01", f"{2014 + family_index}-06-01"
        family = f"wording-date-{family_index:02d}"
        for series_id, families in SUBJECTS.items():
            observations, spec = [], None
            if series_id != REJECT:
                meta = CATALOG["series"][series_id]
                spec = ClaimSpec(
                    claim_text="Dataset source acquisition",
                    series_id=series_id,
                    metric=meta["title"],
                    geography=meta["geography"],
                    unit=meta["units"],
                    aggregation=meta["aggregation"],
                    period_a=a,
                    period_b=b,
                    operator="higher",
                    parser_version="independent-dataset-logical-form-v1",
                )
                observations = fetch(spec)
                values = {o.date: o.value for o in observations}
                if set(values) != {a, b} or any(v is None for v in values.values()):
                    raise ValueError(
                        f"Incomplete dataset evidence for {series_id} {a} {b}"
                    )
                left, right = Fraction(values[a]), Fraction(values[b])
            for variant, subject in enumerate(families[family_index]):
                for operator, verb in VERBS.items():
                    text = f"{subject} {verb} from {a} to {b}."
                    expected, verdict = None, None
                    if spec is not None:
                        expected = spec.model_copy(
                            update={"claim_text": text, "operator": operator}
                        )
                        holds = {
                            "higher": right > left,
                            "lower": right < left,
                            "unchanged": right == left,
                        }[operator]
                        verdict = "SUPPORTED" if holds else "REFUTED"
                        if verify(expected, observations).verdict != verdict:
                            raise ValueError(
                                "Production verifier disagrees with independent label"
                            )
                    examples.append(
                        Example(
                            example_id=f"{family}:{series_id}:{variant}:{operator}",
                            family_id=family,
                            split=split_for_family(family_index),
                            subject=subject,
                            text=text,
                            expected_series=series_id,
                            expected_claim=expected,
                            expected_verdict=verdict,
                            observations=observations,
                        )
                    )
        print(f"Generated family {family_index + 1}/12", flush=True)
    audit_splits(examples)
    return examples
