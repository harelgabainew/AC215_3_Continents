# Antagonist frontend

**Offline review:** root `just up` / `just ms4-up` default to a labelled,
credential-free fixture application. The explicit offline runtime config allows
fixture responses; normal live sessions continue to reject them. See
[startup/provenance](../../demo/offline/README.md) and
[history/security boundaries](../../docs/engineering/ms4-review-safeguards.md).

**MS4 release:** the [release record](../../docs/milestones/ms4/documents/RELEASE_RECORD.md)
identifies the merged source, hosted deployment and actual browser checks.
The dated implementation notes below preserve their original checkpoint status.

**December 12 Perspectives flow (local, frontend only):** case-coverage reports
(`case_coverage`) now read top to bottom in `features/discussion/CaseFlow.tsx`:
the target under debate, the supporting and opposing cases, then the arbiter's
ruling. Martin chose ruling-last for this view, replacing the earlier
arbiter-first order (see [UI decisions](../../docs/product/ui-decisions.md)).
No API, contract or prompt changed. Not pushed or deployed.

**Phase 6:** the existing relationship panel reads additive `ere_model` results,
showing retention and a scoped signed model estimate, with transformations,
window, equation and diagnostics under Model details. Legacy ERE records still
render. No input/evidence/recovery/assessment navigation was redesigned. Desktop
and mobile browser checks include completed/refused model results; the isolated
HTTP integration suite exercises v3 through Nginx, API and the real ERE service
with controlled external data. See
[the report](../../docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md).

**December 1 selected redesign:** [Option A - Finding first](../../docs/milestones/ms4/documents/PHASE5_OPTION_A_IMPLEMENTATION.md) is implemented
locally. New Discussion `case-3` and Claim `claim-assessment-2` reports include cited
headlines, with short explanations and expandable evidence. Prompts are
`discussion-cases-10` and `claim-assessment-3`. Older reports remain readable without
regeneration; input, live evidence and optional recovery retain their flow.
The earlier implementation notes below describe their dated versions. Not pushed
or deployed.

**December 1 Phase 5:** Discussion Perspectives renders compact `case-2` reports,
arbiter first, with computed coverage and expandable source evidence. Old reports
retain their reader. Phase 5 added a durable Claim assessment with two cited
sentences and a deterministic factual summary. The capability and session flag
control availability. Reopening results uses the saved assessment, and recovery
invalidates the prior assessment. Citation drawers and
desktop/mobile flows were tested. See the [implementation report](../../docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md).
No new frontend dependency, Dockerfile change or build-time feature flag is needed.

**December 1 local flow correction:** New Claim submissions immediately use the
existing argument verifier and evidence screen. With preparation enabled, a durable
session now offers optional clarification and one recovery attempt after evidence;
completed facts remain visible. Disabled preparation still uses `/analyze`.
See [Single Claim recovery](../../docs/milestones/ms4/documents/SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md).
Modern Discussion paste submits
directly, checks facts first, and offers one optional recovery round before the
agents when checks fail. Saved preparation sessions remain readable. See
[implementation and validation](../../docs/milestones/ms4/documents/PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md).
This correction is local and awaiting Harel's review; it has not been pushed or deployed.

**Phase 4 local candidate:** [Shared Discussion preparation and cloud execution definitions](../../docs/architecture/discussion-preparation-flow.md) are implemented behind default-off flags. Offline validation is complete; real-provider/cloud acceptance is deferred at Harel's request. No deployment or publication is implied.

**MS4 publication:** Implemented behavior and remaining original-plan work are
tracked in [the November 21 reconciliation](../../docs/milestones/ms4/documents/STATUS_MS4.md). Published application `56a0c2d`
passed all GitHub Tests jobs; cloud deployment and independent model acceptance
remain separate. The detailed component commands below remain authoritative.

