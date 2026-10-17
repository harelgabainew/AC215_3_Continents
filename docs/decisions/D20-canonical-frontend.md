# D20 — Canonical review workspace

| Field | Value |
|---|---|
| Decision ID | D20 |
| Date | 2026-10-17 |
| Status | Authorized by Harel and implemented; broader team acceptance remains separate |
| Supersedes | [D11](D11-frontend-framework.md), the original one-page frontend choice |

The copied MVP review workspace is now the canonical `apps/web` frontend.
Single-claim analysis uses the existing backend contract; the complete review
controls, evidence map, provenance inspection and Perspectives navigation remain.
Discussion, screenshot/manual transcription and optional WebMCP behavior stay
explicit demos. Generated live arguments, synthesis, extraction, opinion/context
classification and OCR require future backend work.

Keep React/TypeScript and Vinext/Vite for this change, exporting static files for
unprivileged Nginx on port 8080 (Compose host port 5175). Framework migration is
outside scope. Separate screens in `features/`, workflow/request state in `state/`,
HTTP/generated types/runtime validation in `api/`, and scripted behavior in `demo/`.

After versioned baselines and before/after checks, remove the unused legacy
frontend, 53 approved UI templates, their unused dependencies, obsolete layout
styles, shadcn CLI/config and the redundant lint alias. Keep six active primitives,
the reserved navigation menu and demos. The original external MVP is unchanged;
`a9f62a7:apps/web-legacy` and earlier commits preserve rollback material.

Build gates cover contract generation, formatting, lint, types, unit/render checks
and export. CI adds desktop/mobile Chromium visual workflows, one isolated
Nginx/API integration check, dependency auditing and runtime-image scanning.
Requests have deadlines/cancellation and the workspace has render-error recovery.
No new backend capability, browser engine or accessibility framework is included.

The explicit build-only braces advisory exception expires November 16, 2026.
Private-plan branch protection was unavailable on October 17; CI results must be
verified manually before publication. See the
[release record](../milestones/ms2/frontend-integration-2026-10-17.md),
[frontend guide](../../apps/web/README.md) and
[component review](../engineering/frontend-component-review.md) for evidence and limits.
