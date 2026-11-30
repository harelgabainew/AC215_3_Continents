# Discussion preparation: opt-in version 2

Implemented locally November 30, 2026; default off, unpublished and not deployed.
Harel requested offline validation only. See the [implementation report](../milestones/ms4/PHASE4_IMPLEMENTATION_REPORT.md) and [deployment runbook](../../infra/runbooks/preparation-rollout.md).

## Contracts and flow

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
4. Pause on the input screen. Questions show their original author/comment.
   Free text records reviewer-supplied interpretation; `I don't know` leaves an
   unresolved predicate blocked. Explicit partial review allows other checks.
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
