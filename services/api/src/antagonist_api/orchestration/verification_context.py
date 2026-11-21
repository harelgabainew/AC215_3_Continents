"""Persisted discussion budget/time adapter for the existing argument executor."""

from datetime import datetime, timezone
import json
from time import monotonic
from uuid import NAMESPACE_URL, uuid5

from antagonist_contracts import TimeContext


class DurableCancellation:
    """A threading.Event-shaped view; cancellation/leases live in the job store."""

    def __init__(self, control):
        self.control = control

    def is_set(self):
        # Let the durable control's typed exception stop execution. Treating a
        # lost lease as a normal false result would permit further provider calls.
        self.control.check()
        return False


class VerificationContext:
    def __init__(self, job, source_id, control):
        self.control = control
        self.time_context = TimeContext.model_validate(job["time_context"])
        expiry = datetime.fromisoformat(job["deadline_at"].replace("Z", "+00:00"))
        if getattr(control, "deadline_at", None):
            expiry = min(expiry, datetime.fromisoformat(control.deadline_at.replace("Z", "+00:00")))
        self.deadline = monotonic() + max(0, (expiry - datetime.now(timezone.utc)).total_seconds())
        self.analysis_id = str(uuid5(NAMESPACE_URL, f"{job['id']}:{job['input_revision']}:{source_id}"))
        # The worker heartbeat sets this event after durable cancellation/lease
        # checks. Transport polling must not turn into repeated store reads.
        self.cancel_event = getattr(control, "cancel_event", None) or DurableCancellation(control)

    def check(self):
        self.control.check()

    def before_fred(self):
        self.control.check()
        self.control.charge("fred_requests", 1)

    def call_jev(self, call, request, stage):
        self.control.check()
        # Byte length is a conservative input-token reservation, not a measured
        # usage report. Missing usage retains the reservation as uncertain cost.
        reserved = {"jev_calls": 1, "input_tokens": len(json.dumps(request, ensure_ascii=False).encode("utf-8")) + 512,
                    "output_tokens": 8192}
        call_id = self.control.begin_call("jev", reserved)
        from ..extraction.jev_client import JevSession
        result = call(request, stage, deadline=self.deadline, cancel_event=getattr(self.control, "cancel_event", None)) if isinstance(call, JevSession) else call(request, stage)
        usage = result.get("usage", {})
        measured = {key: usage[key] for key in ("input_tokens", "output_tokens")
                    if type(usage.get(key)) is int and usage[key] >= 0}
        self.control.finish_call(call_id, measured)
        self.control.check()
        return result
