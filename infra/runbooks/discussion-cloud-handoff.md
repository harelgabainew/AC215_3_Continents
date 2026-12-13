# Cloud Run Discussion handoff

**Historical procedure.** The original deployment used Cloud Run and its own job database, queue and scheduler. The current web route uses GKE. Start with [Discussion operations](discussion.md), [release automation](ms5-release-automation.md) and the [active GKE configuration](../gke-apps/pulumi/README.md).

Use this record to interpret older resource names and receipts. Its access assumptions, commands, approval state and rollout sequence apply to that historical environment. Confirm the target stack before any recovery work.

## December 1 candidate: evidence-first recovery and Phase 5

The [branch readiness record](../../docs/milestones/ms4/documents/PHASE5_BRANCH_READINESS.md)
covers the local candidate, not a cloud deployment. The existing API Pulumi
program supplies `phase5ReportsEnabled` and `claimAssessmentEnabled` to both
the API and private worker. Both default to false. Claim assessment also needs
`claimPreparationEnabled`; case reports need enabled Discussion synthesis.
Existing hosted provider, dispatch, reconciler and authentication prerequisites
still apply. Keep `LOCAL_UNLIMITED_DAILY_USAGE` local; hosted runtimes reject it.

Before a later deployment, inspect the existing stack and preview its changes.
Use one tested API image digest for the API and private worker, and publish the
matching frontend/contracts from the same candidate. Drain active jobs before
changing runtime/configuration identity: old stored results remain readable, but
unfinished work from a different runtime revision is deliberately not resumed.
Do not delete the Firestore database, queues, saved evidence or state to upgrade.
Capture current API/worker image digests, Hosting release and feature flags for
rollback. Revert that complete set if needed, rather than mixing old workers
with new API contracts. Validate authenticated Claim and Discussion execution on
the hosted stack after rollout; local fixtures and Pulumi mocks do not establish
hosted IAM, quota or provider readiness.

The Dockerfiles already include the new Python modules and generated web assets.
There are no additional dependencies, ports, databases or cloud resources for
this increment, and no checked-in stack settings were enabled by the review.

