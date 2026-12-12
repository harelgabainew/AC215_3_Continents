"""Transactional lifecycle, admission, cumulative usage, leases and outbox."""
import hashlib
import json
import math
import re
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from pydantic import ValidationError

from antagonist_contracts import (
    DiscussionCitation,
    DiscussionJob,
    DiscussionRequest,
    DiscussionResult,
    DiscussionRole,
    DiscussionSourceRecord,
)
from antagonist_ml.inference.time_resolution import time_context

from .storage import DocumentTooLarge, StoreUnavailable, encode

TERMINAL = {"completed", "partial", "failed", "cancelled", "expired"}
FINAL_STAGES = {"completed", "failed", "skipped", "uncertain"}
# Five-source development runs used >16k Jev+case output tokens before the
# arbiter. Leave room to reserve its full 4096-token cap without weakening the
# independent daily limits or the evaluation-only dollar ledger.
BUDGETS = {"jev_calls": 256, "fred_requests": 512, "generation_calls": 3, "input_tokens": 250000, "output_tokens": 32768}
DAILY_BUDGETS = {"jev_calls": 2000, "fred_requests": 5000, "generation_calls": 30, "input_tokens": 1500000, "output_tokens": 200000}
PUBLIC = tuple(DiscussionJob.model_fields)


class JobError(Exception):
    def __init__(self, code, status=409, *, retry_after=None):
        super().__init__(code)
        self.code, self.status = code, status
        self.retry_after = retry_after


def utcnow():
    return datetime.now(UTC)


def iso(value):
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def public(job):
    try:
        return DiscussionJob.model_validate({key: job[key] for key in PUBLIC if key in job})
    except ValidationError:
        # Pydantic exception text can contain private source/provider values.
        raise StoreUnavailable("Stored discussion result failed validation") from None


