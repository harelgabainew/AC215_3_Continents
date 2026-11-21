# Discussion Live visual follow-up — frontend validation

Date: 2026-11-21. This record covers the frozen frontend and browser driver. The checks below use offline fixtures; they do not establish real-provider synthesis quality or cloud deployment.

Discussion Live now follows the existing application's three steps: Your input, Claims & evidence, and Perspectives. It uses the same narrow input column, page headings, contribution review pattern, evidence drawer, supporting/opposing case panels, and arbiter section. Discussion Demo, Single claim, and Screenshot Demo remain separate modes. Original contributions, factual checks, source classifications, relationship details, ERE context, citations, failures, and provenance remain accessible. Processing and generation diagnostics are disclosures; completed prose is labeled "AI-generated interpretation".

The clean runtime example is `apps/web/features/input/discussion-example.json`. Load example fills editable input only; Analyze live discussion creates the job. The example explicitly names the United States, May–June 2020, CPIAUCSL and UNRATE, and includes supporting/opposing factual claims, a value preference and a causal question. Its reference date is 2020-07-15 UTC. No expected answer or experiment specification enters runtime code.

The opt-in driver `apps/web/scripts/evaluate-discussion-live.mjs --load-example` clicks the actual UI affordance and compares the populated request against the selected case before its sole submission. It saves the submitted body, server snapshots and desktop/mobile screenshots of evidence and perspectives. It requires `--allow-live`, does not intercept responses and does not retry a job. Paid evaluation is separately recorded by the release owner.

## Final checks

| Check | Result | Evidence |
| --- | --- | --- |
| Pinned browser-image `npm run check` | Passed: schema generation check, formatting, lint, TypeScript, 123 unit tests, production build | [Build log](frontend-ui-final-build.txt) |
| Desktop/mobile browser suite | 30 passed; 4 explicitly opt-in real-provider tests skipped | [Browser log](frontend-ui-final-browser-tests.txt) |
| Production Nginx/API HTTP fixture suite | 7 passed; actual HTTP transport, controlled offline services | [HTTP log](frontend-ui-final-http-integration.txt) |
| Dependency audit | 5 existing low/moderate advisories; 0 unexcepted high/critical | [Audit log](frontend-ui-audit.txt) |
| Patch whitespace | `git diff --check -- apps/web` passed | Executed after final frontend edits |
| Visual inspection | Desktop and 390-pixel mobile input, evidence and perspectives reviewed; no page overflow or clipped result content | Screenshots below |

Browser coverage includes the actual example fields and exact single request, loading after editing a completed job, disabled capabilities, authoritative progress, cancellation, refresh/resumption, source-owned citations, all relationship details, partial evidence, invalid-response rejection and no discussion jobs from Demo. Existing single-claim, demo and screenshot workflows pass without changing their established Linux visual references in this follow-up.

The first UI suite had two stale selector failures after source author text moved into a collapsible table and visible contribution cards. The selectors were corrected to address the visible cards; the final full suite passed. Its initial log and raw failure artifacts remain preserved.

## Selected screenshots and raw evidence

| View | Desktop | Mobile |
| --- | --- | --- |
| Loaded example | [Input](ui-shots/input-desktop.png) | [Input](ui-shots/input-mobile.png) |
| Claims & evidence | [Evidence](ui-shots/evidence-desktop.png) | [Evidence](ui-shots/evidence-mobile.png) |
| Perspectives | [Perspectives](ui-shots/perspectives-desktop.png) | [Perspectives](ui-shots/perspectives-mobile.png) |

Full raw artifacts, including initial failure traces, are retained locally under the ignored short paths `artifacts/discussion-release-ui/initial/`, `artifacts/discussion-release-ui/final/` and `artifacts/discussion-release-ui/http-final/`. They were moved from long documentation paths after verifying resolved source and destination paths stayed within the workspace. No raw artifacts were deleted. [The artifact manifest](frontend-ui-artifact-manifest.json) records paths, sizes and SHA-256 hashes for the raw files and selected screenshots.
