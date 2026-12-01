"""On-demand ERE diagnostics; no factual or causal verdicts.

Versioned additive record adapted from Martin's 8787e1dd; old ere.py stays readable.
"""

import hashlib
import json
import math
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
]


class EREModelRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EREModelWindow(EREModelRecord):
    """Inclusive observation periods, represented by their first calendar day."""

    start: date
    end: date

    @model_validator(mode="after")
    def monthly_window(self):
        if self.start.day != 1 or self.end.day != 1 or self.start > self.end:
            raise ValueError("Use ordered month-start dates for the inclusive window")
        return self


MAX_PREDICTORS = 3


class EREModelReferences(EREModelRecord):
    analysis_id: Identifier
    link_id: Identifier
    premise_statement_ids: list[Identifier] = Field(min_length=1, max_length=6)
    conclusion_statement_id: Identifier

    @model_validator(mode="after")
    def separate_statements(self):
        ids = [*self.premise_statement_ids, self.conclusion_statement_id]
        if len(set(ids)) != len(ids):
            raise ValueError("A relationship requires distinct premise and conclusion statement IDs")
        return self


SeriesID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,80}$")]


class EREModelRequest(EREModelReferences):
    target: SeriesID
    predictors: list[SeriesID] = Field(min_length=1, max_length=MAX_PREDICTORS)

    @model_validator(mode="after")
    def distinct_series(self):
        if self.target in self.predictors or len(set(self.predictors)) != len(self.predictors):
            raise ValueError("Historical ERE requires distinct series")
        return self


Transform = Literal["level", "monthly_percentage_change", "period_percentage_change"]
Coefficient = Annotated[float, Field(allow_inf_nan=False)]


