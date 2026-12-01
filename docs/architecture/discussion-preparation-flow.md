# Discussion preparation: opt-in version 2

Implemented November 30, 2026 and published to the working branch; default off for cloud rollout and not deployed by this work.
Harel requested offline validation only. See the [implementation report](../milestones/ms4/documents/PHASE4_IMPLEMENTATION_REPORT.md) and [deployment runbook](../../infra/runbooks/preparation-rollout.md).

## Contracts and flow

### December 1 local correction: evidence before recovery

New browser requests add `evidence_first: true` to `discussion-2.0`. Pasted
comments submit directly; author/boundary editing is optional. A missing topic
is generated during processing and labelled as inferred, without a confirmation
page or use as factual context. The bundled example preserves its known main post.

Each source first uses the earlier Jev/ArgumentPipeline verification path, with
visible job progress and incremental evidence. After assembly, unresolved
extraction, grounding, acquisition or verification triggers `recovery_review`.
Supported and refuted facts, opinions and questions do not trigger recovery merely
because they disagree with a participant. Reports have not started at this point.

`POST /{job_id}/preparation` additionally accepts `continue` or `recover` with
source-owned `corrections`. Recovery is optional and allowed once per parent job;
it uses one preparation proposal per selected source, then numerical execution.
Completed facts remain unchanged; recovered facts must match original statement
spans. Changed relationship assessments are recomputed and stale ERE is discarded.
Original comments are not rewritten. Failed retry stages retain the old source
evidence and continue to reports. Remaining role output-token reservations are
protected from recovery; existing job limits and provider failures still apply.

Owner, revision, idempotency, leases, cancellation and cumulative accounting remain
authoritative. Refresh cannot grant a second retry. The additive flag defaults to
false, so historical jobs keep their original flow below. Existing configuration
fingerprints still prevent old in-flight jobs running with new implementation code.
See [implementation and validation](../milestones/ms4/documents/PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).

### Historical prepare-before-verify flow (flag absent or false)

Claim keeps `/api/v1/preparations`; Discussion keeps `/api/v1/discussions` and adds
`POST /{job_id}/preparation`. The latter accepts typed `answer`, `execute` or `focus`
actions with an owner, idempotency key and current `expected_revision`. It never
opens a child Claim session or takes executable checks from the browser.

`discussion-1.0` retains its main-post workflow. The capability
`preparation_enabled` advertises the separate `discussion-2.0` path. Its request
permits an optional main post, at most five real contributions, owned context,
an independent/attributed focus, facts-only mode or a topic suggestion request.
Legacy stored jobs remain readable; an incompatible in-flight configuration
cannot be resumed by bypassing its fingerprint.

1. Paste and review authors, exact text, replies and selected comments. Structured
   entry with a main post produces the same source contract. Raw paste, excluded
   text and split/merge provenance stay in browser memory, not the server receipt.
2. Without a title or main post, generate one neutral topic from all selected
   comments. Pause for confirmation/editing. It has no participant author and
   cannot supply missing factual context. Facts-only is also available.
3. Classify and prepare each complete source under the parent job lease/budget.
   The shared `PreparationEngine` uses the same proposition/repair/Jev review,
   typed compiler and numerical operation rules as Claim. Other comments and the
   topic never silently fill the source's dates, definitions or quantities.
4. Pause for explicit review before execution. Genuine clarification questions
   appear on input with their original author/comment. When no question is
   answerable, open the evidence screen with available and unavailable checks;
   system failures do not masquerade as requests for context. The evidence tab
   navigates without starting verification. Free text records reviewer-supplied
   interpretation; `I don't know` leaves an unresolved predicate blocked.
   Explicit partial review starts the available checks.
5. Verify only ready predicates also bound to classifier-confirmed self-asserted
   mentions. Multiple predicates may share a span; each keeps a separate ID.
   FRED vintage is frozen from job creation; deterministic verification is reused.
6. Assemble independent facts and factual relationship gates, then eligible ERE
   context. ERE remains statistical context, never causation. Run the existing
   support/oppose/arbiter only when a comparison focus is present. Facts-only has
   no role stages and no Perspectives navigation.

## Continuation, failure and reuse

