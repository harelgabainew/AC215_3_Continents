# Evidence before optional recovery: local implementation

**Follow-up:** This record preserves the first December 1 checkpoint, when new
Claims used `/analyze` without optional recovery. Harel subsequently requested
closing that gap; see [Single Claim recovery](SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md)
for the current local implementation and validation.

December 1, 2026. Implemented on `feat/ms4-frontend-cleanup` after Harel approved
the [diagnosis and proposal](PHASE34_EVIDENCE_FIRST_FLOW_DIAGNOSIS.md). Local and
awaiting his review; no commit, push or cloud deployment was made by this increment.
Earlier uncommitted UI and local daily-limit changes were preserved.

## What to review

Open **http://127.0.0.1:5175/** and start a new Claim or Discussion.

1. Claim immediately opens the approved evidence/loading screen. New submissions
   use the earlier Jev extraction, grounding, FRED acquisition and deterministic
   verifier through `/api/v1/analyze`. The preparation proposal gate no longer
   precedes every new Claim.
2. Discussion paste has **Analyze live discussion** as its primary action.
   Comment splitting/editing is optional; no mandatory discussion-review page or
   topic confirmation intervenes. The example retains its known main post/replies.
   Other pasted threads can infer a neutral topic during processing.
3. Discussion also uses the earlier argument executor for its initial factual
   checks. The approved evidence cards, coverage, drawers and real stage progress
   remain visible as results arrive.
4. After factual assembly, unresolved checks offer **Continue with available
   evidence** or **Try selected comments once**. Context belongs only to the
   selected source and never rewrites the participant's words.
5. After the one round, the workflow continues to supporting/opposing cases and
   arbiter, including when recovery fails. It opens Perspectives when the run
   finishes. Refresh cannot grant another recovery round.

The optional recovery form is for Discussion. Claim retains its existing argument
editing/rechecking; no new Claim recovery endpoint or Single Claim agent was added.
Explicit saved `?preparation=<id>` sessions still use their historical durable
workflow. Start a new argument to use the restored initial executor.

## Evidence and scope of verification

| Check | Result |
| --- | --- |
| Full API test lane after backend changes | 5,440 passed; existing Starlette deprecation warning |
| Additional focused checks after adding the no-hidden-second-proposal test | 8 passed; includes owner/revision/idempotency, failed retry preservation, report scheduling, output reservation, and initial executor selection |
| Contracts plus focused recovery tests | 156 passed at the preceding checkpoint |
| Frontend unit/render tests | 183 passed |
| Full pinned Linux browser suite | 66 passed; 4 explicitly opt-in live tests skipped |
| Final recovery form desktop/mobile checks | 6 passed with the final component/CSS mounted in the pinned browser image |
| Formatting, frontend lint/types, Python Ruff, generated contract checks | Passed |
| API/web Docker builds | Passed; local API, Discussion worker and web health checked |

The Windows Node 24 build reached successful output but then hit its native
`UV_HANDLE_CLOSING` assertion. The pinned Node 22 Docker build/check passed and is
the local serving artifact. This is not reported as a passing Windows build.

### Real-provider Claim

Harel's PCE/INDPRO sentence completed through the browser in **7.566 seconds**.
Both factual checks were supported. PCE was 13,812.8 in March 2020 and 12,249.2 in
April, a decline of about 11.32%; INDPRO declined from 96.392 to 83.6378. The ERE
profile still does not cover this relationship; no causal verdict was fabricated.
The real `/analyze` submission was used; the separate paid readiness probe was
stubbed to avoid an unrelated model call.

### Real-provider Discussion and failed-recovery continuation

Run `675fb1ca72f166f394150152d053a5e2` submitted the bundled five-contribution
example directly. Initial work reached the post-evidence pause in **26.16 seconds**.
The main post's two factual checks were supported. Participant A's exact-value
UNRATE sentence remained `no_schema`; Participant B produced a refuted numerical
result which remained unbound to the classified mention. Attribution was not
silently relaxed to make coverage appear better.