class EREModelSample(EREModelWindow):
    frequency: Literal["MS", "QS", "YS"]
    observations: int = Field(ge=1, le=10_000)

    @model_validator(mode="after")
    def default_window(self):
        a, b = self.start, self.end
        step = {"MS": 1, "QS": 3, "YS": 12}[self.frequency]
        span = (b.year - a.year) * 12 + b.month - a.month
        if ((a.month - 1) % step or (b.month - 1) % step
                or self.observations != span // step + 1 or a < date(2000, 1, 1)):
            raise ValueError("Historical ERE fitted periods do not match the default window")
        return self


class EREExplanatory(EREModelRecord):
    """Whether one explanatory series is in the final model, and its long-run direction."""

    series_id: SeriesID
    relevant: bool = Field(strict=True)
    direction: Literal["positive", "negative"] | None = None
    long_run_effect: Coefficient | None = None
    direction_reason: Literal["estimated", "not_retained", "zero_effect", "unstable_dynamics", "near_zero_denominator"]

    @model_validator(mode="after")
    def direction_follows_effect(self):
        effect = self.long_run_effect
        expected = None if not effect else "positive" if effect > 0 else "negative"
        if (not self.relevant and effect is not None) or self.direction != expected:
            raise ValueError("Direction must follow the sign of a relevant series' long-run effect")
        if ((self.direction_reason == "not_retained") != (not self.relevant)
                or (self.direction_reason == "estimated") != (effect is not None and effect != 0)
                or (self.direction_reason == "zero_effect") != (effect == 0)):
            raise ValueError("Direction reason must agree with retained status and effect")
        return self


class ERESeries(EREModelRecord):
    series_id: SeriesID
    transform: Transform


class EREModelVariable(ERESeries):
    variable: Identifier
    native_frequency: Literal["M", "Q", "A"]
    units: Annotated[str, StringConstraints(max_length=500)]
    seasonal_adjustment: Annotated[str, StringConstraints(max_length=500)]
    aggregation: Literal["native", "mean", "sum", "last"]


class ERETerm(ERESeries):
    """Coefficients for lags 1, 2, ... of one series in the final model."""

    coefficients: list[Coefficient] = Field(min_length=1, max_length=6)


class EREEquation(EREModelRecord):
    """The final model: the target from a constant and lagged terms."""

    target: ERESeries
    constant: Coefficient
    terms: list[ERETerm] = Field(min_length=1, max_length=9)
    text: Annotated[str, StringConstraints(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def target_lags_first(self):
        series = [term.series_id for term in self.terms]
        first = self.terms[0]
        if ((first.series_id, first.transform) != (self.target.series_id, self.target.transform)
                or len(set(series)) != len(series)
                or len({len(term.coefficients) for term in self.terms}) != 1):
            raise ValueError("The equation must start with the target's own lags and share one lag order")
        return self


class EREModelDiagnostics(EREModelRecord):
    selected_lags: int = Field(ge=1, le=6)
    bic: Coefficient
    residual_df: int = Field(ge=1)
    ar_spectral_radius: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    ar_stable: bool = Field(strict=True)
    effect_denominator: Coefficient
    report_json: Annotated[str, StringConstraints(max_length=100_000)]
    report_sha256: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]

    @model_validator(mode="after")
    def report_identity(self):
        if hashlib.sha256(self.report_json.encode()).hexdigest() != self.report_sha256:
            raise ValueError("Diagnostic report digest mismatch")
        report = json.loads(self.report_json)
        if not isinstance(report, dict) or report.get("selected_lags") != self.selected_lags or report.get("bic") != self.bic:
            raise ValueError("Diagnostic report summary mismatch")
        if self.ar_stable != (self.ar_spectral_radius < 1 - 1e-8):
            raise ValueError("Stability flag must match the AR spectral radius")
        return self


class EREModelFit(EREModelRecord):
    schema_version: Literal["ere-model-fit-1"] = "ere-model-fit-1"
    method_version: Identifier
    evaluation_mode: Literal["in_sample"] = "in_sample"
    causal_status: Literal["not_established"] = "not_established"
    uncertainty_status: Literal["not_evaluated"] = "not_evaluated"
    diagnostics: EREModelDiagnostics
    explanatory: list[EREExplanatory] = Field(min_length=1, max_length=MAX_PREDICTORS)
    equation: EREEquation
    variables: list[EREModelVariable] = Field(min_length=2, max_length=9)
    sample: EREModelSample
    data_vintage: date

    @model_validator(mode="after")
    def consistent_fit(self):
        explanatory = [item.series_id for item in self.explanatory]
        in_model = {term.series_id for term in self.equation.terms[1:]}
        if (len(set(explanatory)) != len(explanatory)
                or self.equation.target.series_id in explanatory
                or any(item.relevant != (item.series_id in in_model) for item in self.explanatory)
                or self.data_vintage < self.sample.end):
            raise ValueError("Historical ERE explanatory series do not match the equation")
        diagnostics = self.diagnostics
        report = json.loads(diagnostics.report_json)
        variables = {row.variable: row for row in self.variables}
        if (len(variables) != len(self.variables) or len({v.series_id for v in self.variables}) != len(self.variables)
                or list(variables) != report.get("variables")
                or report.get("method_version") != self.method_version
                or report.get("residual_df") != diagnostics.residual_df
                or report.get("sample", {}).get("start") != self.sample.start.isoformat()
                or report.get("sample", {}).get("end") != self.sample.end.isoformat()
                or report.get("sample", {}).get("nobs") != self.sample.observations
                or report.get("coefficients", {}).get("const") != self.equation.constant):
            raise ValueError("Model summary must agree with the diagnostic report")
        retained_names = {"target", *report.get("retained_predictors", [])}
        retained = [row for row in self.variables if row.variable in retained_names]
        transforms = {row["variable"]: row["transformation"] for row in report.get("adf", [])}
        if len(retained) != len(self.equation.terms):
            raise ValueError("Equation terms must match the selected report variables")
        for row, term in zip(retained, self.equation.terms, strict=True):
            if (row.series_id != term.series_id or row.transform != term.transform
                    or row.transform != transforms.get(row.variable)
                    or row.series_id != report.get("series", {}).get(row.variable, {}).get("series_id")
                    or term.coefficients != [report.get("coefficients", {}).get(f"{row.variable}_lag{lag}") for lag in range(1, diagnostics.selected_lags + 1)]):
                raise ValueError("Equation must reproduce the selected coefficients and transformations")
        denominator = 1 - sum(self.equation.terms[0].coefficients)
        if (len(self.equation.terms[0].coefficients) != diagnostics.selected_lags
                or not math.isclose(denominator, diagnostics.effect_denominator, rel_tol=1e-10, abs_tol=1e-12)):
            raise ValueError("Equation and effect denominator disagree")
        terms = {term.series_id: term for term in self.equation.terms}
        for item in self.explanatory:
            reason = ("not_retained" if not item.relevant else "unstable_dynamics" if not diagnostics.ar_stable
                else "near_zero_denominator" if denominator <= 1e-6 else None)
            if reason:
                if item.direction_reason != reason or item.long_run_effect is not None:
                    raise ValueError("Undefined model quantity must be withheld")
            else:
                expected = sum(terms[item.series_id].coefficients) / denominator
                if item.long_run_effect is None or not math.isclose(expected, item.long_run_effect, rel_tol=1e-9, abs_tol=1e-12):
                    raise ValueError("Model effect must match the equation")
        return self


class EREModelResponse(EREModelRecord):
    schema_version: Literal["ere-service-3.0"] = "ere-service-3.0"
    status: Literal["completed", "unsupported", "unavailable", "error"]
    code: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    message: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    result: EREModelFit | None = None

    @model_validator(mode="after")
    def matching_status(self):
        if (self.status == "completed") != (self.result is not None):
            raise ValueError("Only a completed historical ERE response can carry a fit")
        return self


class EREModelAssessment(EREModelRecord):
    request: EREModelRequest
    response: EREModelResponse

    @model_validator(mode="after")
    def matching_series(self):
        result = self.response.result
        if result is not None and (
            result.equation.target.series_id != self.request.target
            or [item.series_id for item in result.explanatory] != self.request.predictors
        ):
            raise ValueError("Historical ERE result must identify the requested series")
        return self
