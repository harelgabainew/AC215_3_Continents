# Martin — workstream

**Current workstream · November 4, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#task-board).

Martin and Harel share the non-cloud MS3 implementation and evaluation work; Pam
owns cloud execution/deployment. Data/RAG experience informs the new history,
eligibility and evidence boundaries, but does not restrict Martin to that workstream.
Choose concrete task leads/reviewers and record interfaces before handoff.

API orchestration and deterministic verification are implemented. The existing
observation client fetches bounded values at analysis time; metadata indexing is
not a numerical-history store. The [MS3 plan](../milestones/ms3/PLAN_ms3_v2.md)
proposes separate immutable ERE training histories. Neither historical vintages
nor that training workflow is implied by the current client.

The following October 18 handoff preserves its original review request and scope.
Later reviewed compositional interpretation is described in the
[current verification flow](../architecture/claim-verification-flow.md).

## October 18 reranker handoff from Harel

Review `services/rag_api/reranker.py`, `ranking_policy.py` and the `/search` hook.
MiniLM now reorders up to five existing candidates. Your encoder, catalog,
chunking, metadata and Chroma index are unchanged. Exact-ID/alias priority,
stable ties and the tail are preserved. Explicit real/nominal dollar units
constrain ranking. Original distances stay intact; `reranking` carries separate
scores and provenance. The unused selector `/embed` endpoint is removed.

The API still accepts only exact IDs/reviewed aliases; candidate order never
silently chooses a new interpretation. The older selector and verdict tree are
retired. Review the [source-separated results and official-prose regressions](../milestones/ms2/reranker-active.md).
No re-ingestion or re-embedding is needed. [Setup/rollback](../../services/rag_api/README.md#candidate-reranker)
describes active/shadow/off and explicit fallback. Your review remains pending.
