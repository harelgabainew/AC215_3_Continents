"""Explicit, budgeted development evaluation of production discussion components.

Use the API component environment. --worker instruments the production local
stage runner for a separate real API/frontend Docker run. --cases uses the real
FastAPI routes via TestClient, not a network/browser. Neither is cloud evidence.
Only case.input reaches the engine; evaluation labels are never forwarded.
"""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

from discussion_validation_budget import ValidationBudget, BudgetedGenerator


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def load_cases(path, selected):
    document = json.loads(path.read_text(encoding="utf-8"))
    cases = document["cases"]
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)) or not set(selected) <= set(ids):
        raise ValueError("Case IDs must be unique and selected cases must exist")
    # Explicit whitelist. No expectations/labels enter production requests.
    return document, [{"id": c["id"], "input": c["input"]} for c in cases if not selected or c["id"] in selected]


def summarize(job):
    result = job.get("result") or {}
    sources = result.get("sources", [])
    return {"job_id": job["job_id"], "status": job["status"], "error_code": job.get("error_code"),
        "source_count": len(sources), "target_kind": result.get("target", {}).get("kind"),
        "sources": [{"id": s["source"]["id"], "status": s["status"], "error_code": s.get("error_code"),
            "classification": s["classification"],
            "bindings": [m["binding_status"] for m in s["mentions"]],
            "verdicts": [r["verdict"] for r in (s.get("analysis") or {}).get("claim_results", [])],
            "relationships": [{k: r.get(k) for k in ("gate", "ere_status", "ere_code")} for r in (s.get("analysis") or {}).get("relationships", [])]}
            for s in sources],
        "roles": {name: {k: role.get(k) for k in ("status", "error_code", "model", "input_tokens", "output_tokens", "semantic_status")}
                  for name, role in result.get("roles", {}).items()},
        "usage": job.get("usage", {}), "stages": job["stages"]}


