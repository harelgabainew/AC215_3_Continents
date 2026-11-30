"""On-demand ERE diagnostics; no factual or causal verdicts.

AnalysisResponse 0.10.0 embeds these records after factual checks.
"""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
]


class ERERecord(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EREWindow(ERERecord):
    """Inclusive observation periods, represented by their first calendar day."""

    start: date
    end: date

    @model_validator(mode="after")
    def monthly_window(self):
        if self.start.day != 1 or self.end.day != 1 or self.start > self.end:
            raise ValueError("Use ordered month-start dates for the inclusive window")
        return self


MAX_PREDICTORS = 3


class EREReferences(ERERecord):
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


class EREHistoricalRequest(EREReferences):
    target: SeriesID
    predictors: list[SeriesID] = Field(min_length=1, max_length=MAX_PREDICTORS)

    @model_validator(mode="after")
    def distinct_series(self):
        if self.target in self.predictors or len(set(self.predictors)) != len(self.predictors):
            raise ValueError("Historical ERE requires distinct series")
        return self


Transform = Literal["level", "monthly_percentage_change", "period_percentage_change"]
Coefficient = Annotated[float, Field(allow_inf_nan=False)]


class EREHistoricalSample(EREWindow):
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


class EREExplanatory(ERERecord):
    """Whether one explanatory series is in the final model, and its long-run direction."""

    series_id: SeriesID
    relevant: bool = Field(strict=True)
    direction: Literal["positive", "negative"] | None = None
    long_run_effect: Coefficient | None = None

    @model_validator(mode="after")
    def direction_follows_effect(self):
        effect = self.long_run_effect
        expected = None if not effect else "positive" if effect > 0 else "negative"
        if (not self.relevant and effect is not None) or self.direction != expected:
            raise ValueError("Direction must follow the sign of a relevant series' long-run effect")
        return self


class ERESeries(ERERecord):
    series_id: SeriesID
    transform: Transform


class ERETerm(ERESeries):
    """Coefficients for lags 1, 2, ... of one series in the final model."""

    coefficients: list[Coefficient] = Field(min_length=1, max_length=6)


class EREEquation(ERERecord):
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


class EREHistoricalFit(ERERecord):
    explanatory: list[EREExplanatory] = Field(min_length=1, max_length=MAX_PREDICTORS)
    equation: EREEquation
    sample: EREHistoricalSample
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
            result.equation.target.series_id != self.request.target
            or [item.series_id for item in result.explanatory] != self.request.predictors
        ):
            raise ValueError("Historical ERE result must identify the requested series")
        return self
