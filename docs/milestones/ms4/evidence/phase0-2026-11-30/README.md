# Phase 0 frontend baseline — November 30, 2026

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

**Completed locally.** This is the evidence index for execution-plan steps 0.1–0.2,
not another product audit. No application behavior, dependencies, contract,
configuration or existing screenshot references changed. No commit, push or
deployment was performed. Phase 1 has not started.

## Checkout and preservation

- Starting branch: `main`. A fresh `git fetch origin main` confirmed local and
  remote main at `e72a3beee47f585a27e2e23b9f06835e6c294a66`, zero ahead/behind.
- Working branch: `feat/ms4-frontend-cleanup`, created at that same commit.
- No tracked modifications existed before the work. Existing untracked directories:
  `docs/milestones/ms4/audit/evidence/` and the three November 29 experiment folders
  `discussion-ledger`, `discussion-recovery`, and `grounding-recovery` under
  `experiments/harel/`.
- [Before-work manifest](preserved-files.json): 1,425 files, 41,396,726 bytes.
  [Final preservation check](preservation-check.json): every recorded file still
  exists with the same SHA-256. This verifies preservation; it is not a separate backup.

The component README, environment guide and Discussion runbook were read. Docker
was available, with no running containers. There were no listeners on ports
4176, 5175, 5176, 8000, 8001, 8002, 8003 or 8010 before testing. The existing full-stack
addresses remain frontend 5175/API 8002; native frontend development uses 5176.

The freshly passing build was served by `antagonist-ms4-phase0-preview` at
`http://127.0.0.1:4176` only during browser checks/capture. This owned temporary
container was stopped afterward. No duplicate stack, backend, credentials flow,
cloud change or live provider call was needed for this frontend baseline.

## Checks and the usable build path

| Check | Observed result | Evidence |
|---|---|---|
| Native `npm run check`, Windows Node 24.3.0/npm 11.4.2 | **Failed**, exit `-1073740791`. Contract, format, lint, types and all 134 unit/render tests passed. Export produced output, then the known `UV_HANDLE_CLOSING` native assertion occurred. | [Windows log](web-check-windows-node24.log) |
| Docker `build` target, pinned Node 22.23.3/npm 10.9.9, committed npm lock | **Passed**, exit 0. A fresh `npm ci` and complete `npm run check` ran, including all 134 tests and production export. | [Build log](docker-build.log) |
| Existing desktop/mobile browser suite against that successful build | **26 passed, 4 skipped**, exit 0, 18.9 seconds. Four skips are the opt-in real-provider Claim/ERE tests across both viewports. Existing visual references were not regenerated. | [Browser log](browser-tests.log) |
| Additional screen capture | **12 captured**, exit 0; expected states asserted, no page errors or horizontal overflow. All 12 PNGs were visually reviewed. | [Capture log](capture-complete.log), [metadata and hashes](capture-results.json) |

The original Windows build crash is **not fixed**. The verified container route
removes it as a blocker to checking subsequent frontend changes. It does not prove
that native Node 22 on Windows passes, and this run did not attempt that environment.
The successful target is the frontend builder; the Nginx runtime-image stage,
production-path integration suite and cloud deployment were not checked here.

From the repository root, repeat the reliable full frontend gate with:

```powershell
docker build --target build -f apps/web/Dockerfile -t antagonist-ms4-phase0-build:e72a3be .
```

The default `WEB_GATE=full` runs every check. Do not pass `WEB_GATE=build` when
claiming the full gate. Docker caching is expected on unchanged inputs; this recorded
run executed dependency installation and the gate freshly. The resulting image was
`sha256:ee97e2dd0887ce703783ef90b755e18b6fe9c4815586e3039ecca8a5cc2c4ccd`.

To reproduce the browser baseline, first verify port 4176 is free, then:

```powershell
docker run -d --rm --name antagonist-ms4-phase0-preview -p 127.0.0.1:4176:4176 antagonist-ms4-phase0-build:e72a3be npm run start -- --host 0.0.0.0 --port 4176
Push-Location apps/web
$env:PLAYWRIGHT_BASE_URL = 'http://127.0.0.1:4176'
$env:CI = '1'
npm run test:browser -- --retries=0 --reporter=list --output='C:/Users/gabai/.codex/tmp/ms4-phase0-browser-20261130'
Pop-Location
node docs/milestones/ms4/evidence/phase0-2026-11-30/capture-baseline.mjs
docker stop antagonist-ms4-phase0-preview
```

The browser/capture runner used the existing Windows Node 24.3.0 installation;
only the build ran in Linux. The short browser-output path avoids Windows path
length problems. Capture reruns overwrite this dated evidence, so use a new evidence
directory for future increments rather than replacing this baseline.

## Screenshots

Each image is a fresh rendering of the unchanged current frontend. Desktop viewport:
1280×900; mobile: 390×844. Images capture the full page, so heights vary.

| Screen | Desktop | Mobile |
|---|---|---|
| Claim input, current PCE → industrial production default | [PNG](screenshots/desktop-claim-input.png) | [PNG](screenshots/mobile-claim-input.png) |
| Claim evidence, independent refuted/supported results | [PNG](screenshots/desktop-claim-evidence.png) | [PNG](screenshots/mobile-claim-evidence.png) |
| Claim requiring clarification, with one completed factual result | [PNG](screenshots/desktop-claim-clarification.png) | [PNG](screenshots/mobile-claim-clarification.png) |
| Discussion input after its existing Load example action | [PNG](screenshots/desktop-discussion-input.png) | [PNG](screenshots/mobile-discussion-input.png) |
| Discussion Perspectives, completed roles | [PNG](screenshots/desktop-discussion-completed.png) | [PNG](screenshots/mobile-discussion-completed.png) |
| Discussion Perspectives, unavailable roles/partial job | [PNG](screenshots/desktop-discussion-incomplete.png) | [PNG](screenshots/mobile-discussion-incomplete.png) |

**These are fixture-backed UI checks, not fresh engine results.** Readiness and
capabilities were intercepted. Claim evidence replays `ARG-006` from the existing
Discussion fixture; clarification replays `ARG-019` from `tests/fixtures/jev/responses.json`.
The old receipt envelopes are set to 0.10.0 as in the current browser fixture.
These are separate scenarios, not results for the PCE text pictured on the input screen.
Completed Discussion prose is the existing **synthetic** `completedDiscussion()`
fixture, not agent-generated prose. The incomplete case uses `discussionJob()` with
unavailable synthesis roles. No broader grounding, economic accuracy or agent quality
claim follows from these screenshots. The [capture helper](capture-baseline.mjs)
records the exact inputs/fixtures and intercepts every `/api/v1` request.

Reuse the existing November 30 audit captures (`2026-11-30-code-review/screenshots/`)
for Discussion evidence, its extraction drawer and expanded statistical context;
they remain untouched. The corresponding audit evidence index (`2026-11-30-code-review/README.md`)
retains its original findings and limitations.

The first capture-helper attempt expected capitalized `Unavailable`, while the
existing UI displays lowercase `unavailable`; that helper assertion alone failed.
The [initial attempt log](capture.log) is preserved. Matching the actual full sentence
fixed the helper, and the complete capture rerun passed. Application code was not changed.

Next step is execution-plan **1.1: simplify the homepage**. All later phases remain open.
