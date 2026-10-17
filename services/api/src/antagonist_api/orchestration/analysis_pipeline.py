"""Retrieval -> grounding -> exact observations -> deterministic verification."""

from uuid import uuid4
import os
from antagonist_contracts import AnalysisResponse, GroundingInfo, VerdictPrediction
from antagonist_ml.inference.grounding import ClaimGrounder, PARSER_VERSION
from antagonist_ml.inference.loader import load_selector
from antagonist_ml.inference.time_resolution import time_context
from antagonist_ml.features import FeatureUnavailable
from antagonist_ml.verdict import load_verdict_model
from ..errors import DependencyUnavailable
from ..catalog import CATALOG, POLICY
from ..observations import ObservationClient
from ..retrieval import SeriesRetriever
from ..verification.quantitative_verifier import (
    QuantitativeVerifier,
    abstain,
    claim_problem,
)


class AnalysisPipeline:
    def __init__(
        self, retriever=None, observations=None, grounder=None, verdict_model=None
    ):
        self.retriever = retriever if retriever is not None else SeriesRetriever()
        self.observations = (
            observations if observations is not None else ObservationClient()
        )
        self.grounder_error = None
        selector = None
        if grounder is None and os.getenv("GROUNDING_MODEL_PATH"):
            try:
                selector = load_selector(os.environ["GROUNDING_MODEL_PATH"])
            except ValueError as error:
                self.grounder_error = str(error)
        self.grounder = grounder or ClaimGrounder(selector=selector)
        self.verifier = QuantitativeVerifier()
        self.verdict_model = verdict_model
        self.verdict_model_error = None
        if verdict_model is None and os.getenv("VERDICT_MODEL_PATH"):
            try:
                self.verdict_model = load_verdict_model(
                    os.environ["VERDICT_MODEL_PATH"]
                )
            except ValueError as error:
                self.verdict_model_error = str(error)

    def analyze(
        self, text: str, *, reference_date=None, time_zone="UTC", now=None
    ) -> AnalysisResponse:
        context = time_context(reference_date, time_zone, now)
        if self.grounder_error:
            raise DependencyUnavailable(self.grounder_error)
        if self.verdict_model_error:
            raise DependencyUnavailable(self.verdict_model_error)
        candidates = self.retriever.retrieve(text)
        try:
            claim = self.grounder.ground(text, candidates, context=context)
        except FeatureUnavailable as error:
            raise DependencyUnavailable(str(error)) from None
        if claim.unresolved_fields == ["retrieval_candidate"]:
            # A model-selected ID still needs genuine, validated index metadata.
            candidates.extend(self.retriever.retrieve(claim.series_id))
            if any(c.series_id == claim.series_id for c in candidates):
                claim.unresolved_fields = []
        problem = claim_problem(claim)
        result = (
            abstain(claim, problem)
            if problem
            else self.verifier.verify(claim, self.observations.observations(claim))
        )
        if self.verdict_model is not None:
            prediction, _ = self.verdict_model.predict(
                claim,
                result.observations,
                calculation_available=result.calculation is not None,
            )
            result.verdict_model = VerdictPrediction(
                verdict=prediction,
                model_version=self.verdict_model.version,
            )
        result.selected_series = next(
            (c for c in candidates if c.series_id == claim.series_id), None
        )
        model_used = (
            self.grounder.selector is not None
            and claim.parser_version != PARSER_VERSION
        )
        result.grounding = GroundingInfo(
            implementation="trained_model" if model_used else "rule_baseline",
            version=self.grounder.selector.version if model_used else PARSER_VERSION,
        )
        return AnalysisResponse(
            analysis_id=str(uuid4()),
            execution_mode="live",
            submitted_text=text,
            time_context=context,
            model_version=self.verdict_model.version
            if self.verdict_model is not None
            else result.grounding.version,
            verifier_version=POLICY["version"],
            catalog_version=CATALOG["version"],
            claim_results=[result],
            warnings=(
                [
                    "The four-class verdict model runs in shadow mode for evaluation; the displayed verdict comes from the deterministic verifier."
                ]
                if self.verdict_model is not None
                else []
            )
            + [
                "Exact point and monthly year-over-year comparisons; relative percent changes require a positive baseline. Annual means require all 12 months and are limited to UNRATE, PAYEMS and CPIAUCSL.",
                "Series selection uses a trained three-series pilot with explicit scope guards; dates and operations use rules."
                if model_used
                else "Series selection, dates and operations use explicit rules.",
                "Observations are fetched from FRED at analysis time and may reflect revisions. Historical first-release claims are unsupported.",
            ],
        )
