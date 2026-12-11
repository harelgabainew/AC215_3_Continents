# Trace export strips text, URLs and secrets.
"""Adversarial metadata export: no source labels, prose, URLs or secret strings."""
import json
from copy import deepcopy

import pytest

from antagonist_api.jobs.repository import JobRepository
from antagonist_api.jobs.settings import DiscussionSettings
from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_contracts import (
    DiscussionRequest,
    DiscussionResult,
    DiscussionSourceRecord,
    DiscussionTarget,
)
from scripts.export_discussion_trace import (
    MAX_INPUT_BYTES,
    export_trace,
    load_json,
    main,
)

PRIVATE = "PRIVATE_MARKER_alice_token_123"


@pytest.fixture
def receipt(tmp_path):
    request = DiscussionRequest(main_post={"id": PRIVATE, "author": PRIVATE,
        "text": f'<script>{PRIVATE}</script> https://private.example/{PRIVATE}'})
    settings = DiscussionSettings(enabled=True, development_uid="test", sqlite_path=str(tmp_path / "jobs.sqlite"))
    repo = JobRepository(SQLiteDocuments(settings.sqlite_path), settings)
    job = repo.create(PRIVATE, request, "export-request-1").model_dump(mode="json")
    record = DiscussionSourceRecord(source=request.main_post, status="completed", classification={"status": "complete"},
        error_code=PRIVATE, analysis={"schema_version": "0.10.0", "analysis_id": PRIVATE,
            "execution_mode": "live", "submitted_text": request.main_post.text, "model_version": PRIVATE,
            "claim_results": [{"claim": {"claim_id": PRIVATE, "claim_text": PRIVATE, "metric": PRIVATE,
                "series_id": "UNRATE", "period_a": "2020-01-01", "period_b": PRIVATE,
                "unit": PRIVATE, "parser_version": PRIVATE}, "eligibility": "in_scope", "verdict": "SUPPORTED",
                "explanation": PRIVATE, "observations": [{"observation_id": PRIVATE, "series_id": PRIVATE,
                    "date": "2020-01-01", "value": "5", "units": PRIVATE, "source": PRIVATE,
                    "provider": PRIVATE, "source_url": f"https://private.example/{PRIVATE}",
                    "acquired_at": "2026-11-21T00:00:00Z"}]}], "warnings": [PRIVATE]})
    result = DiscussionResult(target=DiscussionTarget(source_id=PRIVATE, author=PRIVATE, text=request.main_post.text),
                              sources=[record], evidence_revision=PRIVATE, warnings=[PRIVATE])
    for name in ("support", "oppose", "arbiter"):
        role = getattr(result.roles, name)
        role.status, role.model, role.prompt_version, role.error_code = "unavailable", PRIVATE, PRIVATE, PRIVATE
        role.input_tokens, role.output_tokens = 10, 5
    job.update(status="partial", result=result.model_dump(mode="json"), warnings=[PRIVATE], error_code=PRIVATE)
    for stage in job["stages"]:
        stage.update(status="completed", attempts=1, error_code=PRIVATE)
    return job


def test_positive_allowlist_redacts_free_text_and_user_controlled_identifiers(receipt):
    trace = export_trace(receipt)
    raw = json.dumps(trace)
    for forbidden in (PRIVATE, "<script>", "private.example", "claim_text", "source_url", "citation_ids", "author"):
        assert forbidden not in raw
    assert trace["sources"][0]["source_id"] == "source_1"
    assert trace["stages"][0]["source_id"] == "source_1"
    claim = trace["sources"][0]["claims"][0]
    assert claim["series_ids"] == ["UNRATE"] and claim["unknown_series_count"] == 1
    assert claim["period_a"] == "2020-01-01" and claim["period_b"] is None
    assert claim["verdict"] == "SUPPORTED" and claim["binding_status"] == "unbound"
    assert trace["usage"] == {"scope": "reported_role_tokens_only", "input_tokens": 30, "output_tokens": 15}
    assert trace["roles"][0]["model"]["known_model"] is None
    assert len(trace["roles"][0]["model"]["sha256"]) == 64
    receipt["result"]["roles"]["support"]["error_code"] = "generation_http_400"
    assert export_trace(receipt)["roles"][0]["error"]["value"] == "generation_http_400"


def test_completed_narrative_and_citations_are_never_exported(receipt):
    data = deepcopy(receipt)
    sid = data["request"]["main_post"]["id"]
    data["result"]["citations"] = [{"id": PRIVATE, "kind": "source", "source_id": sid, "label": PRIVATE}]
    narrative = {"text": PRIVATE, "citation_ids": [PRIVATE]}
    data["result"]["roles"]["support"].update(status="completed", model="gemini-3.8-flash", error_code=None,
        evidence_revision=PRIVATE, summary=[narrative], conclusion=[narrative],
        contributions=[{"source_id": sid, "summary": narrative, "assessment": narrative}])
    trace = export_trace(data)
    assert PRIVATE not in json.dumps(trace)
    assert trace["roles"][0]["model"]["known_model"] == "gemini-3.8-flash"


def test_cli_preserves_input_existing_output_and_sanitizes_invalid_json(tmp_path, receipt, capsys):
    source, output = tmp_path / "job.json", tmp_path / "trace.json"
    original = json.dumps(receipt)
    source.write_text(original, encoding="utf-8")
    assert main([str(source), "--output", str(output)]) == 0
    assert source.read_text(encoding="utf-8") == original
    saved = output.read_bytes()
    assert main([str(source), "--output", str(output)]) == 2
    assert output.read_bytes() == saved
    assert main([str(source), "--output", str(source)]) == 2
    assert source.read_text(encoding="utf-8") == original
    source.write_text(json.dumps({"authorization": PRIVATE}), encoding="utf-8")
    assert main([str(source), "--output", str(tmp_path / "invalid.json")]) == 2
    captured = capsys.readouterr()
    assert PRIVATE not in captured.out + captured.err
    assert not (tmp_path / "invalid.json").exists()


@pytest.mark.parametrize("payload", [b'{"status":1,"status":2}', b'{"value":NaN}', b" " * (MAX_INPUT_BYTES + 1)],
                         ids=["duplicate-key", "nonfinite-number", "oversized"])
def test_noncanonical_and_oversized_inputs_are_rejected(payload):
    with pytest.raises(ValueError):
        load_json(payload)
