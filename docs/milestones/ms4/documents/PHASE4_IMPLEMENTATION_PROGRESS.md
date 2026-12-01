# Phase 4.1 implementation checkpoint

**Historical checkpoint; superseded for current status by the [Phase 4 implementation report](PHASE4_IMPLEMENTATION_REPORT.md).** The statements below describe the 4.1-only increment, before later integration.

November 30, 2026. Harel authorized updating the plan, recording Phase 3 grounding
failures and starting Phase 4. This is local, uncommitted work on
`feat/ms4-frontend-cleanup`; no push, deployment or new paid inference occurred.

## Completed increment: 4.1

- Added `DiscussionSourcePreparation` to the shared contract exports, JSON schema,
  generated TypeScript and browser runtime guard. Legacy job/analysis schemas
  retain their existing meaning.
- Added `services/api/src/antagonist_api/discussion/preparation.py`. It invokes
  the same `PreparationEngine` used by Claim for one complete source. It passes
  the parent's control rather than opening a new Claim session/allowance.
- Retained source text, author, reply and source identity. Only explicitly owned
  context enters preparation; the main post and other comments are not silently
  used as factual authority. Dates use the job's frozen time context.
- Kept the existing input content hash separate from numbered preparation
  revisions. Job + input hash + source scope prevents repeated C1 IDs in different
  comments from colliding. Changed/stale requests, malformed scope and cancellation
  prevent the adapter from returning a usable result.
- Documented the next binding boundary: readiness is not a factual verdict;
  preparation ownership and Discussion attribution must both authorize a mention
  before execution, and overlapping predicates must remain distinct.

The adapter is **not wired into the public Discussion worker or UI yet**. There is
no new route, waiting stage or cloud resource in this increment. Existing Discussion
still uses its earlier per-source argument pipeline. Sharing a control is tested;
allocating new preparation capacity while preserving agent capacity is 4.2 work.

## Verification

| Check | Observed result |
|---|---|
| Locked API test image, network disabled | **5,405 passed**, one upstream Starlette deprecation warning |
| New adapter/contract tests included in that lane | **17 passed**: matched Claim/comment checks, owned context, frozen date, overlapping predicates, Unicode quotes, foreign/stale scope, cancellation, two comment identities, schema export and real SQLite job/StageControl accounting |
| Frontend pinned Node 22 Docker full gate | Schema check, formatting, lint, typecheck, **169 tests passed**, static production build succeeded |
| New browser contract guard tests included above | **2 passed**, with malformed/cross-source mutations and distinct predicate keys |
| Python Ruff 0.17.6 and test-lane assignment | Passed |
| Windows host frontend gate | Checks and 169 tests passed; build emitted output but process then failed with `UV_HANDLE_CLOSING`. Do not report this command as passed; the pinned Linux gate above passed. |

Build commands: `docker build --target tests -f services/api/Dockerfile -t
antagonist-api-phase4-tests .`, then `docker run --rm --network none
antagonist-api-phase4-tests`; `docker build --target build -f apps/web/Dockerfile
-t antagonist-web-phase4-build .` (default full gate).

These are controlled/offline integration results, including real local persistence
and accounting. They do not establish real-model grounding quality, cloud
execution or complete Discussion clarification. No new browser layout was added.

## Next: 4.2

1. Version the workflow and retain readability of existing jobs.
2. Persist per-source preparation, waiting, answers and factual receipts under
   authenticated parent-job ownership, with idempotent/revision-safe continuation.
3. Allocate preparation and agent capacity explicitly inside one cumulative job
   budget. The current three generation calls are reserved for report roles and
   cannot silently fund per-comment preparation.
4. Replace the one-span-to-one-statement binding assumption; retain every eligible
   predicate and apply both ownership checks before factual verification.
5. Test restart, cancellation, duplicate dispatch, stale answers and selective
   reuse/invalidation before connecting the clarification UI in 4.3.

Subsequent 4.4 handles independent focus/facts-only behavior, 4.5 adds authenticated
cloud worker/dispatch wiring, and 4.6 validates the integrated flows. See the
[execution plan](MS4_EXECUTION_PLAN.md) for ordered tasks and acceptance gates.

## Grounding limitations retained

The [Phase 3 failure register](PHASE3_GROUNDING_FAILURE_REGISTER.md) contains
16 issue categories, all recorded live attempts and 24 diagnosis excerpts. In
particular, the clarified inflation headline remains blocked by review policy;
reserved metric/definition cases and truncation remain unresolved; meaningful live
receipt reuse remains unproven. This integration neither lowers thresholds nor
starts another recovery study. New live validation requires a concrete bounded
batch and fresh authorization; the prior integrated allowance is fully used.
