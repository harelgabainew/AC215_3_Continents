# Discussion Live frontend validation — November 21, 2026

Status: implemented locally and verified with offline fixtures and the isolated production HTTP path. This record does not establish real-model semantic quality, provider availability, cloud authorization or deployment. No deployment was performed.

## Implemented scope

`apps/web` now has a separate **Discussion · Live** tab. Discussion Demo, Screenshot Demo and Single claim remain available. Live input captures the main post, ordered comments, supplied author labels, reply identity and frozen reference-time context. The capability endpoint controls availability and limits. Submission, server-stage polling, cancellation, refresh and terminal-job editing use the production job API; there is no simulated progress or demo fallback.

The result view preserves every contribution, classifications and uncertainty, quote/endorsement attribution, exact mention binding, per-source factual evidence, all relationships, supporting/opposing roles, arbiter, citation inspection and provenance. Relationships with unbound required statements stay outside attributed discussion evidence, while their original engine details remain inspectable. Generated text and original sources render as inert React text. Generated output explicitly says semantic correctness has not been independently evaluated.

Discussion types derive from the exported Python schemas. Runtime validation reuses `isLiveAnalysis` for nested receipts and additionally rejects source/citation ownership defects, Unicode-span mismatches, invalid role provenance, wrong evidence revisions and stale/input-changing polls. Reload stores and restores only the opaque job ID; auth uses the existing Firebase-aware request transport. A saved discussion prevents the default Single claim readiness probe from running during restoration.

## Executed checks

| Check | Result | Evidence |
| --- | --- | --- |
| Initial host baseline | Missing installed Firebase dependency; recovered with locked `npm ci` | `frontend-baseline-check.txt`, `frontend-npm-ci.txt` |
| Restored Windows baseline and later host build | Contracts, formatting, lint, types and tests passed; Vinext printed Build complete, then the host Node process hit the existing `UV_HANDLE_CLOSING` shutdown assertion | `frontend-baseline-restored-check.txt`, `frontend-check-first.txt` |
| Final pinned Linux Docker build, `npm run check` | Passed contract generation check, formatting, lint, types, **118 unit tests** and production build; exit 0 | `frontend-http-integration-final.txt` |
| Full pinned Linux Playwright suite | **28 passed, 4 explicitly skipped opt-in provider cases**, exit 0 | `frontend-linux-browser-final.txt` |
| Isolated Nginx → FastAPI → durable SQLite job/StageRunner browser suite | **7 passed**, exit 0; discussion case creates a real HTTP job, inspects source evidence, completes controlled roles, reloads the owned job and edits it | `frontend-http-integration-final.txt` |
| Windows desktop/mobile visual workflow | **2 passed**, exit 0, after inspecting and updating only the input snapshots for the additional tab | `frontend-windows-visual-final.txt` |
| Existing dependency audit gate | Passed, zero unexcepted high/critical findings; five moderate/low advisories retained | `frontend-audit.txt` |
| `git diff --check -- apps/web` | Passed | Terminal verification |

The discussion unit cases cover strict request/receipt contracts, Unicode offsets, quoted/unbound attribution, relationship citations, eligible and malformed ERE envelopes, foreign/stale revisions, auth transport, HTTP errors, demo isolation and inert HTML-like source/generated text. Browser cases cover disabled capability behavior, zero live mutations during demo actions, exact submitted input and idempotency key, real server status rendering, retained partial evidence, cancellation, refresh without duplicate submission, citation ownership, clean editing and narrow layouts.

The real HTTP integration uses `tests/frontend_integration/api.py`: source verification uses the existing recorded BrowserPipeline and classification/generation are explicitly controlled test data (`offline-browser-fixture`). It has no `page.route` interception. These tests exercise transport, persistence and UI integration, not generation accuracy. The four skipped browser cases require opt-in real Jev/RAG/FRED/ERE providers and were not enabled for this frontend validation.

## Visual review and repaired issues

