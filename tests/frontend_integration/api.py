"""Test-only HTTP API: production pipeline, deterministic external dependencies.

This module is only copied into the API's tests image, never its runtime image.
No production environment switch or fallback can activate these sources.
"""

from antagonist_api.main import create_app
from antagonist_contracts import Observation, SeriesCandidate
from tests.reference.analysis_pipeline import AnalysisPipeline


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
from tests.frontend_integration.discussion_fixture import attach_worker
from tests.frontend_integration.discussion_fixture import (
    repository as discussion_repository,
)
from tests.frontend_integration.discussion_fixture import (
    settings as discussion_settings,
)

app = create_app(AnalysisPipeline(retriever=sources, observations=sources), discussion_settings=discussion_settings, discussion_repository=discussion_repository)

# Argument cases exercise the NEW production pipeline with recorded external
# model/RAG/FRED responses. Existing MS2 browser cases remain reference regressions.
from pytest import MonkeyPatch

from antagonist_api.ere_client import EREClient
from tests.argument_helpers import RECORDINGS, replay_pipeline
from tests.integration.test_argument_ere import ere_pipeline

reference_pipeline = app.state.pipeline


class BrowserPipeline:
    def analyze(self, text, **kwargs):
        # An explicit test-only scenario, using actual API -> ERE HTTP. The
        # module and controlled sources are absent from both runtime images.
        ere, ere_text = ere_pipeline(ere_client=EREClient("http://ere:8003"))
        if text == ere_text:
            return ere.analyze(text, **kwargs)
        model, model_text = ere_pipeline(
            ere_client=EREClient("http://ere:8003", model_context=True),
            predictor_id="RSAFS", target_id="INDPRO", inference_kind="unspecified",
        )
        if text == model_text:
            return model.analyze(text, **kwargs)
        for predictor in ("RSAFS", "PCE"):
            live, live_text = ere_pipeline(
                ere_client=EREClient("http://ere:8003", on_demand=True),
                predictor_id=predictor, inference_kind="unspecified",
            )
            if text == live_text:
                return live.analyze(text, **kwargs)
        case = next((key for key,row in RECORDINGS['graphs'].items()
                     if row['prediction']['submitted_text']==text), None)
        if case is None:
            return reference_pipeline.analyze(text, **kwargs)
        with MonkeyPatch.context() as patch:
            pipeline,_=replay_pipeline(case,patch)
            return pipeline.analyze(text, reference_date='2026-10-18')


app.state.pipeline = BrowserPipeline()
attach_worker(app)
