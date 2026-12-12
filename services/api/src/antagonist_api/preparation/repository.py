"""Transactional preparation lifecycle and selective receipt reuse.

Provider calls run outside transactions. Routes supply an authenticated owner;
only the separate worker holds the lease needed to publish evidence.
"""

import hashlib
import json
import os
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from antagonist_contracts import ClaimResult
from antagonist_contracts.preparation import (
    PreparationRequest,
    PreparationResult,
    validate_answer_reference,
)

from ..jobs.repository import DAILY_BUDGETS


class PreparationError(ValueError):
    pass


INDEX = "claim_preparation_index_v1"
LIMITS = {
    "jev_calls": 32,
    "generation_calls": 8,
    "fred_requests": 256,
    "input_tokens": 250000,
    "output_tokens": 65536,
}


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()


def execution_fingerprint(predicate, request, policy):
    """Revision is deliberately excluded: identical checks can keep evidence.

    Caller policy pins catalog, compiler, verifier and acquisition/vintage identity.
    Missing policy identity never permits reuse.
    """
    required = {"catalog", "compiler", "verifier", "vintage", "acquisition"}
    if not required <= policy.keys() or any(
        not isinstance(policy[k], str) or not policy[k] for k in required
    ):
        raise PreparationError("INCOMPLETE_EVIDENCE_POLICY")
    return digest(
        {
            "source": request.source.model_dump(),
            "evidence": predicate.evidence.model_dump(),
            "interpretation": predicate.interpretation.model_dump(
                exclude={"description", "quantity_quote"}
            ),
            "check": predicate.claim.verification_check.model_dump(),
            "policy": policy,
        }
    )


