# Option A: finding first

December 1, 2026. Harel selected **A** from the three presented alternatives.
This authorizes integrating that layout and its matched content structure, while
retaining the restored input/evidence/recovery workflow and prior backend work.

## Implementation

New Discussion reports use `case-3` and `discussion-cases-10`: a cited headline,
one short summary and one short evidence assessment. Each case retains its own
primary-source assignment; the arbiter sees both cases and the original evidence.
New Claim assessments use contract `claim-assessment-2` / prompt `claim-assessment-3`, with a cited headline and two
sentences. Headline citations, numbers and length are checked; rejected output
does not display a partial headline or modify the evidence.

Option A presents the finding first, then the two cases. Detailed citations,
source membership, statistical/tone counts and provenance expand on demand.
Claim shows its explanation first, with original input and numerical details
expandable. No prose is truncated to fake concision. Prompts ask for ordinary
language and preserve missing-check and inference limits. The no-assigned-side
fallback explicitly distinguishes uncertain classification from agreement.

Legacy reports and prior `case-2` / Claim version 1 results remain readable.
Existing prose is not regenerated or rewritten by opening a saved session. New
contract types/schemas and runtime readers ship together. Input and fact-check
cards retain their existing layout; backend grounding/ERE/reranking are unchanged.

## Bounded real-provider validation

The prior end-to-end implementation/testing instruction and option A selection
cover this corrective validation. Use `scripts/evaluate_phase5_live.py` against
the local API, with one new Claim and two new Discussions (factual disagreement
and inferred-topic opinions), at most nine generation attempts. Preserve all
usage in the existing $5 cumulative Vertex ledger; no reset and no cloud change.
Jev remains separately configured and is not metered by that USD ledger.

Write new receipts under `artifacts/option-a-live/`, preserving all earlier runs.
The runner temporarily replaces ordinary local workers only after checking that
they have no active user work, and uses the same durable workflow and budgets.
Restore ordinary workers after validation. Review actual text/citations and
desktop/mobile output, not just schema acceptance. This is bounded development
validation, not a general semantic-quality guarantee.

Final test outcomes and local handoff are recorded below.

### Corrective pass within the same $5 cumulative cap

The first operator launch failed during API restart, before any model call. It is
preserved under `artifacts/option-a-live/`. The completed first pass is in
`artifacts/option-a-live-verified/`: six generation calls, Claim completed, the
opinion Discussion completed (opposing role computed), but the factual Discussion
opposing role was rejected because the validator split legitimate thousands
separators. The guard now normalizes only correctly grouped comma values; malformed
grouping and changed values are still rejected. Headline wording is also tightened
to avoid the observed jargon and avoid recasting unspecified inference as causality.

Under the standing end-to-end corrective-testing instruction, rerun the same
three development examples, at most nine further generation attempts (15 total),
still preserving the original ledger and $5 total cap. Record the corrected run
under `artifacts/option-a-live-corrected/`. No production auto-retry is added.

## Observed results

- Full API lane: **5,470 passed**, one dependency deprecation warning.
- Frontend unit tests: **185 passed**; browser suite **74 passed, 4 skipped**, rerun after the final CSS correction.
  Final logs: `artifacts/option-a-api-final.log`,
  `artifacts/option-a-browser-final.log`, and `artifacts/option-a-web-final-build.log`.
- Exported contracts, formatting, lint, type checking and production build passed.
- Actual saved new Claim and Discussion sessions were opened in Chrome at desktop
  and mobile sizes. Evidence/assessment navigation, refresh, source drawers and
  returning to input preserved results; no new POSTs, page errors or horizontal
  overflow. Screenshots: `artifacts/option-a-visual/`.
- The corrected real Claim assessment and both Discussions completed their report
  stages. The latter remain `partial` at job level because evidence/classification
  is incomplete. Their opposing reports were deterministic unassigned-side reports,
  not generated opposing cases. The earlier real opposing output that was rejected
  for `13,812.8` passes unchanged in an offline replay after the numeric fix.
- Both completed live passes used six generation attempts each: **12 total**,
  including topic inference. Cumulative ledger accounting moved from **$1.523898**
  to **$1.641863**, leaving **$3.358137** under the original $5 cap. This excludes
  separately configured Jev and infrastructure charges; it is not final billing.
- API runtime identity hashes all Python sources, including the new prompt and
  coverage modules, so the change is included in durable job compatibility checks.

[Saved public results and budget summary](../evidence/phase5-option-a-2026-12-01/README.md)
retain exact outputs. Ordinary local workers were restored after the validation
operator completed. The application runs at http://127.0.0.1:5175 with API on 8002.
No push, deployment, new dependency or Docker/Pulumi resource change was made for A.

## Limits that remain visible

The layout and content structure are implemented; this is not product acceptance.
Stance classification remains imperfect: a comment asserting that spending rose
was refuted numerically but was not assigned to the opposing side in the corrected
run. The arbiter still sees and describes it, and coverage retains its uncertain
membership. The opinions example likewise has opposing views without an assigned
opposing case. Do not interpret those fallback reports as consensus.

Grounding and ERE limits remain unchanged. The PCE/industrial-production example
has two supported facts and an unassessed relationship; this redesign does not
invent a correlation. Narrow citation/numeric guards cannot certify the full
meaning of every generated sentence (`semantic_status=not_evaluated`). These are
development examples, not a new independent evaluation set. Existing saved reports
keep their original prose; new wording appears only in newly generated reports.
