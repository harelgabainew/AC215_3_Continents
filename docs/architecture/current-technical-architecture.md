# The Antagonist: current technical architecture

**Implemented · November 6, 2026 · contract 0.10.0.** See the
[argument verification flow](argument-verification-flow.md) for the complete request
sequence, factual gates, errors, UI and provider limits.

| Component | Current responsibility |
| --- | --- |
| Web / Nginx | Single-person argument input; parent/subclaim review; selected evidence; separate statistical context and provenance; same-origin API proxy |
| Analysis API | Backend-only Jev extraction, source context, per-statement RAG, typed compilation, FRED calls, deterministic verdicts, factual gates and bounded optional ERE calls |
| Jev 1.14.0 | Hosted structured extraction; never a source of observed numerical evidence or truth verdicts |
| RAG API | Metadata search, frozen embeddings and the project-trained cross-encoder reranker |
| Chroma | Persistent index of 1,000 series descriptions, 1,288 chunks; no numerical histories |
| FRED | Exact observations acquired on demand, with dates, vintage and source provenance |
| ERE report service | Optional frozen predictor-selection report for monthly CPI growth → UNRATE level; in-sample context, with relationship assessments still unassessed |

Docker Compose still starts Chroma, one-off ingestion, RAG, API and web using
healthchecks. The original index and model artifacts are unchanged by argument
integration. Only Chroma mounts the index volume. API needs both backend secrets,
`JEV_API_KEY` and `FRED_API_KEY`; no browser credentials or trained model mounts.
The optional `ere` Compose profile mounts a hash-validated report bundle read-only
and publishes no host port. `ERE_API_URL=http://ere:8003` enables API calls; leave
it blank to run factual verification without the service. ERE uses no provider
keys, downloads or fitting during requests. A failed or unsupported diagnostic
never replaces the factual results.

The cross-encoder in RAG performs learned inference at request time; ERE serves
the result of an offline fitted model-selection experiment. It does not refit or
forecast during analysis. Jev is an external extraction model. Its use does not
fulfill MS3's own training and deployment requirements. Pam owns cloud delivery;
Harel and Martin share the remaining implementation. Held-out ERE evaluation,
forecast uncertainty, broader model coverage and cloud release remain unfinished.

Shared contract definitions live in `packages/contracts`, prompt/compiler logic
in `ml`, orchestration/provider clients in `services/api`, and rendering in
`apps/web`. Production never imports experiment runners, answer labels, or the
retired grounder. The deterministic numerical verifier remains authoritative.

## Validation and history

See [ERE application integration evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md),
[earlier argument integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md),
[tests](../../tests/README.md), [data inventory](../data-inventory.md), and
[restoration](../../infra/runbooks/restore.md). The earlier
[MS2 architecture](ms2-technical-architecture.md) and
[MS2 verification walkthrough](ms2-claim-verification-flow.md) remain historical
references for original results and design decisions.
