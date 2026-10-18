# Martin — workstream

> **TODO — Milestone 2** · WP3, WP4 (+ WP6 API orchestration + verifier, per D01)

FRED metadata acquisition/preprocessing, metadata/chunking, embeddings, Chroma, and retrieval, plus the client that fetches observations from FRED at analysis time. Observations are not downloaded or stored, and point-in-time vintages are out of scope ([D14](../decisions/D14-metadata-only-ingestion.md)). Proposed: API orchestration and the deterministic verifier. Record handoffs: catalog and observation client → Harel; `SeriesCandidate[]` → API.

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
