# apps/web — new frontend

> **TODO — Milestone 2** · Owner: Harel · Reviewer: Pam · Tracker: MS2-021, MS2-022 · SRS: REQ-UI-001–004, REQ-API-004, REQ-NFR-008

Rebuilt UI for The Antagonist. The old hosted demo (`mvps/antagonist-mvp`) is a UX reference only; do not copy its scripted results.

**To complete for MS2:**
- Single-claim text input, analyze action, keyboard-usable; statuses not conveyed by color alone.
- Typed API client built from `packages/contracts`; real request/response with `services/api`.
- Empty / loading / error / unsupported / abstention states.
- Unavoidable mode indicator: `fixture` (visibly synthetic) vs `snapshot` (vs later `live`).
- Result view: submitted claim, interpreted metric/period/aggregation, evidence values + units, calculation, status/reason, source, snapshot/model mode.
- FRED attribution notice when FRED data is shown.
- Framework: React + TypeScript + Vite ([D11](../../docs/decisions/D11-frontend-framework.md)). Initialize the Vite project for real so `package.json` and the lockfile are generated, not hand-written (`npm install` → commit; `npm ci` afterwards). Pin the Node runtime with Pam.

**Future milestone (keep disabled or absent in MS2):** discussion view, screenshot input, Perspectives tab (Support/Refute/Arbiter), evidence-linked discussion (REQ-UI-005).
