# Discussion jobs: local operation and cloud preparation

This runbook describes the opt-in Discussion infrastructure and its validation
boundaries. It does not establish hosted availability or model-quality acceptance.
Normal `docker compose up` retains the existing Single claim stack. Discussion
uses a separate job API and a shared API image with a worker entrypoint.

## Local startup

Complete the normal [startup prerequisites](startup.md), including backend Jev and
FRED credentials and the approved local RAG artifact. Keep secrets in `.env`.
The Discussion override adds a named SQLite volume and local dispatcher:

```powershell
just discussion-up
just discussion-status
just discussion-logs
```

`compose.discussion.yaml` enables job submission/dispatch, uses
`DISCUSSION_DEVELOPMENT_UID=local-user`, and keeps synthesis disabled by default.
Both startup recipes enable the `discussion` and `ere` profiles. API and worker
default to `ERE_API_URL=http://ere:8003`, using the existing frozen ERE bundle.
This Discussion default is independent of the ordinary stack's `ERE_API_URL`.
For an intentional facts-only diagnostic run, set `DISCUSSION_ERE_API_URL=`
explicitly empty in `.env`; omitting that override enables the local ERE URL.
ERE remains optional context after an eligible passed factual gate, not a new
factual verdict. The stop/status recipes include the same ERE profile.
This is one local workspace identity, not multi-user authentication. Keep the
existing loopback web/API bindings and do not publish/tunnel this configuration.
The backend rejects the development identity in cloud runtimes and with Firestore.
The API and worker share `/app/state/discussions.sqlite3`; only those two services
mount `discussion-state`. Restarting either process retains jobs/checkpoints.
SQLite is the implemented bounded local adapter; no Firestore emulator is
started. Its transaction tests do not establish managed Firestore/IAM parity.
An API/worker restart, a stopped-volume restart and cloud recovery are separate
acceptance checks.

Generation must be explicitly configured and evaluated. The user's selected
hosted provider is Vertex AI, with `gemini-3.8-flash` selected for a bounded
validation run capped at US$5. This run allowance is not a production spending
policy or evidence of model acceptance. Verify credentials and model availability
in each intended environment. Set the reviewed model and bounds before enabling
`DISCUSSION_SYNTHESIS_ENABLED=true`. Facts-only processing is a useful checkpoint,
not acceptance of the complete report workflow.

The prompt-v6 evaluation profile explicitly sets
`DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS=8192` after a v5 role truncated at the
4,096-token bound. The final five authored development cases completed all
fifteen roles and passed the recorded independent agent reviews; eligible ERE
also completed. This is development evidence, not held-out accuracy or human
acceptance. The evaluated-profile override does not change the 4,096-token code/Compose/Pulumi
default. Timeout remains 240 seconds, context reservation 65,536, and the per-job
32,768-token and daily 200,000-token aggregate allowances remain enforced.

For local Vertex development, obtain Application Default Credentials outside the
repository, set `DISCUSSION_ADC_PATH` to that file's absolute path, and set
`DISCUSSION_GENERATION_PROVIDER=vertex`, `DISCUSSION_VERTEX_PROJECT`,
`DISCUSSION_VERTEX_LOCATION` and `DISCUSSION_GENERATION_MODEL`. Then:

```powershell
just discussion-vertex-up
```

`compose.vertex.yaml` mounts the ADC file read-only into the worker only. It is
not included in Docker builds and does not expose credentials to the browser.
CLI login and ADC are distinct; an active `gcloud` login alone does not prove ADC
is usable. Cloud Run uses its service identity instead of this mount.

Stop while preserving all data:

```powershell
just discussion-down
```

Never use `down --volumes` for recovery. To return to the ordinary local feature
set, stop with that command and run normal `just up`; the saved Discussion volume
remains available for the next opt-in start. Do not remove a live SQLite database
or copy only its main file while WAL writes are active. Back up through SQLite's
backup API or stop both API and worker before copying the complete volume.

## Bounds and recovery

