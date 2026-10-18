# D13 — MS2 candidate reranking

**October 18 current decision:** [D22](D22-active-reranking-and-model-retirement.md)
enables guarded MiniLM candidate ordering. Grounding and verdict authority remain
deterministic. The October 17 follow-up and original decision below are history.

**October 17 follow-up:** [D21](D21-shadow-series-reranker.md) permits an optional
learned reranker for shadow measurement only. It does not change candidate
selection or verdicts. The original decision below is retained as the planning
record; active learned reranking remains deferred.

| Field | Value |
|---|---|
| Decision ID | D13 |
| Date | 2026-10-04 |
| Status | Accepted by Harel on 2026-10-04 · **team confirmation pending**. |
| Participants | Harel (decided); Martin to confirm |

**Question:** What reranking does retrieval do in MS2? (Now in `services/rag_api`; originally planned as `antagonist_pipeline/retrieval/reranker.py`.)

**Selected option:**

**Rule/metadata compatibility reranking only.** It filters or reorders candidates by units, frequency, geography/population, and time definition (REQ-RET-005). A learned reranker is future work (FUT-001) and must beat the baseline in an evaluation report first.

**Alternatives considered:** Learned cross-encoder reranker in MS2; no reranking.

**Reason and evidence:** REQ-RET-005 requires compatibility checks beyond rank; Guide §5.2 defers learned components until failures are understood.

**Affected requirements/interfaces/tasks:** MS2-012, MS2-013; FUT-001.

**Follow-up owner and review date:** Martin implements; Harel reviews against the evaluation set (MS2-017).
