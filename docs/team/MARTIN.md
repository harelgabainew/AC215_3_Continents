# Martin — workstream

**Current workstream · reconciled November 12, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#task-board).

Martin and Harel share the non-cloud MS3 implementation and evaluation work; Pam
owns cloud execution/deployment. Data/RAG experience informs the new history,
eligibility and evidence boundaries, but does not restrict Martin to that workstream.
Choose concrete task leads/reviewers and record interfaces before handoff.

API orchestration and deterministic verification are implemented. The existing
observation client fetches bounded values at analysis time; metadata indexing is
not a numerical-history store. Your predictor-selection prototype now has a
separate frozen seven-series history, reusable offline package, read-only report
service and optional application/UI integration. This does not change the
factual observation client's role or establish evaluated forecasting.

The [November 11 cloud record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
adds a successful Vertex ERE snapshot/selection/validation run, GCS serving
bundle and deployed ERE service. It does not record a cloud ERE diagnostic
request, held-out forecasting or independent recovery of the original local
snapshot/bundle. Your method review remains pending; cloud execution does not
decide its scientific questions or imply your acceptance.

## November 6 ERE integration review

Start with [ERE_MARTIN_REVIEW.md](../milestones/ms3/ERE_MARTIN_REVIEW.md).
It maps your original notebook to the packaged algorithm, guardrails, exact metric
eligibility, artifacts, API/UI behavior, reproduction commands and test evidence.
Review the method/sample/control choices and semantic coverage before expanding
the pilot. Your original notebook/helper and authored audit remain unchanged;
this request is an implementation review, not a reopened plan audit. Your review
and acceptance are pending. The runnable local bundle/raw snapshot still need a
handoff or verified remote publication; Git evidence alone is not that transfer.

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