The job stores source preparations, numbered evidence revisions, action signatures,
stages, cumulative reservations and receipts. Answers reprepare only the affected
source; completed other sources remain. A check fingerprint includes exact source,
interpretation, calculation, catalog/compiler/verifier policy and acquisition
vintage. A changed check cannot borrow an old result. Unchanged checks in a revised
source can reuse receipts. Gates/ERE and cases are recomputed for current evidence.

Topic changes discard stance and case outputs, retain source preparations and
receipts, then reclassify/rebind before using them. Fresh classification may
withhold a formerly bound predicate. User focus never enters the factual context.

Waiting releases the worker lease and dispatch but currently retains the admission
slot until cancellation or the original job deadline (default two hours). It does
not restart that deadline. Actions are bounded to 24 per job; source context keeps
its existing limit. No edit resets paid reservations or grants another allowance.
The default v2 generation allocation is eight preparation/topic calls plus three
reserved report calls, within existing job/daily token and request limits. Exhaustion
can prevent new cases after an edit; facts remain inspectable. Concurrent source
execution is intentionally deferred to Phase 7.

Failed preparation, unknown context, unsupported operations and provider errors
remain distinct from supported/refuted numerical findings. Interrupted paid work
is not silently retried. Browser stale polls and server stale actions cannot replace
newer evidence. Downloaded receipts include private submitted source text.

The local UI restoration reuses the approved evidence cards, coverage and drawers
for preparation results. Completed/partial Claim executions and terminal outcomes
reopen on evidence, even with zero numerical receipts. Discussion's input and
evidence tabs remain independently navigable once a result exists. Clarification
remains optional when reviewing available evidence; refreshing a completed result
does not return it to the preparation gate. See the
[restoration record](../milestones/ms4/documents/PHASE34_UI_FLOW_RESTORATION.md) for local
validation and remaining grounding limitations. This is not cloud rollout evidence.

## Admission errors and daily limits

Submission is admitted before any Jev, FRED or generation call. An HTTP 429 with
`DISCUSSION_DAILY_LIMIT` means the application's shared daily submission counter
has reached its configured allowance (normally 20); it is not a provider quota or
permission error. Its `Retry-After` reaches the next 00:00 UTC reset. Claim
preparation reports its equivalent limit as `DAILY_CAPACITY`.

`USER_JOB_LIMIT` means this owner already has an open Discussion, including one
waiting for clarification. `DISCUSSION_CAPACITY` means all concurrent Discussion
slots are occupied. These errors retain the short retry hint, but resuming or
cancelling open work may be necessary. The frontend interprets known error codes,
does not display raw provider text, and preserves daily retry durations.

Provider call/token limits are separate and are checked before provider work.
Raising daily admission alone cannot fix exhausted generation/token allowances.
Neither restarting containers nor cancelling a job resets accumulated daily usage.
Validation allowances can leave recorded usage above ordinary defaults; their
expiry does not erase that history. See the [local diagnosis](../milestones/ms4/documents/PHASE4_CAPACITY_DIAGNOSIS.md).

For local developer use only, `LOCAL_UNLIMITED_DAILY_USAGE=true` exempts the
configured `DISCUSSION_DEVELOPMENT_UID` from ordinary daily admission and aggregate
provider/token ceilings in both flows, plus Claim's per-owner retained-session
count. Other identities keep normal limits. Counters still accumulate; per-analysis
and concurrency bounds remain. The default is false and startup rejects this flag
in Cloud Run/Functions, Firestore or without a local development identity. Explicit
finite validation policies still apply. API/worker fingerprints include this setting.

## Execution and ownership

Local Discussion uses its existing SQLite worker. Local Claim has its separate
polling entrypoint. Hosted Claim uses `/internal/preparations/run` on the same
private Cloud Run worker and Cloud Tasks queue as Discussion. The authenticated
reconciler scans both durable outboxes. Task payloads contain only opaque session,
revision, work and configuration identities; the worker derives ownership from
storage and validates Google task identity/audience before execution.

Pulumi flags `discussionPreparationEnabled` and `claimPreparationEnabled` default
false and require infrastructure/authentication, dispatch, an unpaused reconciler,
reviewed hosted generation configuration and adequate timeout. API and worker
receive matching public configuration. Packaging tests cannot verify deployed IAM,
credentials, quota, model quality or provider latency.