class PreparationRepository:
    def __init__(
        self,
        documents,
        *,
        clock=None,
        retention_seconds=86400,
        max_active=2,
        max_daily=20,
        configuration="preparation-worker-1",
        budget_policy=None,
        unlimited_daily_owner=None,
        daily_budget_multiplier=1,
    ):
        self.documents = documents
        self.budget_policy = budget_policy
        if type(daily_budget_multiplier) is not int or not 1 <= daily_budget_multiplier <= 10:
            raise ValueError("Invalid DISCUSSION_DAILY_BUDGET_MULTIPLIER")
        self.daily_budget_multiplier = daily_budget_multiplier
        from ..jobs.storage import SQLiteDocuments
        if unlimited_daily_owner and not isinstance(documents, SQLiteDocuments):
            raise ValueError("Unlimited daily usage requires local SQLite")
        self.unlimited_daily_owner = unlimited_daily_owner
        self.clock = clock or (lambda: datetime.now(UTC))
        if not 3600 <= retention_seconds <= 604800:
            raise ValueError("Invalid preparation retention")
        self.retention = retention_seconds
        self.max_active, self.max_daily, self.configuration = (
            max_active,
            max_daily,
            configuration,
        )

    def _daily_exempt(self, owner):
        return bool(self.unlimited_daily_owner) and owner == self.unlimited_daily_owner and self.budget_policy is None

    def _index(self, value):
        now = self.clock().isoformat()
        return {k: v for k, v in (value or {}).items() if v["expires_at"] > now}

    def _admit(self, index, sid, owner):
        active = [
            v
            for k, v in index.items()
            if k != sid and v["status"] in {"queued", "running"}
        ]
        if len(active) >= self.max_active or any(v["owner"] == owner for v in active):
            raise PreparationError("CAPACITY")

    def _ledger(self, value):
        value = value or {"active": {}}
        if self.budget_policy is not None:
            self.budget_policy.check_ledger(value, self.clock())
        day = self.clock().date().isoformat()
        if value.get("day") != day:
            value.update(day=day, daily_jobs=0, usage={})
        return value

    @staticmethod
    def key(session_id):
        return "claim_preparation_v1_" + session_id

    def _owned(self, value, owner):
        if not value or value["owner"] != owner:
            raise PreparationError("NOT_FOUND")
        if value["expires_at"] <= self.clock().isoformat():
            raise PreparationError("EXPIRED")
        return value

    def create(self, owner, request, idempotency_key):
        if (
            not owner
            or not isinstance(idempotency_key, str)
            or not 8 <= len(idempotency_key) <= 128
        ):
            raise PreparationError("INVALID_IDEMPOTENCY_KEY")
        request = PreparationRequest.model_validate(request).model_dump(mode="json")
        sid = digest([owner, idempotency_key])[:32]
        key = self.key(sid)

        def change(values):
            old = values[key]
            if old:
                self._owned(old, owner)
                if PreparationRequest.model_validate(old["original_request"]).model_dump(mode="json") != request:
                    raise PreparationError("IDEMPOTENCY_CONFLICT")
                return {}, old
            now = self.clock()
            index = self._index(values[INDEX])
            if (
                len(index) >= 512
                or (not self._daily_exempt(owner) and sum(v["owner"] == owner for v in index.values()) >= 16)
            ):
                raise PreparationError("SESSION_LIMIT")
            self._admit(index, sid, owner)
            ledger = self._ledger(values["admission"])
            daily_limit = (
                self.budget_policy.max_daily if self.budget_policy else self.max_daily
            )
            if not self._daily_exempt(owner) and ledger["daily_jobs"] >= daily_limit:
                raise PreparationError("DAILY_CAPACITY")
            if self.budget_policy:
                self.budget_policy.admit(ledger, sid)
            ledger["daily_jobs"] += 1
            value = dict(
                schema_version="claim-preparation-session-1",
                id=sid,
                owner=owner,
                revision=0,
                original_request=request,
                request=request,
                status="queued",
                work="prepare",
                lease=None,
                result=None,
                previous_result=None,
                receipts={},
                usable_receipts={},
                answers={},
                usage={},
                budget_limits={**LIMITS, "jev_calls": 256 if request.get("evidence_first") else LIMITS["jev_calls"]},
                calls={},
                assessment_enabled=os.getenv("CLAIM_ASSESSMENT_ENABLED", "false").lower() == "true",
                assessment=None,
                assessments=None,
                created_at=now.isoformat(),
                expires_at=(now + timedelta(seconds=self.retention)).isoformat(),
                outbox={"pending": True, "revision": 0},
                configuration=self.configuration,
            )
            index[sid] = {
                k: value[k] for k in ("owner", "status", "revision", "expires_at")
            }
            return {key: value, INDEX: index, "admission": ledger}, value

        return self.documents.transact([key, INDEX, "admission"], change)

    def get(self, sid, owner):
        return self._owned(self.documents.read(self.key(sid)), owner)

    def _edit(self, sid, owner, revision, callback):
        key = self.key(sid)

        def change(values):
            value = self._owned(values[key], owner)
            if value["revision"] != revision:
                raise PreparationError("STALE_REVISION")
            index = self._index(values[INDEX])
            prior = value["status"]
            result = callback(value)
            if value["status"] == "queued" and prior != "queued":
                self._admit(index, sid, owner)
            index[sid] = {
                k: value[k] for k in ("owner", "status", "revision", "expires_at")
            }
            return {key: value, INDEX: index}, result

        return self.documents.transact([key, INDEX], change)

    def claim(self, sid, owner, revision):
        def change(value):
            if value["configuration"] != self.configuration:
                raise PreparationError("CONFIGURATION_CHANGED")
            if value["status"] != "queued" or value["lease"]:
                raise PreparationError("NOT_QUEUED")
            lease = {
                "token": uuid4().hex,
                "revision": revision,
                "deadline": (self.clock() + timedelta(seconds=300)).isoformat(),
            }
            value.update(
                status="running",
                lease=lease,
                outbox={"pending": False, "revision": revision},
            )
            return lease

        return self._edit(sid, owner, revision, change)

    def publish_initial(self, sid, owner, revision, token, analysis):
        from antagonist_contracts import AnalysisResponse

        from .evidence_first import unresolved
        analysis = AnalysisResponse.model_validate(analysis).model_dump(mode="json")
        def change(value):
            self._lease(value, token)
            if not value["request"].get("evidence_first") or value.get("recovery_attempted") or analysis["submitted_text"] != value["request"]["source"]["text"]:
                raise PreparationError("RESULT_IDENTITY_MISMATCH")
            value.update(initial_analysis=analysis, analysis=analysis, lease=None,
                status="partial_evidence" if unresolved(analysis) else "completed")
            return deepcopy(value)
        return self._edit(sid, owner, revision, change)

    def start_recovery(self, sid, owner, revision, context, idempotency_key):
        from .evidence_first import unresolved
        if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 128:
            raise PreparationError("INVALID_IDEMPOTENCY_KEY")
        signature = digest([revision, context])
        key = self.key(sid)
        def change(values):
            value = self._owned(values[key], owner)
            prior = value.get("recovery_action")
            if prior and prior["key"] == idempotency_key:
                if prior["signature"] != signature:
                    raise PreparationError("IDEMPOTENCY_CONFLICT")
                return {}, deepcopy(value)
            if value["revision"] != revision:
                raise PreparationError("STALE_REVISION")
            if (not value["request"].get("evidence_first") or value.get("recovery_attempted")
                    or value["lease"] or value["status"] not in {"partial_evidence", "failed"}
                    or not unresolved(value.get("analysis"))):
                raise PreparationError("RECOVERY_NOT_AVAILABLE")
            if value["configuration"] != self.configuration:
                raise PreparationError("CONFIGURATION_CHANGED")
            index = self._index(values[INDEX])
            self._admit(index, sid, owner)
            request = deepcopy(value["request"])
            if context.strip():
                request["context"].append(dict(id="recovery_" + digest(sid)[:16],
                    source_id=request["source"]["id"], origin="user_answer", text=context.strip()))
            request = PreparationRequest.model_validate(request).model_dump(mode="json")
            value.update(request=request, revision=revision + 1, recovery_attempted=True,
                assessment=None, assessment_action=None,
                recovery_action=dict(key=idempotency_key, signature=signature), status="queued",
                work="prepare", error=None, outbox={"pending": True, "revision": revision + 1})
            index[sid] = {k: value[k] for k in ("owner", "status", "revision", "expires_at")}
            return {key: value, INDEX: index}, deepcopy(value)
        return self.documents.transact([key, INDEX], change)

    def start_assessment(self, sid, owner, revision, idempotency_key):
        from .assessment import packet
        if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 128:
            raise PreparationError("INVALID_IDEMPOTENCY_KEY")
        def change(value):
            if not value.get("assessment_enabled") or not value["request"].get("evidence_first"):
                raise PreparationError("DISABLED")
            _, fingerprint = packet(value)
            if value.get("assessment") and value["assessment"]["evidence_fingerprint"] == fingerprint:
                return deepcopy(value)
            if value["configuration"] != self.configuration:
                raise PreparationError("CONFIGURATION_CHANGED")
            if value["lease"] or value["status"] not in {"completed", "partial_evidence", "failed", "cancelled", "not_verifiable"}:
                raise PreparationError("NOT_READY")
            if not value.get("analysis") and not value.get("result"):
                raise PreparationError("NOT_READY")
            assessment = dict(status="pending", evidence_fingerprint=fingerprint)
            if value["usage"].get("generation_calls", 0) >= value.get("budget_limits", LIMITS)["generation_calls"]:
                assessment.update(status="unavailable", error_code="BUDGET_EXHAUSTED")
                value["assessment"] = assessment
                return deepcopy(value)
            value.update(assessment=assessment, assessment_action=idempotency_key,
                assessment_return_status=value["status"], status="queued", work="assess", error=None,
                outbox={"pending": True, "revision": revision})
            return deepcopy(value)
        return self._edit(sid, owner, revision, change)

    def publish_assessment(self, sid, owner, revision, token, assessment):
        from antagonist_contracts.assessment import ClaimAssessment

        from .assessment import packet
        result = ClaimAssessment.model_validate(assessment).model_dump(mode="json")
        def change(value):
            self._lease(value, token)
            if value["work"] != "assess" or packet(value)[1] != result["evidence_fingerprint"]:
                raise PreparationError("RESULT_IDENTITY_MISMATCH")
            value.update(assessment=result, status=value["assessment_return_status"], lease=None,
                outbox={"pending": False, "revision": revision})
            return deepcopy(value)
        return self._edit(sid, owner, revision, change)

    def _lease(self, value, token):
        lease = value["lease"]
        if (
            value["status"] != "running"
            or not lease
            or lease["token"] != token
            or lease["deadline"] <= self.clock().isoformat()
        ):
            raise PreparationError("STALE_LEASE")

    def publish(self, sid, owner, revision, token, result, policy):
        result = PreparationResult.model_validate(result)

        def change(value):
            self._lease(value, token)
            if (
                result.id != sid
                or result.revision != revision
                or result.request.model_dump(mode="json") != PreparationRequest.model_validate(value["request"]).model_dump(mode="json")
            ):
                raise PreparationError("RESULT_IDENTITY_MISMATCH")
            usable = {}
            for p in result.predicates:
                if p.status == "ready":
                    fp = execution_fingerprint(p, result.request, policy)
                    if fp in value["receipts"]:
                        usable[p.id] = fp
            value.update(
                result=result.model_dump(mode="json"),
                status=result.status,
                lease=None,
                usable_receipts=usable,
                assessments=None,
                policy=policy,
            )
            if value.get("recovery_attempted") and result.status in {"ready", "partial_ready"}:
                value.update(status="queued", work="execute", outbox={"pending": True, "revision": revision})
            return deepcopy(value)

        return self._edit(sid, owner, revision, change)

    def answer(self, sid, owner, answer, idempotency_key):
        # Check duplicate submission before stale revision: retrying an accepted
        # answer must return its original acknowledgement without new work.
        key = self.key(sid)
        answer = dict(answer)
        signature = digest(answer)
        if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 128:
            raise PreparationError("INVALID_IDEMPOTENCY_KEY")

        def change(values):
            value = self._owned(values[key], owner)
            if value["request"].get("evidence_first"):
                raise PreparationError("RECOVERY_NOT_AVAILABLE")
            index = self._index(values[INDEX])
            prior = value["answers"].get(idempotency_key)
            if prior:
                if prior["signature"] != signature:
                    raise PreparationError("IDEMPOTENCY_CONFLICT")
                return {}, prior["ack"]
            if (
                value["status"]
                not in {"needs_input", "partial_ready", "partial_evidence"}
                or value["lease"]
            ):
                raise PreparationError("NOT_WAITING_FOR_INPUT")
            if len(value["answers"]) >= 8:
                raise PreparationError("ANSWER_LIMIT")
            ledger = self._ledger(values["admission"])
            if self.budget_policy:
                self.budget_policy.answer(ledger, sid, idempotency_key)
            try:
                parsed = validate_answer_reference(value["result"], answer)
            except ValueError:
                raise PreparationError("INVALID_ANSWER_REFERENCE") from None
            if not parsed.unknown:
                self._admit(index, sid, owner)
            request = PreparationRequest.model_validate(value["request"])
            context_id = "answer_" + digest([sid, idempotency_key])[:16]
            question = next(
                q for q in value["result"]["questions"] if q["id"] == parsed.question_id
            )
            added = dict(
                id=context_id,
                source_id=request.source.id,
                origin="user_answer",
                text=f"Question: {question['text']}\nAnswer: "
                + (
                    "The user does not know. " + parsed.text
                    if parsed.unknown
                    else parsed.text
                ),
            )
            updated = PreparationRequest.model_validate(
                {
                    **request.model_dump(),
                    "context": [*[c.model_dump() for c in request.context], added],
                }
            )
            value["revision"] += 1
            ack = {"id": sid, "revision": value["revision"], "status": "queued"}
            value["answers"][idempotency_key] = {
                "signature": signature,
                "answer": parsed.model_dump(),
                "ack": ack,
            }
            value.update(
                request=updated.model_dump(mode="json"),
                previous_result=value["result"],
                result=None,
                status="queued",
                work="prepare",
                usable_receipts={},
                assessments=None,
                outbox={"pending": True, "revision": value["revision"]},
            )
            if parsed.unknown:
                # An explicit unknown is not a new inference opportunity. Keep
                # the unresolved meaning and avoid another paid model attempt.
                result = deepcopy(value["previous_result"])
                result.update(revision=value["revision"], request=value["request"])
                result["questions"] = [
                    q for q in result["questions"] if q["id"] != parsed.question_id
                ]
                for predicate in result["predicates"]:
                    if predicate["id"] == question["predicate_id"]:
                        predicate["status"] = "blocked"
                ready = any(p["status"] == "ready" for p in result["predicates"])
                result["status"] = (
                    "partial_ready"
                    if ready
                    else "needs_input"
                    if result["questions"]
                    else "failed"
                )
                checked = PreparationResult.model_validate(result)
                usable = {}
                for p in checked.predicates:
                    if p.status == "ready":
                        fp = execution_fingerprint(p, checked.request, value["policy"])
                        if fp in value["receipts"]:
                            usable[p.id] = fp
                value.update(
                    result=checked.model_dump(mode="json"),
                    status=checked.status,
                    usable_receipts=usable,
                    outbox={"pending": False, "revision": value["revision"]},
                )
                ack["status"] = value["status"]
            # Preserve receipts and usage; only a newly reviewed plan can reuse them.
            index[sid] = {
                k: value[k] for k in ("owner", "status", "revision", "expires_at")
            }
            return {key: value, INDEX: index, "admission": ledger}, ack

        return self.documents.transact([key, INDEX, "admission"], change)

    def queue_execution(self, sid, owner, revision, *, allow_partial=False):
        def change(value):
            if value["request"].get("evidence_first"):
                raise PreparationError("RECOVERY_NOT_AVAILABLE")
            if value["work"] == "execute" and value["status"] in {
                "queued",
                "running",
                "completed",
                "partial_evidence",
            }:
                return deepcopy(value)
            if value["status"] != "ready" and not (
                allow_partial and value["status"] == "partial_ready"
            ):
                raise PreparationError("NOT_READY")
            value.update(
                status="queued",
                work="execute",
                outbox={"pending": True, "revision": revision},
            )
            return deepcopy(value)

        return self._edit(sid, owner, revision, change)

    def save_receipt(self, sid, owner, revision, token, predicate_id, receipt):
        receipt = ClaimResult.model_validate(receipt)

        def change(value):
            self._lease(value, token)
            if value["work"] != "execute":
                raise PreparationError("WRONG_WORK")
            result = PreparationResult.model_validate(value["result"])
            p = next(
                (
                    p
                    for p in result.predicates
                    if p.id == predicate_id and p.status == "ready"
                ),
                None,
            )
            if p is None or receipt.claim != p.claim:
                raise PreparationError("RECEIPT_IDENTITY_MISMATCH")
            fp = execution_fingerprint(p, result.request, value["policy"])
            payload = receipt.model_dump(mode="json")
            if fp in value["receipts"] and value["receipts"][fp]["result"] != payload:
                raise PreparationError("EVIDENCE_REFRESH_REQUIRED")
            value["receipts"].setdefault(
                fp, {"id": uuid4().hex, "result": payload, "revision": revision}
            )
            value["usable_receipts"][predicate_id] = fp
            return value["receipts"][fp]["id"]

        return self._edit(sid, owner, revision, change)

    def retry(self, sid, owner, revision, idempotency_key):
        """Explicit user/operator retry, never an automatic replay or new budget."""
        if not isinstance(idempotency_key, str) or not 8 <= len(idempotency_key) <= 128:
            raise PreparationError("INVALID_IDEMPOTENCY_KEY")
        key = self.key(sid)

        def change(values):
            value = self._owned(values[key], owner)
            if value["request"].get("evidence_first"):
                raise PreparationError("RECOVERY_NOT_AVAILABLE")
            previous = value.setdefault("retries", {}).get(idempotency_key)
            if previous is not None:
                if previous != revision:
                    raise PreparationError("IDEMPOTENCY_CONFLICT")
                return {}, deepcopy(value)
            if value["revision"] != revision:
                raise PreparationError("STALE_REVISION")
            if value["lease"] or value["status"] in {
                "queued",
                "running",
                "cancelled",
                "expired",
            }:
                raise PreparationError("NOT_RETRYABLE")
            # Explicit retries still share the original provider/token budget.
            if len(value["retries"]) >= 3:
                raise PreparationError("RETRY_LIMIT")
            index = self._index(values[INDEX])
            self._admit(index, sid, owner)
            value["retries"][idempotency_key] = revision
            value.update(
                revision=revision + 1,
                previous_result=value["result"],
                result=None,
                status="queued",
                work="prepare",
                configuration=self.configuration,
                usable_receipts={},
                assessments=None,
                outbox={"pending": True, "revision": revision + 1},
            )
            index[sid] = {
                k: value[k] for k in ("owner", "status", "revision", "expires_at")
            }
            return {key: value, INDEX: index}, deepcopy(value)

        return self.documents.transact([key, INDEX], change)

    def finish_execution(
        self, sid, owner, revision, token, *, error=None, assessments=None, recovered_analysis=None
    ):
        def change(value):
            self._lease(value, token)
            expected = {
                p["id"] for p in value["result"]["predicates"] if p["status"] == "ready"
            }
            if value.get("recovery_attempted"):
                from .evidence_first import merge_recovery, retained_predicates
                prepared = PreparationResult.model_validate(value["result"])
                expected -= retained_predicates(value, prepared)
                value["analysis"] = merge_recovery(value)
                if recovered_analysis is not None:
                    from antagonist_contracts import AnalysisResponse
                    checked = AnalysisResponse.model_validate(recovered_analysis)
                    merged = AnalysisResponse.model_validate(value["analysis"])
                    if checked.model_dump(exclude={"relationships"}) != merged.model_dump(exclude={"relationships"}):
                        raise PreparationError("RECOVERY_EVIDENCE_MISMATCH")
                    value["analysis"] = checked.model_dump(mode="json")
            complete = expected <= value["usable_receipts"].keys()
            fully_ready = value["result"]["status"] == "ready"
            from .evidence_first import unresolved
            recovery_unresolved = value.get("recovery_attempted") and unresolved(value.get("analysis"))
            retained_evidence = value.get("recovery_attempted") and (value.get("analysis") or {}).get("claim_results")
            value.update(
                status="completed"
                if complete and fully_ready and error is None and not recovery_unresolved
                else "partial_evidence"
                if value["usable_receipts"] or retained_evidence
                else "failed",
                lease=None,
                error=error,
                assessments=assessments,
            )
            return deepcopy(value)

        return self._edit(sid, owner, revision, change)

    def cancel(self, sid, owner, revision):
        def change(value):
            if value["work"] == "assess" and value.get("assessment"):
                value["assessment"].update(status="unavailable", error_code="ASSESSMENT_CANCELLED")
                value.update(status=value.get("assessment_return_status", "partial_evidence"), lease=None,
                    outbox={"pending": False, "revision": revision})
                return deepcopy(value)
            value.update(
                status="cancelled",
                lease=None,
                outbox={"pending": False, "revision": revision},
            )
            return deepcopy(value)

        return self._edit(sid, owner, revision, change)

    def pending(self):
        return self._index(self.documents.read(INDEX))

    def dispatched(self, sid, owner, revision, work):
        def change(value):
            if value["status"] == "queued" and value["work"] == work:
                value["outbox"].update(pending=False, sent_at=self.clock().isoformat())
        self._edit(sid, owner, revision, change)

    def redispatch(self, sid, owner, revision):
        def change(value):
            if value["status"] != "queued":
                raise PreparationError("NOT_QUEUED")
            value["outbox"].update(pending=True, round=value["outbox"].get("round", 0) + 1)
            return deepcopy(value)
        return self._edit(sid, owner, revision, change)

    def _needs_recovery(self, value):
        return (
            value["configuration"] != self.configuration
            and value["status"] in {"queued", "running"}
        ) or bool(
            value["lease"] and value["lease"]["deadline"] <= self.clock().isoformat()
        )

    def recover(self, sid, owner):
        value = self.get(sid, owner)
        # Status polls call this every few seconds. Read without a transaction
        # unless the session needs repair, so polling does not lock the session
        # and shared index documents that the worker writes.
        if not self._needs_recovery(value):
            return value

        def change(value):
            if value["configuration"] != self.configuration and value["status"] in {
                "queued",
                "running",
            }:
                value.update(
                    status="failed",
                    lease=None,
                    error="CONFIGURATION_CHANGED",
                    outbox={"pending": False, "revision": value["revision"]},
                )
            if (
                value["lease"]
                and value["lease"]["deadline"] <= self.clock().isoformat()
            ):
                value.update(
                    status="partial_evidence" if value["usable_receipts"] else "failed",
                    lease=None,
                    error="WORKER_INTERRUPTED",
                    outbox={"pending": False, "revision": value["revision"]},
                )
            return deepcopy(value)

        return self._edit(sid, owner, value["revision"], change)

    def check(self, sid, owner, revision, token):
        value = self.get(sid, owner)
        if value["revision"] != revision:
            raise PreparationError("STALE_REVISION")
        self._lease(value, token)

    def fail(self, sid, owner, revision, token, code):
        def change(value):
            self._lease(value, token)
            if value["work"] == "assess" and value.get("assessment"):
                value["assessment"].update(status="unavailable", error_code=code)
                value.update(status=value.get("assessment_return_status", "partial_evidence"), lease=None,
                    error=code, outbox={"pending": False, "revision": revision})
                return
            value.update(
                status="partial_evidence" if value["usable_receipts"] else "failed",
                lease=None,
                error=code,
                outbox={"pending": False, "revision": revision},
            )

        self._edit(sid, owner, revision, change)

    def account(
        self, sid, owner, revision, token, amounts, *, provider=None, call_id=None
    ):
        if any(
            k not in LIMITS or type(n) is not int or n < 0 for k, n in amounts.items()
        ):
            raise PreparationError("INVALID_USAGE")
        key = self.key(sid)

        def change(values):
            value = self._owned(values[key], owner)
            if value["revision"] != revision:
                raise PreparationError("STALE_REVISION")
            self._lease(value, token)
            ledger = self._ledger(values["admission"])
            if call_id:
                call = value["calls"].get(call_id)
                if (
                    not call
                    or call["lease"] != token
                    or call["status"] != "reserved"
                    or set(amounts) - {"input_tokens", "output_tokens"}
                ):
                    raise PreparationError("INVALID_RESERVATION")
                delta = {k: n - call["reserved"].get(k, 0) for k, n in amounts.items()}
                daily_delta = (
                    delta
                    if call["day"] == ledger["day"]
                    else {k: max(0, n) for k, n in delta.items()}
                )
            else:
                if provider not in {
                    "jev",
                    "vertex",
                    "fred",
                    "generation",
                    "ollama",
                    "openai_compatible",
                }:
                    raise PreparationError("INVALID_PROVIDER")
                delta = daily_delta = amounts
                if (value.get("assessment_enabled") and value["work"] != "assess"
                        and value["usage"].get("generation_calls", 0) + amounts.get("generation_calls", 0)
                        > value.get("budget_limits", LIMITS)["generation_calls"] - 1):
                    raise PreparationError("BUDGET_EXHAUSTED")
            daily_limits = (
                self.budget_policy.daily_limits if self.budget_policy
                else {metric: limit * self.daily_budget_multiplier for metric, limit in DAILY_BUDGETS.items()}
            )
            exceeds = any(
                value["usage"].get(k, 0) + n > value.get("budget_limits", LIMITS)[k] for k, n in delta.items()
            ) or (not self._daily_exempt(value["owner"]) and any(
                ledger["usage"].get(k, 0) + n > daily_limits[k]
                for k, n in daily_delta.items()
            ))
            if (exceeds and not call_id) or value.get("budget_exhausted"):
                raise PreparationError("BUDGET_EXHAUSTED")
            for k, n in delta.items():
                value["usage"][k] = value["usage"].get(k, 0) + n
                ledger["usage"][k] = ledger["usage"].get(k, 0) + daily_delta[k]
            if call_id:
                call.update(status="measured", actual=amounts)
                value["budget_exhausted"] = exceeds
            else:
                call_id_new = uuid4().hex
                value["calls"][call_id_new] = {
                    "lease": token,
                    "provider": provider,
                    "reserved": amounts,
                    "status": "reserved",
                    "day": ledger["day"],
                    "revision": revision,
                }
                return {key: value, "admission": ledger}, call_id_new
            return {
                key: value,
                "admission": ledger,
            }, "BUDGET_EXHAUSTED" if exceeds else call_id

        result = self.documents.transact([key, "admission"], change)
        if result == "BUDGET_EXHAUSTED":
            raise PreparationError(result)
        return result
