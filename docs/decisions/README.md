# docs/decisions

> **TODO — Milestone 2** · Coordinator: Harel · Tracker §3 · MS2-003

Decision records, one file per decision, using the template in Tracker §3.2. A record whose status says "team confirmation pending" is its author's decision (Harel's unless stated otherwise) and is not yet agreed by the listed participants.

| ID | Decision | Status |
|---|---|---|
| [D01](D01-api-verifier-ownership.md) | Martin leads API orchestration + verifier; Harel reviews | Accepted by Harel; confirmation pending |
| [D08](D08-python-package-naming.md) | `antagonist_api` / `antagonist_ml` / `antagonist_contracts`; RAG API at `services.rag_api` | Accepted by Harel; confirmation pending |
| [D10](D10-ms2-pipeline-order.md) | Retrieve Top-K → ground → exact lookup → verify | Accepted by Harel; confirmation pending |
| [D11](D11-frontend-framework.md) | React + TypeScript + Vite | Accepted by Harel; confirmation pending |
| [D12](D12-ms2-data-source-scope.md) | FRED only in MS2 | Accepted (restates A06) |
| [D13](D13-ms2-reranking.md) | Rule/metadata compatibility reranking in MS2 | Accepted by Harel; confirmation pending |
| [D14](D14-metadata-only-ingestion.md) | Ingest metadata only, straight into Chroma; fetch observations from FRED at analysis time; no point-in-time store | Accepted by Martin; confirmation pending |

Still open: D02 (catalog/operations), D03 (runtimes/locks), D04 (baseline model), D05 (example origins), D06 (artifact storage), D07 (Javier's expectations), D09 (resource bounds), and the env-var prefix left out of D08.
