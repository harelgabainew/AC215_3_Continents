# Phase 2 design preview — November 30, 2026

**Preview only; awaiting Harel's review.** Open [phase2-review.html](phase2-review.html)
directly in a browser, or use `http://127.0.0.1:5180/phase2-review.html` while the
small local preview server is running. The HTML is self-contained, including its
screenshots, saved records and existing Geist font. It makes no API calls.
The actual Phase 1 app remains unchanged at `http://127.0.0.1:5175`.

Harel requested this separate artifact before production implementation. This
supersedes step 2.1's original suggestion to prototype in application components.
Steps 2.1–2.3 are not approved/completed by creating this file. Nothing was pushed.

## 2.1 — Arrange existing results so the first screen answers the main questions

The proposed order is: **what was checked and what remains unresolved → individual
claims/contributions → asserted relationships → inspectable detail**. Single Claim
keeps the Phase 1 cards and evidence drawers. The proposed new coverage sentence
is derived from existing execution/results, not an agent-generated overall verdict.
The original full argument is expandable; this choice needs Harel's review.

Discussion uses the same idea. A saved five-source discussion has four extracted
statements: one completed/refuted check, two needing clarification, and one skipped
anecdote. Its remaining comment is a reaction. The proposed overview preserves
those distinctions. The current card can say “No factual claim to check” whenever
`claim_results` is empty, even when an execution says `needs_clarification`.
The preview instead displays that existing unresolved status. It does not repair
grounding, run clarification or manufacture a missing factual result.

Completed processing details move below findings; consequential partial-result
warnings stay visible. This file shows completed/partial records, not a new live
progress implementation. Running, cancelled and failed workflows still need their
implementation checks after a layout is approved.

## 2.2 — Concrete display changes for review

| Current presentation | Proposed change | Preserved access |
|---|---|---|
| Full original comment plus almost identical extracted claim on the same card | Show each extracted claim once with its actual result; inspect the untouched original through **Original comment & details** | Author, source position, full wording, classifications, spans, attribution and numerical evidence |
| Classification in the all-contribution table and again in source details | Replace the separate overview table with counts/filters and compact card labels | Exact classification fields and uncertainty remain in contribution detail |
| Processing status precedes already-completed results | Put coverage and findings first; collapse the finished stage record below | Partial warnings, errors and stage details |
| Summary, conclusion, per-contribution assessment and provenance within each agent card | Show the existing complete `summary` field; move complete conclusions and contribution assessments into **Read the complete assessment** | Every original paragraph and its citations; model/prompt/provenance detail |
| Shared job/source/limitation disclosures repeated across result pages | Offer a shared **Sources, limitations and provenance** inspection action from Perspectives | Original sources, warnings and evidence identity |

**Correction to the broad plan wording:** the current live Perspectives page
already does **not** repeat the full factual evidence list. There is no second
fact table to remove. The compact target should remain so the cases make sense.
The preview does not deduplicate, truncate or rewrite the agents' prose. Phase 5
is still where shorter/better generated summaries would be considered.

Harel should review whether **Conclusion and limits** can be collapsed; the preview
keeps the material evidence gaps visible above the reports regardless.

## 2.3 — A Discussion overview, not a new single-claim discussion mode

The proposed counts apply to **comments only, with the main post separate**.
Selecting a count shows its underlying comments. Content categories overlap:
one comment can contain both an opinion and factual assertions, and can also
contain inflammatory language. Stance describes its position toward the main
post; it is independent of the factual verification result.

The production Jev prompt already asks for:

- Stance: `supports`, `refutes`, `mixed`, `neutral`, `unclear`. The UI proposes
  “Opposes” for the stance enum `refutes`, to distinguish it from a numerical
  **Refuted** verdict.
- Multiple content types: `argument`, `factual_assertion`, `opinion`, `question`,
  `reaction`. Factual assertion includes descriptive/predictive and quoted/rejected
  content; it does not mean verified, true, economic or numerically checkable.
- Inflammatory-language presence: true, false or unknown. The prompt includes
  explicit offensive quotations; this is not a count of abusive people or intent.
- Relevance, classification status and uncertainty. Relevance remains in detail;
  no additional top-level metric is proposed here.

The API already returns these fields. The overview needs a frontend aggregation
helper, not new classification prompts or an endpoint. This does not establish
classification accuracy: the preview replays existing model labels and explicitly
separates illustrative labels. Main-post stance is prompted as `supports`, which
is one reason to exclude the main post from the comment denominator.

Proposed uncertainty treatment: missing/unavailable classification is not neutral,
false or “no opinion.” Field-specific uncertainty can put that field in an unknown
bucket; a source's partial extraction does not erase all otherwise available
labels. The current API carries uncertainty messages rather than all raw model
probabilities; production aggregation should use the documented fields and test
their edge cases. The fixture demonstrates unknown stance/language and an
unavailable classification without assigning them a confident category.

Code inspected:

- [Jev classification prompt and compiler](../../../../../ml/src/antagonist_ml/inference/discussion_classification.py)
- [Discussion contracts](../../../../../packages/contracts/src/antagonist_contracts/discussion.py)
- [API stage mapping](../../../../../services/api/src/antagonist_api/discussion/engine.py)
- [Current result presentation](../../../../../apps/web/features/discussion/DiscussionResultView.tsx)
- [Current processing presentation](../../../../../apps/web/features/discussion/DiscussionLiveWorkspace.tsx)

## What the examples establish

- **PCE/industrial production:** exact saved real local response from Phase 1,
  November 30. Both factual claims are supported; the ERE pair remains unsupported.
- **Partial Claim:** existing ARG-019 recording; one supported claim, two unresolved
  claims and a blocked relationship. No claim or relationship becomes fully checked.
- **Discussion/Perspectives:** saved real November 21 response from
  `browser-live-final-synth001-corrected/latest-job.json`. It is a development
  example with known gaps, not an independent accuracy evaluation or a fresh run.
  Existing summaries/conclusions/contribution assessments are retained verbatim.
- **Mixed/unknown composition:** deliberately assigned illustrative classifications,
  labeled in the UI. They exercise overlapping opinion/fact labels, mixed stance,
  inflammatory language and unknown/unavailable classification without calling Jev.

“Before” images were captured from the unchanged current app while intercepting
all API requests with these saved responses. They are actual current-layout
screenshots, not drawings of an imagined old interface. They are not interactive;
the “Proposed” side contains the interactive controls. Desktop and mobile captures
are embedded in the HTML.

## Verification and reproduction

The preview was exercised at desktop and mobile widths. Evidence drawers,
unresolved results, source/fact citations, original role text, comparison modes,
comment filters, overlapping counts and unknown classifications were checked.
No browser page errors, external network requests or horizontal overflow were
observed. Screenshots are under `review-checks/`; [verification log](verification.log).
This is artifact QA, not acceptance of a production implementation.

```powershell
node docs/milestones/ms4/previews/phase2-review-2026-11-30/capture-current.mjs
node docs/milestones/ms4/previews/phase2-review-2026-11-30/build-preview.mjs
node docs/milestones/ms4/previews/phase2-review-2026-11-30/verify-preview.mjs
node docs/milestones/ms4/previews/phase2-review-2026-11-30/serve-preview.mjs
```

The screenshot step requires the unchanged Phase 1 app on port 5175. The final
HTML itself works from disk without a server. The existing font's OFL license is
embedded in the HTML. The preview and scripts stay outside production imports.
