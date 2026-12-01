# Phase 5 implementation and validation

**Latest review candidate:** Harel selected A. [Finding-first implementation and fresh validation](PHASE5_OPTION_A_IMPLEMENTATION.md) records the redesigned Assessment/Perspectives, prompt changes, preserved workflow and remaining classification limits. Implemented locally; awaiting his review, not pushed or deployed.

**Subsequent December 1 review:** Harel rejected the workflow/presentation and
requested Assessment/Perspectives redesign options, including content. Passing
the tests below did not establish UI acceptance. See the
[diagnosis, workflow repairs and validation](PHASE5_UI_CONTENT_REVIEW.md) and
[three interactive design options](../PHASE5_REDESIGN_OPTIONS.html). The options are
editorial previews, not new agent output or an approved integrated redesign.

December 1, 2026. Implemented locally following Harel's instruction to complete
Phase 5 end to end, test it and fix regressions. The running review app is
**http://127.0.0.1:5175**. This working tree includes the earlier, uncommitted
evidence-first/recovery corrections; they were preserved. No commit, push, GitHub
CI run or cloud deployment was performed for this increment. Harel's product
review and broad semantic acceptance remain open.

## Result

Discussion now constructs supporting and opposing cases from explicit source/point
assignments, then presents the arbiter's comparison and assessment above both
cases. Inflammatory comments and opinions remain on their expressed side. Mixed
contributions use only assigned points; uncertain classifications stay shared
context. A side with no assigned sources gets a labelled computed fallback rather
than invented opposition.

Both case agents receive the same source-owned evidence: original contributions,
classification, attributed statements, numerical receipts, preparation issues,
withheld checks, factual gates and the recorded ERE context/limitations. They get
different primary assignments. The arbiter receives that evidence and both accepted
case outputs. Unavailable/rejected cases do not become accepted input to an arbiter.

Coverage is calculated in Python, with explicit units, populations and stable IDs.
Comment tone/stance excludes the main post; check counts count checks, not people.
Mixed-side counts overlap. Only completed attached ERE context counts as available
statistics; zero tested relationships does not mean zero correlation. The UI
displays exact counts/denominators rather than model-written percentages.

Claim has an optional third **Assessment** step after evidence, with a deterministic
factual summary and two cited model sentences. It uses its own durable action and
contract, not fabricated Discussion opponents. Opening it queues work explicitly;
refresh/repeated navigation does not start another generation. Rejected/unavailable
prose leaves the facts and evidence navigation available. Citation buttons open
the source, numerical receipt or relationship evidence.

The direct input -> live evidence -> optional one-round recovery flow is retained
for both modes. Recovery invalidates the Claim assessment; Discussion membership,
counts and roles share the frozen evidence revision. Facts remain authoritative
and are not overwritten by generated prose.

## Implementation map

| Concern | Main files |
| --- | --- |
| Coverage/membership contracts | `packages/contracts/src/antagonist_contracts/cases.py`, `discussion.py` |
| Evidence/assignment/count builder | `services/api/src/antagonist_api/discussion/cases.py`, `engine.py` |
| Case generation | `discussion/case_prompt.py`, `discussion/generation.py` |
| Claim assessment contract/builder | `antagonist_contracts/assessment.py`, `preparation/assessment.py` |
| Durable Claim lifecycle | `preparation/repository.py`, `preparation/runtime.py`, `routes/preparations.py`, private task dispatcher |
| Claim UI | `ClaimAssessmentView.tsx`, `ClaimRecoveryWorkspace.tsx`, preparation hook/client |
| Discussion UI | `CaseCoverage.tsx`, `DiscussionResultView.tsx`, runtime contract guard |

Modern roles use `report_version=case-2` and prompt `discussion-cases-8`. Generation
accepts scalar summary/conclusion objects; persistence uses one-item narrative
lists, retaining the legacy reader. Coverage is `case-coverage-1`; Claim assessment
is `claim-assessment-1`. Exported JSON schemas, frontend generated types and runtime
guards were updated together. Production imports no experiments or golden answers.

Claim's owner-protected `POST /api/v1/preparations/{id}/assessment` requires the
current revision and an idempotency key. It runs through the existing durable
worker/private task route. New enabled sessions reserve one of the existing eight
generation calls for assessment; neither prior usage nor the per-session ceiling
is reset. Evidence fingerprints, leases and revision checks reject stale publication.

## Validation evidence

| Check | Observed result / local artifact |
| --- | --- |
| Full API regression lane | 5,464 passed, one existing Starlette/httpx deprecation warning, `artifacts/phase5-api-final.log` |
| New Phase 5 focused regressions | 16 passed, `artifacts/phase5-final-focused.log` |
| Frontend unit tests | 183 passed, `artifacts/phase5-runtime-build.log` and `artifacts/phase5-web-unit.log` |
| Frontend schema/format/lint/types/production build | Passed, `artifacts/phase5-runtime-build.log`; final browser image built in `artifacts/phase5-browser-final-build.log` |
| Repository Python lint | `ruff@0.17.6 check .` passed, `artifacts/phase5-ruff-final.log` |
| Browser regression suite | 74 passed, four opt-in tests skipped, `artifacts/phase5-browser-final.log` |
| Isolated browser -> Nginx -> FastAPI -> ERE integration | 10 passed, `artifacts/phase5-integration.log` |
| Pulumi mocked resource/config tests and typecheck | Seven tests passed, `artifacts/phase5-pulumi-final.log`; no cloud apply |
| Actual saved live results rendered on desktop/mobile | Three results, six screenshots under `artifacts/phase5-visual/`; no horizontal overflow or browser page errors in those checks |

