# Evidence-first flow: regression diagnosis and proposed correction

**Follow-up:** Harel approved implementation with “do it and iwill revire it later”.
The investigation below is preserved as dated evidence. The current local changes
and validation are recorded in [the implementation report](PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).

December 1, 2026. Harel reported slow Claim processing, previously working examples
failing, missing progress, and excessive Discussion input/review steps. This is a
fresh diagnosis and concrete implementation proposal, not a claim that the repair
below has shipped. No application code was changed during this investigation.
Earlier uncommitted UI/local-limit work remains intact.

## Fresh finding: the initial preparation gate regresses the PCE example

The latest saved Claim session, `9c7aa5c66334dde99ae1e1d53b321bc2`, contains the
same PCE / industrial-production example supplied by Harel. Its extraction retained
both statements, March/April 2020, PCE and INDPRO. It did not fail to extract them.
Both predicates were blocked by `review_operation` before numerical acquisition.

The session records two Vertex proposal calls and two Jev review calls, totalling
18,846 input and 9,425 output tokens. The final operation reviews selected **yes**,
but at selected probabilities **0.60** and **0.61**, below the application heuristic
`REVIEW_THRESHOLD = 0.65`. These are not calibrated truth probabilities. The
provider completed its calls; this saved failure is not evidence of a Google IAM
or daily-capacity error. The stored Claim record has no per-stage timestamps, so
its exact elapsed latency cannot be reconstructed honestly from that record.

A fresh, real-provider POST of the same text to the existing
`/api/v1/analyze` single-claim path completed in **6.61 seconds**. Both predicates
were supported by deterministic checks using returned FRED observations:

| Predicate | Returned observations | Numerical result |
| --- | --- | --- |
| PCE fell more than 10% | 13,812.8 to 12,249.2 | decline 11.319935%, supported |
| Industrial production fell | 96.392 to 83.6378 | lower, supported |

Receipt: `artifacts/phase2-pipeline-pce-recheck.json` (local ignored artifact),
analysis `dbb449b2-2946-4b9a-827c-64a595f37236`. This is one development case, not
an independent quality/latency benchmark. It uses the current running instance
of the earlier pipeline; it is not a separately deployed historical binary.
It establishes a concrete regression of the new mandatory preparation path on
this case, not that the earlier pipeline handles every ambiguity or range claim.

## What changed in the commits

- `bff5d4f`: Phase 1 input/evidence cleanup.
- `26f6b89`: Phase 2 evidence organization plus reviewed Discussion paste.
  Single Claim immediately moved to the evidence screen with `LivePending`.
  Its progress bar was indeterminate: that endpoint returned the full response,
  not real intermediate stage events. Discussion used actual durable stage status.
- `210ff44`: Phases 3/4 shared preparation. `Workspace` selects
  `PreparationWorkspace` before the earlier Claim flow whenever preparation is
  enabled. Discussion's input screen similarly replaced the running evidence
  screen until preparation approval. A new generator/reviewer pass became a
  prerequisite rather than a recovery path.
- The subsequent local restoration reused the approved result cards and fixed
  result navigation. It did **not** restore the earlier initial executor or its
  pending screen. That repair was too narrow for the reported product regression.

The reviewed paste screen originated in `26f6b89`; the topic radio options and
generated-topic confirmation were added by the Phase 4 implementation. Harel's
latest direction supersedes the earlier mandatory-review interaction.

## Harel's requested flow

1. Paste comments or load the example, then choose **Analyze live discussion**.
   No mandatory contribution-review screen, confirmation checkbox or topic choice.
2. Open **Claims & evidence immediately**, using the approved layout and visible
   processing status. Preserve each source/author and show completed results as
   they arrive. Automatically infer a neutral topic when none was supplied;
   label it as inferred and permit optional editing, without a blocking review.