class JobRepository:
    def __init__(self, documents, settings, *, clock=utcnow, configuration_revision=None, budget_policy=None):
        self.documents, self.settings, self.clock = documents, settings, clock
        self.budget_policy = budget_policy
        if budget_policy is not None:
            budget_policy.validate_settings(settings)
        from .versioning import runtime_manifest
        self.configuration_revision, self.manifest = runtime_manifest(settings)
        if configuration_revision is not None:
            self.configuration_revision = configuration_revision

    @staticmethod
    def key(job_id):
        if not re.fullmatch(r"[a-f0-9]{32}", job_id):
            raise JobError("NOT_FOUND", 404)
        return "job_" + job_id

    def _ledger(self, value, now):
        if self.budget_policy is not None:
            # A validation continuation expires rather than rolling over/resetting
            # its day or accepting a replaced policy/counter store.
            self.budget_policy.check_ledger(value, now)
        ledger = value or {"active": {}, "day": "", "daily_jobs": 0, "usage": {}}
        ledger["active"] = {key: entry for key, entry in ledger["active"].items() if entry["deadline_at"] > iso(now)}
        if ledger["day"] != now.date().isoformat():
            ledger.update(day=now.date().isoformat(), daily_jobs=0, usage={})
        return ledger

    def create(self, owner, request, idempotency_key):
        if not re.fullmatch(r"[A-Za-z0-9._:-]{8,128}", idempotency_key or ""):
            raise JobError("INVALID_IDEMPOTENCY_KEY", 422)
        request = DiscussionRequest.model_validate(request)
        modern = request.schema_version == "discussion-2.0"
        if modern and not self.settings.preparation_enabled:
            raise JobError("DISCUSSION_PREPARATION_DISABLED", 503)
        counts = [len(re.findall(r"\w+(?:['’.-]\w+)*|[^\w\s]", source.text)) for source in request.sources]
        if max(counts) > 240 or sum(counts) > 600:
            raise JobError("SOURCE_TOKEN_LIMIT", 422)
        payload = request.model_dump(mode="json")
        revision = digest(payload)
        job_id = hashlib.sha256((owner + "\0" + idempotency_key).encode()).hexdigest()[:32]
        key, now = self.key(job_id), self.clock()

        def change(values):
            old = values[key]
            if old is not None and old["expires_at"] > iso(now):
                if old["owner"] != owner or old["input_revision"] != revision:
                    raise JobError("IDEMPOTENCY_CONFLICT")
                return {}, public(old)
            ledger = self._ledger(values["admission"], now)
            admission_limit = self.settings.max_daily_jobs
            continuation = ledger.get("validation_budget_policy", {}).get("definition", {})
            if continuation.get("day") == ledger["day"]:
                # A persisted validation batch may only tighten API admission.
                admission_limit = min(admission_limit, continuation["max_daily_jobs"])
            daily_exempt = self.settings.daily_usage_exempt(owner) and not self.budget_policy and continuation.get("day") != ledger["day"]
            if not daily_exempt and ledger["daily_jobs"] >= admission_limit:
                # Daily admission is not temporary worker congestion. No job or
                # provider work is created, and a 30-second retry cannot help.
                tomorrow = now.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
                raise JobError("DISCUSSION_DAILY_LIMIT", 429,
                    retry_after=max(1, math.ceil((tomorrow - now).total_seconds())))
            if any(entry["owner"] == owner for entry in ledger["active"].values()):
                raise JobError("USER_JOB_LIMIT", 429)
            if len(ledger["active"]) >= self.settings.max_active_jobs:
                raise JobError("DISCUSSION_CAPACITY", 429)
            stages = [{"id": f"{kind}:{s.id}", "status": "pending", "attempts": 0, "error_code": None} for s in request.sources for kind in ("classify", "verify")]
            stages += [{"id": s, "status": "pending", "attempts": 0, "error_code": None} for s in ("assemble", "support", "oppose", "arbiter")]
            if modern:
                from .prepared import initial_stages
                stages = initial_stages(request)
            job = dict(
                schema_version=request.schema_version, job_id=job_id, id=job_id, owner=owner,
                input_revision=revision, revision=1, status="queued", created_at=iso(now), updated_at=iso(now),
                expires_at=iso(now + timedelta(seconds=self.settings.retention)),
                deadline_at=iso(now + timedelta(seconds=self.settings.job_timeout)),
                time_context=time_context(request.reference_date, request.time_zone, now).model_dump(mode="json"),
                request=payload, stages=stages, result=None, error_code=None, warnings=[],
                status_url=f"/api/v1/discussions/{job_id}", checkpoints={}, usage={}, calls={},
                lease=None, outbox={"pending": True, "generation": 1, "sent_at": None}, dispatch_token=uuid4().hex,
                synthesis_enabled=self.settings.synthesis_enabled, implementation_version="discussion-runtime-1",
                configuration_revision=self.configuration_revision, runtime_manifest=self.manifest,
                validation_budget_policy_sha256=(ledger.get("validation_budget_policy", {}).get("sha256")
                    if ledger.get("validation_budget_policy", {}).get("definition", {}).get("day") == ledger["day"] else None),
            )
            if modern:
                job.update(implementation_version="discussion-runtime-2", evidence_revision=0,
                    preparation_approved=False, source_revisions={}, source_context={}, receipts={}, actions={},
                    preparation_generation_limit=self.settings.preparation_generation_calls,
                    budget_limits={**BUDGETS, "generation_calls": self.settings.preparation_generation_calls + 3})
                # Bound new jobs by their actual source count, then protect the
                # three report prompts. The old flat 250k envelope was exhausted
                # by a normal five-source run before its cases could be written.
                # Persist the policy; old jobs and every daily counter stay intact.
                report_cap = int(self.manifest["configuration"]["DISCUSSION_GENERATION_CONTEXT_TOKENS"])
                job["budget_policy_version"] = "source-and-reports-1"
                job["budget_limits"]["input_tokens"] += (len(request.sources) - 1) * 100000
                if self.settings.synthesis_enabled and not request.facts_only:
                    job["budget_limits"]["input_tokens"] += 3 * report_cap
                if request.evidence_first:
                    # The old allowance covers the initial pipeline and reports.
                    # Add a bounded envelope for one proposal per source plus
                    # optional topic inference; otherwise an 8192-token recovery
                    # reservation can never fit beside three 8192-token roles.
                    proposal_count = min(self.settings.preparation_generation_calls,
                        len(request.sources) + int(request.suggest_focus))
                    output_cap = int(self.manifest["configuration"]["DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS"])
                    job["budget_limits"]["output_tokens"] += proposal_count * output_cap
            ledger["active"][job_id] = {"owner": owner, "deadline_at": job["deadline_at"]}
            ledger["daily_jobs"] += 1
            return {key: job, "admission": ledger}, public(job)
        return self.documents.transact([key, "admission"], change)

    def get(self, job_id, owner=None):
        job = self.documents.read(self.key(job_id))
        if job is None or (owner is not None and job["owner"] != owner) or job["expires_at"] <= iso(self.clock()):
            raise JobError("NOT_FOUND", 404)
        if job["status"] not in TERMINAL and job["deadline_at"] <= iso(self.clock()):
            self.recover(job_id)
            return self.documents.read(self.key(job_id))
        return job

    def _edit(self, job_id, function):
        key, now = self.key(job_id), self.clock()
        def change(values):
            job = values[key]
            if job is None or job["expires_at"] <= iso(now):
                raise JobError("NOT_FOUND", 404)
            ledger = self._ledger(values["admission"], now)
            result = function(job, ledger, now)
            job["revision"] += 1
            job["updated_at"] = iso(now)
            if job["status"] in TERMINAL:
                ledger["active"].pop(job_id, None)
                job["outbox"]["pending"] = False
            public(job)
            return {key: job, "admission": ledger}, result
        return self.documents.transact([key, "admission"], change)

    def cancel(self, job_id, owner):
        def cancel(job, ledger, now):
            if job["owner"] != owner:
                raise JobError("NOT_FOUND", 404)
            if job["status"] not in TERMINAL:
                job["status"] = "cancel_requested" if job["lease"] else "cancelled"
                job["error_code"] = "CANCELLED"
                job["outbox"]["pending"] = False
        self._edit(job_id, cancel)
        return public(self.get(job_id, owner))

    def candidates(self):
        ledger = self.documents.read("admission") or {"active": {}}
        return list(ledger["active"])

    def recover(self, job_id):
        def recover(job, ledger, now):
            if job["status"] in TERMINAL:
                return
            if job["deadline_at"] <= iso(now):
                job.update(status="expired", error_code="JOB_DEADLINE", lease=None)
                return
            lease = job["lease"]
            if lease and lease["expires_at"] <= iso(now):
                stage = next(s for s in job["stages"] if s["id"] == lease["stage"])
                paid = any(c["attempt_id"] == lease["attempt_id"] for c in job["calls"].values())
                if paid:
                    stage.update(status="uncertain", error_code="INTERRUPTED_PROVIDER_ATTEMPT")
                    job["warnings"].append("A provider attempt was interrupted; its cost or output is uncertain. It was not replayed.")
                elif stage["attempts"] >= self.settings.max_attempts:
                    stage.update(status="failed", error_code="STAGE_ATTEMPTS_EXHAUSTED")
                else:
                    stage.update(status="pending", error_code=None)
                job["lease"] = None
                job["outbox"] = {"pending": True, "generation": job["outbox"]["generation"] + 1, "sent_at": None}
                if stage["id"] == "assemble" and stage["status"] != "pending":
                    job.update(status="failed", error_code=stage["error_code"])
                    return
            if job["status"] == "cancel_requested" and not job["lease"]:
                job["status"] = "cancelled"
                return
            if not job["lease"]:
                self._schedule(job, now)
        self._edit(job_id, recover)

    def _schedule(self, job, now):
        pending = next((s for s in job["stages"] if s["status"] == "pending"), None)
        evidence_first = job["request"].get("evidence_first", False)
        if evidence_first and job.get("result") and "assemble" in job["checkpoints"] and not job.get("recovery_decided"):
            from ..discussion.recovery import needs_recovery
            if any(needs_recovery(s) for s in job["result"]["sources"]):
                job.update(status="waiting", lease=None, recovery_review=True)
                job["outbox"]["pending"] = False
                return
            job["recovery_decided"] = True
        if (job["schema_version"] == "discussion-2.0" and job["request"].get("suggest_focus")
                and not evidence_first and pending and pending["id"] != "focus"):
            job.update(status="waiting", lease=None)
            job["outbox"]["pending"] = False
            return
        if (job["schema_version"] == "discussion-2.0" and pending and pending["id"].startswith("verify:")
                and not evidence_first and not job["preparation_approved"]):
            job.update(status="waiting", lease=None)
            job["outbox"]["pending"] = False
            return
        if pending is None:
            complete = job["result"] is not None and all(stage["status"] == "completed" for stage in job["stages"]) and (job["request"].get("facts_only") or all(r["status"] == "completed" for r in job["result"]["roles"].values())) and all(s["status"] == "completed" for s in job["result"]["sources"])
            job["status"] = "completed" if complete else "partial" if job["result"] else "failed"
            return
        sent = job["outbox"]["sent_at"]
        if not job["outbox"]["pending"] and (sent is None or datetime.fromisoformat(sent.replace("Z", "+00:00")) + timedelta(seconds=self.settings.stage_timeout + 60) <= now):
            job["outbox"] = {"pending": True, "generation": job["outbox"]["generation"] + 1, "sent_at": None}

    def claim(self, job_id, stage_id=None):
        def claim(job, ledger, now):
            if job["implementation_version"] not in {"discussion-runtime-1", "discussion-runtime-2"} or job.get("configuration_revision") != self.configuration_revision:
                job.update(status="partial" if job["result"] else "failed", error_code="INCOMPATIBLE_JOB_VERSION", lease=None)
                return None
            if job["status"] in TERMINAL or job["status"] in {"cancel_requested", "waiting"} or job["lease"]:
                return None
            if job["deadline_at"] <= iso(now):
                job.update(status="expired", error_code="JOB_DEADLINE")
                return None
            stage = next((s for s in job["stages"] if s["status"] == "pending"), None)
            if stage is None or (stage_id is not None and stage["id"] != stage_id):
                return None
            attempt = uuid4().hex
            stage.update(status="running", attempts=stage["attempts"] + 1)
            job["lease"] = {"stage": stage["id"], "attempt_id": attempt, "expires_at": iso(now + timedelta(seconds=self.settings.lease_seconds)), "deadline_at": min(job["deadline_at"], iso(now + timedelta(seconds=self.settings.stage_timeout)))}
            job["status"] = "running"
            job["outbox"]["pending"] = False
            return deepcopy(job)
        return self._edit(job_id, claim)

    def _owned_lease(self, job, attempt, now):
        lease = job["lease"]
        if not lease or lease["attempt_id"] != attempt or lease["expires_at"] <= iso(now):
            raise JobError("STALE_LEASE")
        if job["status"] == "cancel_requested" or job["status"] in TERMINAL:
            raise JobError("CANCELLED")
        if min(job["deadline_at"], lease["deadline_at"]) <= iso(now):
            raise JobError("JOB_DEADLINE")
        return lease

    def check(self, job_id, attempt):
        job = self.get(job_id)
        self._owned_lease(job, attempt, self.clock())

    def heartbeat(self, job_id, attempt):
        def heartbeat(job, ledger, now):
            lease = self._owned_lease(job, attempt, now)
            lease["expires_at"] = iso(now + timedelta(seconds=self.settings.lease_seconds))
        self._edit(job_id, heartbeat)

    def dispatched(self, job_id, generation):
        def dispatched(job, ledger, now):
            if job["outbox"]["generation"] == generation:
                job["outbox"].update(pending=False, sent_at=iso(now))
        self._edit(job_id, dispatched)

    def account(self, job_id, attempt, amounts, *, provider=None, call_id=None, finish=False):
        if any(metric not in BUDGETS or type(n) is not int or n < 0 for metric, n in amounts.items()):
            raise ValueError("Unknown usage metric or invalid amount")
        def account(job, ledger, now):
            lease = self._owned_lease(job, attempt, now)
            if job.get("validation_budget_policy_sha256") is not None and self.budget_policy is None:
                raise JobError("VALIDATION_BUDGET_POLICY_REQUIRED")
            daily_limits = (self.budget_policy.limits(job) if self.budget_policy is not None
                else {metric: limit * self.settings.daily_budget_multiplier for metric, limit in DAILY_BUDGETS.items()})
            daily_exempt = self.settings.daily_usage_exempt(job["owner"]) and self.budget_policy is None
            delta = dict(amounts)
            if finish:
                call = job["calls"].get(call_id)
                if not call or call["attempt_id"] != attempt or call["status"] != "started":
                    raise JobError("INVALID_PROVIDER_ATTEMPT")
                # Reservations remain charged for any field the provider did not report.
                delta = {k: v - call["reserved"].get(k, 0) for k, v in amounts.items()}
                for k in ("jev_calls", "fred_requests", "generation_calls"):
                    if k in delta:
                        delta[k] = max(0, delta[k])
            daily_delta = {k: max(0, v) for k, v in delta.items()} if finish and call.get("day") != ledger["day"] else delta
            exceeds = False
            if job.get("budget_exhausted") and not finish:
                raise JobError("BUDGET_EXHAUSTED")
            if (not finish and job.get("budget_policy_version") == "source-and-reports-1"
                    and lease["stage"] not in {"support", "oppose", "arbiter"}
                    and job["synthesis_enabled"] and not job["request"].get("facts_only")):
                remaining_roles = sum(s["id"] in {"support", "oppose", "arbiter"}
                    and s["status"] == "pending" for s in job["stages"])
                config = job["runtime_manifest"]["configuration"]
                for metric, cap in (("input_tokens", int(config["DISCUSSION_GENERATION_CONTEXT_TOKENS"])),
                        ("output_tokens", int(config["DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS"]))):
                    if job["usage"].get(metric, 0) + delta.get(metric, 0) + remaining_roles * cap > job["budget_limits"][metric]:
                        recovery = lease["stage"].removeprefix("verify:") in job.get("recovery_originals", {})
                        raise JobError("RECOVERY_REPORT_BUDGET_RESERVED" if recovery else "REPORT_BUDGET_RESERVED")
            if (not finish and job["request"].get("evidence_first")
                    and lease["stage"].startswith("verify:")
                    and lease["stage"].split(":", 1)[1] in job.get("recovery_originals", {})
                    and job["synthesis_enabled"]):
                # Recovery may use spare output capacity, never the remaining
                # role reservations. No counters are reset and no limit grows.
                remaining_roles = sum(s["id"] in {"support", "oppose", "arbiter"}
                    and s["status"] == "pending" for s in job["stages"])
                output_cap = int(job["runtime_manifest"]["configuration"]["DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS"])
                if (job["usage"].get("output_tokens", 0) + delta.get("output_tokens", 0)
                        + remaining_roles * output_cap > job["budget_limits"]["output_tokens"]):
                    raise JobError("RECOVERY_REPORT_BUDGET_RESERVED")
            for metric, n in delta.items():
                if job["usage"].get(metric, 0) + n > job.get("budget_limits", BUDGETS)[metric] or (not daily_exempt and ledger["usage"].get(metric, 0) + daily_delta[metric] > daily_limits[metric]):
                    if finish and job["schema_version"] == "discussion-2.0":
                        exceeds = True
                    else:
                        raise JobError("BUDGET_EXHAUSTED")
            if job["schema_version"] == "discussion-2.0" and not finish and amounts.get("generation_calls", 0):
                preparing = lease["stage"].startswith(("prepare:", "focus")) or (job["request"].get("evidence_first") and lease["stage"].startswith("verify:"))
                spent = sum(c["reserved"].get("generation_calls", 0) for c in job["calls"].values()
                            if (c["stage"].startswith(("prepare:", "focus")) or (job["request"].get("evidence_first") and c["stage"].startswith("verify:"))) == preparing)
                limit = job["preparation_generation_limit"] if preparing else 3
                if spent + amounts["generation_calls"] > limit:
                    raise JobError("BUDGET_EXHAUSTED")
            for metric, n in delta.items():
                job["usage"][metric] = max(0, job["usage"].get(metric, 0) + n)
                ledger["usage"][metric] = max(0, ledger["usage"].get(metric, 0) + daily_delta[metric])
            if finish:
                call.update(status="finished", actual=amounts)
                if exceeds:
                    job["budget_exhausted"] = True
                    return "BUDGET_EXHAUSTED"
                return call_id
            if provider:
                new_id = uuid4().hex
                job["calls"][new_id] = {"provider": provider, "attempt_id": attempt, "stage": lease["stage"], "reserved": amounts, "status": "started", "day": ledger["day"]}
                return new_id
        result = self._edit(job_id, account)
        if result == "BUDGET_EXHAUSTED":
            raise JobError(result)
        return result

    def complete(self, job_id, attempt, output=None, error_code=None):
        def complete(job, ledger, now):
            nonlocal output, error_code
            lease = job["lease"]
            if not lease or lease["attempt_id"] != attempt:
                raise JobError("STALE_LEASE")
            stage = next(s for s in job["stages"] if s["id"] == lease["stage"])
            if job["status"] == "cancel_requested":
                stage.update(status="skipped", error_code="CANCELLED")
                job.update(status="cancelled", lease=None)
                return
            if job["status"] in TERMINAL or lease["expires_at"] <= iso(now):
                raise JobError("STALE_LEASE")
            if min(job["deadline_at"], lease["deadline_at"]) <= iso(now):
                error_code = "JOB_DEADLINE"
                output = None
            stage.update(status="failed" if error_code else "completed", error_code=error_code)
            if error_code:
                original = job.get("recovery_originals", {}).get(stage["id"].removeprefix("verify:")) if stage["id"].startswith("verify:") else None
                job["checkpoints"][stage["id"]] = ({**deepcopy(original), "status": "partial", "error_code": "RECOVERY_UNAVAILABLE"}
                    if original and "source" in original else {"error_code": error_code})
            else:
                job["checkpoints"][stage["id"]] = output
            if stage["id"] == "focus" and not error_code:
                from antagonist_contracts.discussion import DiscussionFocus
                job["suggested_focus"] = DiscussionFocus.model_validate(output).model_dump(mode="json")
            elif stage["id"] == "focus" and job["request"].get("evidence_first"):
                job["suggested_focus"] = {"text": "What do the supplied comments establish?", "source_id": None, "kind": "unclear"}
                job["warnings"].append("Topic generation was unavailable; a general discussion question is used.")
            if stage["id"] == "assemble":
                if error_code:
                    job.update(status="failed", error_code=error_code)
                else:
                    job["result"] = DiscussionResult.model_validate(output).model_dump(mode="json")
            elif stage["id"] in {"support", "oppose", "arbiter"} and job["result"]:
                role = DiscussionRole.model_validate(output) if not error_code else DiscussionRole(role=stage["id"], status="unavailable", error_code=error_code)
                job["result"]["roles"][stage["id"]] = role.model_dump(mode="json")
                job["result"] = DiscussionResult.model_validate(job["result"]).model_dump(mode="json")
            elif stage["id"].startswith(("classify:", "prepare:", "verify:")):
                self._project_sources(job)
            job["lease"] = None
            job["outbox"] = {"pending": True, "generation": job["outbox"]["generation"] + 1, "sent_at": None}
            if job["status"] not in TERMINAL:
                self._schedule(job, now)
            if error_code is None and len(encode(job).encode("utf-8")) > 650000:
                # Reserve space for cancellation, usage receipts and later failure records.
                raise DocumentTooLarge("Job result exceeds its storage allowance")
        try:
            self._edit(job_id, complete)
        except DocumentTooLarge:
            if error_code is not None:
                raise
            self.complete(job_id, attempt, error_code="RESULT_SIZE_LIMIT")

    def _project_sources(self, job):
        from ..discussion.engine import effective_request
        request = effective_request(job)
        sources = []
        for source in request.sources:
            verified = job["checkpoints"].get("verify:" + source.id)
            classified = job["checkpoints"].get("classify:" + source.id)
            if verified and "source" in verified:
                record = DiscussionSourceRecord.model_validate(verified)
            else:
                fields = {"source": source.model_dump()}
                if classified and "classification" in classified:
                    fields["classification"] = classified["classification"]
                    fields["mentions"] = classified.get("mentions", [])
                error = (verified or {}).get("error_code") or (classified or {}).get("error_code") or job["checkpoints"].get("prepare:" + source.id, {}).get("error_code")
                if error:
                    fields.update(status="error", error_code=error)
                record = DiscussionSourceRecord.model_validate(fields)
            prepared = job["checkpoints"].get("prepare:" + source.id, {}).get("preparation")
            if prepared:
                from antagonist_contracts.preparation import PreparationResult
                record.preparation = PreparationResult.model_validate(prepared)
            sources.append(record)
        from ..discussion.engine import target_for
        target = target_for(request, sources)
        result = DiscussionResult(schema_version=request.schema_version, facts_only=request.facts_only, target=target, sources=sources, citations=[DiscussionCitation(id="source:" + s.source.id, kind="source", source_id=s.source.id, label=s.source.author) for s in sources], evidence_revision=digest([s.model_dump(mode="json") for s in sources]), warnings=["Processing is incomplete. Source assertions are distinct from verified numerical results."])
        job["result"] = result.model_dump(mode="json")

    def preparation_action(self, job_id, owner, action, key):
        from .prepared import apply_action
        def change(job, ledger, now):
            apply_action(self, job, ledger, now, owner, action, key)
        self._edit(job_id, change)
        return public(self.get(job_id, owner))

    def save_prepared_receipt(self, job_id, attempt, sid, fingerprint, result):
        from antagonist_contracts import ClaimResult
        parsed = ClaimResult.model_validate(result).model_dump(mode="json")
        def change(job, ledger, now):
            lease = self._owned_lease(job, attempt, now)
            if lease["stage"] != "verify:" + sid:
                raise JobError("WRONG_RECEIPT_SCOPE")
            receipts = job["receipts"].setdefault(sid, {})
            if fingerprint in receipts and receipts[fingerprint]["result"] != parsed:
                raise JobError("EVIDENCE_REFRESH_REQUIRED")
            receipts.setdefault(fingerprint, {"result": parsed, "revision": job["evidence_revision"]})
        self._edit(job_id, change)
