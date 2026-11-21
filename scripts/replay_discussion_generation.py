"""Explicit one-role component replay against frozen recorded evidence.

This does not rerun Jev/FRED or mutate a job. It is not full-pipeline acceptance.
Use the original cumulative validation ledger; failures retain reservations.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
from threading import Event
from time import monotonic
from uuid import uuid4

from discussion_validation_budget import ValidationBudget, BudgetedGenerator
from evaluate_discussion_live import RecordingGenerator, save


class ReplayControl:
    def __init__(self, seconds):
        self.deadline = monotonic() + seconds
        self.deadline_at = (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat()
        self.cancel_event = Event()
        self.calls = []

    def check(self):
        from antagonist_api.discussion.generation import GenerationError
        if self.cancel_event.is_set():
            raise GenerationError("generation_cancelled")
        if monotonic() >= self.deadline:
            raise GenerationError("generation_deadline_exceeded")

    def begin_call(self, provider, reservation):
        self.check()
        if provider != "vertex" or self.calls or reservation.get("generation_calls") != 1:
            raise ValueError("Component replay permits one Vertex inference attempt")
        if not 0 < reservation.get("input_tokens", 0) <= 250000 or not 0 < reservation.get("output_tokens", 0) <= 8192:
            raise ValueError("Component replay reservation exceeds bounds")
        call_id = uuid4().hex
        self.calls.append({"id": call_id, "provider": provider, "reservation": dict(reservation), "status": "reserved_or_uncertain"})
        return call_id

    def finish_call(self, call_id, usage):
        call = next(c for c in self.calls if c["id"] == call_id)
        if call["status"] != "reserved_or_uncertain":
            raise ValueError("Replay call already measured")
        call.update(status="measured", usage=dict(usage))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-live", action="store_true")
    parser.add_argument("--job", type=Path, required=True)
    parser.add_argument("--role", choices=("support", "oppose", "arbiter"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--budget-ledger", type=Path, required=True)
    args = parser.parse_args()
    if not args.allow_live:
        parser.error("An explicitly authorized replay requires --allow-live")
    if os.getenv("K_SERVICE"):
        parser.error("Component validation is not a Cloud Run entrypoint")
    if not args.budget_ledger.is_file():
        parser.error("Reuse the existing cumulative validation ledger")
    from antagonist_contracts.discussion import DiscussionResult
    from antagonist_api.discussion.generation import GenerationClient, generate_role
    data = args.job.read_bytes()
    if len(data) > 2_000_000:
        parser.error("Recorded job exceeds validation input bound")
    recorded = json.loads(data)
    result = DiscussionResult.model_validate(recorded["result"])
    client = GenerationClient.from_env()
    ledger = ValidationBudget(args.budget_ledger)
    generator = BudgetedGenerator(client, ledger)
    args.output.mkdir(parents=True, exist_ok=False)
    generator = RecordingGenerator(generator, args.output)
    control = ReplayControl(min(client.timeout, 900))
    save(args.output / "manifest.json", {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "evidence_class": "real-provider generation component replay",
        "independent_acceptance": False, "full_pipeline": False,
        "source_job_sha256": hashlib.sha256(data).hexdigest(),
        "source_job_id": recorded.get("job_id"), "evidence_revision": result.evidence_revision,
        "role": args.role, "provider": client.provider, "model": client.model,
        "budget_ledger": args.budget_ledger.name,
    })
    try:
        role = generate_role(result, args.role, generator, control)
        save(args.output / "role.json", role.model_dump(mode="json"))
        print(json.dumps({"role": args.role, "status": role.status, "error_code": role.error_code}), flush=True)
    finally:
        save(args.output / "calls.json", control.calls)
        save(args.output / "budget.json", ledger.report())


if __name__ == "__main__":
    main()
