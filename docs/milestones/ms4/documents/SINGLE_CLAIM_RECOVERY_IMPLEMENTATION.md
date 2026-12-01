# Single Claim: evidence before optional recovery

December 1, 2026. Local implementation on `feat/ms4-frontend-cleanup`, following
Harel's request to close the Single Claim gap. Awaiting his review. This increment
has not been committed, pushed or deployed to the cloud. Earlier local changes
remain intact; the prior [flow correction](PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md)
is a historical checkpoint.

## User flow

1. Submit a Claim. Open the approved loading/evidence screen immediately.
2. Run the original argument verifier first: Jev extraction, grounding, retrieval,
   FRED observations, numerical results, factual gates and eligible ERE context.
   The newer preparation proposal gate does not precede this initial pass.
3. If checks remain unresolved, offer **Keep available evidence** or optional
   clarification followed by **Try unresolved checks once**, on the evidence page.
4. Recovery uses the shared preparation engine with one proposal attempt and
   automatically executes eligible checks. Completed factual receipts remain
   unchanged and are not fetched again. Recovery may still leave checks unresolved.
5. Cancellation, provider failure and refresh preserve the stored baseline.
   No second recovery round or Single Claim agents are introduced.

## Implementation and boundaries

- `PreparationRequest.evidence_first` selects the new durable Claim path.
  Capabilities advertise `single_claim_recovery`; disabled preparation continues
  to use `/analyze`. Historical preparation requests retain their prior workflow.
- The existing preparation worker runs ArgumentPipeline initially and stores the
  authoritative analysis. `POST /api/v1/preparations/{id}/recover` accepts an
  expected revision and optional reviewer context. Owner, expiry, configuration,
  lease, capacity and idempotency checks apply. The browser never submits baseline
  facts. Existing answer/retry/execute actions cannot bypass the one-round limit.
- Exact source-span matches replace unresolved checks only when unambiguous.
  Completed supported/refuted facts remain intact. Changed dependencies have their
  factual gates recomputed and stale ERE context removed.
- When recovery splits a statement and completed baseline facts exist, additional
  numerical results appear separately under **Recovery details**. They do not
  silently certify the unresolved original compound statement. If no original
  facts completed, a reviewed prepared argument can become the primary graph.
- The initial pass keeps its original indeterminate loading display: the verifier
  does not publish granular per-stage progress. Poll failures show a reconnectable
  error instead of an endless loading state.
- Contracts, exported schemas, generated frontend types and runtime guards were
  updated together. Old persisted requests lacking the new flag remain compatible.
- No new dependencies, Dockerfile or Pulumi resources were needed. Existing
  preparation `prepare`/`execute` dispatch remains in use. API, frontend and workers
  were rebuilt/restarted together locally. Cloud execution was not tested or deployed.

## Verification

| Check | Observed result |
| --- | --- |
| Full API offline suite | 5,447 passed before the final legacy-request normalization fix |
| Final recovery/repository tests | 14 passed, including the new historical-request compatibility test |
| Frontend check | Generated contracts, formatting, lint, typecheck, 183 unit tests and production build passed |
| Desktop/mobile browser suite | 70 passed; 4 opt-in live tests skipped |
| Python lint and whitespace | Ruff and `git diff --check` passed |
| Local runtime | Rebuilt API, frontend, Discussion worker and Claim preparation worker started |

Backend tests exercise route/storage/worker execution, single-attempt enforcement,
ownership, stale revisions, cancellation/failure preservation, no-baseline recovery,
reviewed-graph adoption and legacy session compatibility. Browser tests cover
initial loading, recovery on evidence, retained cards, refresh, connection failure
and the absence of a second recovery action. These are controlled offline checks.

### Real-provider development checks

The browser used the local API with actual provider execution; only the separate
readiness probe was intercepted to avoid additional paid readiness work.

- PCE/industrial-production example: both factual checks were **SUPPORTED**.
  End-to-end initial completion was approximately **9.6 seconds** in this run.
- PCE plus the UNRATE 13.2-to-11.0 example: initial PCE evidence was supported,
  while the unemployment statement lacked grounding. One clarification/recovery
  produced **one additional SUPPORTED check**. The completed PCE receipt matched
  its original value exactly. Other proposed checks remained blocked by grounding
  review; the final session was `partial_evidence`, not a fully recovered argument.
- Evidence stayed visible through recovery and refresh. No page errors or mobile
  horizontal overflow were observed. The real calls preceded the final legacy
  normalization and no-baseline graph refinements; those branches were verified
  with controlled tests, not another paid batch.

Local artifacts (not a published evaluation corpus):

- `artifacts/claim-recovery-api-final.log`
- `artifacts/claim-recovery-final-focused.log`
- `artifacts/claim-recovery-acceptance.log`
- `artifacts/claim-recovery-live/`: before/after JSON and desktop/mobile screenshots

Initial browser reruns incorrectly served an older built bundle; subsequent check
attempts lacked fixture mounts. The final acceptance run mounted the required
contracts/fixtures, rebuilt the current frontend and passed. Earlier logs remain
available as diagnostic evidence.

## Review

Open http://127.0.0.1:5175 and start a new Claim. Check the successful example first,
then a partially grounded argument. Review evidence before choosing whether to
clarify/recover. Remaining grounding quality problems are still open; this increment
connects the recovery capability without claiming that every example now resolves.
