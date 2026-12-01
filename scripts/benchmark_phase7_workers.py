"""Durable-worker timing with recorded outcomes or an explicit bounded live batch.

Run inside the locked API test image with network disabled. Each variant creates
isolated SQLite state, uses real routes, leases and stage publication, and replays
identical recorded source/role outcomes. Provider quality/latency is not measured.
The baseline polling policy is pinned to 06bcd20; no production flags are changed.
--allow-live runs the declared four-session batch with the existing USD ledger.
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from copy import deepcopy
from pathlib import Path
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run(output, variant, *, live=False, ledger_path=None):
    from fastapi.testclient import TestClient

    from antagonist_api.discussion.engine import (
        DiscussionEngine,
        assemble_records,
        effective_request,
    )
    from antagonist_api.jobs.dispatch import reconcile
    from antagonist_api.jobs.repository import TERMINAL, JobRepository
    from antagonist_api.jobs.runtime import StageRunner
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.jobs.storage import SQLiteDocuments
    from antagonist_api.main import create_app
    from antagonist_api.preparation.repository import PreparationRepository
    from antagonist_api.preparation.runtime import PreparationWorker
    from antagonist_contracts import AnalysisResponse

    output.mkdir(parents=True, exist_ok=False)
    live_calls = []
    active_stage = "startup"
    patches = []
    ledger = None
    generator = None
    if live:
        from discussion_validation_budget import BudgetedGenerator, ValidationBudget

        from antagonist_api.discussion.generation import GenerationClient
        from antagonist_api.ere_client import EREClient
        from antagonist_api.extraction.jev_client import JevSession
        from antagonist_api.observations import ObservationClient
        from antagonist_api.retrieval import SeriesRetriever

        ledger = ValidationBudget(ledger_path, require_existing=True)
        (output / "budget-before.json").write_text(json.dumps(ledger.report(), indent=2))

        def tracked(provider, call):
            def invoke(*args, **kwargs):
                prior = [c for p in output.parent.glob("live-*/provider-calls.json")
                         for c in json.loads(p.read_text()) if p.parent != output]
                ceiling = {"jev": 176, "vertex": 8}.get(provider)
                if ceiling and sum(c["provider"] == provider for c in [*prior, *live_calls]) >= ceiling:
                    raise ValueError("Phase 7 provider batch exhausted")
                row = dict(provider=provider, stage=active_stage, status="attempted")
                live_calls.append(row)
                path = output / "provider-calls.json"
                path.write_text(json.dumps(live_calls, indent=2))
                started = monotonic()
                try:
                    value = call(*args, **kwargs)
                    row["status"] = "returned"
                    if isinstance(value, dict) and "usage" in value:
                        row["usage"] = value["usage"]
                    elif provider == "vertex":
                        row["usage"] = value[1]
                    return value
                except Exception as exc:
                    row.update(status="failed", error_type=type(exc).__name__)
                    raise
                finally:
                    row["seconds"] = monotonic()-started
                    path.write_text(json.dumps(live_calls, indent=2))
                    (output / "budget-after.json").write_text(json.dumps(ledger.report(), indent=2))
            return invoke

        for cls, name, label in [(JevSession, "__call__", "jev"), (ObservationClient, "_request", "fred"),
                                 (SeriesRetriever, "retrieve", "rag"), (EREClient, "analyze", "ere")]:
            handle = patch.object(cls, name, tracked(label, getattr(cls, name)))
            handle.start()
            patches.append(handle)
        bounded = BudgetedGenerator(GenerationClient.from_env(), ledger)
        generator = SimpleNamespace(generate=tracked("vertex", bounded.generate))
    evidence = ROOT / "docs/milestones/ms4/evidence/phase6-2026-12-01"
    recorded = json.loads((evidence / "live-application/discussion-combined.json").read_text())["result"]
    sources = {s["source"]["id"]: s for s in recorded["sources"]}
    roles = {r: json.loads((evidence / f"agent-generation-final/{r}.json").read_text())
             for r in ("support", "oppose", "arbiter")}
    claim = json.loads((evidence / "live-application/claim-pce-corrected.json").read_text())["result"]
    # This benchmark includes no external calls. Charge one synthetic reservation
    # per replayed operation so before/after also checks durable usage equality.
    def charge(control):
        cid = control.begin_call("jev", {"jev_calls": 1, "output_tokens": 10})
        control.finish_call(cid, {"output_tokens": 5})

    class Replay:
        def run_stage(self, job, stage, control):
            charge(control)
            if stage.startswith("classify:"):
                source = sources[stage.split(":")[1]]
                value = deepcopy({k: source[k] for k in ("classification", "mentions")})
                for mention in value["mentions"]:
                    mention.update(binding_status="not_attempted", statement_id=None)
                return value
            if stage.startswith("verify:"):
                return deepcopy(sources[stage.split(":")[1]])
            if stage == "assemble":
                return assemble_records(effective_request(job), job["checkpoints"]).model_dump(mode="json")
            return deepcopy(roles[stage])

    state = tempfile.TemporaryDirectory(prefix="phase7-")
    settings = DiscussionSettings(enabled=True, preparation_enabled=True, synthesis_enabled=True,
                                  development_uid="benchmark", sqlite_path=str(Path(state.name) / "state.sqlite3"))
    documents = SQLiteDocuments(settings.sqlite_path)
    repo = JobRepository(documents, settings)
    prep = PreparationRepository(documents)
    runner = StageRunner(repo, DiscussionEngine(generator=generator) if live else Replay())
    app = create_app(discussion_settings=settings, discussion_repository=repo,
                     preparation_enabled=True, preparation_repository=prep)
    result = {"mode": "live providers; real routes/storage/worker" if live else "recorded outcomes; real routes/storage/worker", "variant": variant,
              "baseline_commit": "06bcd20067226560298e2a92f6a8362593bd65bc", "cases": {}}
    with TestClient(app) as api:
        payload = dict(schema_version="discussion-2.0", evidence_first=True,
                       main_post=sources["post"]["source"],
                       comments=[sources[s]["source"] for s in ("a", "b", "c", "d")],
                       focus=dict(text=recorded["target"]["text"], source_id="post", kind="descriptive"),
                       reference_date="2026-12-01", time_zone="UTC")
        started = monotonic()
        created = api.post("/api/v1/discussions", json=payload, headers={"Idempotency-Key": "phase7-discussion"})
        assert created.status_code == 202, created.text
        jid = created.json()["job_id"]
        path = f"/api/v1/discussions/{jid}"
        first_evidence = None
        stages, waits = [], []
        while True:
            job = repo.get(jid)
            if job["status"] in TERMINAL:
                break
            if job["status"] == "waiting":
                # Explicit scripted user action, zero think time; no hidden recovery.
                response = api.post(path + "/preparation", json=dict(kind="continue", expected_revision=job["evidence_revision"]),
                                    headers={"Idempotency-Key": "phase7-continue"})
                assert response.status_code == 202, response.text
                job = repo.get(jid)
            stage = next(s["id"] for s in job["stages"] if s["status"] == "pending")
            active_stage = stage
            stage_start = monotonic()
            assert reconcile(repo, runner=runner) == 1
            stages.append({"stage": stage, "seconds": monotonic() - stage_start})
            visible = api.get(path).json()
            if first_evidence is None and visible.get("result") and any(s.get("analysis") for s in visible["result"]["sources"]):
                first_evidence = monotonic() - started
            if repo.get(jid)["status"] not in TERMINAL and variant == "before":
                sleep(1)
                waits.append(1)
        final = api.get(path).json()
        if not live:
            assert all(s["status"] == "completed" for s in final["stages"]), final["stages"]
        result["cases"]["discussion"] = dict(seconds=monotonic()-started, first_evidence_seconds=first_evidence,
            polling_seconds=sum(waits), stages=stages, status=final["status"], usage=repo.get(jid)["usage"],
            result_sha256=hashlib.sha256(json.dumps(final["result"],sort_keys=True).encode()).hexdigest())
        (output / "discussion.json").write_text(json.dumps(final, indent=2))

        def analyze(text, **kwargs):
            control = kwargs["execution_context"].control
            charge(control)
            assert text == claim["submitted_text"]
            return AnalysisResponse.model_validate(deepcopy(claim))

        worker = PreparationWorker(prep, pipeline=None if live else SimpleNamespace(analyze=analyze), generator=generator)
        started = monotonic()
        created = api.post("/api/v1/preparations", json=dict(source=dict(id="claim",text=claim["submitted_text"]),
            evidence_first=True, reference_date="2026-12-01", time_zone="UTC"), headers={"Idempotency-Key":"phase7-claim"})
        assert created.status_code == 202, created.text
        sid = created.json()["id"]
        active_stage = "claim.initial"
        if variant == "before":
            sleep(2)  # Original local worker waits before its first scan.
        assert worker.run(sid, "benchmark")
        final = api.get(f"/api/v1/preparations/{sid}").json()
        assert final["analysis"] is not None, final
        result["cases"]["claim"] = dict(seconds=monotonic()-started, status=final["status"], usage=final["usage"],
            polling_seconds=2 if variant=="before" else 0,
            result_sha256=hashlib.sha256(json.dumps(final["analysis"],sort_keys=True).encode()).hexdigest())
        (output / "claim.json").write_text(json.dumps(final, indent=2))
        if live:
            path = f"/api/v1/preparations/{sid}"
            response = api.post(path + "/assessment", json=dict(expected_revision=final["revision"]),
                                headers={"Idempotency-Key":"phase7-assessment"})
            assert response.status_code == 202, response.text
            active_stage = "claim.assess"
            if variant == "before":
                sleep(2)
            assert worker.run(sid, "benchmark")
            final = api.get(path).json()
            result["cases"]["claim"]["assessment_status"] = final["assessment"]["status"]
            result["cases"]["claim"]["complete_seconds"] = monotonic()-started
            result["cases"]["claim"]["usage"] = final["usage"]
            (output / "claim-with-assessment.json").write_text(json.dumps(final, indent=2))
    for handle in reversed(patches):
        handle.stop()
    (output / "summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--variant", choices=("before", "after"), required=True)
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--ledger", type=Path)
    args = parser.parse_args()
    os.environ["AUTH_MODE"] = ""
    os.environ["PHASE5_REPORTS_ENABLED"] = "true"
    os.environ["CLAIM_ASSESSMENT_ENABLED"] = "true"
    if args.allow_live and (not args.ledger or os.getenv("K_SERVICE") or args.output.name != "live-"+args.variant):
        parser.error("Use the original populated ledger and live-before/live-after output for this local four-session batch")
    run(args.output, args.variant, live=args.allow_live, ledger_path=args.ledger)