The initial defaults are two globally active jobs, twenty submissions per day,
one active stage per worker, a 900-second stage budget, two-hour job lifetime,
120-second renewable lease, at most two stage attempts and seven-day retention.
These are operational bounds, not measured capacity or quality targets. Input,
provider-call/token and model-output limits are also enforced by application
configuration. Review actual token/cost usage before increasing any bound.

Per-job output allowance is 32,768 tokens across Jev and report generation;
the daily output allowance remains 200,000. In a five-source development run,
Jev plus two cases consumed 16,145 output tokens, so the original 20,000 cap
correctly refused the arbiter's full 4,096-token reservation. The larger bounded
job allowance accommodates that measured workload without removing daily or
evaluation-dollar limits. Missing provider usage retains conservative reservations.

Poll the existing job after a browser refresh. Cancellation is a server request,
not closing a tab. Outbox reconciliation and leases resume compatible unfinished
work without re-running completed verification. A provider call interrupted
before its response is checkpointed has uncertain cost/output; do not manually
reset attempts or budgets to force a replay. Investigate sanitized job/stage IDs
and preserve evidence of the interrupted attempt.

## Cloud resource ownership and enablement

The API stack's `discussion.js` owns a named Firestore database, TTL policy,
Cloud Tasks queue, private Cloud Run worker, invocation identities, reconciliation
scheduler and an operational dashboard. `discussionInfrastructure` defaults to
false. Existing stacks create none of these resources until explicitly enabled.
The database and queue are protected resources; disabling the feature means
changing runtime flags, not setting infrastructure ownership back to false.

**Current `dev` stack, November 29, 2026:** these resources exist, and Discussion,
dispatch and synthesis are enabled. See the
[deployment record](../../docs/milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md).

For the authorized release, use the existing shared project and existing team
stacks described in the [cloud handoff](discussion-cloud-handoff.md). Add Discussion
resources behind disabled flags in the existing API stack. Do not adopt `(default)` Firestore or create a second owner of
Firebase authentication. The helper deliberately requires a named database and
the existing `authStack`. API/worker database roles are scoped by an IAM condition
to that database. User ownership remains enforced by the API because server IAM
does not apply Firebase client security rules.
For a new stack in an existing project, unique Discussion names alone are
insufficient: also choose a distinct API `serviceName` and `repositoryId`, and
review every shared API/IAM resource and downstream stack reference. The staging
example is for a new isolated stack; applying its names to an existing `dev`
stack can replace the current service/repository.

The worker has no public invoker. Cloud Tasks and Cloud Scheduler have separate
identities granted invocation only on that worker; API/worker can enqueue and
act as the task identity. The worker receives Jev/FRED secret access and private
RAG/ERE invocation, without direct Chroma network access. Vertex adds
`aiplatform.googleapis.com` and `roles/aiplatform.user` on the explicitly chosen
Vertex project. Generic HTTPS generation uses a pinned Secret Manager version
only on the worker. No frontend config contains generation credentials.

Important API-stack configuration:

| Setting | Default / purpose |
|---|---|
| `discussionInfrastructure` | `false`; creates resources only when explicit |
| `discussionEnabled` | `false`; allows new submissions |
| `discussionSynthesisEnabled` | `false`; allows generated cases/arbiter |
| `discussionDispatchEnabled` | `false`; allows dispatch/recovery |
| `discussionReconcilerPaused` | `true`; Scheduler does not trigger automatically |
| `discussionName` | `<api service name>-discussion`; use a unique staging name |
| `discussionDatabase` | `<discussion name>-jobs`; never `(default)` |
| `discussionGenerationProvider` | `disabled`, `vertex` or `openai_compatible` |
| `discussionGenerationModel` | No default; explicit reviewed model required for synthesis |
| `discussionGenerationSeconds`, `discussionMaxOutputTokens`, `discussionContextTokens` | Defaults `240`, `4096`, `65536`; the v6 evaluation profile explicitly uses `8192` output tokens, including reasoning tokens |
| `discussionVertexProject`, `discussionVertexLocation` | Stack project and `global`; review model availability |
| `discussionGenerationBaseUrl` | HTTPS endpoint for `openai_compatible` only |
| `discussionGenerationApiKey` | Pulumi secret, required only for enabled generic hosted synthesis |
| `discussionMaxInstances` | `2`; worker concurrency remains one |
| `discussionStageSeconds`, `discussionJobSeconds` | `900`, `7200` |
| `discussionMaxActiveJobs`, `discussionMaxDailyJobs`, `discussionMaxAttempts` | `2`, `20`, `2` |
| `discussionRetentionSeconds`, `discussionLeaseSeconds` | `604800`, `120` |
| `discussionNotificationChannels` | `[]`; existing Monitoring channel resource names in the stack project |
| `discussionAlertsEnabled` | `false`; only enable after routing and response validation |
| `imageDigest` | Full tested `registry/image@sha256:...`; bypasses rebuilding |
| `releaseTag`, `sourceRevision` | Optional release tag and full Git commit metadata when building |

