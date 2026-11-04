# Chunked retrieval integration - October 16, 2026

> **Historical release record — October 16, 2026.** The embedded-Chroma shutdown advice and shadow verdict model below describe that release. Today Compose runs a separate Chroma service, and the old verdict model is retired. Use the [current RAG guide](../../../services/rag_api/README.md) and [startup runbook](../../../infra/runbooks/startup.md); retain the recorded measurements below as historical evidence.

[PR #3](https://github.com/harelgabainew/the-antagonist/pull/3) combines Martin's
metadata chunking with the live verifier and model integration on main.
[Decision D19](../../decisions/D19-chunked-metadata-integration.md) records the
resolution of overlapping work.

## Resulting behavior

- Ingest the pinned 1,000-series catalog, with explicit catalog refresh only.
- Build 1,288 sentence chunks; 131 series have multiple chunks. Every chunk
  retains its series metadata. Long notes are no longer truncated at 150 words.
- Return distinct series from semantic search, keeping the closest chunk for
  each. Preserve exact-ID lookup, reviewed aliases and semantic-only evaluation.
- Return actual chunk IDs and validate catalog, encoder and document-policy
  compatibility in the analysis API.
- Check the entire expected chunk set for readiness; repair partial-series
  ingestion and reuse complete indexes without writes.
- Keep the previous collection. The new collection identity includes catalog,
  embedding revision and chunking policy.
- Keep API-owned FRED observation validation, deterministic arithmetic and the
  authoritative verifier. The four-class model continues in shadow mode.
- Keep Martin's notebook FRED helper; defer the proposed RAG `/data` endpoint.

## Validation

Docker API/contracts/verifier tests: 3,210 passed. RAG tests: 37 passed, including
real temporary Chroma storage with a fake encoder (replacement of stale chunks,
distinct-series retrieval and exact lookup). Offline model training/export:
2 passed. Frontend test/build layer passed using the unchanged cached build.

Live Docker ingestion built 1,288 chunks for all 1,000 series. A second run
reported index reuse without writes. The earlier 1,000-document collection is
still present. All 1,000 exact-ID lookups and three distinct-series semantic
queries passed (four live integration tests).

The web/API/FRED smoke checks passed 13 comparisons, six amount claims and three
abstentions; the calculation script passed 12 cases; the shadow-model script
passed six cases covering all four labels. Both existing model artifacts were
enabled. All comparison responses retained actual chunk IDs and shadow mode.
See the [recorded summary](evidence/chunked-retrieval-live.json). Full request/
response records are saved locally under `artifacts/chunked-merge-2026-10-16/`.

These integration checks do not establish that chunking improves retrieval
accuracy. A controlled recall comparison on labeled claims remains future work.

## Run and rollback

Stop the running stack before ingestion opens the shared embedded database:

```powershell
docker compose down
docker compose up --build -d
```

Keep the existing root `.env`, optional model paths and artifacts. No new key is
needed. Do not remove the Chroma volume. Rebuilding an earlier checkout selects
its earlier collection, which is preserved; do not run old/new writers together.
See [RAG setup](../../../services/rag_api/README.md) for interfaces and policy.