- Reviewed input screenshots on Linux and Windows, desktop and mobile. Only `input.png` baselines changed; the other existing visual baselines passed unchanged.
- Reviewed `frontend-discussion-desktop-linux.png`, `frontend-discussion-mobile-linux.png` and `frontend-discussion-http.png`.
- Fixed a real HTTP-origin failure: `crypto.randomUUID()` is unavailable on the isolated non-secure Docker hostname. Idempotency keys now use `crypto.getRandomValues`, with creation inside the submission error-handling boundary.
- Fixed a mobile grid sizing defect found in screenshot review. The contribution table scrolls within a focusable labelled region; it no longer widens the results grid. The test now waits for the evidence dialog to close, checks result-child bounds and checks the PNG width against the viewport, in addition to document scroll width. The final mobile capture is exactly 390 pixels wide.
- Fixed test fixture packaging: the browser image carries an app-local recording with its source provenance; application modules do not import it.

## Exact final test images and cleanup

- Web: `sha256:6f9b7fd5ae8ee96930664e33de084580173ef696ca757405547ba377a1a6ca8d`
- API fixture: `sha256:46c42682a63a2b4d19d5560a1cb71b64e2ef6a33fc610a815d1e70d0d28ed5a8`
- Browser: `sha256:5c44542477c2d64d79415a4baffbd5403f1a17cbc4106a29533a421106510939`

The isolated `antagonist-frontend-check` Compose stack and owned one-shot browser containers were removed after evidence capture. Images remain locally. No application deployment, live generation/provider call, shared runtime volume or cloud resource was changed by this frontend work.

## Later authorized real-provider diagnostic

After the offline checks above, an explicitly authorized SYNTH-001 browser run exercised the local evaluation stack. See `browser-live-01-review.md` for the actual partial/provider-failure outcome and the progressive-evidence revision defect it exposed. That run is separate from the offline acceptance evidence above and is not semantic-quality acceptance.

The repaired boundary permits evolving evidence before `assemble` completes and freezes it afterward. The standalone opt-in browser driver adds three offline input/permission boundary tests; the progression regression adds one more. Updated unit result: **122 passed** (`frontend-progressive-unit-tests.txt`). The pinned Linux build also passes with 122 tests (`frontend-progressive-browser-build.txt`). The updated full Linux UI suite passes **28 tests, 4 opt-in skips** (`frontend-progressive-browser-tests.txt`), including the pre-assembly-to-assembled polling transition. A read-only inspection of the original job records zero new submissions and successful final partial-result rendering.

After the contract review, the final guard also requires the exact ordered stage set, all stages/sources/roles completed for a `completed` job, reference-source/date/zone consistency, matching creation/analysis instants including microseconds, and submission-date conversion in the supplied named zone. Legitimate progressive and partial receipts remain accepted. **123 unit tests pass**, and the frozen pinned Linux build passes (`frontend-job-invariant-tests.txt`, `frontend-frozen-web-build.txt`, `frontend-frozen-browser-build.txt`). The corresponding full browser suite again passes **28 tests with 4 explicit opt-in skips** (`frontend-frozen-browser-tests.txt`).

Actual output review exposed confusion between stage completion and report acceptance. The final UI adds a separate accepted/rejected/unavailable report outcome beside each generation stage and explains the distinction. Its pinned build passes **123 tests** (`frontend-report-status-browser-build.txt`); the focused desktop/mobile discussion suite passes **8/8** (`frontend-report-status-browser-tests.txt`). These outcomes are visible in the subsequent real-provider screenshots. No earlier evidence screenshot was replaced.

Review of a mixed accepted/rejected pair found that a short rejected role stretched vertically to its accepted neighbor's height. The role grid now aligns both reports at their natural top positions. The pinned Linux build again passes **123 unit tests** (`frontend-role-alignment-browser-build.txt`); the focused desktop/mobile discussion suite passes **8/8** (`frontend-role-alignment-browser-tests.txt`). Only the evaluation web service was rebuilt/recreated (`frontend-role-alignment-web-build.txt`). A GET-only inspection of the existing SYNTH-003 job in `browser-live-08-alignment-inspection/` records zero submissions and visually confirms the corrected desktop alignment. The one-shot test container was removed; the shared evaluation stack remains running.
