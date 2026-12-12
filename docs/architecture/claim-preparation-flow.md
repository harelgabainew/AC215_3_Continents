# Opt-in Claim preparation and clarification

**Implemented locally November 30, 2026; default off; live acceptance open.**
See the [Phase 3 report](../milestones/ms4/documents/PHASE3_IMPLEMENTATION_REPORT.md) for
tests, real provider failures and the remaining review-policy gate. This page
describes executable behavior, not a cloud deployment or approval.

The browser checks `GET /api/v1/preparations/capabilities`. With preparation enabled
and `single_claim_recovery: true`, new Claims create a durable preparation session
with `evidence_first: true`. Its worker first runs the existing
[argument verifier](argument-verification-flow.md), without the preparation proposal
gate. The approved loading and evidence views appear immediately. Disabled
preparation continues to use `/analyze`. Open `/app` to start a new Claim or
`/app?preparation=...` to reopen a specific session. A saved Claim link shows
a plain status while its session loads. The screening animation runs for new submissions.
Once evidence is available, **Your input** and **Results** stay available in the
step bar as you scroll. Switching views keeps the Claim draft and the current
result in the workspace.
**Cancel calculations** returns to Step 1 with the original input preserved.
For an active durable session, the browser waits for the session ID and
confirms cancellation with the server before returning. With `/analyze`, it
aborts the browser request.
Historical preparation sessions retain their original flow. Discussion has a separate
[capability and durable job flow](discussion-preparation-flow.md).

After initial evidence, `POST /api/v1/preparations/{id}/recover` accepts optional
reviewer context and permits one recovery round. The shared preparation engine
reviews the unresolved checks, and eligible numerical checks execute automatically.
The server retains completed factual receipts; the browser never supplies baseline
evidence. Cancellation, failure and refresh retain that baseline. Split recovered
checks that cannot safely replace an original statement appear in Recovery details.
That recovery increment itself added no Single Claim agent. See the
[December 1 follow-up and validation](../milestones/ms4/documents/SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md).

## Optional assessment after evidence (Phase 5)

With `CLAIM_ASSESSMENT_ENABLED=true`, new sessions persist `assessment_enabled`
and capabilities advertise `assessment`. The browser renders the Claim results
first, then calls `POST /api/v1/preparations/{id}/assessment` with the current
revision and idempotency key. If recovery is available, it waits for the decision
to keep the available evidence or for recovery to finish. While `work=assess`
is queued or running, the results stay visible above an indeterminate progress
bar. The existing worker builds
an authoritative Claim packet from original input, analysis, preparation/recovery
receipts and factual/ERE limits. The result is two cited sentences, not two invented
Discussion cases. The UI also retains a computed factual summary.

The December 12 UI integration limits automatic assessment to sessions submitted
in the current workspace. Reopening a saved link or History entry reads the
recorded result and polls existing work only. If a finished session has no
assessment, **Generate assessment** explicitly requests it using the existing
revision and idempotency guards. Older root `/?preparation=...` links redirect to
`/app?preparation=...` without starting another verification.

One existing generation call is reserved for assessment; the eight-call session
ceiling is unchanged. Refresh and repeated actions reuse the stored result for the
same evidence fingerprint. Recovery clears that association. Lease, revision and
fingerprint checks block stale publication. A cancelled or failed assessment
records its outcome in the same results view alongside the facts. The flag is
default-off for cloud and enabled locally for review. [Implementation, tests and limits](../milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md).

## Historical preparation-first flow

The input/answer/execute flow below describes historical, non-evidence-first
preparation sessions. New evidence-first sessions reject those answer/retry/execute
actions so they cannot bypass the one-round recovery limit.

Prepared Claim results render through the approved `ArgumentWorkspace` cards,
coverage and evidence drawer. Genuine questions remain on input; system failures
with no question open evidence instead. Executed/partial/failed outcomes are
reviewable even with zero numerical receipts and reopen on evidence after refresh.
An explicit partial-review action starts available checks; switching tabs does
not execute or retry work. See the [local restoration record](../milestones/ms4/documents/PHASE34_UI_FLOW_RESTORATION.md).

```mermaid
flowchart TD
  A[Original claim and context] --> B[POST preparation: durable acknowledgement]
  B --> C[Separate worker: RAG candidates and bounded proposal]
  C --> D[Jev field, coverage and reasoning review]
  D --> E[Deterministic compiler]
  E --> F{Ready checks?}
  F -->|Missing meaning| G[Input question]
  G -->|Answer stored separately| C
  G -->|I do not know| H[Keep unresolved; no new model call]
  F -->|Some ready| I[User may review available evidence]
  F -->|All ready| J[User requests execution]
  I --> K[FRED and deterministic verification]
  J --> K
  K --> L[Persist each receipt]
  L --> M[Recompute factual gates and optional existing ERE]
  M --> N[Evidence view]
```

The proposal generator currently uses the configured Discussion generation
transport; local validation used Gemini/Vertex. Jev remains the separate
semantic reviewer. The compiler validates spans, original quantities, linked
context, source dates, actual candidates and supported operations. Agreement
does not override missing literal date authority. Review scores are heuristics,
not truth probabilities. There is one initial proposal and at most one repair.

Shared definitions live in `packages/contracts/src/antagonist_contracts/preparation.py`.
The independent `argument-1.1` permits overlapping spans for distinct predicates.
Legacy `argument-1.0` validation remains intact. The additive range operations
are part of `VerificationCheck`; required observations and the compositional
verifier expand every interval period, including annual-rate lookbacks.

The new repository uses `claim_preparation_v1_` records and a bounded index in the
existing transactional store. Only the preparation worker consumes their outbox.
Owner authentication, idempotency keys, revision checks and 300-second leases
protect mutations. Answers clear active receipt/assessment associations and queue
a fresh reviewed plan. Identical checks can reattach receipts only when their
source, interpretation and acquisition policy fingerprint still matches. Each
fact is committed independently before subsequent work; completed facts survive
later errors. Provider usage and uncertain reservations remain cumulative.

The worker reuses existing factual gates and the bounded optional ERE adapter.
A passed factual gate is not evidence of causality. Unsupported/failed ERE
remains separate from facts. The original Phase 3 increment had no Claim synthesis/report job; the Phase 5
assessment described below now uses the same durable session. Phase 4 separately integrated
the shared preparation engine into Discussion.

The API, worker and browser must agree on schemas and configuration. A worker
with changed code/configuration terminalizes queued work rather than publishing
under the old identity. Explicit retry adopts the new identity while retaining
usage and clearing current results. Refresh only retrieves server state. No
automatic retry or cloud promotion is implied. Phase 4 added default-off private
cloud task dispatch; see the [rollout runbook](../../infra/runbooks/preparation-rollout.md).

See [API startup](../../services/api/README.md#opt-in-claim-preparation) for the
Compose overlays, endpoints and default-off switch.
