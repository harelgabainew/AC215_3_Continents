# Phase 1 frontend deployment and dependency review

November 30, 2026. Harel reviewed the local Phase 1 UI, said it looked good, and
requested publication to the working branch before Phase 2. Scope:
`feat/ms4-frontend-cleanup`; no merge to `main`, cloud deployment or Phase 2 work.

## Configuration decision

**No Dockerfile, Pulumi, Compose, runtime configuration or npm dependency update is
needed for these changes.** Phase 1 adds presentation helpers and changes layout,
labels and input actions using existing dependencies and API contracts.

| Area reviewed | Finding |
|---|---|
| `apps/web/Dockerfile` | `COPY apps/web ./` includes the new helpers and CSS; the existing build exports `dist/client`, which is copied into Nginx. The runtime stage was rebuilt without its cache, and every current Alpine package pin installed successfully. No new runtime package, port or server behavior is needed. |
| `apps/pulumi/index.js` | The recursive source hash includes the changed components, new helpers, CSS and lockfile. Those changes already trigger the existing `npm ci` / `npm run check` build and Firebase Hosting upload. No trigger or resource update is needed. |
| `apps/pulumi/deploy-hosting.mjs` | The existing static export and runtime `app-config.json` shape are unchanged. No new page route, Hosting rewrite, permission or stack output is required. |
| `apps/web/package.json` / `package-lock.json` | Unchanged. The implementation uses existing React, UI/icon and build dependencies. No added package or version bump is required. |
| Compose, Nginx, browser configuration | Existing web port, API proxy, readiness/capability endpoints and authentication configuration remain applicable. No new environment variable or backend endpoint is introduced. |
| GitHub workflows | `test.yml` runs checks on branch pushes. `deploy-web.yml` already watches `apps/web/**`, but automatic deployment is restricted to `main`. This branch push does not request a cloud deployment. |
| `data/manifest.json` | Updated to register the 12 new Phase 0/1 JSON evidence files included in this publication. This is evidence bookkeeping, not a frontend runtime dependency change. All 6,376 previously registered entries were checked and remain identical. |

## Additional checks for this publication

- Rebuilt the Docker `runtime` target with `--no-cache-filter runtime`; explicit
  Docker exit code **0**. Build/check layers were reused from the already verified
  Phase 1 source build. [Final build log](runtime-image-recheck-final.log).
- Started that fresh image temporarily on port 5177. HTTP health and the API proxy
  returned 200; Playwright verified the actual rendered Phase 1 heading, readiness,
  Load example and textarea focus, with zero analysis requests or browser errors.
  [HTTP/image record](runtime-image-smoke.json), [browser result](runtime-image-browser.json).
  The heading is rendered by browser JavaScript, so it is absent from the raw HTML
  checked in the HTTP record. The temporary container was stopped afterward; the
  user's full app remains at port 5175.
- Ran the existing web Pulumi tests in the pinned Node 22.23.3 Linux image after a
  locked `npm ci`: **18 passed**, including source-hash rebuild triggers, runtime
  configuration and mocked Hosting uploads. [Log](pulumi-web-tests-pinned.log).
  These tests mock cloud operations; no Pulumi update or Firebase release ran.
- Refreshed the frontend npm audit: **five moderate/low advisories, zero high or
  critical advisories**. [Log](npm-audit-publication.log). No dependency files changed.
- Checked all **6,388** data/evidence entries in the publication candidate using
  `scripts/check_data_integrity.py`'s inventory/compare functions over the staged
  Git file list. The ordinary workspace command also discovers the pre-existing,
  unpublished experiment/audit files and fails decoding one of those local files;
  those files were neither altered nor registered as part of this increment.
  The candidate check covers exactly the paths being published. Raw logs retain
  their captured whitespace; source, test and Markdown diffs pass whitespace checks.

The first native Windows Node 24 test attempt was started before installing the
web Pulumi dependencies, reported two Hosting-test failures and did not finish;
it was stopped. Its [log](pulumi-web-tests.log) is retained as an incomplete,
unsuccessful attempt, not acceptance evidence. The pinned Linux run above is the
completed check. The initial runtime build log also records a completed Docker
build but the shell wrapper returned a failure status; the final rerun explicitly
captured Docker's successful exit code.

The [Phase 1 review index](README.md) contains the earlier frontend gate, browser,
integration and real PCE evidence. Existing reranker unavailability and the frozen
ERE profile's unsupported PCE relationship remain separate backend limitations.

## Publication scope

The branch increment contains the Phase 1 frontend implementation, its tests and
reviewed snapshot references, the execution checklist, Phase 0/1 evidence and its
data-manifest entries so
the team can inspect the before/after comparisons. The pre-existing raw audit
directory and November 29 experiment directories stay local and untouched.

GitHub's branch history identifies the implementation commit. Hosted CI status is
separate from these local results and must be checked for that exact commit.
