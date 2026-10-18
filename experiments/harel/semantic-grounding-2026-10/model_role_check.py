"""Isolate old-model effects using actual retrieval, embeddings and FRED evidence.

Run inside the existing API container via stdin. Creates only in-memory pipeline
variants; does not change the serving process, environment or configuration.
"""

from copy import deepcopy
import json

from antagonist_api.orchestration.analysis_pipeline import AnalysisPipeline
from antagonist_api.observations import ObservationClient
from antagonist_api.retrieval import SeriesRetriever
from antagonist_ml.inference.grounding import ClaimGrounder
from antagonist_ml.periods import observation_groups


class RecordedRetrieval:
    def __init__(self):
        self.client, self.records = SeriesRetriever(), {}

    def retrieve(self, text, top_k=5):
        key = text, top_k
        if key not in self.records:
            self.records[key] = self.client.retrieve(text, top_k)
        return deepcopy(self.records[key])


class RecordedObservations:
    def __init__(self):
        self.client, self.records = ObservationClient(), {}

    def observations(self, claim):
        key = claim.series_id, tuple(tuple(group) for group in observation_groups(claim))
        if key not in self.records:
            self.records[key] = self.client.observations(claim)
        return deepcopy(self.records[key])


def stable(value):
    if isinstance(value, dict):
        return {key: stable(item) for key, item in value.items() if key not in {"analysis_id", "analyzed_at", "acquired_at"}}
    if isinstance(value, list):
        return [stable(item) for item in value]
    return value


def run():
    retrieval, observations = RecordedRetrieval(), RecordedObservations()
    current = AnalysisPipeline(retriever=retrieval, observations=observations)
    assert current.grounder.selector is not None and current.verdict_model is not None
    without_verdict = AnalysisPipeline(retriever=retrieval, observations=observations, grounder=current.grounder)
    without_verdict.verdict_model = None
    rules = AnalysisPipeline(retriever=retrieval, observations=observations, grounder=ClaimGrounder())
    rules.verdict_model = None
    claims = [
        "U.S. overall civilian jobless rate increased from May 2024 to June 2024.",
        "U.S. unemployment rate increased from May 2024 to June 2024.",
        "UNRATE increased from May 2024 to June 2024.",
    ]
    results, raw = [], []
    for text in claims:
        outputs = {name: pipeline.analyze(text, reference_date="2026-10-18", time_zone="UTC").model_dump(mode="json") for name, pipeline in [("current", current), ("without_verdict_model", without_verdict), ("without_both_models", rules)]}
        a = stable(outputs["current"]["claim_results"][0])
        b = stable(outputs["without_verdict_model"]["claim_results"][0])
        a.pop("verdict_model", None)
        b.pop("verdict_model", None)
        assert a == b, "Removing only shadow verdict model changed the authoritative result"
        details = {}
        for name, output in outputs.items():
            result = output["claim_results"][0]
            details[name] = {"series": result["claim"]["series_id"], "verdict": result["verdict"], "eligibility": result["eligibility"], "unresolved": result["claim"]["unresolved_fields"], "grounding": result["grounding"], "shadow_prediction": result.get("verdict_model")}
        results.append({"text": text, "shadow_verdict_removal_preserves_authoritative_result": True, "variants": details})
        raw.append({"text": text, "outputs": outputs})
    return {
        "scope": "Three live-source examples with in-memory model ablations; fixed reference date; numerical evidence reused unchanged across variants",
        "selector_version": current.grounder.selector.version,
        "verdict_model_version": current.verdict_model.version,
        "unique_retrieval_queries": len(retrieval.records),
        "unique_observation_requests": len(observations.records),
        "results": results, "raw": raw,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
