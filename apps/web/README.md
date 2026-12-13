# Web application

The React application opens at `/app`. Choose **Claim** to review one person's argument or **Discussion** to compare attributed contributions. The UI renders the server's checks, citations and limits. It does not recalculate live verdicts.

## Run locally

From the repository root, use `just up` and open [the workspace](http://127.0.0.1:5175/app). Select a bundled example. Offline mode replays recorded provider results for exact inputs. Use [live startup](../../infra/runbooks/startup.md) for new text.

For frontend development with a running backend, use Node 22 and the locked dependencies from `apps/web`.

```sh
npm ci
npm run dev
```

Open [the landing page](http://127.0.0.1:5176) and choose **Open app**, or go directly to [the analysis workspace](http://127.0.0.1:5176/app). To check a built version, run `npm run build` then `npm start`. Both local servers forward `/api/v1` to the backend. Set the server-side `API_PROXY_TARGET` environment variable before starting if the API uses another address. No FRED credentials belong in this frontend.

`npm start` uses Vite's local preview server. The Compose/container runtime serves
exported `dist/client` files through unprivileged Nginx on port 8080, with
same-origin `/api` forwarding to `api:8000`. Docker Compose exposes it at
http://127.0.0.1:5175. The separate [Firebase Hosting deployment](../pulumi/README.md)
serves those static files directly, without Nginx or an API rewrite; runtime
configuration points the browser to the Cloud Run API with CORS and Firebase
sign-in. Browser assets contain no backend provider credentials.

### Landing page

The landing page introduces the product and links to the workspace. Its sample content is illustrative. Start a new analysis in the workspace to obtain a job ID and evidence for your own input.

### Runtime configuration and sign-in

The browser reads `/app-config.json` before contacting the API. Firebase Hosting writes the configured API origin and public Firebase web identifiers. The hosted origin points to the GKE gateway. Local Nginx can use same-origin `/api` forwarding.

| Input                  | Behavior                                                                                                         |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `apiBaseUrl`           | Prefix for `/api/v1` requests. Direct browser access must satisfy the API's CORS configuration.                  |
| `firebase`             | Enables Google sign-in. The session module supplies the ID token. The server verifies it and enforces ownership. |
| Missing config locally | Same-origin routing without hosted sign-in.                                                                      |
| Invalid config         | The client stops before submitting any text.                                                                     |

Never put provider keys, service account files or private job payloads in browser configuration.

## Reviewing results

**Claim.** The client checks backend capabilities before creating a durable session. The user can inspect individual facts and calculation receipts, clarify unresolved items once, and read the cited assessment. Completed checks remain visible when a later step fails. The [Claim guide](../../docs/architecture/claim-preparation-flow.md) describes supported actions.

**Discussion.** Paste a discussion, review speaker boundaries and inspect the topic. Each entry retains its original speaker and source. A speaker's position is separate from the verdict on a statement. Open the supporting and opposing cases, follow their citations and read the arbiter's synthesis. Missing reports, unassigned statements and uncertain evidence have separate states. See [how the cases are assembled](../../docs/architecture/discussion-verification-flow.md).

**Statistical evidence.** Where the service provides an eligible ERE fit, review the historical window, predictors and limitations. A missing fit leaves the factual verdict intact. Optional shadow predictions can be absent. The client still validates required citation and source identities.

## Request history

The **History** tab lists the ten most recent accepted Claim and Discussion jobs in this browser. The index is scoped to the signed-in account and API origin. [History storage](api/history.ts) keeps the ID, submission and expiration times and a short preview. Full reports come from the authenticated server.

- Claim links use `/app?preparation=<id>`. Discussion links use `/app?discussion=<id>`.
- Opening a saved link reads existing work. Use **Generate assessment** if a saved Claim has no assessment.
- Expired or inaccessible entries can disappear from the list. Clearing browser history does not remove the corresponding server job.
- The list does not sync between devices. Synchronous `/analyze` requests have no job ID.

## Relative and historical dates

Requests include the browser time zone. An optional historical reference date
anchors relative wording and remains fixed when editing. Inspect returned
interpretations and resolved periods in the selected evidence. Missing observations
are never replaced by nearby dates; a historical reference date does not request
an old data vintage. Jev can abstain on unresolved wording. The [MS2 time guide](../../docs/milestones/ms2/grounding-time-context.md)
describes the retired grammar, not a guarantee of current model coverage.

## Code boundaries

| Directory                  | Responsibility                                                                                                    |
| -------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| `app/`                     | Framework entry points, layout and existing global styles                                                         |
| `features/`                | Input, review, evidence and Perspectives screens; workspace composition                                           |
| `features/review/model.ts` | Pure mapping of authoritative API results into the review model                                                   |
| `state/`                   | Live request lifecycle, editing, selection and workspace navigation                                               |
| `api/`                     | HTTP access, readiness, cancellation, validation and the generated backend transport types and runtime validation |
| `demo/`                    | Original fixtures, demo calculations, scripted cases and optional WebMCP tools                                    |
| `components/ui/`           | Six active UI primitives and the navigation menu reserved for future use                                          |
| `tests/`                   | Unit/render checks and browser workflows with visual references                                                   |

Live results never pass through the demo calculations, scripted cases or synthesis. No backend capabilities were added by this restructuring. Vinext remains the build framework; framework migration is outside this cleanup.

Additional supporting directories:

- `lib/` contains the shared `cn()` class-name helper used by UI components. It combines conditional classes with `clsx` and resolves conflicting Tailwind utilities with `tailwind-merge`.
- `public/` contains directly served assets, including the shared wordmark emblem and the local font files, licenses, and manifests. Workspace font loading uses the landing page’s font definitions with fallbacks from `app/fonts.css`.
- `scripts/` contains development tools: `contracts.mjs` generates/checks API types against the shared schemas, and `audit.mjs` checks dependency advisories under the documented exception policy.

The empty `hooks/` directory was removed. Custom hooks remain beside their responsibilities in `state/` and `demo/`; React does not require a dedicated hooks directory. `state/workflow.ts` defines coupled transitions, `use-workspace.ts` coordinates the workspace and demo interactions, `use-live-workspace.ts` handles live review/editing, and `live-types.ts` defines the live workspace interface. This state is held in browser memory and is not persisted across reloads.

## Frontend root files

These are maintained configuration and documentation, not temporary output:

| Category      | File                                | Responsibility                                                                                                                                        |
| ------------- | ----------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dependencies  | `package.json`                      | Package declarations and development, build, test and check commands.                                                                                 |
| Dependencies  | `package-lock.json`                 | Resolved dependency tree used by `npm ci`; generated by npm but intentionally versioned.                                                              |
| Environment   | `.node-version`                     | Preferred Node.js version for compatible version managers; does not switch Node on its own.                                                           |
| Build         | `vite.config.ts`                    | Vinext/Tailwind integration, local servers and the development/preview API proxy.                                                                     |
| Build         | `next.config.ts`                    | Next-compatible configuration consumed by Vinext; enables static export.                                                                              |
| Types         | `tsconfig.json`                     | Strict TypeScript checks, import resolution, the `@/` alias and incremental checking.                                                                 |
| Quality       | `.oxfmtrc.json`                     | Formatting rules and generated-file exclusions.                                                                                                       |
| Quality       | `.oxlintrc.json`                    | Lint rules for correctness, TypeScript and React usage.                                                                                               |
| Containers    | `Dockerfile`                        | Build, browser-test and production image stages.                                                                                                      |
| Serving       | `nginx.conf`                        | Compose/container static-file serving, `/api/` proxy, caching and `/healthz`; not used by Firebase Hosting.                                           |
| Testing       | `playwright.config.mjs`             | Desktop/mobile Chromium workflows, screenshot references and failure artifacts.                                                                       |
| Testing       | `playwright.integration.config.mjs` | Production-path smoke test against the isolated Docker stack.                                                                                         |
| Git           | `.gitignore`                        | Excludes local dependencies, generated output and environment files from Git; the repository `.dockerignore` separately controls Docker build inputs. |
| Documentation | `README.md`                         | Setup, architecture, capability boundaries, checks and maintenance.                                                                                   |

## Generated files and safe cleanup

These paths are ignored by Git. Removing them does not remove maintained source, but some must be regenerated before development or serving can continue. Stop processes using a directory before cleaning it.

| Path                   | Purpose                                                                                    | Cleanup consequence                                                                                                         |
| ---------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------- |
| `tsconfig.tsbuildinfo` | TypeScript incremental-check cache.                                                        | Safe to remove; a later incremental type check recreates it and may take longer.                                            |
| `next-env.d.ts`        | Generated declarations importing Vinext and route types; not an environment-variable file. | Usually leave alone. Vinext type generation recreates it; editor/type information may be incomplete until then.             |
| `.next/`               | Generated framework files, including route declarations.                                   | Regenerate through Vinext when needed; do not edit its generated types.                                                     |
| `.vinext/`             | Framework cache, previously used for downloaded fonts.                                     | The obsolete local font cache was removed; fonts now come from `public/fonts/`. Future tooling may recreate this directory. |
| `dist/`                | Compiled/exported frontend output.                                                         | Recreate with `npm run build` before previewing or serving it. Production copies `dist/client` into Nginx.                  |
| `node_modules/`        | Installed packages and their dependencies.                                                 | Recreate with `npm ci` before running local tools. Do not edit packages here manually.                                      |
| `test-results/`        | Playwright last-run metadata and failure artifacts such as traces/screenshots.             | Safe to remove when the run is no longer needed for debugging; tests recreate it.                                           |
| `playwright-report/`   | Generated HTML test report.                                                                | Safe to remove when no longer needed; open an existing report with `npx playwright show-report`.                            |

Keep `tests/`, including `tests/e2e/snapshots/`: these are test code and versioned expected images, not disposable results. A saved passing report describes a previous run; it does not establish that the current checkout passes.

The host's `node_modules/` is excluded from Docker build inputs. The build stage installs its own dependencies, and the browser-test stage includes them. The final Nginx image contains no `node_modules/` directory, although the exported browser JavaScript includes the library code the application needs.

## Validation

From `apps/web` run `npm ci` followed by `npm run check`. For component tests and coverage use `npm test` and `npm run test:coverage`. After a contract change, follow the [schema workflow](../../packages/contracts/README.md) and verify `npm run contracts:check`.

At the repository root, `just test-e2e` runs browser workflows and the isolated integration stack. See the [test guide](../../tests/README.md#frontend-workflow-and-production-path-checks) for CI and provider boundaries.

## Reliability and maintenance

Use the current revision and idempotency key when resuming a saved flow. Preserve unfinished and partial states during reload. Do not infer support from a missing opposing report or interpret a budget error as a content decision.

### Production-path smoke test

The isolated stack checks the built Nginx application, proxy, FastAPI routing, schema handling and ERE integration with controlled providers. Hosted sign-in, credentials and live model quality need separate checks.

The separate `tests/e2e/ere-live.spec.mjs` uses `LIVE_ERE_SMOKE=1` to test the
real Jev → RAG → FRED → ERE path through the frontend proxy. Point
`PLAYWRIGHT_BASE_URL` at a running frontend with ERE enabled, then run
`npx playwright test tests/e2e/ere-live.spec.mjs --project desktop`. It submits
an explicit adjacent-month CPI percentage-change premise and UNRATE comparison,
checks both factual results, validates and opens the statistical context, and
inspects C2's evidence. It saves the HTTP response and screenshots. This test uses
real provider requests; it is skipped by default and does not establish general
extraction accuracy, forecasting quality or cloud deployment.

### Dependency and image maintenance

Use the pinned Node and browser environments with `package-lock.json`. Run `npm run audit:check` and inspect CI’s container scan when dependencies or the runtime image change. Review visual changes before regenerating snapshots.

## Discussion evaluation

`compose.discussion-evaluation.yaml` is a separate, operator-run evaluation profile. It mounts the dated evidence directory. Keep evaluator data separate from interactive sessions. The [full evaluation procedure and earlier UI behavior](https://github.com/harelgabainew/AC215_3_Continents/blob/3c8b4b5b785beb95d4091023cc6ff2d6d06317d9/apps/web/README.md) preserve reproduction details for the original cases. For a current walkthrough, see the [AI discussion example](../../docs/engineering/ai-economy-demo-2026-12-12.md).
