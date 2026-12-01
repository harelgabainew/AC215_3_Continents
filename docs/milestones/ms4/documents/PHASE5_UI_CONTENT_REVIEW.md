# Phase 5 UI, workflow and content correction

**Subsequent decision:** Harel selected A. See the [implemented design and fresh checks](PHASE5_OPTION_A_IMPLEMENTATION.md). The diagnosis below records the earlier correction and preview stage.

December 1, 2026. Harel rejected the overall workflow and presentation after the
Phase 5 handoff. He also requested several redesign options for both Assessment
and Perspectives, including better content. This supersedes any implication in the
implementation report that passing tests established product/UI acceptance.

## What was actually wrong

The comparison used the pre-Phase-5 frontend retained in Docker image
`antagonist-claim-recovery-tests`, the Phase 2 commit `26f6b89`, the current source,
the running local configuration, and the saved real-provider outputs.

| Finding | Scope and correction |
| --- | --- |
| Claim had no bottom forward action | The recovery integration suppressed the old bottom control, and Phase 5 added Assessment only to the stepper. Restore a bottom **View assessment** action without restoring the invalid single-claim opposing cases |
| Visiting input cleared the current session | Step 1 called reset. It now changes the view, preserving evidence and assessment; a new submission explicitly creates a new session |
| Refresh selected Assessment just because one existed | Navigation now remembers the chosen screen per session/revision. A new evidence revision opens evidence; a saved result alone does not force Assessment |
| Evidence inherited input hero styles | Durable sessions have separate navigation from the old workspace reducer, whose outer class remained `step-0`. Scoped evidence heading rules prevent the narrow input layout and oversized title from leaking into evidence |
| Recovery prompts preceded evidence | Claim and Discussion recovery controls now follow the original evidence/results, preserving the requested evidence-first review order |
| New assessment was assembled from bare cards | It lacked the established heading wrapper, card spacing, citation wrapping and evidence drawer classes. These structural styling omissions are repaired; a complete replacement design is still for review |
| Perspectives remained visually almost unchanged | Comparison with the previous image confirms the same arbiter/case structure, with new coverage paragraphs appended. The contract changed more than the experience did. Repeated statistics/caveats made the result heavier; detailed coverage is retained in disclosures with compact factual counts outside |

The input composer, existing fact cards, original contributions, evidence drawers,
processing display and backend generation/recovery work have not been removed.
No backend or provider prompt was changed during this UI correction. No existing
server session, factual receipt or saved agent report was deleted or regenerated.

## Why the agent content still feels wrong

The local API currently has `PHASE5_REPORTS_ENABLED=true`,
`CLAIM_ASSESSMENT_ENABLED=true` and synthesis enabled. New Discussion reports use
`discussion-cases-8` / `case-2`; Claim uses `claim-assessment-1`. They contain real
new case membership and coverage, not just renamed legacy agents.

However, the new outputs still read like pipeline reports. The saved Claim says
“empirical evaluation was unsupported due to a metric mismatch.” The saved
Discussion repeatedly explains factual gates, inferential validity and statistical
context. Those may describe system limits, but they fail to lead with a useful
plain-language explanation. Simply moving those paragraphs into nicer cards will
not solve this.

There is also a compatibility effect: old saved jobs intentionally keep their old
report shape and prose. The frontend still reads them. Turning on a new flag does
not rewrite historical results. This can explain unchanged output on an old job;
we did not identify Harel's exact session, so it is not asserted as the cause of
his particular complaint.

The inferred-topic example reveals a substantive upstream limit: some contrasting
preferences were not confidently assigned to the opposing side. The current
fallback says no clear opposing position was identified, although the arbiter
discusses contrasting views in shared context. A redesign must distinguish **no
assigned opposing case** from **nobody disagrees**. It must not hide those comments
or invent a confident classification.

## Three reviewable options

Open [PHASE5_REDESIGN_OPTIONS.html](../PHASE5_REDESIGN_OPTIONS.html), also served locally
at http://127.0.0.1:8767/PHASE5_REDESIGN_OPTIONS.html.

1. **A — Finding first.** Short arbiter finding at the top, then two concise cases.
   Evidence and language breakdowns expand when needed. Closest to Harel's requested
   order and the recommended starting point.
2. **B — Case brief.** A direct comparison of each side's main point and evidential
   strength, with a separate evidence section. More explicit comparison, denser
   on mobile.
3. **C — Guided review.** Plain-language questions organize the result; case tabs
   reduce simultaneous text. Less immediate side-by-side comparison.

Every option has both a Claim Assessment and a Discussion Perspectives screen.
Discussion also includes uncertain-side/opinion and failed-report states. The
original saved agent output is available beneath each preview. The redesigned
copy is **editorial illustration grounded in saved evidence**, not a new model
generation or an integrated product change. No paid call was made for these options.

## Content change required after a design is chosen

The next implementation must give the producer and renderer a matched structure:
one plain-language finding; each side's actual main point; what its cited evidence
supports, refutes or leaves unresolved; and a short arbiter comparison. Original
sources and source-local citations stay attached. Opinion and inflammatory language
remain separate from factual status. Numerical summaries remain computed, with
their denominators; the model does not invent percentages.

Technical diagnostics belong in evidence/provenance details. They must still be
available, but should not replace the main explanation. Incomplete coverage and
unassigned comments must be visible without calling them false. Unsupported ERE
must not become “no correlation,” and supported facts must not become a supported
causal story. Old report readers remain compatible; saved prose is never silently
rewritten.

This needs prompt/output-contract changes and real-output review after Harel
chooses the presentation. CSS truncation or hand-editing stored model results is
not the implementation. Full redesign activation is pending his selection.

## Validation

New browser assertions cover the restored bottom action, non-destructive input
navigation, evidence after returning, selected-screen refresh, and no extra
assessment call when navigating. The existing Claim recovery, Discussion recovery,
legacy report and evidence suites ran alongside them.

| Check | Result |
| --- | --- |
| Full frontend Docker gate | Contracts, format, lint, types, 183 unit tests and production build passed; `artifacts/phase5-ui-repair-build.log` |
| Full browser suite, desktop/mobile | 74 passed, four opt-in provider tests skipped; `artifacts/phase5-ui-repair-browser.log` |
| Current app with actual saved records | Input/evidence/assessment navigation, refresh and Discussion rendering passed with no POST/model calls; `artifacts/phase5-ui-repair-live.log` |
| Actual desktop/mobile appearance | Inspected evidence and assessment screenshots; `artifacts/phase5-ui-repair-visual/` |
| Local runtime | Rebuilt/restarted only the frontend at http://127.0.0.1:5175; healthy. Existing API/workers and records preserved |
| Whitespace | `git diff --check` passed |

The local repairs are implemented; the three full redesign alternatives and their
rewritten copy remain previews. No push or cloud deployment occurred. The prior
API regression results are historical evidence, not a newly rerun API suite; this
correction changes no backend code.

The preview was exercised in desktop and mobile widths for all three designs and
both screens, including its alternate states and actual-output comparison. No
horizontal overflow or page errors were observed. Screenshots are under
`artifacts/phase5-redesign-review/`.

The native Windows production-build command printed a Node/libuv shutdown assertion
after building. Validation therefore uses the repository's Linux Docker build and
browser-test path; the Windows assertion is not counted as a clean build.
