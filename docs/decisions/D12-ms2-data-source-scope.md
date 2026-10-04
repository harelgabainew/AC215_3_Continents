# D12 — MS2 data-source scope: FRED only

| Field | Value |
|---|---|
| Decision ID | D12 |
| Date | 2026-10-04 |
| Status | Accepted by Harel on 2026-10-04. Restates confirmed direction **A06**. |
| Participants | Harel |

**Question:** Which providers are implemented in MS2?

**Selected option:**

**FRED only.** Census, USAspending, BLS, and BEA remain comment-only `TODO — Future milestone` placeholders in `antagonist_pipeline/providers/` (FUT-004). BLS/BEA come only from the archived 2026-09-24 TDD; the current docs name Census and USAspending.

**Alternatives considered:** Adding a second provider in MS2.

**Reason and evidence:** A06; Guide §6.1 and §10.2 keep the critical path FRED-first.

**Affected requirements/interfaces/tasks:** MS2-009 – MS2-013; FUT-004; REQ-DAT-008.

**Follow-up owner and review date:** Revisit when planning MS3.
