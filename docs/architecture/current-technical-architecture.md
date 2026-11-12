# The Antagonist: current technical architecture

**Implemented · reconciled November 12, 2026 · contract 0.10.0.** Cloud observations
below are from November 11, not a new deployment or health check. See the
[argument verification flow](argument-verification-flow.md) for the complete request
sequence, factual gates, errors, UI and provider limits.

| Component | Current responsibility |
| --- | --- |
| Web | Single-person argument input; parent/subclaim review; selected evidence; separate statistical context and provenance; local Nginx proxy or Firebase Hosting with runtime API configuration and Google sign-in |
| Analysis API | Backend-only Jev extraction, source context, per-statement RAG, typed compilation, FRED calls, deterministic verdicts, factual gates and bounded optional ERE calls |
| Jev 1.14.0 | Hosted structured extraction; never a source of observed numerical evidence or truth verdicts |
| RAG API | Metadata search and frozen embeddings; optional project-trained cross-encoder reranking (active locally with restored weights, off in the recorded cloud deployment) |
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
fulfill MS3's own training requirements. The separate
[Vertex/W&B reranker experiment](../../experiments/pam/reranker-vertex-ai/README.md)
records six completed CPU/T4 training runs without changing production weights.
Pam owns cloud delivery; Harel and Martin share the remaining implementation. Held-out ERE evaluation,
forecast uncertainty, broader model coverage and generated explanation remain
unfinished.

## Cloud deployment

Pulumi stacks implement [data/Chroma](../../services/data/pulumi/README.md),
[RAG](../../services/rag_api/pulumi/README.md),
[ERE](../../services/ere/pulumi/README.md),
[Firebase auth](../../services/auth/pulumi/README.md),
[API](../../services/api/pulumi/README.md) and
[Firebase Hosting](../../apps/pulumi/README.md). In this topology the browser calls
the configured Cloud Run API directly; it does not use the local Nginx proxy.
The API verifies Firebase ID tokens and an email allowlist when authentication
is enabled. Backend clients support Cloud Run identity tokens for private
downstream services. Sign-in is access control, not saved analysis/history.

The [November 11 record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
observed API/RAG/ERE Cloud Run services, Chroma on a Compute Engine VM, a completed
Cloud Run ingestion job, Firebase Hosting/sign-in, a live factual verdict and
correlated API/RAG Cloud Logging entries. Cloud RAG had `RERANKER_MODE=off`
because trained weights were absent; local active-reranker evidence does not
establish cloud model inference.

The [Vertex ERE pipeline](../../services/ere/vertexpipeline/README.md) runs
snapshot → select → validate and publishes a frozen serving bundle to GCS.
Its successful run and ERE bundle-load event are recorded, but no cloud ERE
diagnostic request is recorded in that November 11 evidence. This workflow is
not held-out forecasting or the separate tracked MiniLM training pipeline.

The [November 12 hosted request](../milestones/ms3/evidence/submission-2026-11-12/README.md)
subsequently returned two supported facts, a passed factual gate and a completed
ERE diagnostic. The relationship remained unassessed. Its report identity matches
the recorded cloud bundle; a fresh correlated logging trace was not captured.

Dashboards/alerts and independent artifact-recovery acceptance remain open. Source build commits
were not captured in the deployment record; do not infer them from image digests.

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
