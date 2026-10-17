"""Test-only HTTP API: production pipeline, deterministic external dependencies.

This module is only copied into the API's tests image, never its runtime image.
No production environment switch or fallback can activate these sources.
"""

from antagonist_contracts import Observation, SeriesCandidate
from antagonist_api.main import create_app
from antagonist_api.orchestration.analysis_pipeline import AnalysisPipeline


class TestSources:
    def retrieve(self, _text):
        return [
            SeriesCandidate(
                series_id="UNRATE",
                title="Unemployment Rate",
                units="Percent",
                frequency="Monthly",
                seasonal_adjustment="Seasonally Adjusted",
                provider="Synthetic integration fixture",
                chunk_id="UNRATE",
                score=0.2,
                score_type="synthetic test score",
                embedding_revision="test-only",
                source_url="https://fred.stlouisfed.org/series/UNRATE",
            )
        ]

    def observations(self, _claim):
        return [
            Observation(
                observation_id=f"integration-{date}",
                series_id="UNRATE",
                date=date,
                value=value,
                units="Percent",
                source="Synthetic integration fixture",
                provider="Test fixture",
                acquired_at="2026-10-17T00:00:00Z",
                realtime_start="2026-10-17",
                realtime_end="2026-10-17",
                frequency="Monthly",
                seasonal_adjustment="Seasonally Adjusted",
                geography="United States",
            )
            for date, value in [("2024-05-01", "3.9"), ("2024-06-01", "4.1")]
        ]


sources = TestSources()
app = create_app(AnalysisPipeline(retriever=sources, observations=sources))