`apps/web` is the canonical frontend used by Docker Compose, CI and Firebase Hosting. It keeps the complete review workspace while using the Antagonist API for one person's argument and its independently checked subclaims. **Discussion · Live** (the **Discussion** tab) is a separate structured discussion/job workflow, enabled by the backend's capability response. The input screen offers three tabs: **Claim** (Single claim), **Discussion** and **History** (see [Request history](#request-history)); the original demo code remains in `demo/`. The previous frontend is recoverable from Git at `a9f62a7:apps/web-legacy`; the original external MVP is unchanged.

The integrated interface was committed before restructuring (`26120bc`), with pre-refactor desktop/mobile screenshot baselines in `03a18a7`. The approved cleanup removed 53 unused UI templates, their unused dependencies and obsolete layout CSS. Six active UI primitives and the reserved `navigation-menu.tsx` remain. See the [component decisions and CSS cleanup](../../docs/engineering/frontend-component-review.md). The pre-cleanup baseline is `e5d11b3`.

## Code boundaries

| Directory                  | Responsibility                                                                                                    |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `app/`                     | Framework entry points, layout and existing global styles                                                         |
| `features/`                | Input, review, evidence and Perspectives screens; workspace composition                                           |
| `features/review/model.ts` | Pure mapping of authoritative API results into the review model                                                   |
| `state/`                   | Live request lifecycle, editing, selection and workspace navigation                                               |
| `api/`                     | HTTP access, readiness, cancellation, validation and the generated backend transport types and runtime validation |
| `demo/`                    | Original fixtures, demo calculations, scripted cases and optional WebMCP tools                                    |
| `components/ui/`           | Six active UI primitives and the navigation menu reserved for future use                                          |
| `tests/`                   | Unit/render checks and browser workflows with visual references                                                   |

Live results never pass through the demo calculations, scripted cases or synthesis. No backend capabilities were added by this restructuring. Vinext remains the build framework; framework migration is outside this cleanup.

Additional supporting directories:

- `lib/` contains the shared `cn()` class-name helper used by UI components. It combines conditional classes with `clsx` and resolves conflicting Tailwind utilities with `tailwind-merge`.
- `public/` contains directly served assets, including the shared wordmark emblem and the local font files, licenses, and manifests. Workspace font loading uses the landing page’s font definitions with fallbacks from `app/fonts.css`.
- `scripts/` contains development tools: `contracts.mjs` generates/checks API types against the shared schemas, and `audit.mjs` checks dependency advisories under the documented exception policy.

The empty `hooks/` directory was removed. Custom hooks remain beside their responsibilities in `state/` and `demo/`; React does not require a dedicated hooks directory. `state/workflow.ts` defines coupled transitions, `use-workspace.ts` coordinates the workspace and demo interactions, `use-live-workspace.ts` handles live review/editing, and `live-types.ts` defines the live workspace interface. This state is held in browser memory and is not persisted across reloads.

## Frontend root files

These are maintained configuration and documentation, not temporary output:

| Category      | File                                | Responsibility                                                                                                                                        |
| ------------- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dependencies  | `package.json`                      | Package declarations and development, build, test and check commands.                                                                                 |
| Dependencies  | `package-lock.json`                 | Resolved dependency tree used by `npm ci`; generated by npm but intentionally versioned.                                                              |
| Environment   | `.node-version`                     | Preferred Node.js version for compatible version managers; does not switch Node on its own.                                                           |
| Build         | `vite.config.ts`                    | Vinext/Tailwind integration, local servers and the development/preview API proxy.                                                                     |
| Build         | `next.config.ts`                    | Next-compatible configuration consumed by Vinext; enables static export.                                                                              |
| Types         | `tsconfig.json`                     | Strict TypeScript checks, import resolution, the `@/` alias and incremental checking.                                                                 |
| Quality       | `.oxfmtrc.json`                     | Formatting rules and generated-file exclusions.                                                                                                       |
| Quality       | `.oxlintrc.json`                    | Lint rules for correctness, TypeScript and React usage.                                                                                               |
| Containers    | `Dockerfile`                        | Build, browser-test and production image stages.                                                                                                      |
| Serving       | `nginx.conf`                        | Compose/container static-file serving, `/api/` proxy, caching and `/healthz`; not used by Firebase Hosting.                                           |
| Testing       | `playwright.config.mjs`             | Desktop/mobile Chromium workflows, screenshot references and failure artifacts.                                                                       |
| Testing       | `playwright.integration.config.mjs` | Production-path smoke test against the isolated Docker stack.                                                                                         |
| Git           | `.gitignore`                        | Excludes local dependencies, generated output and environment files from Git; the repository `.dockerignore` separately controls Docker build inputs. |
| Documentation | `README.md`                         | Setup, architecture, capability boundaries, checks and maintenance.                                                                                   |

## Generated files and safe cleanup

These paths are ignored by Git. Removing them does not remove maintained source, but some must be regenerated before development or serving can continue. Stop processes using a directory before cleaning it.

| Path                   | Purpose                                                                                    | Cleanup consequence                                                                                                         |
| ---------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| `tsconfig.tsbuildinfo` | TypeScript incremental-check cache.                                                        | Safe to remove; a later incremental type check recreates it and may take longer.                                            |
| `next-env.d.ts`        | Generated declarations importing Vinext and route types; not an environment-variable file. | Usually leave alone. Vinext type generation recreates it; editor/type information may be incomplete until then.             |
| `.next/`               | Generated framework files, including route declarations.                                   | Regenerate through Vinext when needed; do not edit its generated types.                                                     |
| `.vinext/`             | Framework cache, previously used for downloaded fonts.                                     | The obsolete local font cache was removed; fonts now come from `public/fonts/`. Future tooling may recreate this directory. |
| `dist/`                | Compiled/exported frontend output.                                                         | Recreate with `npm run build` before previewing or serving it. Production copies `dist/client` into Nginx.                  |
| `node_modules/`        | Installed packages and their dependencies.                                                 | Recreate with `npm ci` before running local tools. Do not edit packages here manually.                                      |
| `test-results/`        | Playwright last-run metadata and failure artifacts such as traces/screenshots.             | Safe to remove when the run is no longer needed for debugging; tests recreate it.                                           |
| `playwright-report/`   | Generated HTML test report.                                                                | Safe to remove when no longer needed; open an existing report with `npx playwright show-report`.                            |

Keep `tests/`, including `tests/e2e/snapshots/`: these are test code and versioned expected images, not disposable results. A saved passing report describes a previous run; it does not establish that the current checkout passes.

The host's `node_modules/` is excluded from Docker build inputs. The build stage installs its own dependencies, and the browser-test stage includes them. The final Nginx image contains no `node_modules/` directory, although the exported browser JavaScript includes the library code the application needs.

The approved dependency cleanup is recorded in the component review. The workspace shares the landing page’s Plus Jakarta Sans, Cormorant Garamond, and JetBrains Mono fonts. The font files and licenses are served locally, so builds and browsers do not need Google Fonts access. The workspace uses its palette through `app/workspace-theme.css`.

The opt-in [Claim preparation flow](../../docs/architecture/claim-preparation-flow.md) uses `PreparationWorkspace`, `use-preparation` and `api/preparation-client.ts`, with the approved `ArgumentWorkspace` evidence presentation. Capability discovery preserves the legacy flow when disabled. Genuine questions stay on input; completed/partial executions and failed outcomes open evidence, including after refresh. Partial execution is explicit; switching tabs only navigates. Discussion likewise exposes prepared/unavailable checks in its existing contribution cards. See the [UI restoration record](../../docs/milestones/ms4/documents/PHASE34_UI_FLOW_RESTORATION.md). A Claim session link carries the server-owned opaque ID. Opening `/app` always starts at the input step; `/app?preparation=...` resumes the linked Claim and `/app?discussion=...` the linked Discussion. Submitting either replaces the other's link, so a reload reopens the latest job. The API and generated session/result guards validate replies; stale polls cannot replace newer revisions. See the [Phase 3 report](../../docs/milestones/ms4/documents/PHASE3_IMPLEMENTATION_REPORT.md) before enabling: live review-policy acceptance remains open.

## Current integration: one person's argument → Results

The **Single claim** tab accepts one person's argument with multiple subclaims.
It sends `{ "text": "…", "input_type": "single_claim" }` to `POST /api/v1/analyze`,
checks `GET /api/v1/ready`, validates schema `0.10.0`, and retains the full response
in memory. The browser supports 1–8,000 characters; extraction is bounded to six
statements and 240 source tokens. Overflow requests explain those limits without
silently dropping claims. There is no fixture fallback.

`ArgumentWorkspace.tsx` shows the original parent argument, each subclaim's own
factual result and the extracted links. A single link between two claims sits
between their cards, with statistical context below that link. Claim ID badges
and a word such as **Therefore** or **Then** show the relationship direction.
Larger arguments
show each claim once and list the links with navigable claim IDs, including
joint or alternative premises, conditionals, contrasts and denied inferences.
Narrow screens stack the cards in source order and label the direction of each
link. **View evidence** opens the selected statement’s calculation and observations
or explains its unresolved check. **Evidence coverage** opens the **At a glance**
summary. The historical non-argument compatibility view and demo keep their maps.
It counts completed numerical checks separately from clarification, insufficient
evidence, skipped/unavailable checks and unresolved attribution. Supporting facts
do not establish the asserted relationship; extraction gaps remain explicit.
`LiveClaimReview.tsx` displays only the selected result's observations, calculation,
interpretation and provenance. It leads with the verdict, one plain sentence and
**What the data shows** (series, exact observation table and the verifier's change);
**How it was checked**, **Source details**, **How the claim was interpreted**,
**Notes and limitations** and the **Complete factual receipt** are collapsed.
Claim cards use the same one-line reading
when a result has two observations of one series, and otherwise keep the
verifier's explanation. All values, changes and missing observations come from the
backend; the browser only groups digits and rounds the displayed change, keeps the
exact values in the details, and does not calculate a verdict.

Factual verdicts appear as filled status icons with labels on hover, focus
or tap. Supported uses a white check on green, Refuted a white cross on red,
and Insufficient evidence an exclamation mark on amber.
Needs clarification, Not checked and Check unavailable distinguish interpretation,
unsupported claims and dependency failures. Empty, overflow and extraction-error
responses remain editable. The extraction may be partial; the interface keeps
its uncertainty visible. A chart icon marks a completed historical fit, and an
amber question mark shows that the fit is unavailable. Hover, focus or tap the
icon for the selection result, including retention counts for joint fits.
The info button provides the original connective, factual gate details and
limits on interpreting the fit. Establishing causation or validating the stated
inference requires separate evidence.

The panel labels predictor retention as in-sample model selection, with no causal
or overall argument verdict. Its expandable evidence shows predictor and target
definitions, control variables, claim and fitted-data windows, sample size, lags,
BIC removal history, limitations and artifact identifiers. Blocked, unsupported,
unavailable and failed diagnostics are explicit; each claim retains its factual
result. Editing the parent hides old statistical context along with the old
claim evidence. Cancellation restores the original result.

**Edit argument** hides existing results and rechecks the whole revised argument.
A failed draft does not inherit a verdict. Cancel restores the previous result;
reopening the editor restores its verified wording. Original wording before edits
remains available. **New argument** starts over. Optional question/source URL are
local context; the source page is not fetched. Cancellation aborts the browser
request and lets the API stop subsequent work; an in-flight provider call can
continue until its bounded timeout.

The Claim flow shows the evidence and **Assessment** on the same results page.
When enabled, the assessment starts after the evidence is displayed. An
indeterminate progress bar appears beneath the checks while the assessment runs.
For unresolved checks, the assessment follows the choice to keep the available
evidence or the completion of the optional recovery round. Refresh resumes the
pending request or displays the saved result. Discussion provides the case
comparison through its job and role-result interface described below. The
Discussion · Demo code and related WebMCP
tools have no input tab. The historical compatibility view reads older
non-argument claim receipts.

The initial text, restored by reloading the page, is:

> Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020.

This is an argument to investigate, not a verified assertion. It uses plain names
so retrieval has to find the series. In a local live run on November 27, 2026,
they resolved to `PCE` (13,812.8 → 12,249.2, an 11.32% fall) and `INDPRO`
(96.392 → 83.6378); both claims were supported, the factual gate passed and
on-demand ERE completed (2000-08 to 2026-10, 315 monthly observations, predictor
retained). That context is in-sample predictor selection, not causal evidence.
FRED can revise data. Plain "retail sales" is not a good substitute: it matches
several FRED series and grounding declines it, and its retail-and-food-services
reading duplicates the `RSAFS` control, which makes the fit singular.

**Load example** restores this editable Claim text without submitting or resetting
the historical reference date. **Analyze claim** remains the explicit submission
action. Both input modes share a compact task heading; the longer explanation is
under **How Antagonist works**, below the input. Reference-date/time-zone controls
remain connected and collapsed by default.

**Statistical context** shows the fitted period above a left-to-right diagram.
Green and red dotted paths meet at the model output and mark positive and negative
long-run associations. Muted paths stop short for inputs the model left out.
Kept inputs with a zero or unavailable estimate have their own labels. Expand
**Other model inputs** to see how the controls connect to the same output.

**Model details** includes the claim comparison for signed model results,
alongside the sample, transforms, estimates, lags, controls and provenance.
The comparison checks supported rises or falls in the same level measures over
the same claimed periods. It identifies when the claim and model use different
quantities, such as levels and growth rates.

The documented CPI example
(`CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.`)
still passes its factual gate, but on-demand ERE returns `missing_data` for it:
FRED has no October 2025 CPIAUCSL or UNRATE observation, and the fit does not
fill gaps. The frozen v1 profile is not affected.

## Relative and historical dates

Requests include the browser time zone. An optional historical reference date
anchors relative wording and remains fixed when editing. Inspect returned
interpretations and resolved periods in the selected evidence. Missing observations
are never replaced by nearby dates; a historical reference date does not request
an old data vintage. Jev can abstain on unresolved wording. The [MS2 time guide](../../docs/milestones/ms2/grounding-time-context.md)
describes the retired grammar, not a guarantee of current model coverage.

## Request history

The **History** tab lists the last 10 Claim and Discussion jobs submitted in this
browser, newest first: type, submission time and a preview of the submitted text
(a discussion shows its first post and number of contributions). Selecting a row
reopens the job through its link: `/app?preparation=<id>` for a Claim,
`/app?discussion=<id>` for a Discussion. Leaving History returns to the current
input; drafts are kept.

Reopening a saved Claim only reads its recorded evidence and assessment. If no
assessment was saved, **Generate assessment** explicitly starts one; new Claim
submissions still generate it automatically after checks and any recovery choice.

This is a browser-only feature; the API was not changed. It has no endpoint that
lists a user's jobs, so `api/history.ts` records each newly accepted job in
`localStorage` under a key scoped to the API URL and the signed-in Firebase UID.
Each entry stores the job ID, a whitespace-collapsed preview of at most 140
characters, the submission time and the server's `expires_at`; full text, results
and tokens are not stored. Entries are removed when `expires_at` passes (Claim
sessions default to 24 hours, Discussion jobs to 7 days), when the server answers
403/404/410 for them, or when the user selects **Clear**. Consequences:

- History does not follow the user to another browser or device, and clearing site
  data removes it.
- The owner check still happens on the server; another account's IDs are not shown
  and could not be opened.
- Requests from the legacy synchronous Claim path (`POST /api/v1/analyze`) have no
  job ID and are not recorded.

A cross-device history needs an owner-scoped list endpoint; see the
[MS4 audit implementation plan](../../docs/milestones/ms4/documents/MS4_AUDIT_IMPLEMENTATION_PLAN.md).

## Feature support and remaining backend gaps

| Feature                         | Current behavior                                                               | Remaining work                                              |
| ------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------- |
| Multiple claims from one person | Live extraction, independent factual results and source tracing                | Fresh independent extraction acceptance evaluation          |
| Evidence and editing            | Selected claim's evidence; edit/recheck the parent                             | No new endpoint needed                                      |
| Relationship assessment         | Factual gates and optional contextual ERE selection diagnostic                 | Held-out forecasting, uncertainty and causal assessment     |
| Discussion · Live               | Attributed input, durable job polling/cancel, source evidence and role reports | Configured worker/provider and separate semantic acceptance |
| Discussion · Demo               | No input tab; demo code and optional WebMCP tools remain                       | Illustrative only; not live fact checks                     |
| Request history                 | Last 10 jobs in this browser; previews in `localStorage`; reopen until expiry  | Owner-scoped list endpoint for cross-device history         |
| Source URLs                     | Local context and safe outgoing link                                           | Fetching and source verification                            |
| Generated explanations          | Deterministic explanations from verified calculations                          | Evidence-grounded narrative generation                      |

## Run locally

Use Node.js 22 and npm, from `apps/web`. The container pins Node 22.23.3. The existing backend must be running at `http://127.0.0.1:8002`.

```sh
npm ci
npm run dev
```

Open [the landing page](http://127.0.0.1:5176) and choose **Open app**, or go directly to [the analysis workspace](http://127.0.0.1:5176/app). To check a built version, run `npm run build` then `npm start`. Both local servers forward `/api/v1` to the backend. Set the server-side `API_PROXY_TARGET` environment variable before starting if the API uses another address. No FRED credentials belong in this frontend.

`npm start` uses Vite's local preview server. The Compose/container runtime serves
exported `dist/client` files through unprivileged Nginx on port 8080, with
same-origin `/api` forwarding to `api:8000`. Docker Compose exposes it at
http://127.0.0.1:5175. The separate [Firebase Hosting deployment](../pulumi/README.md)
serves those static files directly, without Nginx or an API rewrite; runtime
configuration points the browser to the Cloud Run API with CORS and Firebase
sign-in. Browser assets contain no backend provider credentials.

### Landing page

The landing page uses the design from
[Harel's Google Sites embed](https://sites.google.com/view/the-antagonist-empirical-disco/full-page-embed).
Edit `landing/content.html` for the page and `public/landing/landing.js` for the
results explorer. The explorer uses `public/landing/sample-results.js` to show
excerpts from saved provider runs of the workspace's **Load example** inputs.
The observations, outcomes, and report summaries come from the
[December 1 Claim run](../../docs/milestones/ms4/evidence/phase7-2026-12-01/live-after/claim-with-assessment.json)
and the [November 21 Discussion run](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/browser-live-example-v6-01/latest-job.json).

Open `/app` to run a new check against FRED. Existing saved Claim links at
`/?preparation=...` open in the workspace.

Run these commands from `apps/web` to rebuild the local stylesheet after editing
`landing/styles.css`, utility classes, or the theme.

```sh
npm exec --yes --package=tailwindcss@3.4.17 -- tailwindcss -c landing/tailwind.config.cjs -i landing/styles.css -o landing/landing.css
npm run format -- landing/landing.css
```

### Runtime configuration and sign-in

At startup the workspace fetches `/app-config.json` once (`cache: 'no-store'`). A
deployment can write this file at the site root; both keys are optional:

```json
{
  "apiBaseUrl": "https://antagonist-api-xxxx.run.app",
  "firebase": {
    "apiKey": "…",
    "authDomain": "…",
    "projectId": "…",
    "appId": "…"
  }
}
```

- **No file** (HTTP 404, or a host's HTML single-page fallback): the app behaves
  as before, with no sign-in and same-origin `/api/v1/...` requests. Local dev,
  `npm start`, Compose and the tests need no file. Nginx returns 404 for it.
- **`apiBaseUrl`**: an absolute `https` URL (`http` only for localhost); requests
  go to `${apiBaseUrl}/api/v1/...`. The API must allow this site's origin (CORS).
- **`firebase`**: `features/auth/AuthGate.tsx` lazily loads the Firebase SDK and
  requires Google sign-in (popup, or redirect when the popup is blocked). The
  workspace renders only when signed in, with the account and **Sign out** in the
  header. `api/session.ts` supplies the user's Firebase ID token to
  `api/client.ts` as `Authorization: Bearer …`; tokens are not stored or logged.
  HTTP 401 returns to the sign-in screen; 403 says the account is not allowed.
- **Invalid file** (malformed JSON, `firebase` object or `apiBaseUrl`): a
  configuration error screen; the workspace does not load.

Nothing renders while the file loads, so no API request starts before the
origin and token provider are known. The Firebase web configuration is public
client configuration, not a secret; the API verifies tokens itself.
The API session/client modules do not persist tokens; Firebase manages its own
authentication-session persistence. Reloading clears argument workspace state,
not necessarily the Firebase sign-in session.

The separate [OpenAI Sites preview](../../infra/runbooks/share-preview.md) publishes
this frontend in a Sites source repository using a Worker proxy to the temporary
local backend connection. It requires a separate Sites publication after frontend
changes; a GitHub push does not deploy it. The normal Compose build stays as above.

From the repository root, with the existing API stack running:

```sh
docker compose build web
docker compose up -d --no-deps web
```

The frontend build checks contract drift, formatting, lint, TypeScript, unit/render tests and the production export. The runtime image contains only Nginx and static files, with a `/healthz` health check. The unused legacy frontend was removed after reference and baseline checks; Git commit `a9f62a7` preserves it.

The Firebase stack runs `npm ci` and `npm run check` (`apps/pulumi/index.js`) before it
uploads, so the deploy repeats the full gate. In CI the Docker builds pass
`--build-arg WEB_GATE=build`, which replaces the gate in the image with the
production build; the `frontend-coverage` job runs the gate natively instead. The
[November 11 cloud record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents Hosting, signed-in readiness and an authenticated API verdict, not a
browser screenshot of a returned verdict or general model quality. Its RAG
deployment had `RERANKER_MODE=off`, so it is not trained-reranker serving evidence.

## Demo walkthrough

The input screen no longer offers the Discussion · Demo or Screenshot · Demo tabs. The demo
screens below remain in `demo/`; only the optional WebMCP `analyze_demo_discussion` tool,
which has not been exercised in a browser exposing that API, still opens them.

1. In **Results**, read each claim's verdict, explanation and evidence values together. Open an evidence row for calculations and provenance, or expand the original comments. Edit wording or exclude a claim from perspectives here. Filters and the **Evidence map** offer alternate ways to inspect the same analysis.
2. Open **Compare the cases**. Both scripted cases receive the same included evidence IDs. Click a citation to inspect the corresponding evidence, or a claim in the synthesis to return directly to its explanation. Swap positions to demonstrate that display order does not change synthesis.
3. Start a new discussion.

## Demo capabilities and limitations

- Real: editable inputs, sentence/clause heuristics, exact normalized deduplication, original-text tracing, claim inclusion controls, deterministic arithmetic, graph construction, all four factual verdict states plus opinion, dynamic shared evidence pool, inspection/navigation, responsive UI.
- Simulated: three bundled evidence fixtures, five staged progress messages, example-question support/refute arguments and synthesis. FRED-style unemployment numbers mirror the worked training example; Census-style income numbers are invented for demonstrating nominal/real differences. No claim is represented as verified public data.
- Unknown claims abstain. Changing a recognized claim invalidates its previous evidence unless the edited wording matches another fixture. No percentage is presented as calibrated confidence.
- Custom central questions intentionally receive no fabricated opposing cases or generated synthesis.
- The discussion demo does not call live data connectors, trained models or LLM agents. Its calculations and cases still use the bundled fixtures.
- Demo text stays in the browser and are not retained across reloads. **Single claim** and **Discussion · Live** send their own input to the backend; demo actions do not create analysis requests or discussion jobs.

## Validation

The approved MS4 Phase 2 evidence layout preserves the current Claim/Discussion
pages. Discussion adds **Evidence coverage** above **Every contribution**, with
classification tags directly on each original comment. The main post has no
self-support tag. Overlapping content types, uncertain fields and unavailable
classification stay distinct from factual verdicts. A missing result uses the
recorded execution/source status instead of implying that there was no claim.
**Original comment & details** groups original text, classification, independent
checks, relationships, attribution and the complete source record. Unresolved
checks can be inspected without starting another request. There is no extra
overview page, aggregate comment filter or new classifier. Perspectives report
layout/prose remains unchanged; its redesign belongs with Phase 5 agent work.
See the [Phase 2 execution record](../../docs/milestones/ms4/evidence/phase2-2026-11-30/README.md)
for fresh validation and local availability; this is not cloud publication.

```sh
npm run check
npx playwright install chromium
npm run test:browser
```

`npm run check` verifies generated contracts and formatting, then runs full-frontend lint (warnings fail), TypeScript across the whole app, unit/render tests, and the production build. The tests cover request validation, response preservation, verdict mapping, evidence/provenance, review controls, graph references, filtering, shared-pool symmetry, unresolved claims, precision, annual observations, model separation, HTTP failures, cancellation, readiness and the original demo logic.

The lint gate covers every remaining source, test and configuration file, including the reserved navigation menu. The unused-template exceptions and import-traversal lint script were removed after the approved cleanup. The redundant `lint:all` alias was removed; use `npm run lint`.

Playwright covers Claim input, review, map and drawer navigation on desktop and
mobile Chromium. It also covers rechecks, cancellation, reset, unresolved filters
and historical reference dates. Eight screenshots per operating system cover input,
claim review, map and drawer. These browser tests intercept the API with explicit
test responses.

CI compares Linux screenshots in the pinned Playwright 1.64.1 Noble image, matching the package version. Windows references cover the same screens on the local Windows browser. Run the same container checks locally from the repository root:

```sh
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-browser-tests .
docker run --rm --init --ipc=host antagonist-browser-tests
```

`make test-web-browser` runs those two commands. CI uploads the HTML report and failure traces. Screenshot updates are an explicit review step (`npm run test:visual:update`), never part of CI; update Linux references inside the same pinned image and inspect the resulting changes before committing. `PLAYWRIGHT_BASE_URL` can point the suite at an already-running frontend instead of its temporary preview server.

The optional WebMCP tools (`analyze_demo_discussion`, `read_demo_analysis`) use the same React state and validate their inputs. They feature-detect browser support. The browser workflow is tested; the experimental WebMCP interface itself has not been exercised in a browser exposing that API.

Node 24.3.0 on this Windows host reported a native libuv shutdown assertion after Vinext finished exporting. Build with Node 22 LTS when using this environment.

## Reliability and maintenance

- `api/generated/` comes from the backend JSON schemas in `packages/contracts/schemas/`. Run `npm run contracts:generate` after updating the backend schema exports. `npm run contracts:check` fails on drift, including schema constraints that TypeScript cannot express. Backend contract tests separately check the schemas against Pydantic. The existing runtime field and evidence-reference guards remain in `api/contracts.ts`; generated types alone do not validate network responses.
- Requests have deadlines covering both headers and response bodies: 180 seconds for readiness, 330 seconds for analysis. Timeouts ask the user to retry; explicit cancellation remains distinct. No automatic POST retry or fixture fallback is added. Cancellation does not guarantee that server work stops.
- `state/workflow.ts` owns typed input modes, stages and coupled result/reset transitions. Presentation toggles remain local. Inline rechecking preserves original text and inclusion while replacing the complete verified receipt.
- `WorkspaceBoundary.tsx` catches client render failures and offers a reload. Reloading clears the in-memory workspace. Request errors remain in the input/editor. No telemetry service is introduced.
- `npm run format:check` enforces the existing formatter. Generated types have their own exact generation check and are excluded from formatting. `npm run format` applies formatting.

### Production-path smoke test

The isolated suite exercises the built Nginx frontend, proxy, real FastAPI contract validation and argument pipeline with recorded Jev, retrieval and FRED responses. It checks the actual default linked example, independent evidence selection, zero/one/three claims, edits, failed-edit/cancellation recovery and narrow-screen layout. An explicit historical parser scenario is retained separately. These replays do not prove live provider availability; the opt-in `tests/e2e/argument-live.spec.mjs` exercises the real default example when `LIVE_ARGUMENT_SMOKE=1` against a running stack.

The separate `tests/e2e/ere-live.spec.mjs` uses `LIVE_ERE_SMOKE=1` to test the
real Jev → RAG → FRED → ERE path through the frontend proxy. Point
`PLAYWRIGHT_BASE_URL` at a running frontend with ERE enabled, then run
`npx playwright test tests/e2e/ere-live.spec.mjs --project desktop`. It submits
an explicit adjacent-month CPI percentage-change premise and UNRATE comparison,
checks both factual results, validates and opens the statistical context, and
inspects C2's evidence. It saves the HTTP response and screenshots. This test uses
real provider requests; it is skipped by default and does not establish general
extraction accuracy, forecasting quality or cloud deployment.

From the repository root:

```sh
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml down --volumes
```

The isolated stack exposes no host ports, mounts no live data and needs no credentials. Its API entry point lives under `tests/frontend_integration/` and is absent from the production API image. CI retains its reports/logs. No additional browser engines or accessibility test framework were added.

### Dependency and image maintenance

The December 1 submission check updated the locked `websocket-driver` to 0.8.3
and its required `websocket-extensions` to 0.3.0 after five high/critical
advisories failed CI. Both satisfy the existing transitive dependency ranges;
Firebase itself and application imports are unchanged. No audit exception was
added. See the [submission verification record](../../docs/milestones/ms4/evidence/submission-package-2026-12-01/README.md#final-dependency-check)
for advisory links and the distinction between this check and the hosted release.

`npm run audit:check` checks the complete npm dependency tree and rejects unexcepted high/critical advisories. Vite is pinned to 8.1.6, the earliest fixed Vite 8 release for the Windows editor-launch vulnerability [GHSA-587h-7wmj-h5pm](https://github.com/vitejs/launch-editor/security/advisories/GHSA-587h-7wmj-h5pm), which failed the November 4 CI run on 8.0.16. This stays within Vinext's Vite 8 peer range. React/RSC have received patch updates; targeted overrides update `image-size`, `tinypool` and `esbuild` without replacing Vinext. `firebase` 12.19.0 pins `@grpc/grpc-js` ~1.9 through Firestore (Node-only and never imported here; the app loads only `firebase/app` and `firebase/auth`), so an override raises it to 1.14.6 for [GHSA-m9gg-hp2v-232j](https://github.com/advisories/GHSA-m9gg-hp2v-232j). Review/remove overrides when their parent dependencies incorporate the fixes. The schema generator is a development-only dependency.

There is one explicit, temporary exception in `scripts/audit.mjs`: [GHSA-vfj7-8cjw-p6xm](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm) in `braces`, for which no patched version was available on 2026-10-17. It processes repository globs during builds and is absent from the shipped static/Nginx image. The exception expires on **2026-11-16**; it does not suppress other advisories. Do not expose development servers publicly or add untrusted glob inputs. This is a documented remaining dependency issue, not a zero-vulnerability claim.

CI also scans the shipped Nginx image with digest-pinned Trivy and fails on high/critical findings, including those without fixes. That scan runs even if the dependency audit fails, unless the job is cancelled, so one failure does not hide the other check. Node, Playwright and Nginx base images are pinned by digest. Review updates monthly and when advisories appear: resolve the desired tag with `docker buildx imagetools inspect`, update its digest, rebuild, run both browser suites, and rerun the container scan before committing. Keep the Playwright image version aligned with its npm package; review screenshot changes explicitly.

The current checks are `data-integrity`, `offline`, `ere-offline`, `infrastructure`, `backend-coverage`, `frontend-browser`, `frontend-integration` and `frontend-security`. On 2026-10-17, GitHub returned HTTP 403 for branch protection because the private repository's plan at that time did not support it. Workflows run on push/PR, but required-check merge enforcement cannot be claimed until repository settings support and enable those checks. The original frontend work was developed on `refactor/canonical-frontend`; the [October 17 release record](../../docs/milestones/ms2/frontend-integration-2026-10-17.md) preserves that publication scope and validation.

## Next integration boundary

Argument extraction and separate subclaim/relationship displays are implemented.
The optional ERE integration shows a frozen predictor-selection diagnostic, not
forecast evaluation or causal identification. The
[ERE integration plan](../../docs/milestones/ms3/ERE_INTEGRATION_PLAN.md) records
its scope. The [MS3 plan](../../docs/milestones/ms3/PLAN_ms3_v2.md) still requires
the remaining model evaluation and an evidence-grounded explanation layer;
supporting/refuting agents remain optional.
The live `api/client.ts` checks the parent submitted text, and `api/contracts.ts`
validates every graph-linked result, source span, execution and relationship gate.
`state/use-workspace.ts` explicitly distinguishes `discussion_live` from the
preserved `discussion` demo. The live job workflow has separate contracts,
transport, request state and source ownership checks.

The backend's searchable examples catalog is not connected to this interface;
the old picker remains recoverable at `a9f62a7:apps/web-legacy/src/components/ExamplePicker.tsx`.

## Counterpoint design

Antagonist uses a neutral, typography-led interface. The demo Perspectives screen centers the question above two equal argument columns, with an inline synthesis below. Citations and the shared-source control open an accessible evidence sheet without leaving the comparison. Limitations and the claim breakdown are available on demand. The three-step workflow is Your input → Results → Perspectives. Each claim shows its verdict, explanation and evidence together; original comments and detailed provenance stay available on demand. The evidence map remains available. Stage transitions, the evidence sheet, claim disclosure and swapping argument positions use restrained motion; reduced-motion preferences disable movement. The name in the app and page metadata is Antagonist.

The Nginx base remains pinned to the October 19 `stable-alpine` digest (nginx
1.30.6, Alpine 3.24.2); the registry still resolved that digest on November 4.
The November 4 scan found later advisories, so the runtime stage temporarily
pins Alpine's patched `brotli-libs` 1.2.1-r0 (CVE-2026-111497), `curl`/`libcurl`
8.23.0-r0 (CVE-2026-92392) and `libexpat` 2.10.0-r0 (CVE-2026-113351,
CVE-2026-117610, CVE-2026-118370). Package installation runs as root during
the build; the image returns to UID 101 before serving. This adds no
vulnerability exceptions. Prefer a newer reviewed stable digest and remove
these pins once it includes the fixes and passes the scan and production-path
test. The earlier baseline is recorded in [MS2 release
validation](../../docs/milestones/ms2/reranker-active.md).

The November 12 CI scan found five additional high-severity package findings:
`libxslt` (CVE-2026-87636, CVE-2026-9947), `musl`/`musl-utils`
(CVE-2026-107891) and `zlib` (CVE-2026-85091). The stable tag still resolves to
the same digest. The runtime patch list therefore also pins `libxslt` 1.1.43-r4,
`musl`/`musl-utils` 1.2.6-r3 and the repository's available `zlib` 1.4-r0.
The existing high/critical scan gate and unprivileged runtime remain unchanged;
no advisory is suppressed.

On November 25 the web image build failed in CI with "unable to select packages":
Alpine's v3.24 repository keeps only the newest build of each package and had
replaced the pinned `nginx` 1.30.7-r0 and `libexpat` 2.10.0-r0 with `nginx`
1.30.8-r0 and `libexpat` 2.11.0-r0. The runtime stage now pins those two versions;
the other pins were still served. Exact pins break the build each time Alpine
replaces one, until a newer reviewed stable digest lets them be removed.

## Single-person arguments

The Single claim tab now submits one person's argument, potentially with multiple
subclaims. `ArgumentWorkspace.tsx` renders a parent submission, independent factual
results, selectable evidence and separate relationship gates. Zero extracted claims,
overflow, missing interpretation and provider failures stay explicit. The forum
demo and screenshot modes remain demos. Editing the parent hides its old results and
reruns extraction. Optional ERE diagnostics appear as separate statistical context;
links are never labeled verified.

Frontend guards accept graph-linked result lists and reject inconsistent spans,
IDs, evidence references or gate outcomes. `LiveClaimReview` accepts a selected
result, so C2 never borrows C1's evidence. Existing non-argument receipt views remain
for historical fixture regressions. The analysis deadline and Nginx timeout are
330 seconds to cover bounded multi-stage backend work.

`api/ere-contract.ts` checks service envelopes, source-claim metric mapping,
reference identity, monthly sample coverage and model-selection consistency before
rendering a diagnostic. BIC validation compares decimal strings exactly. Synthetic
Node and browser tests cover these checks, separate factual verdicts, responsive
statistical evidence, service failure and stale-result hiding during edits. These
fixtures do not establish real-model accuracy or cloud deployment.

## Discussion · Live

The input tab is labelled **Discussion**. This separately implemented workflow uses `discussion-1.0`; it does not replace
the existing 0.10.0 Single claim contract or either demo. Availability and limits
come from the cheap `GET /api/v1/discussions/capabilities` endpoint. Disabled
discussion or synthesis is shown explicitly. A visible tab does not establish
that a worker or generation provider is configured or deployed.

1. **One text box** is the only discussion input (December 2 increment; the
   structured **Enter separately** editor and the **Review comments** step were
   removed). Paste or type the post and comments as `Name: text`, one
   contribution per label (the **Load example** format); unlabeled input falls
   back to blank lines. The box is an ordinary textarea that is always drawn as
   a chat (avatars, bubbles, coloured names) by a mirror of the text under the
   transparent textarea (`features/input/ChatPasteBox.tsx`): while empty, the
   placeholder appears as a faded example conversation; text is split exactly
   as it will be submitted, with a “?” avatar for unlabeled contributions.
   Caret, selection, undo and paste stay native and the text is never
   rewritten. Its frame, bar and bubble style (`compose-*` in
   `app/composer.css`) are shared with the Single claim box, which shows the
   claim as one bubble. This is a local draft splitter,
   not a platform scraper or an LLM interpretation. Quoted lines and fenced text
   stay inside their contribution. In a new discussion, the first contribution
   is the original post. Editing a saved comments-only discussion preserves its
   comparison settings and keeps each contribution as a comment.
   Duplicate display names do not merge identities. Leading/trailing whitespace
   is removed before submission. Reply targets stay null (the existing
   classifier uses the main post as context); the importer does not infer
   nesting. **Edit discussion and start a new job** reopens the submitted
   discussion as text in the same box.
   The box opens with an editable AI-economy debate (**Load example** restores
   it): a post proposing faster AI adoption, two supporting comments about
   productivity and employment, and two opposing comments about worker protection
   and electricity costs. Its introduction labels the voices as fictional and
   disappears when the example is edited. These facts do not establish AI causation.
   Its reference date is 2026-12-12 UTC. Reply targets and reference date are kept
   while its text matches the example; new text uses today and the browser's time
   zone. Edits to a saved discussion keep its reference date and time zone.
   Input comes from `features/input/discussion-example.json`; results always come
   from a new live job after **Analyze discussion**. Provider availability,
   extraction, attribution and report guards still determine the actual outcome.
   See the [AI-economy example and presentation guide](../../docs/engineering/ai-economy-demo-2026-12-12.md)
   for real local runs and their remaining extraction limits. The earlier
   five-contribution version and its two local live runs are recorded
   in the UI merge at `3bc2cc20`; those historical results do not guarantee future
   runs. See the [public access and demo review](../../docs/engineering/public-access-discussion-2026-12-12.md)
   for the subsequent hosted comparison and remaining limits.
2. **Analyze live discussion** submits directly. Newly typed input uses today
   and the browser's time zone. Raw input is bounded to 64 KiB UTF-8 and 10,000 lexical tokens. The
   browser checks the server's advertised bounds (currently at most five
   contributions, 240 lexical tokens/source, 600 total, 8,000 characters/source,
   16,000 total), using the same token rule as admission. A contribution count
   above the limit shows a warning while editing and blocks submission. The
   app preserves the full text so the discussion can be shortened in place.
   The backend independently enforces these limits.
3. Submit with an idempotency key. The browser polls the returned owned job with
   bounded backoff. Detailed stage counts and IDs remain under
   **Processing details**; counts are not time estimates. No simulated progress runs.
   While the job runs, **Results** shows the Single claim checkpoint
   scene with one tray per contribution
   (`features/discussion/DiscussionCheckpoint.tsx`). Each tray moves when that
   contribution's own stages change: waiting, identifying statements, checking
   evidence, processed, or processed with gaps (a failed, skipped or unconfirmed
   stage). "Processed" is not a verdict. The service publishes each
   contribution's record when its stages finish; only then is its result box
   created below the scene, and its card flies out of the scanner into the box
   (`features/discussion/flight.ts`, a view transition). Once every contribution
   is processed, the trays are gathered into one folder while the evidence is
   assembled. When the evidence record exists, the reports were attempted and
   at least one contribution was analyzed, Perspectives begins. If the person
   is watching the checkpoint (at least half of it on screen, no drawer open),
   the page moves to **Perspectives** on its own with the checkpoint in place;
   if they are reading results below it, the page stays and keeps what they
   read in place. There the three reports (supporting case, opposing case,
   arbiter assessment) go through the same checkpoint in the order the server
   writes them; each report's card flies into its panel when its stage
   finishes. A job without Perspectives (facts only, case generation off, or
   nothing analyzed) keeps the evidence checkpoint until it ends. The
   checkpoint leaves when the job finishes; a finished job with reports opens
   on Perspectives. On the results page the step bar stays visible when you scroll.
   **Your input** opens the submitted discussion, **Results** returns to the factual
   checks, and **Perspectives** opens the reports. The two result views keep their
   scroll positions when switching. Each step shows its phase apart from
   which one is open: a check when done, a pulsing ring while it is prepared.
   A finished job whose steps failed says why above the results; the
   service's daily usage limit is named and resets at 00:00 UTC.
4. Inspect every contribution, classification uncertainty, quote/endorsement
   attribution, exact mention binding, independent facts and all source-qualified
   relationships. Unbound engine output remains labelled and cannot become
   attributed discussion evidence. Statistical context retains its existing limits.
   The service marks a contribution `partial` when any single classifier choice
   is below its confidence threshold, even when every claim was checked. Cards
   therefore flag only what the analysis left undone
   (`contributionGaps` in `features/evidence/coverage.ts`): an error, a check that
   could not run, or uncertain extraction that left a claim without a result.
   Uncertain tag fields keep their own marks, and the raw status stays in the
   source details.
   The finished **Results** view follows the Single claim pane: one
   summary line (contributions, statements checked, outcome counts), then a
   hairline-separated list where each contribution shows its author, text, tags
   and verdict rows; a verdict row opens the exact calculation in the evidence
   drawer. **Details** on each contribution exposes complete source details and
   relationships, including the verification engine's separate extraction
   status and uncertainties. The job status block is shown only while the job
   runs or when it fails; once finished, the classification table, limitations,
   stage record and provenance sit in one **Details and provenance** disclosure.
5. **Perspectives** reads as a flow (`features/discussion/PerspectivesFlow.tsx`):
   the original conversation, drawn as the read-only input chat
   (`features/input/ChatTranscript.tsx`), branches into the supporting and the
   opposing case, which converge into the arbiter's assessment. Each card shows
   the report's own headline (or, for reports without one, the first sentence
   of its conclusion), a short lead and up to three things its conclusion
   cites (checks with verdicts and values, or quoted comments); nothing is
   written by the browser. The full report, with every paragraph's citations,
   opens in the evidence drawer. Rejected/unavailable role prose is not
   displayed. Generated interpretation carries its semantic review status;
   structural acceptance is not an accuracy measurement. Coverage reports
   (`case_coverage`) use their own flow (`features/discussion/CaseFlow.tsx`,
   derivations in `case-flow.ts`). The target under debate is quoted with its
   checked statements underlined and each assessed link (such as "therefore")
   highlighted, using the server's spans. The supporting and opposing cases
   show the report headline and summary, the participants the coverage record
   assigned to that side, and each side's own checks; a link is drawn as
   premise → connective → conclusion. A strip at the foot of each case
   summarizes its checks and links, and lines carry each outcome into the
   arbiter's ruling. The ruling shows the arbiter's headline and summary above
   three columns built from the coverage metrics, never from report text:
   **Established** (supported checks), **Still open** (every assessed link,
   since the checks never test reasoning, plus insufficient or unexecuted
   checks) and **Rejected** (refuted checks). Attribution-withheld checks are
   left out. Colour means evidence outcome only; the sides are told apart by
   position and icon. On narrow screens the cases stack and the lines are not
   drawn. Claims and links open their evidence in the drawer, and the full
   reports open from **Read the case** and **Read the full assessment**.

The paste increment is part of the `feat/ms4-frontend-cleanup` branch delivery;
cloud deployment is separate. It uses the existing
`POST /api/v1/discussions` request and backend; no new dependency, schema, Docker,
Pulumi or provider parsing call is needed. [Checks, screenshots and live-budget
limitation](../../docs/milestones/ms4/evidence/discussion-paste-2026-11-30/README.md).
This is display order only: generation dependencies are unchanged. Pending or
unavailable arbiter output remains explicitly incomplete. Workflow navigation
returns to evidence without creating a new job. 6. Open citation buttons for the original source or the exact factual/relationship
evidence. Labels identify the supplied author, contribution position and check;
exact registry IDs remain under **Citation details** in the drawer. Source
assertions do not become verified observations. Downloading a
receipt is explicit and includes the user's original text.

`api/discussion-client.ts` reuses the existing Firebase-aware HTTP transport.
Each status/create/cancel request has a 30-second deadline; the server job has its
own persisted budget. Closing/switching a tab stops browser requests, not server
work. **Cancel server job** requests actual server cancellation and preserves
completed evidence. Status updates poll automatically while the job runs and pause after a request error; **Reconnect** resumes them without starting paid work.
The open job is linked in the address as `/app?discussion=<id>`. Reload or the
link resumes that job through authorization. A plain `/app` first recovers any
legacy API-scoped `sessionStorage` bookmark once: after a successful authorized
read, it moves the job into the URL and History and removes the old bookmark.
Explicit Claim or Discussion links take precedence. A 401 retains the bookmark
for sign-in recovery; 403/404/410 remove it. Subsequent plain `/app` visits start
at the input step. No token or full
discussion text is written to browser storage; [Request history](#request-history)
keeps the job ID and a preview of at most 140 characters of the first post in
`localStorage`. Permission/expired-job failures remove the inaccessible job link;
an expired sign-in retains it for reconnecting. Terminal jobs can be edited into a new
submission; previous reports are removed from that editing view.

`api/discussion-contracts.ts` validates exact source/mention ownership, Unicode
code-point spans, bound self-assertions, nested `isLiveAnalysis` receipts, citation
registry membership, every contribution in completed roles, frozen evidence
revisions and monotonic polling revisions. Unknown/cross-source/malformed results
are rejected while existing evidence remains visible. Types are generated from
the exported Python schemas by the existing contract-generation/check commands.

Tests live in `tests/discussion.test.mjs` and `tests/e2e/discussion.spec.mjs`.
They cover ownership/unsafe-input rejection, partial results, source/claim
citations, cancellation, refresh, revision invalidation, desktop/mobile layout
and zero live submissions from demo run/edit/case actions. Browser interception
is controlled test data, never an application fallback. See the
[integration evidence](../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/)
for actual executed checks and their limitations.

For an explicitly authorized local real-provider evaluation, the standalone
`scripts/evaluate-discussion-live.mjs` driver uses Chromium through the real UI:

```powershell
node scripts/evaluate-discussion-live.mjs --allow-live --case SYNTH-001 --output ../../docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/browser-live-001
```

Start the separate `compose.discussion-evaluation.yaml` stack and its shared
provider-budget worker first. The driver itself does not enforce the dollar
budget. It defaults to `http://localhost:5176` and the synthesis `inputs-v2`
case file; `--base-url`, `--cases` and `--output` are configurable. Only local
origins are accepted. `--case` selects exactly one case and only its `.input`
fields reach the browser. The manifest records original-to-UI source ID mapping,
the actual submitted body, job ID and all discussion responses. It saves final
desktop/mobile screenshots and the result receipt. There is one submission,
no response interception and no retry. The maximum wait is 20 minutes; stopping
the driver does not cancel server work. Each run requires a fresh output folder.
Use `--validate-only --case SYNTH-001` to inspect the input mapping without a
browser or network request. This driver is outside default browser tests; its
small offline tests check opt-in, local-target and answer-leakage boundaries.
Use `--inspect-job JOB_ID` with the same explicit case and a new output directory
to restore an existing job and capture its current UI with zero submissions.

Use `--load-example` with a case whose input exactly matches the shipped example
to test that affordance. The driver clicks **Load example**, reads every populated
field and refuses submission if it differs from the selected case. It also checks
the actual POST body. Evidence captures include both **Results** and
**Perspectives**, on desktop and mobile; `loaded-example.json` records the input
read from the UI. This mode cannot be combined with `--inspect-job`.
