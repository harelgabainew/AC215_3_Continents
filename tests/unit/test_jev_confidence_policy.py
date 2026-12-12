"""Configurable abstention and routing; no external models or observations."""
from contextlib import nullcontext
from copy import deepcopy
from unittest.mock import Mock

import pytest

from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.versioning import runtime_manifest
from antagonist_api.orchestration.argument_pipeline import ArgumentPipeline
from antagonist_ml.inference.confidence import minimum_probability
from antagonist_ml.inference.discussion_classification import classify_source
from tests.argument_helpers import RECORDINGS
from tests.unit.test_discussion_classification_validation import Script, discussion


@pytest.mark.parametrize("value", ["0.5", "-1", "1.1", "NaN", "inf", "", "high"])
def test_invalid_policy_is_rejected(value):
    with pytest.raises(ValueError, match="JEV_MIN_PROBABILITY"):
        minimum_probability({"JEV_MIN_PROBABILITY": value})


def test_default_and_configured_floor_keep_original_probability(monkeypatch):
    monkeypatch.delenv("JEV_MIN_PROBABILITY", raising=False)
    assert minimum_probability() == 0.65
    split = {"c1:classification": {"stance": ("neutral", 0.7)}}
    def classify():
        return classify_source(discussion(), 1, Script({"c1:classification": {"stance": "supports"}}, split))
    assert not any(u["field"] == "classification:stance" for u in classify()["uncertainties"])
    monkeypatch.setenv("JEV_MIN_PROBABILITY", "0.8")
    item = classify()
    assert item["status"] == "partial"
    assert {"field": "classification:stance", "reason": "low_selected_probability", "probability": 0.7} in item["uncertainties"]


def test_policy_changes_invalidate_inflight_configuration():
    settings = DiscussionSettings()
    a, _ = runtime_manifest(settings, {"JEV_MIN_PROBABILITY": "0.65"})
    b, _ = runtime_manifest(settings, {"JEV_MIN_PROBABILITY": "0.8"})
    assert a != b


def test_close_choices_are_not_published_as_confident_labels(monkeypatch):
    from antagonist_api.discussion import engine
    from antagonist_contracts.discussion import DiscussionRequest

    picks = {"stance": "supports", "relevance": "relevant", "type_opinion": "yes", "inflammatory": "insult"}
    split = {"stance": ("neutral", 0.51), "relevance": ("irrelevant", 0.51),
        "type_opinion": ("no", 0.51), "inflammatory": ("none", 0.51)}
    body = discussion()
    item = classify_source(body, 1, Script({"c1:classification": picks}, {"c1:classification": split}))
    monkeypatch.setattr(engine, "classify_source", lambda *_: item)
    monkeypatch.setattr(engine, "VerificationContext", lambda *_: Mock())
    provider = Mock()
    provider.session.return_value = nullcontext(Mock())
    result = engine.DiscussionEngine(classifier_provider=provider).run_stage(
        {"request": DiscussionRequest.model_validate(body).model_dump(mode="json"),
         "time_context": {"reference_date": "2026-12-12", "time_zone": "UTC"}}, "classify:c1", Mock())
    assert result["classification"]["stance"] == "unclear"
    assert result["classification"]["relevance"] == "unclear"
    assert result["classification"]["inflammatory_present"] is None
    assert "opinion" not in result["classification"]["content_types"]
    assert result["classification"]["status"] == "partial"


@pytest.mark.parametrize("field", ["type", "mode", "negated"])
def test_uncertain_empirical_routing_abstains_before_retrieval(field):
    raw = deepcopy(next(v["prediction"] for v in RECORDINGS["graphs"].values()
        if len(v["prediction"]["statements"]) == 1
        and v["prediction"]["statements"][0]["statement_type"] == "historical_numeric"))
    raw["schema_version"] = "argument-1.0"
    cid = raw["statements"][0]["id"]
    raw["uncertainties"] = [f"attributes_{cid}:{cid}_{field}"]
    provider = Mock()
    provider.session.return_value = nullcontext(Mock(side_effect=AssertionError("Unexpected model call")))
    retrieval, observations = Mock(), Mock()
    pipeline = ArgumentPipeline(provider=provider, extractor=lambda *_: raw,
        retriever=retrieval, observations=observations)
    result = pipeline.analyze(raw["submitted_text"])
    assert not result.claim_results
    assert result.executions[0].status == "needs_clarification"
    retrieval.retrieve.assert_not_called()
    observations.observations.assert_not_called()


@pytest.mark.parametrize("kind", ["non_quantitative", "forecast", "unknown"])
def test_non_empirical_statements_never_receive_numerical_verdicts(kind):
    raw = deepcopy(next(v["prediction"] for v in RECORDINGS["graphs"].values()
        if len(v["prediction"]["statements"]) == 1))
    raw["schema_version"] = "argument-1.0"
    raw["statements"][0]["statement_type"] = kind
    provider = Mock()
    provider.session.return_value = nullcontext(Mock(side_effect=AssertionError("Unexpected model call")))
    retrieval, observations = Mock(), Mock()
    result = ArgumentPipeline(provider=provider, extractor=lambda *_: raw,
        retriever=retrieval, observations=observations).analyze(raw["submitted_text"])
    assert not result.claim_results
    assert result.executions[0].status == "skipped"
    retrieval.retrieve.assert_not_called()
    observations.observations.assert_not_called()
