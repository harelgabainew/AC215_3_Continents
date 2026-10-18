"""Retrieval -> grounding -> exact observations -> deterministic verification."""

from uuid import uuid4
from antagonist_contracts import AnalysisResponse, GroundingInfo
from antagonist_ml.inference.grounding import ClaimGrounder, PARSER_VERSION
from antagonist_ml.inference.time_resolution import time_context
from ..catalog import CATALOG, POLICY
from ..observations import ObservationClient
from ..retrieval import SeriesRetriever
from ..verification.quantitative_verifier import (
    QuantitativeVerifier,
    abstain,
    claim_problem,
)


class AnalysisPipeline:
    def __init__(self, retriever=None, observations=None, grounder=None):
        self.retriever = retriever if retriever is not None else SeriesRetriever()
        self.observations = (
            observations if observations is not None else ObservationClient()
        )
        self.grounder = grounder if grounder is not None else ClaimGrounder()
        self.verifier = QuantitativeVerifier()

    def analyze(
        self, text: str, *, reference_date=None, time_zone="UTC", now=None
    ) -> AnalysisResponse:
        context = time_context(reference_date, time_zone, now)
        candidates = self.retriever.retrieve(text)
        claim = self.grounder.ground(text, candidates, context=context)
        problem = claim_problem(claim)
        result = (
            abstain(claim, problem)
            if problem
            else self.verifier.verify(claim, self.observations.observations(claim))
        )
        result.selected_series = next(
            (c for c in candidates if c.series_id == claim.series_id), None
        )
        result.grounding = GroundingInfo(
            implementation="rule_baseline", version=PARSER_VERSION,
        )
        applied = next(
            (c.reranking for c in candidates
             if c.reranking and c.reranking.status == "applied"),
            None,
        )
        fallback = any(
            c.reranking and c.reranking.status in {"unavailable", "busy", "failed"}
            for c in candidates
        )
        return AnalysisResponse(
            analysis_id=str(uuid4()),
            execution_mode="live",
            submitted_text=text,
            time_context=context,
            model_version=applied.model_version if applied else None,
            verifier_version=POLICY["version"],
            catalog_version=CATALOG["version"],
            claim_results=[result],
            warnings=(
                [
                    "Candidate reranking was unavailable for this request; the original retrieval order was used."
                ]
                if fallback
                else []
            )
            + [
                "Reviewed comparisons, thresholds and changes use exact dated observations. Relative percent changes require a positive baseline; alternative interpretations must agree. Annual means still require all 12 months and are limited to UNRATE, PAYEMS and CPIAUCSL.",
                "Only reviewed metric phrases and comparison wording are interpreted automatically. Candidate ranking is not a factual verdict or permission to select an unreviewed metric.",
                "Observations are fetched from FRED at analysis time and may reflect revisions. Historical first-release claims are unsupported.",
            ],
        )
