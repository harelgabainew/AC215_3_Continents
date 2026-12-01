"""Explicit local end-to-end Phase 5 batch; retain the existing Vertex USD ledger.

Run with ordinary workers stopped, the rebuilt API running, and its shared state
and provider configuration mounted. This operator harness is never a production import.
"""

import argparse
import json
import os
import sys
from pathlib import Path
from uuid import uuid4

import httpx
from discussion_validation_budget import BudgetedGenerator, ValidationBudget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--budget-ledger", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--discussions-only", action="store_true")
    args = parser.parse_args()
    if not args.allow_live or os.getenv("K_SERVICE"):
        parser.error("Explicit local validation only")
    sys.path.insert(0, str(Path.cwd()))
    from antagonist_api.discussion.engine import DiscussionEngine
    from antagonist_api.discussion.generation import GenerationClient
    from antagonist_api.jobs.runtime import StageRunner, repository_from_settings
    from antagonist_api.jobs.settings import DiscussionSettings
    from antagonist_api.preparation.runtime import (
        PreparationWorker,
        repository_from_env,
    )

    args.output.mkdir(parents=True, exist_ok=False)
    def save(name, data):
        (args.output / name).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    ledger = ValidationBudget(args.budget_ledger, require_existing=True)
    before = ledger.report()
    save("budget-before.json", before)
    client = GenerationClient.from_env()
    bounded = BudgetedGenerator(client, ledger)
    calls = []
    class Recorder:
        def generate(self, messages, schema, control):
            if len(calls) >= 9:
                raise ValueError("Phase 5 batch reservation ceiling reached")
            number = len(calls) + 1
            row = dict(number=number, status="attempted")
            calls.append(row)
            save(f"generation-{number:02}.json", dict(messages=messages, schema=schema))
            try:
                result, usage = bounded.generate(messages, schema, control)
                row.update(status="measured", usage=usage)
                save(f"generation-{number:02}.json", dict(messages=messages, schema=schema, result=result, usage=usage))
                return result, usage
            finally:
                save("calls.json", calls)
                save("budget-after.json", ledger.report())
    recorder = Recorder()
    GenerationClient.from_env = classmethod(lambda cls: recorder)
    settings = DiscussionSettings.from_env()
    if settings.store != "sqlite" or not settings.development_uid:
        raise ValueError("Local owned SQLite validation required")
    prep = repository_from_env()
    jobs = repository_from_settings(settings)
    if any(v["status"] in {"queued", "running"} for v in prep.pending().values()):
        raise ValueError("Active Claim work must finish before this batch")
    worker = PreparationWorker(prep, generator=recorder)
    runner = StageRunner(jobs, DiscussionEngine(generator=recorder))
    api = httpx.Client(base_url="http://api:8000/api/v1", timeout=30)
    def post(path, body):
        response = api.post(path, json=body, headers={"Idempotency-Key": "phase5-" + uuid4().hex})
        response.raise_for_status()
        return response.json()
    text = "Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020."
    try:
        if not args.discussions_only:
            claim = post("/preparations", dict(source=dict(id="claim", text=text), evidence_first=True,
                reference_date="2026-12-01", time_zone="UTC"))
            sid = claim["id"]
            worker.run(sid, settings.development_uid)
            initial = api.get("/preparations/" + sid).json()
            save("claim-before.json", initial)
            post(f"/preparations/{sid}/assessment", dict(expected_revision=initial["revision"]))
            worker.run(sid, settings.development_uid)
            final = api.get("/preparations/" + sid).json()
            save("claim-after.json", final)
            assert initial["analysis"] == final["analysis"]
            print(json.dumps({"claim": sid, "assessment": final.get("assessment", {}).get("status")}), flush=True)
        cases = [dict(name="mixed-evidence", main_post=dict(id="post", author="Post author", text=text),
            comments=[dict(id="a", author="A", text="Personal consumption expenditures increased from March 2020 to April 2020."),
                      dict(id="b", author="B", text="Only an idiot would ignore how badly industry was hit. Protecting jobs should come first.")],
            focus=dict(source_id="post", text=text, kind="descriptive")),
            dict(name="inferred-opinions", comments=[
                dict(id="a", author="A", text="Lower inflation should be the priority."),
                dict(id="b", author="B", text="Jobs should come first, even when prices rise."),
                dict(id="c", author="C", text="Only an idiot would put prices before jobs.")], suggest_focus=True)]
        for case in cases:
            name = case.pop("name")
            job = post("/discussions", dict(schema_version="discussion-2.0", evidence_first=True,
                reference_date="2026-12-01", time_zone="UTC", **case))
            jid = job["job_id"]
            for _ in range(40):
                runner.run(jid)
                response = api.get("/discussions/" + jid)
                response.raise_for_status()
                job = response.json()
                if job.get("recovery_review"):
                    post(f"/discussions/{jid}/preparation", dict(kind="continue", expected_revision=job["evidence_revision"]))
                elif job["status"] in {"completed", "partial", "failed", "cancelled", "expired"}:
                    break
            else:
                raise ValueError("Discussion did not reach a terminal state")
            save(name + ".json", job)
            print(json.dumps({"discussion": jid, "case": name, "status": job["status"],
                "roles": {k: v["status"] for k, v in (job.get("result") or {}).get("roles", {}).items()}}), flush=True)
    finally:
        save("calls.json", calls)
        save("budget-after.json", ledger.report())
        api.close()


if __name__ == "__main__":
    main()