class RecordingGenerator:
    """Evaluation-only raw evidence capture; never installed in normal workers."""
    def __init__(self, generator, directory):
        self.generator, self.directory = generator, directory

    def generate(self, messages, schema, control):
        path = self.directory / ("generation-" + uuid4().hex + ".json")
        evidence = {"messages": messages, "schema": schema, "status": "started"}
        diagnostics = []
        save(path, evidence)
        try:
            raw, receipt = self.generator.generate(messages, schema, control, diagnostic_observer=diagnostics.append)
        except Exception as exc:
            from antagonist_api.discussion.generation import GenerationError
            evidence.update(status="failed", error_code=str(exc) if isinstance(exc, GenerationError) else type(exc).__name__)
            if diagnostics:
                evidence["provider_diagnostics"] = diagnostics
            save(path, evidence)
            raise
        evidence.update(status="provider_completed", raw=raw, receipt=receipt)
        save(path, evidence)
        return raw, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--cases", type=Path)
    mode.add_argument("--worker", action="store_true")
    parser.add_argument("--case", action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--budget-ledger", type=Path, required=True)
    parser.add_argument("--continuation-policy", type=Path,
                        help="Audited local-only daily allowance; requires the existing worker store and USD ledger")
    parser.add_argument("--allow-live", action="store_true")
    args = parser.parse_args()
    if not args.allow_live:
        parser.error("Real Jev/FRED/Vertex calls require explicit --allow-live")
    from antagonist_api.discussion.engine import DiscussionEngine
    from antagonist_api.discussion.generation import GenerationClient
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.jobs.repository import TERMINAL, public
    from antagonist_api.jobs.runtime import StageRunner, repository_from_settings
    from antagonist_api.jobs.dispatch import reconcile
    from antagonist_api.logger import setup_logging
    settings = DiscussionSettings.from_env()
    policy = None
    if args.continuation_policy:
        if not args.worker or not args.budget_ledger.is_file() or not Path(settings.sqlite_path).is_file():
            parser.error("Continuation requires --worker and the existing job database and USD ledger")
        from antagonist_api.jobs.validation_budget import ValidationBudgetPolicy
        policy = ValidationBudgetPolicy(json.loads(args.continuation_policy.read_text(encoding="utf-8")))
        policy.validate_settings(settings)
    if settings.store != "sqlite" or not settings.development_uid or not settings.enabled or not settings.synthesis_enabled:
        parser.error("Evaluation requires explicitly enabled local SQLite discussion/synthesis with a development UID")
    if os.getenv("K_SERVICE"):
        parser.error("This local validation harness is not a Cloud Run entrypoint")
    generator = GenerationClient.from_env()
    ledger = ValidationBudget(args.budget_ledger, require_existing=policy is not None)
    if policy is not None and len(ledger.report()["calls"]) < policy.value["before"]["usage"]["generation_calls"]:
        parser.error("The USD ledger does not preserve the prior generation attempts")
    generator = BudgetedGenerator(generator, ledger)
    args.output.mkdir(parents=True, exist_ok=False)
    generator = RecordingGenerator(generator, args.output)
    if not args.worker:
        settings = replace(settings, sqlite_path=str(args.output / "jobs.sqlite3"))
    repository = repository_from_settings(settings, budget_policy=policy)
    policy_audit = policy.install(repository) if policy is not None else None
    runner = StageRunner(repository, DiscussionEngine(generator=generator))
    save(args.output / "manifest.json", {"started_at": datetime.now(timezone.utc).isoformat(),
        "evidence_class": "real-provider local Docker API/worker" if args.worker else "real-provider local FastAPI TestClient",
        "configuration_revision": repository.configuration_revision, "runtime_manifest": repository.manifest,
        "evaluation_only": True, "independent_acceptance": False,
        "provider": "vertex", "model": "gemini-3.8-flash", "budget_ledger": args.budget_ledger.name})
    if policy_audit is not None:
        save(args.output / "validation-budget-policy.json", policy_audit)
        manifest = json.loads((args.output / "manifest.json").read_text(encoding="utf-8"))
        manifest["validation_budget_policy"] = policy_audit
        manifest["validation_budget_policy_history"] = repository.documents.read("admission").get("validation_budget_policy_history", [])
        manifest["budget_at_start"] = ledger.report()
        save(args.output / "manifest.json", manifest)
    setup_logging("discussion-evaluation")

    def capture(job_id):
        job = repository.get(job_id)
        save(args.output / (job_id + ".json"), public(job).model_dump(mode="json"))
        save(args.output / (job_id + "-receipt.json"), {"usage": job["usage"], "calls": job["calls"],
            "configuration_revision": job["configuration_revision"], "manifest": job["runtime_manifest"]})
        save(args.output / (job_id + "-summary.json"), summarize(job))
        save(args.output / "budget.json", ledger.report())
        return job

    try:
        if args.worker:
            # The public API process uses the same durable store; no injected
            # extraction/data/model answers. Only the cost ledger is added.
            while True:
                reconcile(repository, runner=runner)
                # Capture terminal documents too; admission candidates omit them.
                import sqlite3
                with sqlite3.connect(settings.sqlite_path) as db:
                    keys = db.execute("SELECT id FROM documents WHERE id LIKE 'job_%' AND json_extract(payload,'$.configuration_revision')=?",
                                      (repository.configuration_revision,)).fetchall()
                for (key,) in keys:
                    capture(key.removeprefix("job_"))
                sleep(1)
        else:
            from fastapi.testclient import TestClient
            from antagonist_api.main import create_app
            document, cases = load_cases(args.cases, args.case)
            save(args.output / "inputs.json", {"dataset_version": document.get("dataset_version"),
                "source_sha256": hashlib.sha256(args.cases.read_bytes()).hexdigest(), "cases": cases})
            client = TestClient(create_app(discussion_settings=settings, discussion_repository=repository))
            summaries = []
            for case in cases:
                start = monotonic()
                response = client.post("/api/v1/discussions", json=case["input"],
                    headers={"Idempotency-Key": "evaluation-" + uuid4().hex})
                response.raise_for_status()
                job_id = response.json()["job_id"]
                save(args.output / (case["id"] + "-submission.json"), response.json())
                while repository.get(job_id)["status"] not in TERMINAL:
                    if not runner.run(job_id):
                        raise RuntimeError("No runnable stage; evaluation stopped without retry")
                    capture(job_id)
                job = capture(job_id)
                summary = {"case_id": case["id"], "elapsed_seconds": round(monotonic()-start, 3), **summarize(job)}
                summaries.append(summary)
                save(args.output / "summary.json", summaries)
                print(json.dumps({"case_id": case["id"], "job_id": job_id, "status": job["status"],
                                  "elapsed_seconds": summary["elapsed_seconds"]}), flush=True)
    finally:
        save(args.output / "budget.json", ledger.report())


if __name__ == "__main__":
    main()
