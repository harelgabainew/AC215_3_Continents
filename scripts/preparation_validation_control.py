"""Evaluation-only reservations against the existing local admission document.

No application imports this module. A single authorized batch has separate audit
records and never becomes a fake completed Discussion job. Prior shared usage
and uncertain reservations survive errors and restarts.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from threading import Event
from uuid import uuid4

from antagonist_api.jobs.repository import BUDGETS, DAILY_BUDGETS, JobError

LIMITS = {
    "jev_calls": 330,
    "generation_calls": 10,
    "fred_requests": 32,
    "input_tokens": 500000,
    "output_tokens": 80000,
}
CASES = (
    "official-002-raw",
    "control-compound-level",
    "control-table-number",
    "control-false-level",
    "control-headline",
)
KEY = "preparation_validation_ms4_20261130_a"


class ValidationControl:
    def __init__(self, documents, *, clock=None):
        self.documents = documents
        self.clock = clock or (lambda: datetime.now(UTC))
        self.cancel_event = Event()
        self.deadline_at = None
        self.run = None

    def authorize(self, *, input_hash, approval, max_daily_jobs):
        """Call once after explicit user approval; repeat cannot refill allowance."""
        if approval != "Harel approved the bounded Phase 3 live batch":
            raise ValueError("Explicit batch authorization is required")
        now = self.clock()

        def change(values):
            existing, admission = values[KEY], values["admission"]
            if existing:
                if existing["input_hash"] != input_hash or existing["limits"] != LIMITS:
                    raise ValueError("Existing batch definition cannot change")
                return {}, existing
            if (
                not admission
                or admission.get("day") != now.date().isoformat()
                or admission.get("active")
            ):
                raise JobError("VALIDATION_ADMISSION_UNAVAILABLE")
            if admission["daily_jobs"] + len(CASES) > max_daily_jobs:
                raise JobError("DISCUSSION_CAPACITY")
            value = dict(
                day=admission["day"],
                input_hash=input_hash,
                approval=approval,
                started_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=40)).isoformat(),
                before=deepcopy(admission),
                limits=LIMITS,
                usage={},
                calls={},
                runs={},
                halted=False,
            )
            value["daily_limits"] = {
                k: max(DAILY_BUDGETS[k], admission.get("usage", {}).get(k, 0) + n)
                for k, n in LIMITS.items()
            }
            # Five paired validation cases consume five daily job admissions.
            admission["daily_jobs"] += len(CASES)
            admission.setdefault("validation_allowances", []).append(
                {
                    "id": KEY,
                    "approval": approval,
                    "input_hash": input_hash,
                    "cases": list(CASES),
                    "limits": LIMITS,
                    "daily_limits": value["daily_limits"],
                    "started_at": now.isoformat(),
                }
            )
            return {KEY: value, "admission": admission}, value

        return self.documents.transact([KEY, "admission"], change)

    def start(self, case, mode):
        if case not in CASES or mode not in {"old", "new"}:
            raise ValueError("Case/mode is outside the approved batch")
        self.run = f"{case}:{mode}"
        now = self.clock()
        self.deadline_at = (now + timedelta(seconds=300)).isoformat()

        def change(values):
            batch = values[KEY]
            self._check(batch, values["admission"], active=False)
            prior = batch["runs"].get(self.run)
            if (prior and prior["status"] != "preflight_resolved") or any(
                v["status"] == "running" for v in batch["runs"].values()
            ):
                raise JobError("VALIDATION_ALREADY_STARTED")
            batch["runs"][self.run] = {
                "status": "running",
                "started_at": now.isoformat(),
                "deadline_at": self.deadline_at,
                "preflight_history": prior.get("preflight_history", [])
                if prior
                else [],
            }
            return {KEY: batch}, None

        self.documents.transact([KEY, "admission"], change)

    def resolve_unbilled_preflight(self, case, mode, reason):
        """Explicit operator recovery only when no model/FRED call was reserved.

        Preserve the failed preflight audit and every counter. A paid/uncertain
        attempt cannot use this path; there is no automatic invocation.
        """
        run = f"{case}:{mode}"

        def change(values):
            batch = values[KEY]
            prior = batch["runs"].get(run)
            if (
                not batch["halted"]
                or not prior
                or prior["status"] == "running"
                or any(c["run"] == run for c in batch["calls"].values())
                or not reason.strip()
            ):
                raise JobError("VALIDATION_RETRY_FORBIDDEN")
            batch["runs"][run] = {
                "status": "preflight_resolved",
                "preflight_history": [
                    {
                        "prior": prior,
                        "reason": reason,
                        "resolved_at": self.clock().isoformat(),
                    }
                ],
            }
            batch["halted"] = False
            return {KEY: batch}, None

        self.documents.transact([KEY], change)

    def resume_remaining(self, reason):
        """Operator continuation after a fix; never retry a started case.

        Keep reservations, failed runs, limits and expiry. No automatic caller.
        """

        def change(values):
            batch = values[KEY]
            if (
                not batch["halted"]
                or not reason.strip()
                or any(r["status"] == "running" for r in batch["runs"].values())
            ):
                raise JobError("VALIDATION_RESUME_FORBIDDEN")
            batch.setdefault("operator_continuations", []).append(
                {
                    "reason": reason,
                    "at": self.clock().isoformat(),
                    "usage": deepcopy(batch["usage"]),
                    "runs": deepcopy(batch["runs"]),
                }
            )
            batch["halted"] = False
            return {KEY: batch}, None

        self.documents.transact([KEY], change)

    def _check(self, batch, admission, active=True):
        now = self.clock()
        if (
            not batch
            or not admission
            or batch["day"] != admission["day"]
            or batch["day"] != now.date().isoformat()
            or batch["halted"]
            or now.isoformat() >= batch["expires_at"]
            or self.cancel_event.is_set()
        ):
            raise JobError("VALIDATION_STOPPED")
        if active and (
            self.run not in batch["runs"]
            or batch["runs"][self.run]["status"] != "running"
            or now.isoformat() >= batch["runs"][self.run]["deadline_at"]
        ):
            raise JobError("VALIDATION_RUN_EXPIRED")

    def check(self):
        self._check(self.documents.read(KEY), self.documents.read("admission"))

    def begin_call(self, provider, reservations):
        if provider not in {"jev", "vertex", "fred"}:
            raise ValueError("Unexpected evaluation provider")
        return self._account(provider, reservations)

    def charge(self, metric, amount):
        if metric != "fred_requests":
            raise ValueError("Only FRED reads use the direct charge adapter")
        self._account("fred", {metric: amount})

    def finish_call(self, call_id, usage):
        return self._account(None, usage, call_id)

    def _account(self, provider, amounts, call_id=None):
        if any(
            k not in BUDGETS or type(v) is not int or v < 0 for k, v in amounts.items()
        ):
            raise ValueError("Invalid usage")

        def change(values):
            batch, admission = values[KEY], values["admission"]
            self._check(batch, admission)
            calls = batch["calls"]
            if call_id:
                call = calls.get(call_id)
                if not call or call["run"] != self.run or call["status"] != "reserved":
                    raise ValueError("Unknown or completed reservation")
                if set(amounts) - {"input_tokens", "output_tokens"}:
                    raise ValueError("Only measured tokens release reservations")
                delta = {k: v - call["reserved"].get(k, 0) for k, v in amounts.items()}
            else:
                delta = amounts
            for k, v in delta.items():
                if (
                    batch["usage"].get(k, 0) + v > LIMITS[k]
                    or admission["usage"].get(k, 0) + v > batch["daily_limits"][k]
                ):
                    raise JobError("BUDGET_EXHAUSTED")
            for k, v in delta.items():
                batch["usage"][k] = batch["usage"].get(k, 0) + v
                admission["usage"][k] = admission["usage"].get(k, 0) + v
            if call_id:
                calls[call_id].update(status="measured", usage=amounts)
                result = call_id
            else:
                result = uuid4().hex
                calls[result] = {
                    "run": self.run,
                    "provider": provider,
                    "reserved": amounts,
                    "status": "reserved",
                }
            return {KEY: batch, "admission": admission}, result

        return self.documents.transact([KEY, "admission"], change)

    def finish_run(self, status, *, halt=False):
        def change(values):
            batch = values[KEY]
            batch["runs"][self.run].update(
                status=status, finished_at=self.clock().isoformat()
            )
            batch["halted"] = batch["halted"] or halt
            return {KEY: batch}, None

        self.documents.transact([KEY], change)
