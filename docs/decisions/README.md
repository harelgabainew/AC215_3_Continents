# docs/decisions

Coordinator: Harel · Tracker section 3 · MS2-003

Decision records, one file per decision, using the template in Tracker §3.2. A record whose status says "team confirmation pending" is its author's decision (Harel's unless stated otherwise) and is not yet agreed by the listed participants.

| ID | Decision | Status |
|---|---|---|
| [D01](D01-api-verifier-ownership.md) | Martin leads API orchestration + verifier; Harel reviews | Accepted by Harel; confirmation pending |
| [D08](D08-python-package-naming.md) | `antagonist_api` / `antagonist_ml` / `antagonist_contracts`; RAG API at `services.rag_api` | Accepted by Harel; confirmation pending |
| [D10](D10-ms2-pipeline-order.md) | Retrieve Top-K → ground → exact lookup → verify | Accepted by Harel; confirmation pending |
| [D11](D11-frontend-framework.md) | Original single-page React + TypeScript + Vite frontend | Superseded by D20 |
| [D12](D12-ms2-data-source-scope.md) | FRED only in MS2 | Accepted (restates A06) |
| [D13](D13-ms2-reranking.md) | Original rule/metadata compatibility reranking plan | Refined by D21 for shadow evaluation only; active learned selection deferred |
| [D14](D14-metadata-only-ingestion.md) | Ingest metadata only, straight into Chroma; fetch observations from FRED at analysis time; no point-in-time store | Accepted by Martin; confirmation pending |
| [D15](D15-unrate-first-slice.md) | Implement one UNRATE monthly comparison path, rule grounder, verifier and Docker integration | Authorized by Harel; implementation awaits team review |
| [D16](D16-fred-1000-examples.md) | Executable exact-ID examples for 1,000 series, reviewed aliases for three series, live point requests | Authorized by Harel; implementation awaits team review |
| [D17](D17-calculations-and-selector.md) | Percent/year-over-year/annual-mean calculations and a trained three-series selector | Authorized by Harel; implementation awaits team review |
| [D18](D18-verdict-model-target.md) | Main model predicts four verdict classes; verifier stays authoritative during evaluation | Explicitly selected by Harel; implemented, team review pending |
| [D19](D19-chunked-metadata-integration.md) | Chunked metadata retrieval with pinned ingestion and API-owned observation validation | Authorized by Harel; implemented in PR #3 integration |
| [D20](D20-canonical-frontend.md) | Canonical review workspace, explicit demos, static Vinext export and frontend quality gates | Authorized by Harel; implemented, broader team acceptance remains separate |
| [D21](D21-shadow-series-reranker.md) | Optional trained cross-encoder inside RAG; proposed rankings logged without changing results | Authorized by Harel; implemented and locally validated, team review pending |

Still open: D02 (catalog/operations), D03 (runtimes/locks), D04 (baseline model), D05 (example origins), D06 (artifact storage), D07 (Javier's expectations), D09 (resource bounds), and the env-var prefix left out of D08.

- [D22: active reranking and classifier retirement](D22-active-reranking-and-model-retirement.md) supersedes the current model roles in D17/D18 and the shadow-only limit in D21.