Cloud Tasks queues created by the pinned Pulumi provider start running; the
submission/dispatch flags and paused scheduler prevent work during preparation.
For an emergency pause of already-enqueued delivery, pause the actual queue;
changing only the submission flag is not a queue pause. Review current jobs and
record the operator action before resuming. The SDK's configuration tests are not
a successful cloud preview, IAM check, database persistence test or deployment.

## Validation and promotion

```powershell
just test-infra
```

This uses the locked Pulumi Node packages and mocks. It creates no GCP resources.
After installing the Pulumi CLI and restoring authorized cloud credentials, run
`pulumi preview` from `services/api/pulumi` on the intended staging stack. Review
replacements, imports, secrets, names, IAM and deletion protection before any
apply. `deploy-api.yml` applies the checked-in stack settings on merges to `main`
without a preview step, so run the preview from an authorized machine before merging.

GCP login/ADC and Pulumi backend login are separate requirements. The checked-in
API `dev` config references `pamelafahimhlaing-gmail-com-org` stacks for auth, RAG
and ERE. A preview needs access to the intended API stack's state/secret
decryption and those referenced outputs. Do not create a replacement stack or
switch to a local backend to work around missing state access. The
[November 21 read-only inspection](../../docs/milestones/ms4/evidence/discussion-infra-2026-11-21/README.md)
records the observed access limits and existing service configuration.

After backend access is available, the safe order is to list accessible stacks,
inspect the explicitly named current stack without displaying secrets, establish
resource ownership and staging isolation, then prepare the staging config with
all submission/synthesis/dispatch flags off and the reconciler paused. Review a
preview against the intended state before applying. Using `imageDigest` avoids
an incidental image build during that preview. The pinned Docker-build provider
otherwise builds on preview by default (without registry export); this is not a
test run or deployment. Preserve the preview artifact and its exact source/config
identity. Do not run `pulumi refresh`, import, initialize replacement state or
apply as part of a read-only state inspection.

Build once and promote the tested digest. Current image builders publish mutable
tags but services already consume digests. A tag or digest alone is not proof of
the source checkout: record the commit, working-tree manifest if dirty, lock
hashes and model/prompt/contract/catalog/bundle versions. If RAG index identities
change, update the data-stack image, explicitly execute/validate ingestion, then
deploy RAG. A model-only serving-image promotion with identical catalog,
embedding and document identities can reuse the existing Chroma collection;
the [RAG deployment guide](../../services/rag_api/pulumi/README.md) describes that path.
The Discussion helper does not change Chroma or initiate ERE training.
Firebase Hosting's Pulumi build now runs `npm run check` before uploading a
changed frontend, including contract drift, formatting, lint, types, unit tests
and build. Browser, integration and security checks remain separate release
gates; runtime capabilities are obtained from the API, not a frontend secret or
independent compile-time Discussion flag.

For final coverage, freeze the candidate first and use the same `SOURCE_REVISION`
for all three rebuilt locked test images. Record a dirty-tree manifest hash with
the commit when the candidate is uncommitted; a commit alone is insufficient.
`just coverage` collects API (including Discussion lifecycle/API/pipeline tests),
RAG and ERE reports and enforces the executable-line union floor of 50%. The
reports retain individual source hashes and test exit status. Shared contracts
and ML are reported separately. Intermediate coverage does not validate later
source changes; see the [test guide](../../tests/README.md).

