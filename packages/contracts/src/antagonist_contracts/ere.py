"""Standalone experimental ERE diagnostics; no factual or causal verdicts.

AnalysisResponse 0.10.0 embeds these envelopes after factual and metric checks.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ERE_SCHEMA_VERSION = "ere-service-1.0"
Identifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
]
VariableName = Annotated[
    str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")
]
Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Estimate = Annotated[
    str, StringConstraints(pattern=r"^-?\d+(\.\d+)?$", max_length=128)
]


class ERERecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EREMetric(ERERecord):
    series_id: Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,80}$")]
    transform: Literal["level", "monthly_percentage_change", "yoy"]


class EREWindow(ERERecord):
    """Inclusive observation months, represented by their first calendar day."""

    start: date
    end: date

    @model_validator(mode="after")
    def monthly_window(self):
        if self.start.day != 1 or self.end.day != 1 or self.start > self.end:
            raise ValueError("Use ordered month-start dates for the inclusive window")
        return self


class ERESample(EREWindow):
    nobs: int = Field(ge=1, le=10_000, strict=True)

    @model_validator(mode="after")
    def sample_count(self):
        months = (self.end.year - self.start.year) * 12 + self.end.month - self.start.month + 1
        if self.nobs != months:
            raise ValueError("The monthly sample count must match its contiguous window")
        return self


class EREReferences(ERERecord):
    analysis_id: Identifier
    link_id: Identifier
    premise_statement_id: Identifier
    conclusion_statement_id: Identifier

    @model_validator(mode="after")
    def separate_statements(self):
        if self.premise_statement_id == self.conclusion_statement_id:
            raise ValueError("A relationship requires two distinct statement IDs")
        return self


class ERERequest(EREReferences):
    schema_version: Literal["ere-service-1.0"] = ERE_SCHEMA_VERSION
    operation: Literal["predictor_selection"] = "predictor_selection"
    profile_id: Identifier
    target: EREMetric
    predictor: EREMetric
    claim_window: EREWindow

    @model_validator(mode="after")
    def separate_metrics(self):
        if self.target == self.predictor:
            raise ValueError("Predictor and target must identify different metrics")
        return self


class EREVariable(ERERecord):
    variable: VariableName
    metric: EREMetric


class ERESelectionStep(ERERecord):
    removed: VariableName
    bic: Estimate
    nobs: int = Field(ge=1, le=10_000, strict=True)


class ERESelectionResult(ERERecord):
    profile_id: Identifier
    run_id: Digest
    snapshot_id: Digest
    report_sha256: Digest
    data_vintage: date
    method_version: Identifier
    target: EREMetric
    predictor: EREMetric
    target_variable: VariableName
    predictor_variable: VariableName
    sample: ERESample
    selected_lags: int = Field(ge=1, le=6, strict=True)
    predictor_retained: bool = Field(strict=True)
    controls: list[EREVariable] = Field(max_length=30)
    retained_predictors: list[VariableName] = Field(max_length=31)
    selection_history: list[ERESelectionStep] = Field(min_length=1, max_length=32)
    bic: Estimate
    evaluation_mode: Literal["in_sample"] = "in_sample"
    causal_status: Literal["not_established"] = "not_established"
    direction_status: Literal["not_assessed"] = "not_assessed"
    uncertainty_status: Literal["not_evaluated"] = "not_evaluated"
    context_only: Literal[True] = True
    limitations: list[Annotated[str, StringConstraints(min_length=1, max_length=2000)]] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def coherent_selection(self):
        if self.data_vintage < self.sample.end:
            raise ValueError("Data vintage cannot precede the fitted sample")
        if self.target == self.predictor or self.target_variable == self.predictor_variable:
            raise ValueError("Predictor and target must be distinct")
        controls = [item.variable for item in self.controls]
        names = [self.target_variable, self.predictor_variable, *controls]
        metrics = [(self.target.series_id, self.target.transform),
                   (self.predictor.series_id, self.predictor.transform),
                   *((item.metric.series_id, item.metric.transform) for item in self.controls)]
        if len(set(names)) != len(names) or len(set(metrics)) != len(metrics):
            raise ValueError("Variable names and metrics must be unique")
        candidates = {self.predictor_variable, *controls}
        retained = set(self.retained_predictors)
        if len(retained) != len(self.retained_predictors) or not retained <= candidates:
            raise ValueError("Retained predictors must be distinct declared candidates")
        if self.predictor_retained != (self.predictor_variable in retained):
            raise ValueError("Predictor retention disagrees with the retained-variable list")
        history = self.selection_history
        if history[0].removed != "start":
            raise ValueError("Selection history must start with the full candidate model")
        removed = [step.removed for step in history[1:]]
        if len(set(removed)) != len(removed) or set(removed) != candidates - retained:
            raise ValueError("Removal history must account for each excluded candidate once")
        if any(step.nobs != self.sample.nobs for step in history):
            raise ValueError("Every BIC comparison must use the same sample")
        if any(Decimal(b.bic) >= Decimal(a.bic) for a, b in zip(history, history[1:])):
            raise ValueError("Accepted predictor removals must strictly improve BIC")
        if Decimal(history[-1].bic) != Decimal(self.bic):
            raise ValueError("Final BIC must match the last selected model")
        return self


class EREResponse(EREReferences):
    schema_version: Literal["ere-service-1.0"] = ERE_SCHEMA_VERSION
    profile_id: Identifier
    status: Literal["completed", "unsupported", "unavailable", "error"]
    code: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    message: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    result: ERESelectionResult | None = None

    @model_validator(mode="after")
    def result_matches_status(self):
        if (self.status == "completed") != (self.result is not None):
            raise ValueError("Only completed diagnostics may carry a selection result")
        if self.result is not None and self.result.profile_id != self.profile_id:
            raise ValueError("Response and result must identify the same profile")
        return self


SeriesID = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]{1,80}$")]


class EREHistoricalRequest(EREReferences):
    target: SeriesID
    predictor: SeriesID

    @model_validator(mode="after")
    def distinct_series(self):
        if self.target == self.predictor:
            raise ValueError("Historical ERE requires distinct series")
        return self


# The ERE service sends the full fit report; these models drop its extra fields
# when parsing, and the API only ever emits the declared ones, so the published
# schema stays closed to extra properties.
IGNORE_EXTRA_CLOSED_SCHEMA = ConfigDict(
    extra="ignore", json_schema_extra={"additionalProperties": False}
)


class EREHistoricalSample(EREWindow):
    model_config = IGNORE_EXTRA_CLOSED_SCHEMA
    nobs: int = Field(ge=1, le=10_000)


class EREHistoricalVariable(ERERecord):
    variable: VariableName
    series_id: SeriesID
    native_frequency: Literal["D", "W", "BW", "M", "Q", "SA", "A"]
    stock_flow: Literal["stock", "flow"]


class EREHistoricalTransform(ERERecord):
    model_config = IGNORE_EXTRA_CLOSED_SCHEMA
    variable: VariableName
    transformation: Literal["level", "monthly_percentage_change", "period_percentage_change"]


class EREHistoricalFit(ERERecord):
    model_config = IGNORE_EXTRA_CLOSED_SCHEMA
    method_version: Identifier
    sample: EREHistoricalSample
    frequency: Literal["MS", "QS", "YS"]
    data_vintage: date
    selected_lags: int = Field(ge=1, le=6)
    claim_predictor_retained: bool = Field(strict=True)
    retained_predictors: list[VariableName] = Field(max_length=6)
    variables: list[EREHistoricalVariable] = Field(min_length=2, max_length=7)
    adf: list[EREHistoricalTransform] = Field(min_length=2, max_length=7)
    evaluation_mode: Literal["in_sample"]
    causal_status: Literal["not_established"]

    @model_validator(mode="after")
    def consistent_fit(self):
        a, b = self.sample.start, self.sample.end
        step = {"MS": 1, "QS": 3, "YS": 12}[self.frequency]
        span = (b.year - a.year) * 12 + b.month - a.month
        if ((a.month - 1) % step or (b.month - 1) % step
                or self.sample.nobs != span // step + 1
                or a < date(2000, 1, 1) or self.data_vintage < b):
            raise ValueError("Historical ERE fitted periods do not match the default window")
        names = [row.variable for row in self.variables]
        retained = set(self.retained_predictors)
        if (names[:2] != ["target", "predictor"] or len(set(names)) != len(names)
                or len({row.series_id for row in self.variables}) != len(names)
                or [row.variable for row in self.adf] != names
                or len(retained) != len(self.retained_predictors)
                or not retained <= set(names[1:])
                or self.claim_predictor_retained != ("predictor" in retained)):
            raise ValueError("Historical ERE variables do not match the fit")
        return self


class EREHistoricalResponse(ERERecord):
    status: Literal["completed", "unsupported", "unavailable", "error"]
    code: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
    message: Annotated[str, StringConstraints(min_length=1, max_length=2000)]
    result: EREHistoricalFit | None = None

    @model_validator(mode="after")
    def matching_status(self):
        if (self.status == "completed") != (self.result is not None):
            raise ValueError("Only a completed historical ERE response can carry a fit")
        return self


class EREHistoricalAssessment(ERERecord):
    request: EREHistoricalRequest
    response: EREHistoricalResponse

    @model_validator(mode="after")
    def matching_series(self):
        result = self.response.result
        if result is not None and (
            result.variables[0].series_id != self.request.target
            or result.variables[1].series_id != self.request.predictor
        ):
            raise ValueError("Historical ERE result must identify the requested pair")
        return self
