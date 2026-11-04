# The Antagonist: current technical architecture

**Implemented · November 4, 2026 · contract 0.9.0.** See the
[argument verification flow](argument-verification-flow.md) for the complete request
sequence, factual gates, errors, UI and provider limits.

| Component | Current responsibility |
| --- | --- |
| Web / Nginx | Single-person argument input; parent/subclaim review; selected evidence; same-origin API proxy |
| Analysis API | Backend-only Jev extraction, source context, per-statement RAG, typed compilation, FRED calls, deterministic verdicts and factual gates |
| Jev 1.14.0 | Hosted structured extraction; never a source of observed numerical evidence or truth verdicts |
| RAG API | Metadata search, frozen embeddings and the project-trained cross-encoder reranker |
| Chroma | Persistent index of 1,000 series descriptions, 1,288 chunks; no numerical histories |
| FRED | Exact observations acquired on demand, with dates, vintage and source provenance |
| ERE | Not implemented; relationship assessments remain unassessed |

Docker Compose still starts Chroma, one-off ingestion, RAG, API and web using
healthchecks. The original index and model artifacts are unchanged by argument
integration. Only Chroma mounts the index volume. API needs both backend secrets,
`JEV_API_KEY` and `FRED_API_KEY`; no browser credentials or trained model mounts.

The only project-trained model used at runtime remains the cross-encoder in RAG.
Jev is an external extraction model. Its use does not fulfill MS3's own training
and deployment requirements. Pam owns cloud delivery; Harel and Martin share the
remaining implementation. ERE/model selection and cloud release remain future work.

Shared contract definitions live in `packages/contracts`, prompt/compiler logic
in `ml`, orchestration/provider clients in `services/api`, and rendering in
`apps/web`. Production never imports experiment runners, answer labels, or the
retired grounder. The deterministic numerical verifier remains authoritative.

## Validation and history

See [integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md),
[tests](../../tests/README.md), [data inventory](../data-inventory.md), and
[restoration](../../infra/runbooks/restore.md). The earlier
[MS2 architecture](ms2-technical-architecture.md) and
[MS2 verification walkthrough](ms2-claim-verification-flow.md) remain historical
references for original results and design decisions.
