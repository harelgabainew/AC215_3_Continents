# Normal local preview UI receipt

November 21, 2026. Read-only browser check of `http://localhost:5175` through the pinned repository Playwright browser container (`host.docker.internal:5175`). This is separate from the paid evaluation stack at port 5176. No job was submitted and no provider call was requested. Every non-GET request was blocked as a precaution; the browser attempted none.

## Initial check

[Receipt](normal-ui-initial/manifest.json), [desktop](normal-ui-initial/desktop-input.png), [mobile](normal-ui-initial/mobile-input.png), [artifact hashes](normal-ui-initial/sha256.json). Captured at 2026-11-21T12:32:51Z, desktop 1280 x 900 and mobile 390 x 844. An earlier identical check's images remain under ignored `artifacts/discussion-release-ui/normal-preview`; the second check added response URLs to diagnose its console assertion failure.

- Capabilities returned HTTP 200 with `enabled=true`, `synthesis_enabled=true` and no disabling reason.
- Clicking the actual Load example affordance populated the complete request, exactly equal to the clean runtime `apps/web/features/input/discussion-example.json` after JSON parsing. Post, four comments, authors, reply targets, reference date `2026-11-05` and `UTC` were retained.
- The main-post field was edited and restored; all comment fields were editable. Analyze live discussion was enabled but never clicked. No alert or JavaScript exception appeared.
- The desktop and mobile screenshots were visually inspected. Fields, labels and action remain readable without page overflow; measured document width equals viewport width on both. The existing mobile input-tab strip scrolls within its container.
- There were 22 GET requests, zero non-GET attempts, zero blocked requests and zero submitted jobs.

**Initial blanket console check failed:** `GET /app-config.json` returned 404 on each device, producing one console resource error per context. The app's fallback still allowed the checks above. The reviewer initially reported this as a possible configuration defect. The release owner identified that this is the documented local contract; the reviewer then checked `apps/web/nginx.conf:24` and `apps/web/api/runtime-config.ts:97`, which explicitly return the default same-origin API/no-sign-in configuration when this optional file is absent. No configuration correction is required for that behavior. The original assertion failure and exact URLs remain in the receipt; it is not described as a zero-console-message run.

## Final supported check

[Final receipt](normal-ui-final/manifest.json), [desktop](normal-ui-final/desktop-input.png), [mobile](normal-ui-final/mobile-input.png), [artifact hashes](normal-ui-final/sha256.json). The check was repeated against the unchanged normal preview, with a narrow allowance only for the documented `/app-config.json` 404 and its corresponding console resource message. All other failed responses, JavaScript exceptions and console errors still fail the assertion. The browser check exited successfully.

Both viewports again passed exact example equality, editing/restoration, enabled Analyze action, no visible alert and no page overflow. There were 22 GET requests, zero non-GET attempts, zero blocked requests, zero submitted jobs, zero JavaScript exceptions and zero unexpected console/response errors. Each context requested only the normal readiness and discussion-capabilities API endpoints; no analysis/job POST or unexpected API call occurred. The two expected optional-config console messages remain visible in the final receipt. No application source, runtime image or configuration was changed by this reviewer.

This check establishes only local input readiness. It does not execute a new analysis, establish end-to-end provider readiness for arbitrary inputs, or replace the separate immutable real-provider and hosted acceptance records.