Only Participant A was selected for recovery. All other source records were
compared before/after and remained identical. After the unresolved retry, all
three agents completed and the browser opened Perspectives, including after
refresh. No page errors or horizontal overflow were observed on desktop/mobile.

This run exposed a budget-sizing defect in the first implementation: three
8192-token role reservations left no space for a recovery proposal inside the
old 32,768-token job output allowance. Thus this first run proves failed-recovery
continuation, not an actual recovery model call. The correction adds a bounded
proposal envelope to **new evidence-first jobs**: one configured output reservation
per source plus optional inferred topic, capped by the existing preparation call
count. Existing counters and jobs are not reset. Recovery still protects the
remaining role output reservations. Input/call/time limits and external provider
availability can still prevent a recovery or report.

### Real recovery after the budget correction

Run `fc168a363b584586d8c258b0a4d84677` used the same main post and Participant A
as a two-source check. Its new bounded output envelope was 49,152 tokens. The
selected-source recovery made **one completed Vertex proposal call** (3,675 input,
5,084 output tokens), followed by the existing grounding review. No second proposal
was made. The source still did not yield a safely merged factual check, so its
original unresolved result remained. The main post's complete source record was
unchanged. Support, oppose and arbiter all completed; Perspectives opened
automatically and remained selected after refresh. Desktop/mobile overflow and
page-error assertions passed. This proves the real recovery invocation and
continuation boundary, not successful repair of this particular sentence.

The first run's browser polling was interrupted while the web container was
restarted for the final mobile styling; the same durable job was restored and
its completed result checked without resubmitting. The second run completed
without that restart interruption.

## Implementation boundaries

- Additive contracts: `DiscussionRequest.evidence_first`, job recovery flags and
  `recover`/`continue` actions; schema exports, generated web types and guards were
  updated together. Historical requests default to their original behavior.
- No production code imports experiment or golden-answer logic. No Jev review
  threshold, model prompt acceptance threshold or factual verdict rule was lowered.
- `recovery_attempted` is server-owned. Repeated requests use existing ownership,
  expected revision, idempotency, lease and cancellation controls.
- Failed retry stages retain the original source checkpoint. Successful supported
  or refuted facts are not replaced. Recovered unresolved facts must match exact
  original statement spans; changed relationships are recomputed without stale ERE.
- A different recovery decomposition can therefore remain unresolved. This is a
  deliberate evidence-preservation boundary, not proof that grounding is solved.
- The recovery engine permits one proposal per selected source. No hidden second
  semantic repair proposal runs in this flow. Provider transport behavior remains
  bounded by the existing client and job controls.
- The old paused session `13372a355712393b2d4b9372d6b33a93` was cancelled to release
  the local single-active-job slot. Its evidence was saved before cancellation and
  remains in the store. It was not resumed under a changed runtime fingerprint.
- Ordinary local daily limits remain removed as previously authorized. Cloud
  configuration, deployment defaults and published branch state were not changed.

## Local artifacts

All paths below are relative to the repository root; artifacts are local evidence,
not newly committed fixtures or a broad model evaluation.

- `artifacts/evidence-first-live/`: real Claim response, five-source Discussion
  before/after receipts, old-session cancellation snapshot, desktop/mobile screens.
- `artifacts/evidence-first-second-live/`: final two-source recovery receipts and
  final desktop/mobile recovery/Perspectives screenshots.
- `artifacts/evidence-first-api-final.log`: full API test result.
- `artifacts/evidence-first-browser-final.log`: full pinned browser result.
- `artifacts/evidence-first-layout-final.log`: final form checks.
- `artifacts/evidence-first-final-build.log`: final API/web Docker build.

Grounding/classification quality, unbound mentions, broader ERE coverage, agent
writing quality and parallel source processing remain separate work. This increment
restores the requested journey and evidence access; it is not a declaration that
all economic claims or agent interpretations are correct.
