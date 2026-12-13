# Job execution and storage

The [hosted API and worker](../../../../../infra/gke-apps/pulumi/README.md) share a Firestore database. Firebase authenticates the owner. Cloud Tasks and Scheduler call worker routes through the gateway with separate identities. The local stack uses SQLite and polling. See [Claim preparation](../../../../../docs/architecture/claim-preparation-flow.md) for the separate session lifecycle.

## Discussion stages

For new `discussion-2.0` requests with `evidence_first: true`, the initial sequence
below runs before optional recovery. After assembly, unresolved factual checks
pause with `recovery_review=true`; `continue` skips recovery, while `recover`
resets only selected verify stages and dependent assembly/roles. That round cannot
repeat. Successful source evidence is retained on failure. See
[current flow](../../../../../docs/architecture/discussion-preparation-flow.md).
The per-job output envelope adds one proposal reservation per source (plus optional
topic inference) to the existing initial/report allowance. Recovery protects the
remaining role output reservations. Daily counters, input/call bounds and leases
remain cumulative.

## Transactions and reservations

The API enables Discussion and synthesis by profile through `DISCUSSION_ENABLED` and `DISCUSSION_SYNTHESIS_ENABLED`. Both default to false in the absence of configuration.

`repository.py` owns admission, UID-scoped idempotency, immutable inputs, source
checkpoints, leases, cumulative provider reservations, cancellation and outbox
state. `storage.py` supplies the same transactional document interface through
SQLite locally and authenticated Firestore REST in the hosted environment. Provider work runs outside transactions.

The sequence is `classify:<source>`, `verify:<source>` for each ordered source,
then `assemble`, `support`, `oppose`, `arbiter`. The domain implementation is
`discussion.engine.DiscussionEngine.run_stage(job, stage, control)`. Classification
returns classification/mention records, verification returns one source record,
assembly returns a complete evidence envelope, and each role returns a separately
validated role record. Failed stages retain safe error checkpoints. The browser
can inspect completed source evidence before all stages finish.

The worker calls `control.check()` before further work. `begin_call(provider,
reservations)` atomically reserves `jev_calls`, `fred_requests`, `generation_calls`,
`input_tokens` and/or `output_tokens`; `finish_call(call_id, measured_usage)` can
release unused token reservations. Call counts are never refunded. Unknown
provider usage retains its reservation. Missing output after any recorded
provider attempt marks the stage uncertain on lease recovery; it is not
automatically replayed. A pre-provider crash may retry the stage at most twice.
Uncertain/failed stages leave other source evidence available.

The input freezes reference time/zone and expires after seven days by default.
Job processing has a separate two-hour deadline, with stages bounded to 900
seconds and renewable 120-second leases. Cancellation is durable; late or stale
workers cannot publish their result. Polling does not cancel or start a job.
Jobs created by a different implementation/public model configuration are stopped
before provider calls, with their prior evidence preserved. `versioning.py`
records source hashes, catalog/verifier identity, public provider configuration
and optional `DISCUSSION_RELEASE_ID`; it never records API keys or user tokens.

Starting limits are one active job per UID, two admitted jobs overall and twenty
new jobs per UTC day. Each job permits at most 256 Jev calls, 512 FRED HTTP
attempts, three generation calls, 250,000 input tokens and 32,768 output tokens.
Shared daily counter limits are enforced independently. These are conservative
work bounds, not measured latency or dollar-price guarantees. Direct model
validation uses a separate explicitly approved spending ledger.

`validation_budget.py` supports an explicit evaluation-only continuation injected
by `scripts/evaluate_discussion_live.py --worker --continuation-policy <file>`.
Normal factories retain the production daily limits. The continuation requires
local SQLite, an explicit development UID, the original populated job/USD stores,
an exact UTC day, reason and prior counters. It persists an immutable policy/hash
without resetting counters, permits at most five additional jobs, and caps each
metric at the existing usage plus their finite per-job envelope (or the unchanged
larger production default). API and worker must use the policy's stricter
`DISCUSSION_MAX_DAILY_JOBS`; it is included in their configuration identity.
New evaluation jobs pin the policy hash. A worker without that policy cannot
charge them. Day changes, unaudited policy changes, mismatched counters and a sixth job fail
closed; restarting with the same policy never grants new headroom. The separate
cumulative USD cap remains unchanged. The harness saves the applied policy and
starting dollar ledger in its manifest; it does not enable this path in hosted
workers or production environment configuration.

