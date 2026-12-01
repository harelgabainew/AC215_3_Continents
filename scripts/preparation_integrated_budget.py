"""Explicit local-only integrated validation allowance; ordinary defaults unchanged."""

from copy import deepcopy
from datetime import timedelta

from antagonist_api.preparation.repository import PreparationError

KEY = "preparation_integrated_validation_ms4_20261130_b"
LIMITS = dict(
    jev_calls=200,
    generation_calls=34,
    fred_requests=80,
    input_tokens=1000000,
    output_tokens=170000,
)
APPROVAL = "Harel approved the bounded integrated batch"


class IntegratedBudget:
    def __init__(self, record):
        self.record = record
        self.daily_limits = record["daily_limits"]
        self.max_daily = record["max_daily"]

    @classmethod
    def authorize(cls, documents, now, *, approval, fingerprint):
        if approval != APPROVAL:
            raise ValueError("Explicit integrated batch approval required")

        def change(values):
            ledger = values["admission"]
            if not ledger or ledger.get("day") != now.date().isoformat():
                raise ValueError("Preserve the existing current-day admission store")
            prior = ledger.get(KEY)
            if prior:
                if prior["fingerprint"] != fingerprint:
                    raise ValueError(
                        "The live batch code/inputs changed; do not silently rerun"
                    )
                return {}, prior
            record = dict(
                approval=approval,
                fingerprint=fingerprint,
                day=ledger["day"],
                before=deepcopy(ledger["usage"]),
                limits=LIMITS,
                daily_limits={
                    k: ledger["usage"].get(k, 0) + n for k, n in LIMITS.items()
                },
                max_daily=ledger["daily_jobs"] + 11,
                sessions=[],
                answers=[],
                started_at=now.isoformat(),
                expires_at=(now + timedelta(hours=2)).isoformat(),
            )
            ledger[KEY] = record
            return {"admission": ledger}, record

        return cls(documents.transact(["admission"], change))

    def check_ledger(self, ledger, now):
        record = ledger.get(KEY)
        if (
            not record
            or record["fingerprint"] != self.record["fingerprint"]
            or ledger["day"] != record["day"]
            or now.isoformat() >= record["expires_at"]
        ):
            raise PreparationError("VALIDATION_ALLOWANCE_EXPIRED")
        if any(ledger["usage"].get(k, 0) < n for k, n in record["before"].items()):
            raise PreparationError("VALIDATION_COUNTER_RESET")

    def admit(self, ledger, sid):
        sessions = ledger[KEY]["sessions"]
        if sid not in sessions:
            if len(sessions) >= 11:
                raise PreparationError("VALIDATION_SESSION_LIMIT")
            sessions.append(sid)

    def answer(self, ledger, sid, key):
        answers = ledger[KEY]["answers"]
        if [sid, key] not in answers:
            if len(answers) >= 6:
                raise PreparationError("VALIDATION_ANSWER_LIMIT")
            answers.append([sid, key])

    @classmethod
    def adopt_fixed_candidate(cls, documents, now, fingerprint):
        """Explicit operator continuation; no extra sessions, time, or spending."""

        def change(values):
            ledger = values["admission"]
            record = ledger[KEY]
            cls(record).check_ledger(ledger, now)
            if record["fingerprint"] != fingerprint:
                record.setdefault("candidate_changes", []).append(
                    dict(
                        at=now.isoformat(),
                        previous=record["fingerprint"],
                        current=fingerprint,
                        reason="Deterministic date authorization, out-of-catalog metadata empty context provenance, contiguous range canonicalization and answer-informed retrieval fixes; explicit retries of development cases only. Reserved failures retained without rerun.",
                    )
                )
                record["fingerprint"] = fingerprint
            return {"admission": ledger}, record

        return cls(documents.transact(["admission"], change))
