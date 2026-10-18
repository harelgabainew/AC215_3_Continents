# D21 — Optional series reranker in shadow mode

**Superseded in part, October 18:** [D22](D22-active-reranking-and-model-retirement.md) removes both older classifiers and enables guarded candidate reranking. This dated decision remains history; deterministic calculations remain active.

| Field | Value |
|---|---|
| Decision ID | D21 |
| Date | 2026-10-17 |
| Status | Authorized by Harel and implemented; Martin/Pam review remains separate |
| Refines | [D13](D13-ms2-reranking.md) for evaluation-only neural scoring |

Load A's trained MiniLM cross-encoder inside `services/rag_api`, where its
transformer dependencies already exist. Score at most five retrieved documents
and log a proposed order. Preserve exact-ID/reviewed-alias priority and stable
ties in that proposal; return the original `/search` response unchanged.
The current grounder, observation client and deterministic verifier retain their
roles. No automatic top-ranked selection, new service or frontend contract is added.

The source experiments compare A (reranker), B (retriever), C (extraction) and
D (eligibility/ambiguity). Only A receives a runtime loader, and only in shadow
mode. B/C/D remain in `experiments/`; production imports none of that directory.
Frozen weights are exported offline through `ml/`, hash-checked, mounted read-only
and loaded once on CPU. Trained weights and local `.env` stay outside Git.

The committed default is `RERANKER_MODE=off`. Missing/incompatible optional
weights and scoring errors preserve ordinary retrieval, with availability and
counters in `/ready.reranker`. One inference runs at a time; busy requests skip
shadow scoring. This bounds concurrent work but adds synchronous latency when
scoring runs and does not impose a hard timeout. Rollback is `off` plus recreation
of RAG, without re-embedding or deleting Chroma.

Reason: A improved top-1 ranking on the authored challenge and team golden set,
but regressed on the small official-excerpt set. Candidate reranking cannot
recover absent evidence or repair claim parsing. Active selection needs a separate
decision backed by better evaluation of interpretation and abstention errors.
FUT-001 and milestone acceptance are not complete.

Harel supplies the export, model evaluation and integration. Martin reviews
candidate/document semantics and the retrieval boundary; Pam reviews operation
and reproducibility. These review assignments do not imply teammate sign-off.
See the [experiment](../../experiments/harel/semantic-grounding-2026-10/README.md),
[validation report](../milestones/ms2/reranker-shadow.md) and
[operation/rollback commands](../../services/rag_api/README.md#candidate-reranker).
