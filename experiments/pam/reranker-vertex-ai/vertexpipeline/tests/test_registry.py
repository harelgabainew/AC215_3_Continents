"""Mock the Vertex Model Registry API. No registry or endpoint is created."""

import pytest

from reranker_pipeline_steps import common, registry

JOB = "projects/p/locations/us-central1/pipelineJobs/full-1"
ARTIFACT = "gs://bucket/release"
SHA = "f" * 64


@pytest.mark.parametrize("first", [True, False])
def test_registration_is_content_addressed_and_reusable(monkeypatch, first):
    calls = []
    registered = {}

    def api(url, body=None):
        assert url.startswith("https://us-central1-aiplatform.googleapis.com/v1/projects/p/locations/us-central1/")
        if url.endswith("/models:upload"):
            calls.append(body)
            assert "artifactUri" not in body["model"] and "containerSpec" not in body["model"]
            registered.update(body["model"], versionId="3")
            return {"name": "projects/p/locations/us-central1/operations/123"}
        if url.endswith("/operations/123"):
            return {"done": True}
        if url.endswith("/models/antagonist-reranker"):
            return None if first else {"name": "existing"}
        assert url.endswith("/models/antagonist-reranker@release-" + SHA[:32])
        return registered or None

    monkeypatch.setattr(registry, "request", api)
    monkeypatch.setattr(registry.time, "sleep", lambda _: None)
    result = registry.register(JOB, ARTIFACT, SHA)
    assert result["version_id"] == "3"
    assert registry.register(JOB, ARTIFACT, SHA) == result
    assert len(calls) == 1
    assert ("modelId" in calls[0]) == first
    assert ("parentModel" in calls[0]) != first
    assert ARTIFACT in registered["versionDescription"] and SHA in registered["versionDescription"]


def test_alias_collision_blocks_publication(monkeypatch):
    monkeypatch.setattr(registry, "request", lambda url: {"versionDescription": "other", "versionId": "1"})
    with pytest.raises(common.StepError, match="does not match"):
        registry.register(JOB, ARTIFACT, SHA)


def test_failed_operation_blocks_publication(monkeypatch):
    monkeypatch.setattr(registry, "request", lambda url, body=None: {"done": True, "error": {"code": 403}} if body else None)
    with pytest.raises(common.StepError, match="registration failed"):
        registry.register(JOB, ARTIFACT, SHA)


def test_invalid_job_resource_never_sends_credentials(monkeypatch):
    monkeypatch.setattr(registry, "request", lambda *a: pytest.fail("invalid destination"))
    with pytest.raises(common.StepError):
        registry.register("not-a-resource", ARTIFACT, SHA)
