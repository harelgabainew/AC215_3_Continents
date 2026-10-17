# D11 — Frontend framework

| Field | Value |
|---|---|
| Decision ID | D11 |
| Date | 2026-10-04 |
| Status | Superseded on 2026-10-17 by [D20](D20-canonical-frontend.md). The original decision below is retained as history. |
| Participants | Harel (decided); Pam to confirm build/runtime fit |

**Question:** Which framework and toolchain for the rebuilt frontend in `apps/web`?

**Selected option:**

**React + TypeScript + Vite** for MS2. The Node version and lockfile are still pinned and generated for real under D03/MS2-005.

**Alternatives considered:** Next.js (used by the old demo); adopting the unrecovered starter's frontend shell.

**Reason and evidence:** Lightweight; sufficient for one input page plus result views; static build is simple to containerize.

**Affected requirements/interfaces/tasks:** MS2-021, MS2-022; `apps/web/`; Pam's `apps/web/Dockerfile`.

**Follow-up owner and review date:** Harel initializes the Vite project for real (generating `package.json` and lockfile) in the first frontend PR.