A separately authorized fixed follow-up batch can use policy schema
`discussion-validation-budget-2` with the exact current `supersedes_sha256`.
Replacement requires the same UTC day, exact current cumulative counters, zero
active jobs and matching API/worker admission limits. It preserves the prior
policy definition/hash/application time in `validation_budget_policy_history`,
records replacement time and successor hash, and never resets usage. Only the
new finite envelope is active; old injected workers fail the policy check.
Restarting the successor does not append another history entry or grant more
jobs. The harness records this history in its manifest. This remains local
evaluation infrastructure, with the original independent dollar cap unchanged.

Each job is one bounded document. A newly completed result must leave headroom
under 650,000 UTF-8 bytes; the storage adapter rejects documents above 700,000
bytes. Size-limit failures preserve the last valid evidence and expose
`RESULT_SIZE_LIMIT`. This deliberately limits very large evidence envelopes.
Firestore permits 1 MiB documents and 10 MiB API requests; transactions here read
and write only the job and admission documents. See the
[Firestore limits](https://firebase.google.com/docs/firestore/quotas).
The JSON `payload` field should be exempt from indexing. An `expires_at`
timestamp supports TTL, and application reads enforce expiry before physical
cleanup. There are no child subcollections to orphan. SQLite removes expired job
documents in the local dispatcher loop.

## Delivery and recovery

Cloud Tasks payloads contain only job/stage IDs, input revision and dispatch
generation. Deterministic task names make enqueue/ack gaps recoverable. An
authenticated scheduled reconciliation pass recovers pending intents and expired
leases. Task and scheduler identities are distinct OIDC principals. GKE routes worker traffic through the gateway. The standby Cloud Run worker also uses IAM. The worker health route calls no providers.

Local commands, using the API project's locked environment:

```text
python -m antagonist_api.discussion_worker --local
python -m antagonist_api.discussion_worker --healthcheck
```

Local operation requires SQLite plus an explicit `DISCUSSION_DEVELOPMENT_UID`;
that identity is rejected on Cloud Run or with Firestore. Hosted API requests
require the existing Firebase verifier and configured access policy. Saved jobs remain owner-scoped in public access mode. The CLI healthcheck reads a
durable heartbeat, including while a provider stage is running. The cloud worker
entrypoint is `antagonist_api.discussion_worker:app`; reconciliation can also run
once with `python -m antagonist_api.discussion_worker --reconcile`.

The local worker runs one stage per eligible job per pass and immediately scans
again after progress. It sleeps one second only when idle or after a store outage.
The Claim polling worker likewise waits two seconds only after a pass claims no
work. User clarification/recovery pauses and active leases remain ineligible;
there is no new parallel execution. Hosted Cloud Tasks dispatch is unchanged.
`claim_stage_started` / `claim_stage_finished` now complement Discussion stage
logs with session ID, revision, work, duration, status and cumulative usage.
They log no submitted text. These durations exclude queue time and user think time.

Validation covers deterministic lifecycle failure injection and mocked cloud
protocols. Actual Firestore IAM, Cloud Tasks delivery and cloud recovery require
a separate authenticated staging run; mocked tests do not claim those results.

Provider transport uses `bounded_http.py`: one absolute monotonic deadline spans
connect, headers and every response chunk; cancellation closes and awaits the
active async stream. Jev keeps its session connection pool while honoring the
shorter request/context deadline. Generation checks the durable control before
authentication; auth and inference share the stage deadline. Cancellation signals
are observed during blocked I/O, while durable cancellation detection depends on
the worker's periodic lease/control checks (normally within 20 seconds).
Transport watchers reuse the heartbeat's event rather than polling Firestore.
Generation HTTP failures publish only fixed `generation_http_<status>` codes;
normal workers do not consume or retain provider error bodies. The evaluation
recorder can explicitly inject a bounded, redacted diagnostic observer. It is
never enabled through environment configuration.

## Vertex credentials

Vertex authentication supports a local `authorized_user` ADC file and hosted
workload metadata. google-auth parses/refreshes local user credentials through a
bounded, single-attempt HTTP bridge; quota project headers are preserved. Auth
refresh has a ten-second maximum within the remaining stage time. Other ADC
credential types are explicitly unsupported in this adapter; it does not execute
external credential helpers or discover metadata from an unconfigured local
machine. Token values and refresh credentials are never logged or checkpointed.