Staging acceptance must separately prove Firebase/CORS ownership, task OIDC,
Firestore transactions/TTL and size bounds, duplicate delivery, worker restart,
lease recovery, reconciliation, cancellation, budget exhaustion and safe partial
results. Show a real source-to-report job in the browser with matching logs and
artifact versions. Semantic acceptance and paid-provider measurement remain
separate from infrastructure tests. Verify actual active reranking before making
a learned-reranking release claim.

Before enabling generated reports for users, retain the separately reviewed
semantic acceptance set, predeclared critical-error thresholds and human review.
Authored regressions, provider connectivity probes and a successful development
job establish their recorded scope only. The local Docker/browser demonstration
must link one continuous job to its stored response and stage logs, with a false
or unresolved assertion and a non-factual contribution. Use complementary cases
for ERE/reranking when one case cannot legitimately exercise both.

The November 21 development review found cross-source authority wording despite
correct stored factual receipts. A narrow final guard now requires a cited
checked observation for the observed assessment/conclusion wording pattern.
Numeric-format allowances likewise remain limited to stored values, stored
calculations and explicitly signaled rounding; they do not establish prose meaning
or causal validity.
The original saved validation snapshot covered the authority guard offline only;
the [release follow-up](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/PROTOCOL.md)
records any subsequent paid validation and its semantic decision. Do not treat structural completion,
numeric checks or a completed role as semantic acceptance. Keep synthesis off
for release until the separate semantic gate is satisfied; the existing saved
jobs remain historical evidence and are not retroactively certified.

**November 29, 2026:** synthesis was enabled on the `dev` stack by Pam's decision
before this gate was satisfied. The gate is unchanged and still open.

## Monitoring and rollback

The helper declares a dashboard for queue depth and worker request outcomes.
When existing notification channels are explicitly configured, it also declares
two disabled-by-default alert policies: Cloud Tasks dispatch-delay P95 above
300,000 ms for ten minutes, and more than two worker HTTP 5xx responses in a
five-minute alignment window. These initial operational thresholds are not
measured latency SLOs. Provisioning them does not establish semantic monitoring
or alert-delivery acceptance. The [handoff](discussion-cloud-handoff.md) records
the existing project channel and the owner-run enablement sequence.
Inspect structured job/stage/attempt logs and application counters for stale
leases, queue age, latency, failures, generation usage and uncertain attempts.
Do not use job IDs as metric labels or put source discussions/tokens in logs.
Confirm notification channels, thresholds and a tested response procedure before
enabling outbound alerts. The dispatch-delay metric observes attempts after they
dispatch; it cannot detect a queue that never dispatches. The current implementation
does not implement oldest-queue-age or stuck-stage alerting,
latency SLOs, semantic canaries or sampled human review. Those thresholds, owners
and response receipts remain operational release requirements. The browser's
owner export includes original source text. Use the evaluation-only
`scripts/export_discussion_trace.py` to create a separate metadata-only trace;
see [its command and limits](../../scripts/README.md#discussion-trace-export-and-runtime-artifact-boundary).
Review retained dates/series/model fingerprints before sharing. The browser
export itself remains unredacted.

Rollback: disable new submissions/synthesis as needed, pause queue delivery and
the scheduler if processing is unsafe, preserve completed evidence, and drain or
cancel compatible jobs deliberately. Restore the previous tested API/worker
digest and frontend Hosting release. Keep persisted-schema readers compatible
or perform an explicit versioned migration; never delete the database/queue to
roll back code. ERE bundle promotion/rollback remains separate.

Reference behavior: [Cloud Tasks duplicates](https://docs.cloud.google.com/tasks/docs/common-pitfalls),
[task deadlines and OIDC](https://docs.cloud.google.com/tasks/docs/creating-http-target-tasks),
[Firestore database IAM conditions](https://docs.cloud.google.com/firestore/native/docs/manage-databases),
[Cloud Run deterministic URLs](https://docs.cloud.google.com/run/docs/triggering/https-request).