**November 29 status:** the API-stack part of this handoff was applied through
deploy-on-merge (pull request #31) in one step, not in the staged order below. See the
[deployment record](../../docs/milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md).
The access section predates deploy-on-merge: `deploy-api.yml` applies checked-in
stack settings with the repository's Pulumi token and deploy identity. The reranker
promotion, hosted acceptance checks and frontend steps were not performed. The rest
of this document is the November 21 handoff, kept as written.

**Main publication security follow-up, November 21:** use the current GitHub
`main` source and the patched web runtime
`us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/web@sha256:206e190c4f07fa834dfd229d20c3478ffb721956939562a94227f78c569afc23`.
The older web digest and source archive below are historical and superseded for
Docker deployment. Static frontend contents and API/model images are unchanged.
See [the scan and release QA](../../docs/milestones/ms4/evidence/main-release-qa-2026-11-21/README.md).
Use the current Dockerfile when rebuilding; no cloud apply is implied.

This is an operator handoff, not a deployment receipt. The authorized target is
the shared GCP project `the-antagonist-513806`, region `us-central1`, and its
existing Pulumi Cloud organization `pamelafahimhlaing-gmail-com-org`. On November
21 the user confirmed they do not have access to that organization. No replacement
state, import, new project, cloud apply or Firebase release was performed.

The [11:49 UTC control-plane snapshot](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/cloud-control-plane-20261121.json)
records actual cloud revision/digest/Hosting identities and a fresh permission
probe after Google login. It is not proof of service health or end-to-end behavior.
Local acceptance and the remaining semantic gate are recorded separately in the
[release-followup protocol](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/PROTOCOL.md).

## Access required before a real preview

GCP CLI login, Application Default Credentials, Firebase user login and Pulumi
Cloud membership are different credentials. The checked-in deployment README
explicitly uses Pulumi Cloud; all six Pulumi projects have no backend override.
The Windows and Ubuntu WSL installations have no authorized Pulumi session.
The shared project's two buckets have no `.pulumi/` prefix, and its three named
Secret Manager entries are the existing FRED, Jev and W&B credentials, not a
Pulumi credential. Secret payloads were not inspected. These checks support the
documented team backend; they do not authorize replacing it.

The smallest handoff is for a teammate who already has both team-state access
and deployment permissions to run the reviewed commands from the exact source
snapshot. Alternatively, the team administrator can grant this user's Pulumi
account access to the existing stacks and the project administrator can grant
the missing deployment permissions. Do not share personal tokens in chat or
commit credentials to the repository.

| Layer | Required access |
|---|---|
| Pulumi state | Read/update existing `antagonist-rag/dev`, `antagonist-api/dev`, `antagonist-web/dev`; read referenced `antagonist-data/dev`, `antagonist-auth/dev`, `antagonist-ere/dev`; decrypt existing stack secrets |
| Existing GCP identity | `hag046@g.harvard.edu`; direct project Editor and Billing Project Manager were observed, not Owner |
| Missing project permission | `resourcemanager.projects.setIamPolicy` for the scoped runtime grants |
| Resource permissions to verify/grant | `iam.serviceAccounts.setIamPolicy`, `run.services.setIamPolicy`, `cloudtasks.queues.setIamPolicy`, `secretmanager.secrets.setIamPolicy`, `datastore.databases.create` |
| Already returned by the fresh project probe | Artifact Registry upload, Cloud Run update, service-account act-as, Firebase Hosting update, Monitoring alert creation and log-metric creation |

The resource permissions above were not returned by the project-level
`testIamPermissions` probe; resource-level applicability must be checked by the
authorized deployer. This is an exact missing-permission list, not a request for
blanket Owner. An existing authorized teammate can deploy without expanding this
user's privileges.

## State and source review

The integration is published on GitHub main; application commit
`56a0c2dc1eb31ebee19cc6f97c5f9619598394e1` passed all eight Tests jobs.
Fetch the repository and use that tested application source or a reviewed later
documentation-only descendant. The older source-only archive in the
[artifact handoff](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/release-artifacts/README.md)
is historical and predates the web security fix. Retain the operator's existing
`Pulumi.dev.yaml` files and authorized state; these are not replaced by Git.
The owner still needs those stack configurations, referenced state and permissions.

Use `stack select`, never `stack init`, for the existing stacks. From the
corresponding directory, an authorized operator first runs:

```powershell
pulumi whoami --verbose
# services/rag_api/pulumi:
pulumi stack select pamelafahimhlaing-gmail-com-org/antagonist-rag/dev
pulumi config
pulumi stack output --json
# services/api/pulumi:
pulumi stack select pamelafahimhlaing-gmail-com-org/antagonist-api/dev
pulumi config
# apps/pulumi:
pulumi stack select pamelafahimhlaing-gmail-com-org/antagonist-web/dev
pulumi config
```

Do not use `--show-secrets`. Keep any state backup or plan in an operator-private
directory outside the repository. Check current resource ownership, reference
outputs, service names, repository names, secret versions and rollback identities
before editing config. No state refresh/import is needed merely to inspect.

Run `just test-infra` and any required cloud release gates against the selected
source. The published application has a green CI receipt; any additional runtime
change requires its applicable checks. Record the commit, build-source manifest,
component locks, Docker image IDs and registry digests. Previously built API/RAG
artifacts retain their original source-manifest provenance; publication does not
retroactively change their build metadata. Do not set `sourceRevision` to imply
that a dirty build equals the commit. The API and worker
must use one identical immutable image; `DISCUSSION_RELEASE_ID` is that image
reference, and runtime configuration/prompt fingerprints must match.

The API image override currently omits the Pulumi `api-image` build resource.
Newly declared builds use `retainOnDelete`, but an older stored resource may not
have that option. Inspect the real preview before using an override on `dev`.
If it proposes deleting a managed image/tag, retain that existing build resource
through a reviewed state-aware transition first. Never accept image deletion,
service/repository replacement, secret replacement or ownership adoption merely
to reach a digest-pinned release. This detail cannot be resolved without team
state access.

## Restore the approved reranker without reingestion

The approved existing export is `artifacts/series-reranker-v1`, version
`cross-encoder-16cd8f0835fdc919`; no retraining or new model candidate is required.
Manifest SHA-256:
`a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1`.
The complete weight SHA-256 is
`16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8`.

The [prepared artifact receipt](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/rag-model-promotion/README.md)
records successful offline parity, local index/search readiness, matching existing
cloud index identities, and publication to the existing registry. Its tested
immutable digest is
`us-central1-docker.pkg.dev/the-antagonist-513806/antagonist-data/rag@sha256:c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f`.
The cloud service still uses its prior digest with reranking off.

From repository root:

```powershell
docker build --target cloudrun-reranker `
  --build-context reranker-artifact=./artifacts/series-reranker-v1 `
  --build-arg RERANKER_MANIFEST_SHA256=a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1 `
  -f services/rag_api/Dockerfile `
  -t antagonist-rag-reranker-release:16cd8f0835fdc919 .
```

The separate context copies only eight allowlisted export files. The normal
runtime/cloudrun/ingest target is unchanged. The new target validates the complete
manifest and retains the pinned embedding cache. Audit the resulting image for
evaluation/test/golden data and credentials, run the real CPU parity fixture
offline, and verify `/ready` and `/search` against the existing local index.
Only then push an immutable release tag to the existing `antagonist-data`
repository and record the registry digest. Never overwrite `latest` for this
promotion. Verify the cloud's catalog/embedding/document/collection identity
matches before reusing its index; a code or image hash difference alone does not
require reingestion.

In `services/rag_api/pulumi`, set the **actual tested registry digest** and:

```powershell
pulumi config set imageDigest us-central1-docker.pkg.dev/the-antagonist-513806/antagonist-data/rag@sha256:c6b9d606e4f084fa2bb635751f091408ecb5c917209a90744c5b5d86dfc5200f
pulumi config set rerankerManifestSha256 a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1
pulumi config set rerankerModelVersion cross-encoder-16cd8f0835fdc919
pulumi config set rerankerMode shadow
pulumi preview --diff
```

`imageDigest` must be a full `us-central1-docker.pkg.dev/the-antagonist-513806/...@sha256:...`
reference. The expected change is only the existing RAG service revision and new
provenance outputs; its service identity, private invocation model, data-stack
reference, Chroma network and ingestion remain unchanged. Review the actual
preview before `pulumi up`. Verify authenticated `/ready` reports the expected
model and complete index, then exercise real searches with timing and candidate
provenance. Promote `rerankerMode=active` only after the same-policy parity gate;
retain the shadow and active receipts separately. A Cloud Run cold-start/runtime
measurement remains necessary even after a local image passes.

## Add Discussion behind flags in the existing API stack

The [published API/web artifacts](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/release-artifacts/README.md)
record the source-matched v6 API image, v3 web image and static frontend archive.
API and worker must both use
`us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/api@sha256:edfc443cb3c1c3acaafbf87f10df97b196721b8763ff892136b38716ef42e156`.
This artifact is uploaded; the existing cloud service has not been changed.

Use `services/api/pulumi` and the existing `antagonist-api/dev` state. Preserve its
service/repository names, FRED/Jev secrets, auth/RAG/ERE/data references and Firebase
allowlist. Do not apply `discussion.staging.example.yaml` to this stack: it is a
new-stack example and renames existing resources.

Set `discussionInfrastructure=true`, with `discussionEnabled=false`,
`discussionSynthesisEnabled=false`, `discussionDispatchEnabled=false`, and
`discussionReconcilerPaused=true`. Choose the explicit named Discussion database
and queue in the existing project. Configure Vertex `gemini-3.8-flash`, project
`the-antagonist-513806`, location `global`, timeout 240 seconds, explicit output cap
8,192 (`discussionMaxOutputTokens=8192`) and context reservation 65,536. The final
five authored v6 development cases completed all fifteen roles and passed the
recorded independent agent reviews, with eligible ERE completed. These are not
held-out accuracy or human-acceptance measurements. Code,
Compose and Pulumi defaults remain 4,096: the release profile must set the
reviewed override explicitly. Per-job 32,768 and daily 200,000 aggregate output
budgets remain unchanged. No API key is required for Vertex; the worker uses
its own service identity. Keep API and worker public generation settings identical.

After resolving the managed `api-image` retention guard above, the authorized
operator can prepare this disabled rollout from `services/api/pulumi`:

```powershell
npm ci --ignore-scripts --no-audit --no-fund
npm test
pulumi stack select pamelafahimhlaing-gmail-com-org/antagonist-api/dev
pulumi config set imageDigest us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/api@sha256:edfc443cb3c1c3acaafbf87f10df97b196721b8763ff892136b38716ef42e156
pulumi config set discussionInfrastructure true
pulumi config set discussionEnabled false
pulumi config set discussionSynthesisEnabled false
pulumi config set discussionDispatchEnabled false
pulumi config set discussionReconcilerPaused true
pulumi config set discussionGenerationProvider vertex
pulumi config set discussionGenerationModel gemini-3.8-flash
pulumi config set discussionVertexProject the-antagonist-513806
pulumi config set discussionVertexLocation global
pulumi config set discussionGenerationSeconds 240
pulumi config set discussionMaxOutputTokens 8192
pulumi config set discussionContextTokens 65536
pulumi config set discussionAlertsEnabled false
pulumi config set --path 'discussionNotificationChannels[0]' projects/the-antagonist-513806/notificationChannels/12312799718804857950
pulumi preview --diff
```

The commands above change local stack configuration and request a preview; they
do not constitute an executed preview receipt. Confirm configured resource names
are unused before the first provisioning. Keep the actual preview and exact
source/config identity in the operator's private evidence directory, review it,
then run `pulumi up` on that same selected stack. Do not apply if the preview
removes the existing image resource, replaces existing services/secrets/repository,
or changes unrelated resources.

The preview should add the named protected Firestore database and TTL/index
policy, bounded Cloud Tasks queue, three service identities, private Cloud Run
worker using the API image, scoped IAM, paused reconciliation Scheduler job,
dashboard and optionally disabled alerts. Firestore/Tasks APIs were not enabled
at the initial read-only check; enabling them is an explicit expected change.
The existing public API continues to enforce Firebase authentication. The worker
accepts only the task/reconciler identities and has no public invoker. Review
unexpected IAM, replacements or deletions before any apply.

After provisioning, run disabled-generation checks for Firebase ownership and
CORS; private-worker/incorrect-audience rejection; Firestore transactions and
payload limits; duplicate delivery; outbox reconciliation; worker interruption,
lease recovery, cancellation and retention. Enable admissions/dispatch and resume
the reconciler in a reviewed step. Preserve durable jobs during every transition.
Cloud TTL is asynchronous; inspect the configured policy and a real expiry test
without assuming immediate deletion.

Cloud generation is a separate acceptance step. The normal cloud worker does not
use the local evaluation SQLite dollar ledger. Before each cloud submission, the
validation operator must reserve the worst-case three role calls against the
same aggregate US$5 allowance already used locally, then reconcile actual usage.
Unknown responses retain their reservations. Do not reset daily counters or
increase production budgets to finish validation. See the current ledger and
semantic decision in the release-followup record before enabling synthesis.

## Frontend and actual-user acceptance

Deploy `apps/pulumi`, existing `antagonist-web/dev`, only after API acceptance.
The existing Firebase Hosting site and auth ownership remain unchanged.
`npm run check` is a build/upload prerequisite; browser/security/lifecycle tests
and semantic review are separate gates. Preview first, then apply the reviewed
frontend change. Preserve the actual prior finalized Hosting version.

The prepared web runtime is
`us-central1-docker.pkg.dev/the-antagonist-513806/antagonist/web@sha256:390a6ad5410b0c122690b21b53f10fb536b644be663741d559b3a29b3b10f932`.
Firebase uses its static export, not that Docker image. The source-matched local
archive at `artifacts/discussion-release-handoff-v6/frontend-dist-7a8994da3306567ec9cc341f72caab78d08d761c243abaccbe4179c7620c6a1b.tar.gz`
has SHA-256 `7a8994da3306567ec9cc341f72caab78d08d761c243abaccbe4179c7620c6a1b`.
It contains 28 static files, with no deploy-time `/app-config.json`. Verify the
archive and the [per-file/source manifest](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/release-artifacts/frontend-static-bundle.json)
before sharing or comparing it with a rebuild. The existing stack remains the
release owner and adds public runtime config from existing auth/API outputs;
do not invoke `deploy-hosting.mjs` independently to bypass state access.

Using the reviewed working-tree source handoff, run from `apps/pulumi`:

```powershell
npm ci --ignore-scripts --no-audit --no-fund
pulumi stack select pamelafahimhlaing-gmail-com-org/antagonist-web/dev
pulumi config
pulumi preview --diff
# After reviewing this exact preview and completing API/live acceptance:
pulumi up
```

Keep `siteId`, `authStack`, `apiStack` and project configuration unchanged. The
program runs the frontend build/check gate and creates a version/release in the
existing site. The archive serves as an exact tested-file reference; a changed
rebuild needs its own hash comparison and acceptance before release.

Sign in using the existing authorized Google user through the existing Firebase
frontend or `services/auth/pulumi/token-helper.js` at `http://localhost:5001`.
The helper accepts public `FIREBASE_CONFIG` when state-output lookup is unavailable.
Do not record bearer tokens, screenshots of tokens or user source text in public
evidence. A gcloud identity token is not a Firebase ID token. The official
[Identity Platform sign-in method](https://docs.cloud.google.com/identity-platform/docs/reference/rest/v1/accounts/signInWithIdp)
can create accounts and marks `autoCreate` deprecated; this handoff does not use
an undocumented no-create exchange, fabricated user or signed custom token.
Use the [normal Firebase Google sign-in flow](https://firebase.google.com/docs/auth/web/google-signin).

Demonstrate one continuous source-to-report browser job owned by that user,
refresh recovery, cancellation, factual gates, optional legitimate ERE and actual
active reranking. Check original Single claim and Demo flows. Cloud success must
have its own source/image/config and request evidence; local Docker success does
not establish these cloud checks.

## Monitoring, stop conditions and rollback

An existing enabled email channel named `Pam` was observed:
`projects/the-antagonist-513806/notificationChannels/12312799718804857950`.
Reuse it through `discussionNotificationChannels` if the operator confirms its
routing; do not create another recipient or send manual messages. Keep
`discussionAlertsEnabled=false` while provisioning. The two prepared policies
are P95 dispatch delay over five minutes sustained ten minutes, and more than two
worker HTTP 5xx responses per five-minute alignment window. Enable after a
controlled routing/response test. These are initial symptom thresholds, not an
achieved SLO; queue delay only measures attempts that actually dispatch.

The deployment operator owns immediate response until an explicit handoff is
recorded. The existing team guide assigns operational monitoring/deployment to
Pam; that historical allocation is not evidence of a new acceptance or agreement.
Inspect durable outbox/lease age, partial/failed stages and per-job/day usage;
successful HTTP delivery does not prove a successful report. Stop admissions and
synthesis on critical semantic errors, budget uncertainty or provider failures;
pause actual queue delivery and Scheduler if processing must stop. A submission
flag alone does not pause already-enqueued work.

Capture current identities again immediately before applying. The November 21
11:49 UTC rollback baseline was:

| Component | Existing identity |
|---|---|
| API | revision `antagonist-api-00009-4l7`, image `antagonist/api@sha256:f91adcc17d274f3bfd2eda3c7db40ec1d68bd8b76ce44a3282dd1cc93113eeaf` |
| RAG | revision `antagonist-rag-00002-z5s`, image `antagonist-data/rag@sha256:52032d2b926dd2a18e43fbc1a90bb1f34a7a4286bd38dba61f81c8e54fa93032`, mode `off` |
| ERE | revision `antagonist-ere-00001-62x`, image `antagonist-ere/ere@sha256:30ffb905640cd59f182ee4f063de03d4ec8d98c9fd5a3dec894dcf5ac85a4cf6` |
| Hosting | finalized version `sites/the-antagonist-513806/versions/5500574d8153b940`, release `1794355406481000` |

All image paths above have the prefix
`us-central1-docker.pkg.dev/the-antagonist-513806/`. In the authorized stacks,
restore the recorded full API/worker or RAG image digest and RAG mode, preview,
then apply. For RAG, reverting to the unchanged data-stack output by removing the
override is also valid only after confirming it still equals the captured digest.
Restore the captured finalized Hosting version through the authorized operator's
Hosting rollback flow and reconcile the Pulumi release output/trigger before the
next deployment. Do not delete Firestore, queue, completed evidence or the model
artifact as a code rollback. Incompatible in-flight jobs require an explicit
drain/cancel/migration decision; an older worker must not process a newer fingerprint.

Official metric definitions: [Cloud Tasks metrics](https://docs.cloud.google.com/monitoring/api/metrics_gcp_c)
and [Cloud Run metrics](https://docs.cloud.google.com/monitoring/api/metrics_gcp_p_z).
