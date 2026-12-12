# The Antagonist: current technical architecture

**December 12 deployment:** Firebase Hosting now calls the GKE HTTPS gateway.
API, Discussion worker, Chroma, RAG and ERE run in namespace `antagonist` on
`antagonist-gke` (`us-central1`). RAG uses active reranking and loads the confirmed
GCS release at startup. Hosted ERE on-demand model context is enabled. GKE has
its own Firestore database, task queue and Chroma
volume. Cloud Run services remain deployed as the source of image/configuration
for Pulumi GKE releases. See the [current runbook](../../infra/runbooks/ms5-release-automation.md)
and [MS5 verification record](../milestones/ms5/README.md). Historical entries below
do not override this topology.

**December 3 synchronization:** [review and validation](../milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md).
The API, grounding, agents and ERE calculations retain the seven-phase release
implementation. The frontend adds live checkpoints and reorganized evidence;
comments-only input still supports an inferred, unattributed topic. Cloud RAG
configuration now enables active reranking and startup release loading. The full
local MS4 profile keeps shadow ordering. No fresh cloud execution was checked here.

**December 1 MS4 release:** the shared factual-gate adapter now has
an additive v3 multi-predictor ERE route, enabled in the reviewed release. Its typed source-owned receipt
travels through Claim, per-comment Discussion, recovery, case coverage, agent
context and the existing relationship panel. Recovery merges authoritative facts
before refreshing affected model context. V1/v2 remain readable. RAG can reconstruct
the checkpoint's original document representation for scoring; shadow retains
original ordering. [Evidence and limits](../milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md)
describe the implementation; the [release record](../milestones/ms4/documents/RELEASE_RECORD.md)
identifies actual cloud revisions and hosted checks. The dated status notes below
preserve their original checkpoints and are not the current deployment inventory.

**December 1 selected redesign:** [Option A - Finding first](../milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md) is implemented
locally. New Discussion `case-3` and Claim `claim-assessment-2` reports include cited
headlines, with short explanations and expandable evidence. Prompts are
`discussion-cases-10` and `claim-assessment-3`. Older reports remain readable without
regeneration; input, live evidence and optional recovery retain their flow.
The earlier implementation notes below describe their dated versions. Not pushed
or deployed.

**December 1 Phase 5 local implementation:** [Cases, coverage and Claim assessment](../milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md)
adds source-specific supporting/opposing cases, computed coverage, an arbiter
comparison and a durable two-sentence Claim assessment. The evidence-first and
optional recovery flow is preserved. Offline suites and bounded real-provider
checks passed after documented fixes; uncertain classification and general semantic
limits remain. Enabled locally for review, default-off for cloud; not pushed or
deployed. Earlier dated status notes below retain their historical scope.

**December 1 local flow correction:** With preparation enabled, new Claims run the
existing ArgumentPipeline first inside a durable preparation session, then offer
one optional recovery round. Disabled preparation uses `/analyze`. See
[Single Claim recovery](../milestones/ms4/documents/SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md).
Modern Discussion adds `evidence_first: true`: optional topic inference, original
per-source verification, evidence assembly, optional one-round recovery, then roles.
Historical jobs retain their old flow and runtime fingerprint. See [the correction record](../milestones/ms4/documents/PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).
This local change has not been pushed or deployed.

**Phase 4 local candidate:** [Shared Discussion preparation and cloud execution definitions](discussion-preparation-flow.md) are implemented behind default-off flags. Offline validation is complete; real-provider/cloud acceptance is deferred at Harel's request. No deployment or publication is implied.

**November 30 opt-in local addition:** [Claim preparation and clarification](claim-preparation-flow.md) adds a separate durable input/answer/execute path. Its [live acceptance remains open](../milestones/ms4/documents/PHASE3_IMPLEMENTATION_REPORT.md); the default legacy flow and prior cloud observations below are unchanged.

**Implemented · reconciled November 12, 2026 · contract 0.10.0.** Cloud observations
below are from November 11, not a new deployment or health check. See the
[argument verification flow](argument-verification-flow.md) for the complete request
sequence, factual gates, errors, UI and provider limits.

**November 21 local addition:** [Discussion Live](discussion-verification-flow.md)
now implements source-preserving classification, durable jobs, per-source reuse
of the argument executor, optional Vertex cases/arbiter and a separate frontend
workspace. The [follow-up evidence](../milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md)
records the matching UI, real example and enabled bounded local Vertex preview.
Five development jobs complete all 15 roles, with documented remaining quality
limits. Configuration defaults remain opt-in. Its Firestore/Cloud Tasks/private-worker Pulumi definitions are
not a cloud deployment; the dated MS3 cloud observations below remain historical.

