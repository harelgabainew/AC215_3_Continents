"""Explicit, local-only daily continuation for a fixed evaluation batch.

Normal API/worker factories inject no policy and retain production daily limits.
The evaluation harness must preserve the same job store and independent USD ledger.
"""
import hashlib
import json
import os
import re
from copy import deepcopy
from datetime import date

from .repository import BUDGETS, DAILY_BUDGETS, JobError, iso


class ValidationBudgetPolicy:
    def __init__(self, value):
        expected = {"schema_version", "id", "day", "reason", "additional_jobs", "before", "max_daily_jobs", "daily_limits"}
        version = value.get("schema_version") if isinstance(value, dict) else None
        if version == "discussion-validation-budget-2":
            expected.add("supersedes_sha256")
        if not isinstance(value, dict) or set(value) != expected or version not in {
            "discussion-validation-budget-1", "discussion-validation-budget-2"
        }:
            raise ValueError("Invalid validation budget policy")
        if version == "discussion-validation-budget-2" and (not isinstance(value["supersedes_sha256"], str)
                or not re.fullmatch(r"[0-9a-f]{64}", value["supersedes_sha256"])):
            raise ValueError("An exact prior validation policy hash is required")
        if not isinstance(value["id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,100}", value["id"]):
            raise ValueError("Invalid validation policy ID")
        date.fromisoformat(value["day"])
        if not isinstance(value["reason"], str) or not 10 <= len(value["reason"]) <= 1000:
            raise ValueError("A bounded validation authorization reason is required")
        additional = value["additional_jobs"]
        before = value["before"]
        if type(additional) is not int or not 1 <= additional <= 5:
            raise ValueError("Validation continuation is limited to five additional jobs")
        if not isinstance(before, dict) or set(before) != {"daily_jobs", "usage"} or type(before["daily_jobs"]) is not int or before["daily_jobs"] < 0:
            raise ValueError("Expected admission counters are required")
        usage = before["usage"]
        if not isinstance(usage, dict) or set(usage) != set(BUDGETS) or any(type(n) is not int or n < 0 for n in usage.values()):
            raise ValueError("Exact existing usage counters are required")
        limits = {metric: max(DAILY_BUDGETS[metric], usage[metric] + additional * BUDGETS[metric]) for metric in BUDGETS}
        if value["daily_limits"] != limits or value["max_daily_jobs"] != before["daily_jobs"] + additional:
            raise ValueError("Validation limits must equal the finite existing-usage-plus-job allowance")
        self.value = deepcopy(value)
        self.sha256 = hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def validate_settings(self, settings):
        if settings.store != "sqlite" or not settings.development_uid or os.getenv("K_SERVICE") or os.getenv("FUNCTION_TARGET"):
            raise ValueError("Validation budget continuation is restricted to explicit local SQLite development")
        if settings.max_daily_jobs != self.value["max_daily_jobs"]:
            raise ValueError("API and worker DISCUSSION_MAX_DAILY_JOBS must match the validation policy")

    def _day(self, now):
        if now.date().isoformat() != self.value["day"]:
            raise JobError("VALIDATION_BUDGET_DAY_MISMATCH")

    def install(self, repository):
        """Install/reuse an exact allowance, preserving any superseded audit."""
        self.validate_settings(repository.settings)
        now = repository.clock()
        self._day(now)
        def change(values):
            ledger = values["admission"]
            if ledger is None or ledger.get("day") != self.value["day"]:
                raise JobError("VALIDATION_BUDGET_DAY_MISMATCH")
            existing = ledger.get("validation_budget_policy")
            if existing is not None:
                if existing.get("sha256") == self.sha256 and existing.get("definition") == self.value:
                    return {}, deepcopy(existing)  # Restart reuses the same finite ceiling.
                if self.value.get("supersedes_sha256") != existing.get("sha256"):
                    raise JobError("VALIDATION_BUDGET_POLICY_CONFLICT")
                if existing.get("definition", {}).get("day") != self.value["day"]:
                    raise JobError("VALIDATION_BUDGET_DAY_MISMATCH")
            elif self.value.get("supersedes_sha256") is not None:
                raise JobError("VALIDATION_BUDGET_POLICY_CONFLICT")
            before = self.value["before"]
            if ledger.get("daily_jobs") != before["daily_jobs"] or ledger.get("usage", {}) != before["usage"] or ledger.get("active"):
                raise JobError("VALIDATION_BUDGET_COUNTER_MISMATCH")
            audit = {"definition": deepcopy(self.value), "sha256": self.sha256, "applied_at": iso(now)}
            if existing is not None:
                history = ledger.setdefault("validation_budget_policy_history", [])
                if not isinstance(history, list):
                    raise JobError("VALIDATION_BUDGET_POLICY_CONFLICT")
                history.append({"policy": deepcopy(existing), "superseded_at": iso(now),
                                "superseded_by_sha256": self.sha256})
            ledger["validation_budget_policy"] = audit
            return {"admission": ledger}, deepcopy(audit)
        return repository.documents.transact(["admission"], change)

    def check_ledger(self, ledger, now):
        self._day(now)
        audit = (ledger or {}).get("validation_budget_policy", {})
        if (ledger or {}).get("day") != self.value["day"] or audit.get("sha256") != self.sha256 or audit.get("definition") != self.value:
            raise JobError("VALIDATION_BUDGET_POLICY_MISMATCH")

    def limits(self, job):
        if job.get("validation_budget_policy_sha256") != self.sha256:
            raise JobError("VALIDATION_BUDGET_JOB_MISMATCH")
        return self.value["daily_limits"]
