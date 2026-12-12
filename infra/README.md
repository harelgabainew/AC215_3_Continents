# Runtime, containers and runbooks

**December 1 release:** use the [release record](../docs/milestones/ms4/documents/RELEASE_RECORD.md)
for current main commits, Pulumi applies, immutable images and hosted acceptance.
The November checkpoint below is retained as historical evidence.

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

Component Dockerfiles live beside `apps/web`, `services/api`, `services/rag_api`,
`services/ere` and `ml`; root `compose.yaml` and `Makefile` provide the local runtime/test entry
points. The optional [justfile](../justfile) wraps existing Docker/uv commands,
including `just up`, `just test` and `just smoke`. The frontend is a static export served by unprivileged Nginx, alongside
the analysis API and persistent metadata RAG service.
The optional [ERE service](../services/ere/README.md) serves a read-only frozen
report on the internal network. With `ERE_API_URL` enabled, eligible passed
factual gates receive separate statistical context. It exposes no host port and
does not fit models or need provider credentials at request time.

The selected reranker also has a separate [training job and Dockerfile](../experiments/harel/semantic-grounding-2026-10/TRAINING.md).
It uses its own locked CPU environment, cache and output directory, outside
the default runtime stack. Use `train-reranker`/`test-training`; the retired
selector/verdict Makefile targets have been removed.

- [Startup](runbooks/startup.md): prerequisites, ports and readiness.
- [Discussion jobs](runbooks/discussion.md): optional SQLite/worker startup, Vertex credentials, cloud preparation and release gates.
- [Troubleshooting](runbooks/troubleshooting.md): observable failures and recovery.
- [Environment setup](../docs/engineering/environment-setup.md): tested runtimes and lock workflows.
- [Runtime architecture](../docs/architecture/ms2-runtime.md): service relationships, volumes and jobs.
- [Tests](../tests/README.md): isolated checks and opt-in live validation.

## Cloud operations

**Current implementation · reconciled November 12, 2026.** Pulumi manages
[data/Chroma](../services/data/pulumi/README.md),
[RAG](../services/rag_api/pulumi/README.md),
[ERE](../services/ere/pulumi/README.md),
[Firebase auth](../services/auth/pulumi/README.md),
[API](../services/api/pulumi/README.md) and
[Firebase Hosting](../apps/pulumi/README.md).

**Proposed · December 11, 2026.** A side-by-side GKE Autopilot copy of the API,
Discussion worker, Chroma, RAG and ERE is defined in [infra/gke](gke/pulumi/README.md)
(cluster) and [infra/gke-apps](gke-apps/pulumi/README.md) (workloads), deployed by the
manual **Deploy GKE** and **Deploy GKE apps** workflows. The site calls it only while
the Hosting stack's `apiUrlOverride` is set; otherwise users stay on Cloud Run.
The [November 11 cloud record](../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
observed these deployments, a live factual API result, sign-in/readiness in the
hosted browser and correlated API/RAG Cloud Logging entries. These are dated
observations, not a fresh availability check. Image digests were recorded; their
source build commits were not.

Cloud RAG used `RERANKER_MODE=off`, not the locally restored MiniLM reranker.
The Vertex ERE workflow runs snapshot → select → validate, writes GCS bundles
and supports manual promotion to the private report service. A successful run
and bundle-load event are recorded, but no cloud ERE diagnostic request is.
This is in-sample predictor selection, not held-out forecasting or MiniLM
training. W&B tracking, a Vertex MiniLM training run, dashboards/alerts and
independent bulk-artifact recovery remain open. Pipeline GCS bundles do not
establish publication or restore of the separate DVC candidates.

Pam owns cloud deployment. Harel and Martin share application/model code,
contracts and the executable handoff to Pam. The dated recovery evidence does
not establish a fresh independent full-stack setup rehearsal; cloud observations
have their separate dated record above.