The API tests cover old and new report readers, independent stance/tone, mixed
point ownership, computed denominators, partial/withheld evidence, stale revisions,
case rejection, invalid citations/numbers, observed causal-upgrade wording, scalar
output shape, durable assessment idempotency, cancellation, recovery invalidation
and the reserved final call. An explicit known-limitation test demonstrates that
valid citations/numbers alone still cannot detect arbitrary negation reversal.
Passing that limitation test records the gap; it does not fix or approve the prose.

Ten [controlled traces](../evidence/phase5-2026-12-01) and the
[labelled HTML preview](../PHASE5_REPORT_PREVIEW.html) document packet/coverage design.
They are not real model outputs. See the [authority review](PHASE5_AGENT_TRACE_REVIEW.md).

## Real-provider results and corrections

The [bounded batch](PHASE5_LIVE_VALIDATION_BATCH.md) used actual local API sessions,
durable workers, Jev, retrieval/FRED and Vertex text generation. Original results
and corrected results are kept separately; no failed attempt was erased.

| Session | Observed outcome |
| --- | --- |
| Claim `6a256731853fdb687b926b3c40c54767` | PCE/industrial-production example: two supported facts, completed two-sentence assessment, byte-equivalent analysis before/after assessment when serialized as JSON; relationship remains unassessed |
| Initial mixed Discussion `3559145d36adee46772cfec801021e18` | One rejected case; no arbiter. Saved output exposed invalid paragraph cardinality and added causal wording |
| Initial inferred-topic Discussion `28680c9633b4b90e3e2e4f6f878decc3` | One rejected case; no arbiter |
| Corrected mixed Discussion `91c6b175a1ad17f95866ab57c7a31844` | Both model cases and arbiter completed; supported premises and refuted counterclaim distinguished; inferential link remains unassessed |
| Corrected inferred-topic Discussion `642ec5ee53bbec21e5cb5dab7e59e738` | Support and arbiter generated; opposing role uses computed no-assigned-side fallback. Ambiguous comments remain shared context and their contrasting preferences appear in the arbiter |

The first runs revealed that the provider could emit multiple paragraphs in an
array despite the requested cardinality. Using scalar narrative objects fixes the
generation shape without truncation or automatic retries. A prompt correction and
narrow guard reject the observed upgrade of an unspecified inference into “led to”
or an “asserted causal relationship.” The corrective runs completed after these
changes. Those guards do not prove arbitrary semantic correctness.

Eleven generation attempts were recorded across both passes, including topic
inference. The original cumulative Vertex ledger increased from **$1.407825** to
**$1.523898**, leaving **$3.476102** under its $5 cap. All prior usage and uncertain
reservations were retained. These are local accounting estimates using the ledger's
recorded rates, not a new invoice or Jev/cloud-resource charge accounting.

Raw local receipts are in `artifacts/phase5-live/` and
`artifacts/phase5-live-corrected/`. Selected public example results are also retained
in the dated evidence directory so the report is reviewable independently of those
ignored local artifact folders.

## Remaining limitations and activation boundary

- Jev can assign uncertain stance even when a reader recognizes contrasting
  preferences. This can leave a side without primary sources. We preserve that
  uncertainty; Phase 5 does not repair classification or manufacture a case.
- Existing grounding/attribution limitations remain. Coverage includes observed
  checks; it does not claim every sentence was successfully extracted. Model prose
  may emphasize completed evidence more than a skipped or unresolved point; the
  source/check details remain available.
- Arbitrary negation reversal, subtle swapped attribution and semantic overstatement
  cannot be certified by schema/citation/numeric guards. The known audit limitation
  is retained in a test. `semantic_status=not_evaluated` remains honest. This is
  local development validation, not approval for unrestricted report activation.
- Claim assessment rejection records the typed failure; full paid-provider accounting
  lives in the session/validation ledger even where a rejected role lacks token
  metadata. No failed generation changes numerical receipts.
- ERE profile expansion, live reranker activation, faster parallel source processing,
  broad independent quality evaluation and cloud acceptance remain later work.

## Local review and cloud preparation

The local API, frontend and both workers are running. Start a new Claim or
Discussion to exercise the new flags; existing saved sessions retain their stored
contract/configuration and do not gain a new allowance retroactively.
Final local health returned `{"status":"ok"}`, the frontend returned HTTP 200,
and preparation capabilities reported `assessment: true` and `single_claim_recovery: true`.

`PHASE5_REPORTS_ENABLED` and `CLAIM_ASSESSMENT_ENABLED` default to false in the
example environment, Compose and Pulumi. They are enabled for this local review.
Pulumi keys `phase5ReportsEnabled` and `claimAssessmentEnabled` propagate the same
values to API and workers and validate required infrastructure/provider settings.
Claim assessment also requires Claim preparation. No new dependency or Dockerfile
change was necessary; current API/web images were built successfully. Cloud flags,
secrets and deployed services were not changed.

The next review is Harel's local product review. Phase 6 remains separate; do not
silently enable broader ERE/reranker behavior or publish this working tree.
