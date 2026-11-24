"""Exact dated comparisons after semantic and evidence checks."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from fractions import Fraction

from antagonist_contracts import (
    Calculation,
    ClaimResult,
    ClaimSpec,
    Observation,
    Reason,
)
from antagonist_ml.periods import ANNUAL_MEAN, observation_groups

from ..catalog import CATALOG, POLICY, valid_value


def claim_problem(claim: ClaimSpec) -> Reason | None:
    if claim.unresolved_fields:
        return Reason(
            code="UNRESOLVED_INTERPRETATION",
            message=claim.temporal_issue or "Use a catalog series ID or a reviewed economic measure with explicit or unambiguous relative dates. Annual averages and monthly year-over-year forms are also supported.",
        )
    if claim.verification_check is not None:
        from .compositional_verifier import check_problem
        return check_problem(claim)
    if claim.series_id not in CATALOG["series"]:
        return Reason(
            code="OUTSIDE_CATALOG",
            message="The series is outside the loaded FRED metadata catalog.",
        )
    meta = CATALOG["series"][claim.series_id]
    if claim.operator not in POLICY["operators"]:
        return Reason(
            code="UNSUPPORTED_TRANSFORM",
            message="Only higher, lower and unchanged comparisons are enabled.",
        )
    if claim.claimed_quantity is not None:
        percent = claim.transformation == "relative_percent_change"
        if (
            claim.operator == "unchanged"
            or (
                claim.claimed_quantity_unit != "percent"
                if percent
                else claim.claimed_quantity_unit not in meta.get("quantity_units", {})
            )
            or Decimal(claim.claimed_quantity) <= 0
            or (percent and Decimal(claim.claimed_quantity).as_tuple().exponent < -6)
        ):
            return Reason(
                code="UNSUPPORTED_TRANSFORM",
                message="Amount claims require a positive quantity and a supported unit. Percent claims allow at most six decimal places and are rounded half up to the stated precision.",
            )
    elif claim.claimed_quantity_unit is not None:
        return Reason(
            code="UNSUPPORTED_TRANSFORM", message="A quantity unit requires a quantity."
        )
    if claim.transformation not in ("absolute_change", "relative_percent_change"):
        return Reason(code="UNSUPPORTED_TRANSFORM", message="Unsupported calculation.")
    annual = claim.aggregation == ANNUAL_MEAN
    if annual and not (meta.get("annual_average") and meta["frequency_short"] == "M"):
        return Reason(
            code="UNSUPPORTED_TRANSFORM",
            message="Annual means are enabled only for reviewed monthly series.",
        )
    if (claim.geography, claim.unit, claim.aggregation) != (
        meta["geography"],
        meta["units"],
        ANNUAL_MEAN if annual else meta["aggregation"],
    ):
        return Reason(
            code="SEMANTIC_MISMATCH",
            message="The interpretation does not match the selected series definition.",
        )
    try:
        a, b = date.fromisoformat(claim.period_a), date.fromisoformat(claim.period_b)
        if a >= b or a < date.fromisoformat(meta["first_period"]):
            raise ValueError()
        if annual and (a.month, a.day, b.month, b.day) != (1, 1, 1, 1):
            raise ValueError()
        if claim.comparison_basis not in ("point", "year_over_year"):
            raise ValueError()
        if claim.comparison_basis == "year_over_year" and (
            annual
            or meta["frequency_short"] != "M"
            or a.day != 1
            or b.day != 1
            or a != b.replace(year=b.year - 1)
        ):
            raise ValueError()
    except (TypeError, ValueError):
        return Reason(
            code="UNRESOLVED_PERIOD",
            message=f"Use two different observation dates in chronological order, from {meta['first_period']} onward.",
        )
    return None


def abstain(claim, reason, observations=None):
    return ClaimResult(
        claim=claim,
        eligibility="ambiguous" if claim.unresolved_fields else "in_scope",
        verdict=None if claim.unresolved_fields else "INSUFFICIENT_EVIDENCE",
        reasons=[reason],
        observations=observations or [],
        explanation=reason.message,
    )


class QuantitativeVerifier:
    def verify(self, claim: ClaimSpec, evidence: list[Observation]) -> ClaimResult:
        problem = claim_problem(claim)
        if problem:
            return abstain(claim, problem, evidence)
        if claim.verification_check is not None:
            from .compositional_verifier import verify_check
            return verify_check(claim, evidence)
        meta = CATALOG["series"][claim.series_id]
        groups = observation_groups(claim)
        required = [period for group in groups for period in group]
        annual = claim.aggregation == ANNUAL_MEAN
        if len(evidence) != len(required) or {o.date for o in evidence} != set(
            required
        ):
            return abstain(
                claim,
                Reason(
                    code="INCOMPLETE_PERIOD" if annual else "MISSING_OBSERVATIONS",
                    message="All 12 months in each calendar year are required; partial-year averages are not used."
                    if annual
                    else "Both exact dated observations are required; no nearest-date substitution is made.",
                ),
                evidence,
            )
        if len({o.observation_id for o in evidence}) != len(required):
            return abstain(
                claim,
                Reason(
                    code="INVALID_EVIDENCE",
                    message="Observation identifiers must be unique.",
                ),
                evidence,
            )
        for observation in evidence:
            if (
                observation.series_id,
                observation.units,
                observation.frequency,
                observation.seasonal_adjustment,
                observation.geography,
            ) != (
                claim.series_id,
                meta["units"],
                meta["frequency"],
                meta["seasonal_adjustment"],
                meta["geography"],
            ):
                return abstain(
                    claim,
                    Reason(
                        code="SEMANTIC_MISMATCH",
                        message="Observation series, units or population do not match the claim.",
                    ),
                    evidence,
                )
            if observation.value is None:
                return abstain(
                    claim,
                    Reason(
                        code="MISSING_OBSERVATIONS",
                        message="FRED reports a missing value for a required date.",
                    ),
                    evidence,
                )
            if not valid_value(Decimal(observation.value), meta):
                return abstain(
                    claim,
                    Reason(
                        code="INVALID_EVIDENCE",
                        message="Observation is outside the valid bounds for this series.",
                    ),
                    evidence,
                )
            try:
                if date.fromisoformat(observation.realtime_start) > date.fromisoformat(
                    observation.realtime_end
                ):
                    raise ValueError()
            except (TypeError, ValueError):
                return abstain(
                    claim,
                    Reason(
                        code="INVALID_PROVENANCE",
                        message="Valid FRED realtime dates are required.",
                    ),
                    evidence,
                )
        if (
            len({(o.acquired_at, o.realtime_start, o.realtime_end) for o in evidence})
            != 1
        ):
            return abstain(
                claim,
                Reason(
                    code="INCONSISTENT_RETRIEVAL",
                    message="Use observations from the same retrieval and realtime interval.",
                ),
                evidence,
            )
        by_date = {o.date: o for o in evidence}
        ordered = [by_date[period] for period in required]
        sums = [
            sum((Fraction(by_date[period].value) for period in group), Fraction(0))
            for group in groups
        ]
        a, b = [total / len(group) for total, group in zip(sums, groups)]
        difference = b - a
        holds = {"higher": b > a, "lower": b < a, "unchanged": b == a}[claim.operator]
        symbol = {"higher": ">", "lower": "<", "unchanged": "="}[claim.operator]
        left, right = [decimal_text(value) for value in (a, b)]
        expression_a, expression_b = (
            [f"({decimal_text(total)} / 12)" for total in sums]
            if annual
            else [left, right]
        )
        condition = f"{expression_b} {symbol} {expression_a}"
        expression = f"{expression_b} - {expression_a}"
        result_value = difference
        result_unit = meta["difference_unit"]
        rounding_note = ""
        percent = claim.transformation == "relative_percent_change"
        if percent:
            if a <= 0:
                return abstain(
                    claim,
                    Reason(
                        code="ZERO_BASELINE"
                        if a == 0
                        else "NEGATIVE_BASELINE_UNSUPPORTED",
                        message="Relative percentage change requires a positive starting value.",
                    ),
                    evidence,
                )
            result_value = difference / a * 100
            result_unit = "percent change"
            expression = f"(({expression_b} - {expression_a}) / {expression_a}) * 100"
        if claim.claimed_quantity is not None:
            expected = Fraction(claim.claimed_quantity)
            if not percent:
                expected *= Fraction(
                    meta["quantity_units"][claim.claimed_quantity_unit]
                )
            if claim.operator == "lower":
                expected = -expected
            if percent:
                places = -Decimal(claim.claimed_quantity).as_tuple().exponent
                actual = decimal_text(result_value, places)
                holds = holds and Fraction(actual) == expected
                rounding_note = f" Percentage change is rounded half up to the claim's {places} decimal places."
            else:
                actual = expression if annual else decimal_text(result_value)
                holds = holds and result_value == expected
            condition += (
                f" and change {actual} = claimed {decimal_text(expected)} {result_unit}"
            )
        displayed = decimal_text(result_value, 6 if annual or percent else None)
        basis = (
            "Calendar-year means (12 months each)" if annual else "Exact observations"
        )
        if claim.comparison_basis == "year_over_year":
            basis = "Year-over-year, the same month one year apart"
        explanation = f"{basis}: {claim.period_b}: {right} {meta['units']} versus {claim.period_a}: {left} {meta['units']}. The comparison {condition} is {'true' if holds else 'false'}.{rounding_note}"
        if annual or percent:
            explanation += " Displayed calculated values use up to six decimal places; comparisons use exact source values before the stated rounding."
        return ClaimResult(
            claim=claim,
            eligibility="in_scope",
            verdict="SUPPORTED" if holds else "REFUTED",
            observations=ordered,
            explanation=explanation,
            calculation=Calculation(
                operation=condition,
                expression=expression,
                result=displayed,
                unit=result_unit,
                evidence_ids=[o.observation_id for o in ordered],
                interpretation=explanation,
            ),
        )


def decimal_text(value: Fraction, places: int | None = None) -> str:
    with localcontext() as context:
        context.prec = 60
        number = Decimal(value.numerator) / Decimal(value.denominator)
        # Repeating annual means are only rounded for display, never for direction tests.
        if places is None and value.denominator != 1:
            denominator = value.denominator
            for factor in (2, 5):
                while denominator % factor == 0:
                    denominator //= factor
            if denominator != 1:
                places = 6
        if places is not None:
            number = number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        if number == 0:
            number = abs(number)
        text = format(number, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