3. Complete available factual checks before asking for recovery. Show only the
   failed/unresolved checks in a focused optional correction section. Keep original
   text and successful evidence visible. Opinions and questions are not failures;
   a completed refutation is not a retrieval failure.
4. Offer **Continue with available evidence** or **Try these corrections once**.
   Corrections are reviewer context, not silent edits to the participant's words.
5. After that one recovery attempt, continue to support/oppose/arbiter even if
   some checks remain unresolved. Their outputs must preserve those limitations.
   There must be no repeated clarification/recovery loop.

For Claim, preserve the same immediate evidence/progress experience and optional
recovery, without manufacturing Discussion agents for a single argument.

## Implementation order and boundaries

### 1. Select the initial executor

Recommended: retain the earlier Jev extraction/grounding/FRED/deterministic
verification path as the first pass; invoke preparation/repair only for unresolved
checks. Keep its new range operations and source-owned clarification capabilities.
Do not lower the Jev threshold merely to make this example pass. A replacement
initial executor needs comparative evidence before becoming the default again.

Harel subsequently approved this choice. It changes backend execution, not merely
styling. The current implementation report records its scope and limitations.

### 2. Introduce the durable post-evidence pause before changing the UI

- Distinguish checking facts, awaiting optional recovery, recovering, and generating
  reports. Currently Discussion pauses **before verification**; `execute` then
  schedules verification, assembly and roles without a second recovery gate.
- Pause after evidence assembly and before any role call when recoverable checks
  remain. Skip the pause when there are none. Facts-only mode has no role stages.
- Store the one-attempt bound server-side; refresh, repeated clicks and an old
  request must not grant another attempt. Use owner/revision/idempotency checks.
- Preserve unaffected receipts. Recompute dependent relationships and report
  revisions only from the resulting current evidence. Do not mix old and new
  source meaning or invoke the earlier pipeline secretly behind a new verdict.
- Reserve room for the agents independently of recovery. A recovery provider
  failure must not create another automatic model loop or falsely mark facts.
- Read historical sessions without silently upgrading their runtime identity;
  changed configuration must not resume old in-flight jobs under new rules.

### 3. Simplify input and reconnect the approved pending/evidence screen

- Make Analyze the primary paste action; make author/boundary correction an
  optional disclosure. Preserve all pasted contributions. Oversized/ambiguous
  parsing errors remain actionable; never silently drop text to meet limits.
- Load example must retain its known post/comment structure instead of throwing
  that metadata away and asking the user to reconstruct it.
- Keep topic generation within processing, with a labelled topic shown on evidence.
  An inferred topic never supplies missing dates, quantities or author assertions.
- Show real backend stages and elapsed waiting where available. Keep an honest
  indeterminate bar where the API exposes no intermediate progress; no fake percent.
- Add the compact recovery controls alongside failed checks, not a new mandatory
  page. An unavailable provider is not a question about the author's meaning.

### 4. Verify before enabling locally

- Re-run PCE/INDPRO through the selected initial executor and verify both receipts.
- Test direct submit, generated topic, visible processing, all-ready, partial,
  all-failed, opinions/questions, refuted claims, correction success/failure,
  skip, refresh during recovery, duplicate requests, cancellation and stale results.
- Assert zero role calls before recovery review; exactly one permitted recovery;
  report continuation with explicit limitations after failure; unchanged receipts
  for unaffected sources; no claims attributed to inferred topics.
- Compare desktop/mobile pending and result presentation to approved Phase 2.
  Keep existing screenshots/receipts as historical evidence, not overwrite them.
- Update shared schemas, generated frontend types and runtime guards together,
  then test backend transitions, frontend flows and the running local stack.

## Scope of this investigation

Inspected current code, actual saved local state, the Phase 2/3/4 commit boundary,
and one live earlier-path API execution. No cloud setting, review threshold,
application code, user session or previously stored verdict was modified. No push
or deployment occurred. The proposed flow is not implemented by this report.
