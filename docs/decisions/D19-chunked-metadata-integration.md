# D19: Integrate chunked retrieval with the working verifier

**November 4 scope note:** [D22](D22-active-reranking-and-model-retirement.md)
subsequently removed the shadow verdict model mentioned below. The chunking,
compatibility and API-owned observation decisions remain implemented. The
original PR #3 account is retained as dated history.

Date: 2026-10-16. Authorized by Harel during the PR #3 conflict review.

Combine Martin's sentence chunking and distinct-series search with the pinned
catalog, resumable ingestion, exact-ID/alias lookup, readiness and embedding
endpoints already on main. Metadata refresh remains an explicit operation via
`scripts/refresh_fred_catalog.py`; ingestion never selects a different catalog
by silently refreshing popularity rankings.

Every series has one or more `<series_id>#<number>` chunks. Readiness checks the
entire expected chunk set, not just whether each series has its first chunk.
Interrupted ingestion rebuilds incomplete series. A collection identity includes
catalog, encoder and chunking policy, preserving previous collections for rollback.
Search returns the actual matching chunk ID, unique series, match type and
catalog/encoder/document compatibility fields. The analysis adapter validates
these fields and preserves the chunk ID in the response.

The runtime FRED observation client stays in the analysis API. Martin's proposed
RAG `/data` endpoint is deferred until it can preserve exact observation windows,
revision consistency, validation and error semantics through a tested adapter.
His `fred.get_data` helper remains available for notebook exploration only.
Neither Chroma nor the application maintains a numerical observation store.

The deterministic verifier remains authoritative; the verdict model remains in
shadow mode. Catalog and encoder inputs to existing model artifacts are unchanged.
Chunking quality is not established by passing integration tests; compare recall
on the same labeled retrieval set before claiming an accuracy improvement.

This decision extends D14/D16's metadata policy. It does not claim milestone
acceptance or approval on behalf of teammates.
