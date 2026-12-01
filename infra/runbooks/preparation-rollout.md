# Claim and Discussion preparation rollout

Originally prepared November 30 for local deployment. Harel chose offline
validation for that checkpoint; its six-session provider batch remains deferred.
The separately authorized December 1 release and hosted checks are recorded in
the [release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md).
Do not activate provider checks as part of an ordinary local build.
See [architecture](../../docs/architecture/discussion-preparation-flow.md) and
[verification](../../docs/milestones/ms4/documents/PHASE4_IMPLEMENTATION_REPORT.md).

## Candidate and preview

1. Record the reviewed branch/SHA, build both actual runtime images and record
   digests. API and private worker must use the same candidate digest. Export
   contracts and check generated browser schemas before building the web client.
2. Record current API/worker image digests, active jobs, flags, queue/Scheduler
   state and service identities without dumping secrets. Drain old active work,
   including waiting jobs, before changing the runtime fingerprint. Keep existing
   documents, admission counters, uncertain reservations and TTL protections.
3. Review `pulumi preview --diff` in `services/api/pulumi` for the intended stack.
   Do not apply implicitly. Existing shared named Firestore database, private
   Cloud Run worker, queue, scheduler and IAM are reused; do not add a public
   Claim worker or duplicate store. The disabled flags must preserve old intake.
4. Preview the final enabled combination only after publication/deployment is
   authorized: `discussionInfrastructure=true`, a real `authStack`,
   `discussionEnabled=true`, `discussionPreparationEnabled=true`,
   `claimPreparationEnabled=true`, `discussionDispatchEnabled=true`,
   `discussionReconcilerPaused=false`. Require the reviewed provider/model,
   task and reconciler identities and downstream Jev/RAG/FRED/ERE configuration.
   Keep synthesis explicit (`discussionSynthesisEnabled`); it does not control
   the proposer/topic generator. Jev's API key/account is separate from the
   generation provider's credentials/billing.
5. Default preparation allocation is eight calls per Discussion job
   (`discussionPreparationGenerationCalls`), with three report calls reserved.
   Existing token/daily limits still apply. Neither this setting nor a Pulumi
   change authorizes new validation spending. Retain the prior $5 cumulative
   Vertex validation cap and exhausted Phase 3 accounting.

## Hosted activation and smoke matrix (not executed)

After an authorized apply, verify actual image digests and capabilities rather
than inferring success from a deployment log. API and worker must agree on
catalog, schema, code, model, acquisition and configuration identities.

| Check | Required observation |
|---|---|
| Health and auth | API liveness and private worker health; unauthenticated/wrong-principal internal requests rejected; no public worker IAM |
| Disabled feature | Capability false; v1 Claim/Discussion still usable; new v2 intake rejected |
| Claim | Owner creates, clarifies and explicitly executes; task dispatch and a factual receipt observed |
| Discussion | Each comment has its own preparation; partial review exposes independent facts |
| No title | Topic generated from all selected comments, reviewed, never attributed as a participant |
| Resume | Refresh uses the same job; a duplicate action/task makes no duplicate paid call |
| Change | Answer/focus edit removes stale roles; unchanged receipts reused only under matching identity |
| Failure | Unsupported/quoted/unknown checks never acquire a factual verdict; provider failure preserves prior evidence |
| Boundaries | Another owner cannot read/write; expired/cancelled/revised tasks cannot publish |
| Recovery | Reconciler sends pending work; ambiguous paid work is retained without automatic paid replay |
| Operational | Queue delay/worker errors visible; actual provider usage/limits and original deadlines retained |

Real smoke needs its own bounded allowance and recorded credentials/quota check.
Do not run `/ready` as a supposedly free health probe: it invokes live providers.
Cloud IAM, provider transport, FRED vintage availability and task timing remain
unverified by the offline tests.

## Rollback

1. Stop new preparation intake and stop dispatch/reconciliation; allow already
   leased work to drain or cancel it while preserving evidence. Pause before
   changing a configuration fingerprint. Disabling only the browser is insufficient.
2. Set both preparation flags false, retaining data, schema readers and budgets.
   Current candidate code can still read stored v2 records. An older binary is
   not guaranteed to understand them; prefer the compatible candidate with flags
   off. Pin the prior image only after old/new jobs have been separated or drained.
3. Restore the previously recorded legacy dispatch/synthesis settings as needed.
   Do not delete Firestore, SQLite volumes, reservations or TTL/index protections.
4. Verify legacy Claim and v1 Discussion, owner access to preserved receipts and
   disabled v2 capabilities. Record which queued jobs were stopped and why.

## Local commands and opt-in

`compose.discussion.yaml` passes `DISCUSSION_PREPARATION_ENABLED` (default false)
and `DISCUSSION_PREPARATION_GENERATION_CALLS` (default 8) to both API and worker.
Only explicitly enable after arranging provider configuration/allowance. Claim
still uses `compose.preparation.yaml` and its separate local worker; combine the
existing Vertex overrides when that provider is explicitly intended. A new flag
must be applied to API and worker together, after draining existing work.

Offline packaging commands from the repository root:

```powershell
docker build --target tests -f services/api/Dockerfile -t antagonist-api-phase4-tests .
docker run --rm --network none antagonist-api-phase4-tests
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-web-phase4-browser .
docker run --rm --network none antagonist-web-phase4-browser npx playwright test --retries=0
docker build --target runtime -f services/api/Dockerfile -t antagonist-api-phase4-runtime .
docker build --target runtime -f apps/web/Dockerfile -t antagonist-web-phase4-runtime .
npm --prefix services/api/pulumi test
```

These use controlled providers, mocked cloud resources and local images. They
neither invoke paid models nor apply infrastructure. Local development bypass
identities must never be exposed on public interfaces.
