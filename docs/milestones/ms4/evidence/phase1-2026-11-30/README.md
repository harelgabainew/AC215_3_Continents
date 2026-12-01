# Phase 1 frontend review — November 30, 2026

Local implementation on `feat/ms4-frontend-cleanup`, based on `e72a3be`.
Harel authorized Phase 1 and requested the running local app for his review.
At the initial local handoff, no commit, push, merge or cloud deployment had been
performed and Harel's review was pending. **Follow-up:** Harel reviewed the UI,
said it looked good, and requested a push to this branch. The
[deployment/dependency review](DEPLOYMENT_REVIEW.md) records the additional checks
and why no Docker, Pulumi or npm dependency update is needed. Branch publication
does not authorize a merge to `main`, cloud deployment or Phase 2.

## Changes for review

1. Replaced the repeated large brand introduction with a compact task heading and
   economic scope. The longer explanation is below the input in **How Antagonist works**.
2. Added Claim **Load example**, reusing the existing PCE → industrial-production
   text. It restores editable text and focuses the field, without submission or
   resetting the historical reference date. The Discussion example remains available.
3. Removed the argument's Evidence map. Every factual result, evidence drawer,
   relationship gate and ERE panel remains accessible from the single Claim view.
   Historical non-argument compatibility/demo maps remain separate.
4. Put the arbiter before supporting/opposing cases in both DOM and visual order.
   Pending and unavailable assessments stay explicitly incomplete.
5. Replaced raw narrative citation IDs with author/contribution/check labels.
   Clicks still use the original registry entry; exact IDs are in **Citation details**.
   Running status now names the actual server phase. Technical stage counts and
   the progress bar are under **Processing details**, with no time estimate.

Backend endpoints, contracts, model prompts, verification, ERE, reranker behavior,
generation dependencies and time-context semantics were not changed. Interactive
clarification, whole-thread paste import, shortened generated prose and a Claim
agent remain later-phase work.

## Verification

| Check | Result | Evidence |
|---|---|---|
| TypeScript and lint | Passed | Also included in the complete Docker gate below |
| Unit/render tests | 138 passed | [Native run](unit-tests.log) |
| Pinned Node 22.23.3 frontend gate | Passed contracts, format, lint, types, 138 tests and export | [Build log](frontend-build.log) |
| Windows desktop/mobile browser suite | 32 passed, 4 live-provider tests skipped | [Final log](browser-windows-final.log) |
| Pinned Playwright 1.64.1 Linux desktop/mobile suite | 32 passed, 4 live-provider tests skipped | [Final log](browser-linux-final.log) |
| Isolated browser → Nginx → FastAPI → ERE checks | 9 passed, using recorded/controlled providers | [Integration log](integration.log) |
| npm dependency audit | Passed policy; 5 moderate/low advisories, zero unexcepted high/critical | [Audit log](npm-audit.log) |
| Existing local evidence/experiments | All 1,447 recorded files unchanged | [Preservation check](preservation-check.json) |
| Real local PCE → INDPRO UI request | HTTP 200; both claims supported; both drawers accessible; no page errors | [Result](live-claim-summary.json), [response](live-claim-response.json) |

The four skips in each browser run are opt-in real-provider Claim/ERE tests on
two viewports. The suites above do not establish live model quality. The pinned
Linux route avoids the previously recorded Windows Node 24 build shutdown crash;
that native environment issue was not repaired here.

Both first browser runs had the two intended input-image differences and one
mobile job-restoration assertion failure. The latter expected the transient input
tab after reload; the stable restored-job assertions now verify completion, same
job ID, no resubmission and no repeated Claim readiness call. Application restoration
code was unchanged. Only the four `input.png` references (desktop/mobile ×
Windows/Linux) were updated and inspected. Final full runs used no snapshot updates.
Initial logs and targeted-update logs are retained beside the final logs.

The isolated integration project and temporary fixture-preview container were
removed/stopped after verification. Live local service startup uses the normal
`just discussion-vertex-up` recipe and retains existing volumes.

## Before and after screenshots

