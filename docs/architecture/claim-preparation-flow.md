# Opt-in Claim preparation and clarification

**Implemented locally November 30, 2026; default off; live acceptance open.**
See the [Phase 3 report](../milestones/ms4/PHASE3_IMPLEMENTATION_REPORT.md) for
tests, real provider failures and the remaining review-policy gate. This page
describes executable behavior, not a cloud deployment or approval.

The browser checks `GET /api/v1/preparations/capabilities`. If disabled, it retains
the [legacy argument route](argument-verification-flow.md). If enabled, the Claim
input uses `PreparationWorkspace` and `usePreparation`; Discussion is unchanged.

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
remains separate from facts. There are no Claim synthesis/report jobs in this
increment; agent redesign and Discussion integration remain later phases.

The API, worker and browser must agree on schemas and configuration. A worker
with changed code/configuration terminalizes queued work rather than publishing
under the old identity. Explicit retry adopts the new identity while retaining
usage and clearing current results. Refresh only retrieves server state. No
automatic retry, cloud task dispatch or cloud promotion is implied.

See [API startup](../../services/api/README.md#opt-in-claim-preparation) for the
Compose overlays, endpoints and default-off switch.
