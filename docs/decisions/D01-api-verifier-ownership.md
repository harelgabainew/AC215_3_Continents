# D01 — API orchestration and verifier ownership

**November 4 scope note:** This records the original MS2 allocation and its
pending confirmation. The [MS3 draft](../milestones/ms3/PLAN_ms3_v2.md#12-work-packages-and-concrete-acceptance)
records Harel's proposed Pam-cloud/Harel-and-Martin-shared allocation for the
next milestone. It does not retroactively change this decision or claim teammate
acceptance.

Update 2026-10-15: [D15](D15-unrate-first-slice.md) records Harel taking the bounded first UNRATE verifier/integration slice under this decision's fallback. Wider team ownership confirmation remains pending.

| Field | Value |
|---|---|
| Decision ID | D01 |
| Date | 2026-10-04 |
| Status | Accepted by Harel on 2026-10-04 · **team confirmation pending**. Tracker lists all three members as participants; Martin must confirm capacity. |
| Participants | Harel (decided); Martin and Pam to confirm |

**Question:** Who owns API orchestration and the deterministic numerical verifier?

**Selected option:**

**Martin** leads API orchestration (`services/api`) and the deterministic verifier. **Harel** reviews model semantics, numerical semantics, and integration.

Fallback: if Martin's data/RAG load is too high, the verifier (`antagonist_api.verification`) moves to Harel. Record that as a superseding decision.

**Alternatives considered:** Harel leads the verifier; split API/verifier between Martin and Harel from the start.

**Reason and evidence:** Matches the proposal in Guide §9.1 and the README team table. It keeps the retrieval→observation→verification data path with one owner.

**Affected requirements/interfaces/tasks:** MS2-019, MS2-020; SRS REQ-VER-*, REQ-API-*; owner labels in `services/api/` and `configs/verifier_policy.yaml`; risk R02.

**Follow-up owner and review date:** Harel to confirm with Martin at the next team check-in; revisit if R02 materializes.
