"""Retrieval -> grounding -> exact observations -> deterministic verification."""

import logging
from time import perf_counter
from uuid import uuid4

from antagonist_api.catalog import CATALOG, POLICY
from antagonist_api.errors import DependencyUnavailable
from antagonist_api.logger import elapsed_ms, text_fields
from antagonist_api.observations import ObservationClient
from antagonist_api.verification.quantitative_verifier import (
    QuantitativeVerifier,
    abstain,
    claim_problem,
)
from antagonist_contracts import AnalysisResponse, GroundingInfo
from antagonist_ml.inference.time_resolution import time_context
from tests.reference.grounding import PARSER_VERSION, ClaimGrounder

from .retrieval import SeriesRetriever

LOGGER = logging.getLogger(__name__)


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
        started = perf_counter()
        timings = {}
        stage = "retrieval"
        try:
            context = time_context(reference_date, time_zone, now)
            candidates = self.retriever.retrieve(text)
            timings["retrieval_ms"] = elapsed_ms(started)
            stage = "grounding"
            claim = self.grounder.ground(text, candidates, context=context)
            problem = claim_problem(claim)
            if problem:
                result = abstain(claim, problem)
            else:
                stage = "observations"
                fetched = perf_counter()
                observations = self.observations.observations(claim)
                timings["observations_ms"] = elapsed_ms(fetched)
                stage = "verification"
                result = self.verifier.verify(claim, observations)
        except DependencyUnavailable:
            LOGGER.warning(
                "analysis_failed",
                extra={
                    **text_fields("claim", text),
                    "stage": stage,
                    "duration_ms": elapsed_ms(started),
                },
            )
            raise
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
        analysis_id = str(uuid4())
        LOGGER.info(
            "analysis_completed",
            extra={
                "analysis_id": analysis_id,
                **text_fields("claim", text),
                "eligibility": result.eligibility,
                "verdict": result.verdict,
                "reason_codes": [reason.code for reason in result.reasons],
                "series_id": claim.series_id,
                "candidate_ids": [c.series_id for c in candidates],
                "observation_count": len(result.observations),
                "reranking_model": applied.model_version if applied else None,
                "reranking_fallback": fallback,
                **timings,
                "duration_ms": elapsed_ms(started),
            },
        )
        return AnalysisResponse(
            analysis_id=analysis_id,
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
