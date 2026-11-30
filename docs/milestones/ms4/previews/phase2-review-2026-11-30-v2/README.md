# Phase 2 revised HTML review — November 30, 2026

**Status:** local preview only; awaiting Harel's review. Production implementation has not started. This is the current design candidate; the [first preview](../phase2-review-2026-11-30/README.md) is preserved as historical design work.

Open **[the HTML file](phase2-review.html)** or **http://127.0.0.1:5181/phase2-review.html** while the local preview server is running. The file embeds all fonts, styles, screenshots and saved responses, so it can also be opened directly without a server.

## What changed after Harel's review

| Area | Revised proposal |
| --- | --- |
| Claim evidence | Keep the current original-argument panel, subclaim cards and expanded relationship assessment. Add **At a glance** above them. |
| View evidence | Organize the drawer into observations, calculation, source details and the complete factual receipt. |
| Discussion evidence | Keep the current processing block, author/thread cards and full original comments. Add **Evidence coverage** above Every contribution. |
| Comment inspection | Replace the Review label with **Original comment & details**, opening the organized source, classification, factual-check and detailed-record sections. |
| Classification | Tags on each actual comment: stance relative to the main post, overlapping content types, inflammatory-language presence and uncertainty. No aggregate/filter overview or extra product page. |
| Perspectives | Keep the existing presentation and exact role prose, including visible conclusions. Revisit with the agents in Phase 5. |

The first preview's Comment overview tab was a demonstration of composition information, not a proposed application route. It is removed from this revision. The tabs in the HTML review switch between existing product screens. The illustrative tag example uses the same Discussion evidence screen.

One small copy correction is explicitly proposed: where a comment has an extracted statement but no completed result, display its existing **Needs clarification** or **Outside numerical scope** status instead of **No factual claim to check**. The backend result is unchanged. This prevents a contradiction between the new coverage summary and the existing card. No other processing-panel or relationship-panel redesign is bundled in.

## How to review

1. In Claim evidence, inspect At a glance and open either **View evidence** drawer. The full original argument and current ERE warning remain expanded. Switch to the partial example to see one supported statement and two needing clarification.
2. In Discussion evidence, inspect **Evidence coverage**, each comment's tags and **Original comment & details**. The original comments remain visible in the page. An unresolved check opens its recorded reason; the refuted main-post check opens the actual numerical receipt.
3. Select **Tag placement example** to see assigned opinion/factual/reaction tags, inflammatory language, mixed/unclear positions and unavailable classification. This sample was not run through Jev or the numerical verifier; no coverage or agent verdict is fabricated for it.
4. Open Perspectives, or use Compare the cases inside a recorded preview. Discussion reports retain the current summaries, conclusions, contribution disclosures and citation links. Single claim retains its current Discussion-only notice. No agent has been added.
5. Use Current / Revised preview / Side by side and Mobile width. Current screenshots are static; the revised screens have interactive inspection. Editing/submitting inputs is outside this artifact and displays a preview-only explanation.

## Evidence and implementation boundary

- Recorded PCE → industrial-production response: `docs/milestones/ms4/evidence/phase1-2026-11-30/live-claim-response.json`. Both facts supported; ERE unsupported; relationship not assessed.
- Partial claim: `ARG-019` in `tests/fixtures/jev/responses.json`. One supported statement, two needing clarification; unresolved relationship gate. This is recorded fixture evidence, not a new provider call.
- Recorded Discussion: `docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/browser-live-final-synth001-corrected/latest-job.json`. Five contributions, four extracted statements: one refuted, two needing clarification and one skipped; the remaining contribution is a reaction.
- `capture-snapshots.mjs` replays those responses into the existing local app on port 5175 with API requests intercepted. It captures the actual rendered markup and CSS. The preview reuses them inside an isolated document and inserts only the additions listed above. Viewport minimum height is removed only for sizing the embedded preview.
- `captures/*.json` preserve current markup/CSS; Current screenshots come from the first preview, plus the newly captured single-claim Perspectives screenshot. The single-claim Current screenshot is desktop-scaled at mobile width; the interactive page itself is responsive.
- The review file makes no API/model calls. It cannot edit an analysis or deploy changes. Published-source links in an opened evidence drawer navigate externally only if clicked. Receipt inspection in this file opens the saved receipt; it does not download a newly generated job.
- No application source, shared contracts, dependencies, Docker/Pulumi files, prompts, runtime configuration or production behavior changed. No commit/push/deployment was performed.

## Classification semantics

These tags use the fields already carried by `SourceRecord.classification`; they do not require a new classifier or endpoint:

- `stance`: supports/refutes/mixed/neutral/unclear. The UI calls refutes **Opposes main post** to distinguish position from a factual Refuted verdict. The main post's forced self-support label is not shown as an independent stance.
- `content_types[]`: argument, factual_assertion, opinion, question, reaction. Multiple labels can coexist. A factual assertion is not necessarily true or within the numerical verifier's scope.
- `inflammatory_present`: true/false/null. Unknown stays unknown. A positive flag can include quoted offensive language; tags describe the comment, not the author's character.
- `status` and `uncertainties[]`: unavailable/field-uncertain labels remain visible. A partial classification does not automatically erase every selected field.

Sources: `ml/src/antagonist_ml/inference/discussion_classification.py`, `packages/contracts/src/antagonist_contracts/discussion.py`, and `services/api/src/antagonist_api/discussion/engine.py`. This preview demonstrates presentation of those fields, not classifier accuracy.

## Reproduce and verify

From the repository root:

```powershell
node docs/milestones/ms4/previews/phase2-review-2026-11-30-v2/build-preview.mjs
node docs/milestones/ms4/previews/phase2-review-2026-11-30-v2/verify-preview.mjs
node docs/milestones/ms4/previews/phase2-review-2026-11-30-v2/serve-preview.mjs
```

The optional snapshot recapture requires the unchanged local app running on port 5175. Building/reviewing the saved HTML does not require it.

Desktop and mobile browser checks cover original wording, coverage, individual tags, uncertainty, evidence and source drawers, recorded quantities, unchanged role summaries/conclusions, citation destinations, navigation, comparison and horizontal overflow. See [verification.log](verification.log) and [review screenshots](review-checks/). These are offline preview checks, not new model/provider tests or approval of Phase 2 implementation.
