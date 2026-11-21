"""Revalidate saved provider outputs through the final production role boundary.

Run with the API component's locked environment. No model/provider is called.
The historical jobs and their other role results are never rewritten.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from time import sleep
from unittest.mock import patch

OUTPUT = Path(__file__).resolve().parent
EVIDENCE = OUTPUT.parent
ROOT = EVIDENCE.parents[4]
for source_path in (ROOT / "services/api/src", ROOT / "packages/contracts/src"):
    sys.path.insert(0, str(source_path))
from antagonist_contracts.discussion import DiscussionJob
from antagonist_api.discussion.generation import generate_role, PROMPT_VERSION


CASES = [
    ("descriptive_followup", "docker-live-06", "5290d6a3135af48e1249952754033917"),
    ("broader_conclusion", "docker-live-05", "56da44e921e1bbe18b74781f8bd423d7"),
    ("normative_priority", "docker-live-05", "9a4580e2eb72a3f88ac8adfa3140311f"),
    ("ere_causal_question", "docker-live-05", "f118656446810a217b2c49e68745b62f"),
]
PRODUCTION = [
    "services/api/src/antagonist_api/discussion/generation.py",
    "packages/contracts/src/antagonist_contracts/discussion.py",
    "packages/contracts/src/antagonist_contracts/models.py",
]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    # The evaluation worker may still refresh identical terminal captures.
    for attempt in range(10):
        data = path.read_bytes()
        try:
            return json.loads(data), digest(data)
        except json.JSONDecodeError:
            if attempt == 9:
                raise
            sleep(0.02)


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


class NoProviderControl:
    def __getattr__(self, name):
        raise AssertionError(f"Offline replay must not use provider control: {name}")


class RecordedGenerator:
    def __init__(self, capture, record, role):
        self.capture, self.record, self.role = capture, record, role
        self.calls = 0

    def generate(self, messages, schema, control):
        self.calls += 1
        assert self.calls == 1
        payload = json.loads(messages[1]["content"])
        original = json.loads(self.capture["messages"][1]["content"])
        assert payload["role"] == original["role"] == self.role
        assert payload["evidence"]["evidence_revision"] == original["evidence"]["evidence_revision"] == self.record.evidence_revision
        assert payload["evidence"]["target"] == original["evidence"]["target"]
        assert [s["source"] for s in payload["evidence"]["sources"]] == [s["source"] for s in original["evidence"]["sources"]]
        if self.role == "arbiter":
            # Preserve actual recorded support/oppose, not replay replacements.
            assert payload["case_outputs"] == original["case_outputs"]
        return deepcopy(self.capture["raw"]), deepcopy(self.capture["receipt"])


def authority_proof(record, role):
    if role not in {"support", "arbiter"}:
        return None
    original = getattr(record.roles, role)
    narrative = original.contributions[3].assessment if role == "support" else original.conclusion[1]
    registry = {citation.id: citation for citation in record.citations}
    sources = {source.source.id: source for source in record.sources}
    references = []
    for cid in narrative.citation_ids:
        citation = registry[cid]
        source = sources[citation.source_id]
        results = source.analysis.claim_results if source.analysis else []
        result = next((r for r in results if r.claim.claim_id == citation.statement_id), None)
        references.append({"id": cid, "kind": citation.kind, "source_id": citation.source_id,
                           "has_cited_checked_observations": bool(result and result.observations and result.verdict in {"SUPPORTED", "REFUTED"})})
    return {"json_pointer": "/result/roles/support/contributions/3/assessment" if role == "support" else "/result/roles/arbiter/conclusion/1",
            "text": narrative.text, "citations": references, "missing_checked_reference": "claim:post:C1"}


def main():
    if (OUTPUT / "results.json").exists():
        raise SystemExit("Replay evidence already exists; preserve it and use a new output directory for a new run.")
    hashes = {path: digest((ROOT / path).read_bytes()) for path in PRODUCTION}
    entries, input_hashes = [], {}
    # Defense in depth: accidentally invoking an HTTP/provider path fails locally.
    with patch("socket.socket.connect", side_effect=AssertionError("Network disabled for offline replay")), \
         patch("socket.socket.connect_ex", side_effect=AssertionError("Network disabled for offline replay")), \
         patch("httpx.Client.send", side_effect=AssertionError("HTTP disabled for offline replay")), \
         patch("httpx.AsyncClient.send", side_effect=AssertionError("HTTP disabled for offline replay")):
        for case, directory, job_id in CASES:
            path = EVIDENCE / directory / (job_id + ".json")
            raw_job, job_hash = read_json(path)
            input_hashes[str(path.relative_to(EVIDENCE))] = job_hash
            job = DiscussionJob.model_validate(raw_job)
            assert job.status in {"completed", "partial"} and job.result is not None
            captures = {}
            for candidate in (EVIDENCE / directory).glob("generation-*.json"):
                capture, capture_hash = read_json(candidate)
                payload = json.loads(capture["messages"][1]["content"])
                if payload["evidence"]["evidence_revision"] == job.result.evidence_revision:
                    assert payload["role"] not in captures
                    captures[payload["role"]] = (candidate, capture, capture_hash)
            assert set(captures) == {"support", "oppose", "arbiter"}
            for role in ("support", "oppose", "arbiter"):
                candidate, capture, capture_hash = captures[role]
                assert capture["status"] == "provider_completed"
                input_hashes[str(candidate.relative_to(EVIDENCE))] = capture_hash
                original = getattr(job.result.roles, role)
                assert original.status == "completed"
                for field in ("summary", "contributions", "conclusion"):
                    assert original.model_dump(mode="json")[field] == capture["raw"][field]
                generator = RecordedGenerator(capture, job.result, role)
                result = generate_role(job.result, role, generator, NoProviderControl())
                assert generator.calls == 1
                changed = (original.status, original.error_code) != (result.status, result.error_code)
                entry = {"case": case, "job_id": job_id, "role": role,
                         "source_job": str(path.relative_to(EVIDENCE)), "source_job_sha256": job_hash,
                         "source_capture": str(candidate.relative_to(EVIDENCE)), "source_capture_sha256": capture_hash,
                         "evidence_revision": job.result.evidence_revision,
                         "original_status": original.status, "original_error_code": original.error_code,
                         "replay_status": result.status, "replay_error_code": result.error_code,
                         "status_changed": changed, "recorded_provider_receipt": capture["receipt"],
                         "replay_role": result.model_dump(mode="json")}
                if case == "descriptive_followup" and role in {"support", "arbiter"}:
                    assert result.status == "rejected" and result.error_code == "uncited_observation_authority_rejected"
                    entry["authority_proof"] = authority_proof(job.result, role)
                    assert not result.summary and not result.contributions and not result.conclusion
                else:
                    assert result.status == "completed" and result.error_code is None
                    for field in ("summary", "contributions", "conclusion"):
                        assert result.model_dump(mode="json")[field] == capture["raw"][field]
                entries.append(entry)
    assert hashes == {path: digest((ROOT / path).read_bytes()) for path in PRODUCTION}, "Production source changed during replay"
    for path, expected in input_hashes.items():
        _, actual = read_json(EVIDENCE / path)
        assert actual == expected, "Historical evidence changed during replay"
    report = {"evidence_class": "offline recorded-provider role validation replay",
              "provider_calls": 0, "network_disabled": True, "historical_inputs_unchanged": True,
              "whole_job_reexecuted": False, "other_roles": "original recorded roles retained, including for arbiter input",
              "prompt_version": PROMPT_VERSION, "production_source_sha256": hashes,
              "replay_script_sha256": digest(Path(__file__).read_bytes()),
              "reviewed_jobs": len(CASES), "reviewed_role_outputs": len(entries),
              "completed": sum(e["replay_status"] == "completed" for e in entries),
              "rejected": sum(e["replay_status"] == "rejected" for e in entries),
              "changed": sum(e["status_changed"] for e in entries), "entries": entries}
    save(OUTPUT / "results.json", report)
    print(json.dumps({key: report[key] for key in ("provider_calls", "reviewed_jobs", "reviewed_role_outputs", "completed", "rejected", "changed")}))


if __name__ == "__main__":
    main()
