# apps/web — The Antagonist frontend (MS2)

Expansion: **Explore examples** searches 1,000 FRED series and includes percent-change, year-over-year and annual-average starters. Contract v0.4.0 displays the calculation basis and whether rules or the trained selector answered. Numerical values load only on Analyze.

Current live stack: run `docker compose up --build -d` from the root and open http://127.0.0.1:5175. The frontend Dockerfile builds/tests React and serves it through Nginx, which proxies `/api` to the analysis API. UNRATE monthly comparisons are implemented; see the [root quickstart](../../README.md).

Owner: Harel · Reviewer: Pam · Tracker: MS2-021, MS2-022 · SRS: REQ-UI-001–004, REQ-API-004, REQ-NFR-008

One page: the user writes one economic claim and the API returns a result. The page shows the interpretation, observations, calculation, verdict (or a reasoned non-decision), and provenance. Its look follows the earlier Antagonist MVP (`mvps/antagonist-mvp`), but the old app's scripted behaviour was not carried over. See [`docs/product/ui-decisions.md`](../../docs/product/ui-decisions.md).

Stack: React + TypeScript + Vite ([D11](../../docs/decisions/D11-frontend-framework.md)), plain CSS, self-hosted Geist fonts, Vitest. No UI or icon libraries.

## Run

Node version: see [`.node-version`](.node-version) (24.3.0, verified locally; Pam to confirm for containers).

```bash
cd apps/web
npm ci                 # install exactly what package-lock.json pins
npm run dev            # http://localhost:5173, proxies /api → API_PROXY_TARGET (default http://localhost:8000)
```

Fixture mode, for UI work without the API:

```bash
VITE_ENABLE_FIXTURES=true npm run dev
```

Fixture mode shows an unmissable **FIXTURE MODE** banner and a scenario picker (supported / refuted / insufficient / not checkable / 422 / 503). Its payloads come from [`packages/contracts/examples`](../../packages/contracts/examples) and are synthetic. With fixtures off, the page talks only to the real API, and an API failure is shown as a failure, never replaced by fixture data. The default build contains no fixture data; fixtures are dynamically imported only when the flag is `true`.

Other commands:

```bash
npm run typecheck      # tsc --noEmit
npm test               # vitest run
npm run build          # typecheck + production build → dist/
npm run preview        # serve dist/ locally (also proxies /api)
```

## Container handoff (for Pam)

| Item | Value |
|---|---|
| Install | `npm ci` (lockfile committed; don't regenerate during builds) |
| Build | `npm run build` → static files in `apps/web/dist/` |
| Runtime | Static files only. No Node server needed in production. |
| API path | The page calls same-origin **`/api/v1/...`** (`/ready`, `/analyze`). Whatever serves `dist/` must proxy `/api` to the API service. |
| Build-time env | `VITE_ENABLE_FIXTURES`: leave unset/`false` for any real or submitted build. |
| Dev-only env | `API_PROXY_TARGET`: dev/preview proxy target, never sent to the browser. See `.env.example`. |
| Secrets | None. The frontend never holds FRED keys or other credentials (REQ-NFR-002). |

## What the API must return

The page renders contract v0.2.0 from [`src/types/analysis.ts`](src/types/analysis.ts), matching the Python models and generated JSON schemas. Live observations carry acquisition time and FRED realtime dates; legacy synthetic snapshot fields are optional. Readiness returns `200 {ready: true, mode: "live"}` after a real probe; failures return 503 with a reason or structured error. Wider team contract review remains pending.

## Layout

```text
src/
├── main.tsx, App.tsx          app shell, fixture switch, readiness
├── pages/AnalyzePage.tsx      the single MS2 page
├── components/                ClaimInput, AnalysisStatus, ClaimResultCard, EvidenceTable,
│                              VerdictBadge, SourceBadge, TopBar, FixtureBanner
├── api/client.ts              HTTP client + failure mapping
├── fixtures/scenarios.ts      fixture scenarios (dev only, flag-gated)
├── types/analysis.ts          contract mirror (draft)
├── utils/formatting.ts        display-only formatting
└── styles/global.css          visual system (ported from the MVP)
```

Future milestone pages (`pages/DiscussionPage.tsx`, `EvidenceGraphPage.tsx`, `PerspectivesPage.tsx`) remain comment-only placeholders and aren't shown in the UI.
