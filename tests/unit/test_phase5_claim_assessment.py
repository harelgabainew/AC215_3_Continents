# Claim assessment route is explicit, idempotent and keeps evidence.
"""Durable Claim assessment routes/worker: no provider work in HTTP handlers."""

from copy import deepcopy

import pytest

from antagonist_api.preparation.repository import PreparationError
from antagonist_api.preparation.runtime import public
from tests.unit.test_claim_evidence_recovery import setup
from tests.unit.test_discussion_domain import Generator


def output():
    return dict(headline=dict(text="Facts checked; the connection remains unassessed.", citation_ids=["analysis"]), sentences=[dict(text="The submitted argument contains independently checked factual premises.", citation_ids=["source"]),
        dict(text="The factual results do not establish a causal connection.", citation_ids=["analysis"])])


def test_assessment_is_explicit_idempotent_and_preserves_evidence(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAIM_ASSESSMENT_ENABLED", "true")
    repo, api, sid, worker, _, calls = setup(tmp_path, complete=True)
    baseline = deepcopy(repo.get(sid, "harel")["analysis"])
    worker.generator = Generator(output())
    path = f"/api/v1/preparations/{sid}/assessment"
    headers = {"Idempotency-Key": "assessment-test"}
    for _ in range(2):
        reply = api.post(path, json=dict(expected_revision=0), headers=headers)
        assert reply.status_code == 202 and reply.json()["work"] == "assess"
    assert repo.get(sid, "harel")["usage"] == {}
    assert worker.run(sid, "harel")
    final = public(repo.get(sid, "harel"))
    assert final.assessment.status == "completed"
    assert final.analysis.model_dump(mode="json") == baseline
    assert not worker.run(sid, "harel")
    assert api.post(path, json=dict(expected_revision=0), headers=headers).json()["assessment"] == final.assessment.model_dump(mode="json")
    assert calls == ["initial"]
    with pytest.raises(PreparationError, match="NOT_FOUND"):
        repo.start_assessment(sid, "other", 0, "assessment-test")


def test_recovery_invalidates_assessment_not_completed_facts(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAIM_ASSESSMENT_ENABLED", "true")
    repo, _, sid, worker, _, _ = setup(tmp_path)
    before = deepcopy(repo.get(sid, "harel")["analysis"])
    worker.generator = Generator(output())
    repo.start_assessment(sid, "harel", 0, "assessment-test")
    assert worker.run(sid, "harel")
    repo.start_recovery(sid, "harel", 0, "Clarify the remaining measure.", "recovery-test")
    value = repo.get(sid, "harel")
    assert value["assessment"] is None and value["analysis"] == before
    with pytest.raises(PreparationError, match="STALE_REVISION"):
        repo.start_assessment(sid, "harel", 0, "assessment-stale")


@pytest.mark.parametrize("cancel", [True, False])
def test_cancel_or_rejected_prose_retains_baseline(tmp_path, monkeypatch, cancel):
    monkeypatch.setenv("CLAIM_ASSESSMENT_ENABLED", "true")
    repo, _, sid, worker, _, _ = setup(tmp_path, complete=True)
    before = deepcopy(repo.get(sid, "harel")["analysis"])
    repo.start_assessment(sid, "harel", 0, "assessment-test")
    if cancel:
        repo.cancel(sid, "harel", 0)
    else:
        worker.generator = Generator(dict(sentences=[dict(text="Invented.", citation_ids=["missing"])] * 2))
        assert worker.run(sid, "harel")
    value = public(repo.get(sid, "harel"))
    assert value.assessment.status in {"unavailable", "rejected"}
    assert not value.assessment.sentences and value.analysis.model_dump(mode="json") == before


def test_recovery_reserves_final_generation_call_for_assessment(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAIM_ASSESSMENT_ENABLED", "true")
    repo, _, sid, _, _, _ = setup(tmp_path)
    repo.start_recovery(sid, "harel", 0, "", "recovery-budget")
    lease = repo.claim(sid, "harel", 1)
    repo.account(sid, "harel", 1, lease["token"], {"generation_calls": 7}, provider="generation")
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(sid, "harel", 1, lease["token"], {"generation_calls": 1}, provider="generation")
    repo.cancel(sid, "harel", 1)
    repo.start_assessment(sid, "harel", 1, "assessment-budget")
    assessment_lease = repo.claim(sid, "harel", 1)
    repo.account(sid, "harel", 1, assessment_lease["token"], {"generation_calls": 1}, provider="generation")
    assert repo.get(sid, "harel")["usage"]["generation_calls"] == 8
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(sid, "harel", 1, assessment_lease["token"], {"generation_calls": 1}, provider="generation")
