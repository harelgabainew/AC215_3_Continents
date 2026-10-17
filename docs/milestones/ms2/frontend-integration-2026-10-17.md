# Canonical frontend integration — October 17, 2026

The full review workspace is now the canonical `apps/web` interface. This release
integrates single-claim analysis, preserves the original demo capabilities and
organizes the frontend for continued backend work. Backend baseline: `9567808`;
frontend implementation through `e2ba56c`, developed on `refactor/canonical-frontend`.
Harel confirmed `harelgabainew/the-antagonist`, target `main`, for publication after
documentation updates and validation. Git history and Actions identify the final
publication commit and run; this record does not imply a public deployment or
milestone submission.

## Delivered scope

- Live single-claim input, claim review, filters, edits/rechecks/cancellation,
  inclusion, original text, evidence map, observation/calculation/provenance
  inspection and Perspectives navigation.
- Explicit discussion and screenshot/manual-transcription demos, scripted cases
  and feature-detected optional WebMCP tools retained.
- Screens, typed workflow/request state, HTTP/contract validation and demo logic
  separated into `features/`, `state/`, `api/` and `demo/`.
- Approved unused templates/dependencies/layout CSS, legacy frontend, shadcn
  CLI/config and redundant lint alias removed. Six active UI primitives and the
  reserved navigation menu remain. JSON export remains removed.
- Schema-generated transport types with drift detection, runtime response guards,
  request deadlines, render recovery, formatting/lint/type/build gates and
  dependency/image checks.
- Static Vinext/Vite export in a digest-pinned, unprivileged Nginx image, host
  port 5175 → container 8080, with same-origin `/api` forwarding. No Node server
  or credentials in the shipped browser assets.

## Validation evidence

Local validation on October 17 covered the following. The full backend suites
were rerun during release preparation; frontend results also appear in the
[component review](../../engineering/frontend-component-review.md) and CI runs.

| Check | Result and evidence boundary |
|---|---|
| API/contract/parser/verifier/integration Docker suite | 3,226 passed; external dependencies mocked |
| RAG Docker suite | 37 passed; offline encoder/test storage |
| ML training/export Docker suite | 2 passed; reproducible offline training |
| Frontend unit/render checks | 63 passed, plus contract drift, formatting, lint, TypeScript and production export |
| Chromium workflow/visual suite | 14 passed on Windows and pinned Linux; API responses intercepted; no baseline changes |
| Isolated production-path browser smoke | 1 passed through Nginx and real FastAPI/parser/verifier with synthetic external sources |
| npm advisory gate | Passed with one explicit temporary build-only braces exception |
| Shipped runtime-image scan | No high/critical findings in the recorded local scan; CI rescans |
| Local live browser check | Readiness and analysis HTTP 200; UNRATE May 2024 = 3.9, June = 4.1, Supported; no browser JavaScript errors |

The live browser result is a dated observation, not a promise about revised FRED
values or future availability. Offline tests are not independent claim-accuracy
evaluation. Optional WebMCP browser API behavior has not been exercised in a
browser exposing that experimental API.

CI has four jobs: `offline`, `frontend-browser`, `frontend-integration` and
`frontend-security`, defined in [test.yml](../../../.github/workflows/test.yml).
Use [Actions](https://github.com/harelgabainew/the-antagonist/actions) to inspect the
run for the publication commit. Branch protection returned 403 under the current
private-repository plan; workflows run, but required-check enforcement is not
configured.

## Subsequent directory review and cleanup

After the original release, the directory walkthrough removed unused Cyrillic, extended Cyrillic and Vietnamese font assets and their CSS/manifest entries (`e702174`). Latin/extended Latin fonts, Mono symbols and both licenses remain; other characters use fallback fonts. The walkthrough also removed an empty local `hooks/` directory and disposable `.vinext/` and TypeScript caches. Those local-only deletions do not appear in Git and caches may regenerate.

The [frontend README](../../../apps/web/README.md#frontend-root-files) documents each root file, supporting directories and safe cleanup. The [component review](../../engineering/frontend-component-review.md#directory-walkthrough-and-font-cleanup-2026-10-17) records the approved scope. Existing workflows, demos, dependencies and screenshot references remain unchanged. The validation table above records the original release; use the Actions run for the cleanup publication commit for its own CI results.

Cleanup validation on October 17: the pinned Node 22 Docker build passed contract drift, formatting, lint, type checking, all 63 unit/render tests and static export. All 14 pinned Linux Chromium workflows passed against unchanged screenshot references, and the isolated Nginx/API smoke test passed. The dependency audit passed with the existing temporary `braces` exception. These checks used synthetic test sources, not a fresh live-provider verification.

## Remaining limits

The existing backend does not yet generate supporting/opposing arguments or
synthesis, extract discussion claims, classify opinion or competing
interpretations, perform OCR, or fetch a submitted source URL. Live ambiguous
claims show Needs clarification. The backend searchable example catalog remains
unconnected. No persistent workspace, accounts or public deployment was added.

Vinext remains the current beta build framework. The dependency audit has one
documented build-only `braces` exception, expiring **2026-11-16**; this is not a
zero-vulnerability claim. See the [maintenance procedure](../../../apps/web/README.md#dependency-and-image-maintenance).

## Review and recovery references

| Commit | Preserved state |
|---|---|
| `26120bc` | Integrated workspace before restructuring |
| `03a18a7` | Pre-refactor desktop/mobile screenshot references |
| `e5d11b3` | Canonical frontend before approved unused-component cleanup |
| `a9f62a7` | Post-component cleanup; recoverable `apps/web-legacy` tree |
| `cc05e72` | Legacy frontend, shadcn tooling/config and lint alias removed |
| `e2ba56c` | Reliability, generated contracts and CI/security checks |

The original external MVP is unchanged. Use Git history to inspect/recover
specific files; do not overwrite current backend work with a whole-tree rollback.

Read the [frontend guide](../../../apps/web/README.md), [D20](../../decisions/D20-canonical-frontend.md),
[architecture](../../architecture/current-technical-architecture.md),
[test guide](../../../tests/README.md) and [startup runbook](../../../infra/runbooks/startup.md)
for the maintained operating instructions. Independent evaluation, another-machine
rehearsal, team acceptance and milestone submission remain separate work.
