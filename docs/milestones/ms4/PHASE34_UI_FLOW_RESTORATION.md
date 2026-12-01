# Phase 3/4 UI flow restoration

Status: implemented locally for Harel's review, not pushed or cloud-deployed.
Harel authorized the repair after the [regression diagnosis](PHASE34_UI_FLOW_REGRESSION_DIAGNOSIS.md).
This record supplements the historical Phase 3/4 reports; it does not replace them.

## Restored behavior

- Claim preparation now uses the existing Phase 2 `ArgumentWorkspace`, At a glance,
  statement cards, evidence drawer and relationship presentation. The separate
  replacement evidence screen has been removed.
- Executing available Claim checks leads directly to evidence. Reloading a completed
  or partial execution restores that screen. Failed, cancelled, expired and
  nonverifiable outcomes remain inspectable even when there are no numerical receipts.
- Genuine questions remain on input. System failures with no question open evidence
  with an unavailable label. Reviewing a tab never starts a model or FRED call.
- Discussion's evidence tab now controls the displayed screen instead of being
  overridden by the preparation gate. Both routes back from clarification work.
  Waiting jobs with no questions show the approved contribution cards and an
  explicit Review available evidence execution action.
- Discussion preserves author/comment tags and original-comment drawers. Prepared
  statements contribute to coverage as unresolved, never as numerical verdicts.
  Failed preparation and nonfactual contributions have readable labels and details.
- Completed results use the saved backend receipts. No legacy reanalysis, invented
  model provenance, new numerical result or automatic paid retry is introduced.
  The API schemas, backend preparation/verification logic and reuse policy are unchanged
  by this UI repair. Earlier authorized local-limit changes remain in the working tree.

## Validation

The pinned Node 22 Docker gate passed: exported-contract checks, formatting, lint,
TypeScript, all **183 unit/component tests**, and production build. The pinned
Playwright desktop/mobile suite passed **60 tests**; **4 opt-in live-provider tests
were skipped**, with no failures. Regression checks cover partial execution,
genuine clarification, answer/reuse, refresh, zero-result terminal outcomes,
Discussion tab navigation and no-question system failures.

The browser suite uses controlled API fixtures, not live model output. Its
existing screenshot expectations were not regenerated to hide
layout changes. New restoration screenshots are review captures rather than
preapproved visual baselines.

Read-only browser replay also used the real saved cases from the diagnosis:

| Saved case | Confirmed local behavior |
| --- | --- |
| PCE / industrial production Claim | Opens evidence; PCE remains supported with its saved observations; industrial production remains unavailable; relationship is not assessed. The evidence drawer and refresh work. |
| Failed Claim with no receipts | Opens the review screen with original wording; no numerical verdict is invented. |
| CPI / UNRATE Discussion with five contributions | Opens evidence rather than an unanswered context screen; all five contributions remain visible; the input/evidence tabs and original-comment drawer work. Refresh stays on evidence. |

Both desktop (1440 px) and mobile (390 px) replays found no horizontal document
overflow or browser page errors. They blocked non-GET API requests and attempted
none; the readiness inference probe was stubbed. No fresh model run or mutation of
these saved sessions was used to establish the UI result.

Local evidence lives under `artifacts/ui-flow-restoration/` (ignored by Git):

- `claim-desktop.png`, `claim-mobile.png` and `claim-drawer-*.png`.
- `claim-failed-desktop.png` and `claim-failed-mobile.png`.
- `discussion-desktop.png`, `discussion-mobile.png` and `discussion-drawer-*.png`.
- `observations.json` records displayed text and replay assertions.

The reproduction script is `artifacts/ui-flow-restoration.cjs`. Build/test logs are
`artifacts/ui-restoration-final-build.log` and `artifacts/ui-restoration-final-browser.log`.

## Review and remaining limitations

Open **http://127.0.0.1:5175/**. The original PCE result can be opened directly at
`http://127.0.0.1:5175/?preparation=1ed69efe585d50b99cdbca003a70237f`.
Refresh an already-open tab to load the rebuilt frontend.

This restores presentation and navigation; it does not fix the saved industrial
production interpretation failure, the Discussion metric/calculation failures,
or its earlier provider interruption. Those outcomes stay visible and are not
relabelled as successful or false. The generic provider failure still lacks exact
cause diagnostics. Per-job/concurrency limits and saved-job retention still apply.
New model quality, cloud permissions and deployment readiness are not established
by these frontend checks. Harel's visual review remains pending.