**November 29 cloud addition:** those definitions are applied on the `dev` API stack,
with Discussion, dispatch and synthesis enabled. See the
[deployment record](../milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md);
hosted acceptance checks have not run.

| Component | Current responsibility |
| --- | --- |
| Web | Public landing page at `/` and analysis workspace at `/app`; argument input, claim review, selected evidence and statistical context; local Nginx proxy or Firebase Hosting with workspace API configuration and Google sign-in |
| Analysis API | Backend-only Jev extraction, source context, per-statement RAG, typed compilation, FRED calls, deterministic verdicts, factual gates and bounded optional ERE calls |
| Jev 1.14.0 | Hosted structured extraction; never a source of observed numerical evidence or truth verdicts |
| RAG API | Metadata search and frozen embeddings; project-trained cross-encoder reranking (active in the current GKE and Cloud Run deployment) |
| Chroma | Persistent index of 1,000 series descriptions, 1,288 chunks; no numerical histories |
| FRED | Exact observations acquired on demand, with dates, vintage and source provenance |
| ERE service | Optional frozen CPI-to-unemployment report by default; opt-in on-demand historical fits for eligible pairs. Neither mode assesses relationship validity. |
| Discussion job API/worker | Owner-scoped admission, immutable input/configuration, durable stages, per-source reuse of factual verification, polling and cancellation; optional generated roles |
| Discussion storage/dispatch | SQLite and local dispatcher in Compose; dedicated Firestore/Cloud Tasks and GKE worker for the hosted website; the earlier Cloud Run deployment remains available |

Docker Compose still starts Chroma, one-off ingestion, RAG, API and web using
healthchecks. The original index and model artifacts are unchanged by argument
integration. Only Chroma mounts the index volume. API needs both backend secrets,
`JEV_API_KEY` and `FRED_API_KEY`; no browser credentials or trained model mounts.
The optional `ere` Compose profile mounts a hash-validated report bundle read-only
and publishes no host port. `ERE_API_URL=http://ere:8003` enables API calls; leave
it blank to run factual verification without the service. The frozen mode uses
no provider key or request-time fitting. The opt-in mode (`ERE_ON_DEMAND=true`)
uses `FRED_API_KEY`, fetches fresh histories and refits without a bundle. A failed
or unsupported diagnostic never replaces the factual results.

The cross-encoder in RAG performs learned inference at request time; ERE reports
historical model selection and does not forecast. Jev is an external extraction model. Its use does not
fulfill MS3's own training requirements. Pam owns cloud delivery;
Harel and Martin share the remaining implementation. Held-out ERE evaluation,
forecast uncertainty, broader model coverage and generated explanation remain
unfinished.

## Cloud deployment

Pulumi stacks implement [data/Chroma](../../services/data/pulumi/README.md),
[RAG](../../services/rag_api/pulumi/README.md),
[ERE](../../services/ere/pulumi/README.md),
[Firebase auth](../../services/auth/pulumi/README.md),
[API](../../services/api/pulumi/README.md) and
[Firebase Hosting](../../apps/pulumi/README.md). The browser calls
the configured GKE API gateway directly; it does not use the local Nginx proxy.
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
diagnostic request is recorded. This workflow is not held-out forecasting or a
Vertex MiniLM training job. W&B tracking, that training run, dashboards/alerts
and independent artifact-recovery acceptance remain open. Source build commits
were not captured in the deployment record; do not infer them from image digests.

Shared contract definitions live in `packages/contracts`, prompt/compiler logic
in `ml`, orchestration/provider clients in `services/api`, and rendering in
`apps/web`. Production never imports experiment runners, answer labels, or the
retired grounder. The deterministic numerical verifier remains authoritative.
Runtime Dockerfiles copy package metadata and source without `ml/data` answer
files, test fixtures, golden datasets or experiments. Test targets copy their
required development labels separately. CI's first-party runtime image audit is
an additional artifact-boundary check; imported-code tests alone cannot establish
which data files an image contains.

## Validation and history

See [ERE application integration evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md),
[earlier argument integration evidence](../milestones/ms3/evidence/argument-integration-live-2026-11-04/README.md),
[tests](../../tests/README.md), [data inventory](../data-inventory.md), and
[restoration](../../infra/runbooks/restore.md). The earlier
[MS2 architecture](ms2-technical-architecture.md) and
[MS2 verification walkthrough](ms2-claim-verification-flow.md) remain historical
references for original results and design decisions.