The [Phase 0 index](../phase0-2026-11-30/README.md#screenshots) and all its images
remain unchanged. These pairs use the same inputs and intercepted API fixtures.

| Screen | Before | After |
|---|---|---|
| Desktop Claim input | [PNG](../phase0-2026-11-30/screenshots/desktop-claim-input.png) | [PNG](screenshots/desktop-claim-input.png) |
| Mobile Claim input | [PNG](../phase0-2026-11-30/screenshots/mobile-claim-input.png) | [PNG](screenshots/mobile-claim-input.png) |
| Desktop Claim evidence | [PNG](../phase0-2026-11-30/screenshots/desktop-claim-evidence.png) | [PNG](screenshots/desktop-claim-evidence.png) |
| Mobile Claim evidence | [PNG](../phase0-2026-11-30/screenshots/mobile-claim-evidence.png) | [PNG](screenshots/mobile-claim-evidence.png) |
| Desktop Claim clarification | [PNG](../phase0-2026-11-30/screenshots/desktop-claim-clarification.png) | [PNG](screenshots/desktop-claim-clarification.png) |
| Mobile Claim clarification | [PNG](../phase0-2026-11-30/screenshots/mobile-claim-clarification.png) | [PNG](screenshots/mobile-claim-clarification.png) |
| Desktop Discussion input | [PNG](../phase0-2026-11-30/screenshots/desktop-discussion-input.png) | [PNG](screenshots/desktop-discussion-input.png) |
| Mobile Discussion input | [PNG](../phase0-2026-11-30/screenshots/mobile-discussion-input.png) | [PNG](screenshots/mobile-discussion-input.png) |
| Desktop completed Perspectives | [PNG](../phase0-2026-11-30/screenshots/desktop-discussion-completed.png) | [PNG](screenshots/desktop-discussion-completed.png) |
| Mobile completed Perspectives | [PNG](../phase0-2026-11-30/screenshots/mobile-discussion-completed.png) | [PNG](screenshots/mobile-discussion-completed.png) |
| Desktop incomplete Perspectives | [PNG](../phase0-2026-11-30/screenshots/desktop-discussion-incomplete.png) | [PNG](screenshots/desktop-discussion-incomplete.png) |
| Mobile incomplete Perspectives | [PNG](../phase0-2026-11-30/screenshots/mobile-discussion-incomplete.png) | [PNG](screenshots/mobile-discussion-incomplete.png) |

The [capture helper](capture-baseline.mjs) uses the actual built UI and intercepts
every API request in that browser context. Claim results use frozen ARG-006/ARG-019
receipts under the current envelope; they are separate scenarios from the PCE
default shown in the input. Discussion prose is synthetic browser-fixture text.
These captures are layout/state evidence, not newly generated agent reports.
[Capture metadata](capture-results.json) records each image's source and SHA-256.

Two additional controlled running-state captures show **Checking facts** with
technical processing details collapsed: [desktop](screenshots/desktop-discussion-processing.png)
and [mobile](screenshots/mobile-discussion-processing.png). There are 14 fixture
captures total, all visually inspected.

## Local handoff

Open **http://127.0.0.1:5175**. The full stack was rebuilt and started successfully
using `just discussion-vertex-up`; web, API, RAG, Discussion worker, ERE and Chroma
are healthy and left running. The ingestion job completed successfully with 1,000
series / 1,288 indexed chunks. The frontend, health/readiness endpoints, Discussion
capabilities and API documentation returned HTTP 200. [Health responses](local-health.json),
[startup log](local-stack-start.log). The API is also reachable at
`http://127.0.0.1:8002/docs`.

One real request used **Claim → Load example → Analyze claim** through the running
frontend, without API interception. It returned `PCE` and `INDPRO`, both
`SUPPORTED`; both evidence drawers and the relationship section were accessible,
with zero browser page errors. [Live input](screenshots/live-claim-input.png),
[live evidence](screenshots/live-claim-evidence.png), [run log](live-claim-run.log).
The relationship factual gate passed, but ERE reported `unsupported` and the
relationship remained `not_assessed`: this pair is outside the current frozen
CPIAUCSL → UNRATE profile. That existing limitation was preserved explicitly.

The initial live drawer PNGs caught their CSS opening transition. Readable
[PCE drawer](screenshots/recorded-live-evidence-C1.png) and
[INDPRO drawer](screenshots/recorded-live-evidence-C2.png) captures replay the exact
saved live response with animations disabled and all API traffic intercepted.
[Replay script](replay-live-claim.mjs), [replay summary](replay-live-claim-summary.json).
The original live captures remain saved; replay did not issue another provider request.

The RAG readiness response reports `reranker.mode=active`, `available=false` and
`error_type=ValueError`. The existing reranker artifact incompatibility remains;
this passing request does not establish reranker operation. No model, flag or
backend change was made to hide the limitation. Discussion and synthesis
capabilities are enabled. ADC refresh succeeded using the same credential file
mounted by the worker; no credential/token was displayed or saved in these
artifacts. No new live Discussion/Vertex generation was run, so health/capability
checks and fixture reports do not prove generation quality or live report success.

For review, try reloading/editing the Claim example, opening both evidence drawers,
then Discussion's existing example and Perspectives. Longer agent prose and the
remaining structured comment editor belong to later phases. Harel has not yet
reviewed or approved this increment for publication.

## Reproduction

From the repository root:

```powershell
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-ms4-phase1-browser:local .
docker run --rm --init --ipc=host antagonist-ms4-phase1-browser:local npm run test:browser -- --retries=0 --reporter=list
docker compose -p antagonist-ms4-phase1-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-ms4-phase1-check -f tests/frontend_integration/compose.yaml down
just discussion-vertex-up
```

The final Linux browser run mounted the current `apps/web/tests` directory into
the already-built browser image to use the reviewed references and corrected test;
it exercised the same compiled application. The normal local stack build then
included the final source/tests/references and reran the frontend gate. Subsequent
review screenshots should go in a new directory to preserve this dated evidence.
