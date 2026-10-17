# Martin — workstream

> **TODO — Milestone 2** · WP3, WP4 (+ WP6 API orchestration + verifier, per D01)

FRED metadata acquisition/preprocessing, metadata/chunking, embeddings, Chroma, and retrieval, plus the client that fetches observations from FRED at analysis time. Observations are not downloaded or stored, and point-in-time vintages are out of scope ([D14](../decisions/D14-metadata-only-ingestion.md)). Proposed: API orchestration and the deterministic verifier. Record handoffs: catalog and observation client → Harel; `SeriesCandidate[]` → API.

## October 17 reranker handoff from Harel

Review `services/rag_api/reranker.py` and its startup/search hook in `api.py`.
The checkpoint scores the existing query and returned chunk documents; it does
not replace your encoder, catalog, chunking or Chroma search. `/search` preserves
all original records, order and distance values. Exact IDs and reviewed aliases
retain priority in the logged proposal. No ingestion or re-embedding is required.

`/ready` adds a separate `reranker` status. Optional shadow failures do not make a
complete index unready. Check the [integration report](../milestones/ms2/reranker-shadow.md)
for actual tests, ranking regressions and candidate provenance; the
[RAG README](../../services/rag_api/README.md#optional-shadow-reranker) has setup
and rollback commands. Team review and active-selection approval remain pending.
