# Preparation budget counters and caps persist.
from datetime import UTC, datetime, timedelta

import pytest

from antagonist_api.jobs.storage import SQLiteDocuments
from antagonist_api.preparation.repository import (
    PreparationError,
    PreparationRepository,
)
from scripts.preparation_integrated_budget import APPROVAL, KEY, IntegratedBudget
from tests.unit.test_preparation import request


@pytest.mark.parametrize("local_owner", [None, "existing-owner"])
def test_integrated_allowance_retains_counters_caps_and_expiry(tmp_path, local_owner):
    now = datetime(2026, 11, 30, 18, tzinfo=UTC)
    docs = SQLiteDocuments(str(tmp_path / "ledger.sqlite"))
    docs.transact(
        ["admission"],
        lambda _: (
            {
                "admission": dict(
                    day="2026-11-30",
                    active={},
                    daily_jobs=14,
                    usage=dict(output_tokens=205453, generation_calls=22),
                )
            },
            None,
        ),
    )
    policy = IntegratedBudget.authorize(
        docs, now, approval=APPROVAL, fingerprint="frozen"
    )
    repo = PreparationRepository(docs, clock=lambda: now, budget_policy=policy, unlimited_daily_owner=local_owner, daily_budget_multiplier=2)
    value = repo.create("existing-owner", request(), "integrated-case-one")
    lease = repo.claim(value["id"], "existing-owner", 0)
    call = repo.account(
        value["id"],
        "existing-owner",
        0,
        lease["token"],
        {"output_tokens": 8192},
        provider="jev",
    )
    assert docs.read("admission")["usage"]["output_tokens"] == 213645
    repo.account(
        value["id"],
        "existing-owner",
        0,
        lease["token"],
        {"output_tokens": 100},
        call_id=call,
    )
    assert docs.read("admission")["usage"]["output_tokens"] == 205553
    ledger = docs.read("admission")
    ledger["usage"]["input_tokens"] = policy.daily_limits["input_tokens"]
    docs.transact(["admission"], lambda _: ({"admission": ledger}, None))
    with pytest.raises(PreparationError, match="BUDGET_EXHAUSTED"):
        repo.account(value["id"], "existing-owner", 0, lease["token"], {"input_tokens": 1}, provider="jev")
    repeated = IntegratedBudget.authorize(
        docs, now, approval=APPROVAL, fingerprint="frozen"
    )
    assert repeated.record["started_at"] == policy.record["started_at"]
    assert docs.read("admission")[KEY]["sessions"] == [value["id"]]
    with pytest.raises(PreparationError, match="EXPIRED"):
        policy.check_ledger(docs.read("admission"), now + timedelta(hours=3))
    with pytest.raises(ValueError, match="changed"):
        IntegratedBudget.authorize(docs, now, approval=APPROVAL, fingerprint="changed")
