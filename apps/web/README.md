# Antagonist frontend

`apps/web` is the canonical frontend used by Docker Compose and CI. It keeps the complete review workspace while using the existing Antagonist API for single claims. Claim review, evidence map, filters, editing, inclusion, original input, evidence inspection and navigation are available for live results. Discussion and screenshot analysis retain their original demo behavior. The previous frontend is recoverable from Git at `a9f62a7:apps/web-legacy`; the original external MVP is unchanged.

The integrated interface was committed before restructuring (`26120bc`), with pre-refactor desktop/mobile screenshot baselines in `03a18a7`. The approved cleanup removed 53 unused UI templates, their unused dependencies and obsolete layout CSS. Six active UI primitives and the reserved `navigation-menu.tsx` remain. See the [component decisions and CSS cleanup](../../docs/engineering/frontend-component-review.md). The pre-cleanup baseline is `e5d11b3`.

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

The approved dependency cleanup is recorded in the component review. Interface fonts are pinned locally in `public/fonts/`, with licenses and hashes, so builds and browsers do not need Google Fonts access to preserve the validated typography.

## Current integration: single claim → Claims & evidence

The default **Single claim** tab sends `{ "text": "…", "input_type": "single_claim" }` to `POST /api/v1/analyze`. It checks `GET /api/v1/ready`, supports 1–8,000 characters, loading, cancellation and request errors, validates the schema `0.5.0` result and keeps the full response in memory. There is no fixture fallback.

A successful request opens the original **Claims & evidence** layout: question subtitle, Claim review/Evidence map tabs, All/With evidence/Unresolved filters, Edit and Include controls, verdict/explanation, compact evidence row and Original comment disclosure. Clicking the evidence row or map node opens the evidence drawer. Calculation, interpretation, per-observation provenance, processing versions and limitations are expandable. Decimal strings and missing values are preserved; calculations are displayed as supplied by the backend, never recomputed. Two observations use the paired layout; longer sets show every observation in a table.

Supported, Refuted and Insufficient evidence come from the verifier. Ambiguous interpretation shows **Needs clarification**. Explicit out-of-scope or not-verifiable eligibility is displayed if the API supplies it, but is never inferred from the shadow model. Opinion and Context-dependent remain demo-only labels. Experimental model predictions appear only in provenance, labeled evaluation-only, and never replace the verifier result.

**Edit** opens an inline editor. **Save claim** re-runs the existing API and replaces the claim/evidence together only when successful. Pending or failed drafts do not inherit the old verdict. Cancelling preserves the previous verified wording. The original input is retained separately for traceability. **Edit input** returns to the input screen with optional central question and source URL; these are local review context, not additional verification inputs. Source URLs are references and are not fetched. Changing input modes or reloading discards the live result; cancelling stops the browser from waiting but does not guarantee that the backend stops its work.

**Include** controls the shared evidence selection without changing the verdict. Evidence-map nodes trace the single submitted claim and actual observations; they do not imply that discussion extraction occurred.

**Compare the cases** and **Perspectives** remain accessible for live results. The original two-column case layout, shared-source inspector, Swap sides, limitations, Arbiter synthesis section, claim breakdown and navigation remain present. Each missing generator is identified in place. Included observations are available equally to both sides, but no supporting/opposing arguments or synthesis are fabricated. Original scripted Perspectives remain available in demo mode. WebMCP tools still operate on the demo only.

## Feature support and remaining backend gaps

| Feature                                      | Current behavior                                                                | Backend gap                                                                                    |
| -------------------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| Review, filters, evidence drawer             | Live verdict/explanation/observations, full provenance and calculations         | No new endpoint needed                                                                         |
| Evidence map                                 | Built in the browser from the real response and user context                    | No new endpoint needed                                                                         |
| Edit and recheck                             | Save calls the existing single-claim endpoint                                   | No separate edit endpoint needed                                                               |
| Include, shared-source selection, Swap sides | Local workspace controls; preserve the authoritative verdict                    | Agents still need to consume this selection                                                    |
| Original comment, question and source URL    | Preserved locally; original text survives inline edits                          | URL fetching and source-content verification are absent                                        |
| Supporting/opposing cases                    | Full UI retained with actual shared evidence and explicit unavailable state     | Support and Refute agents are TODOs in `services/agents/`                                      |
| Arbiter synthesis                            | Section and claim breakdown retained; generated synthesis unavailable           | Arbiter is a TODO in `services/agents/arbiter.py`                                              |
| Opinion                                      | Existing demo behavior retained                                                 | No live opinion classifier                                                                     |
| Context-dependent                            | Existing demo behavior retained; ambiguous live input shows Needs clarification | No comparison of competing interpretations/definitions                                         |
| Discussion extraction/grouping               | Existing discussion demo retained                                               | API accepts only a single claim; extraction and source-span/dedup handling are not implemented |
| Screenshots                                  | Image preview and manual transcription demo retained                            | OCR/image analysis and live discussion processing are not implemented                          |

Try: **The U.S. unemployment rate increased from May 2024 to June 2024.** A valid analysis can also report ambiguity or insufficient evidence; receiving an analysis does not mean that the claim was supported.

## Run locally

Use Node.js 22 and npm, from `apps/web`. The container pins Node 22.23.3. The existing backend must be running at `http://127.0.0.1:8002`.

```sh
npm ci
npm run dev
```

Open http://127.0.0.1:5176. To check a built version, run `npm run build` then `npm start`. Both local servers forward `/api` to the backend. Set the server-side `API_PROXY_TARGET` environment variable before starting if the API uses another address. No FRED credentials belong in this frontend.

`npm start` uses Vite's local preview server. Production uses the exported `dist/client` files served by unprivileged Nginx on port 8080, with same-origin `/api` forwarding to `api:8000`. Docker Compose exposes it at http://127.0.0.1:5175. Browser assets contain no API credentials.

From the repository root, with the existing API stack running:

```sh
docker compose build web
docker compose up -d --no-deps web
```

The frontend build checks contract drift, formatting, lint, TypeScript, unit/render tests and the production export. The runtime image contains only Nginx and static files, with a `/healthz` health check. The unused legacy frontend was removed after reference and baseline checks; Git commit `a9f62a7` preserves it.

## Demo walkthrough

1. Select **Discussion · Demo**, keep the preloaded discussion and click **Analyze discussion**.
2. In **Claims & evidence**, read each claim's verdict, explanation and evidence values together. Open an evidence row for calculations and provenance, or expand the original comments. Edit wording or exclude a claim from perspectives here. Filters and the **Evidence map** offer alternate ways to inspect the same analysis.
3. Open **Compare the cases**. Both scripted cases receive the same included evidence IDs. Click a citation to inspect the corresponding evidence, or a claim in the synthesis to return directly to its explanation. Swap positions to demonstrate that display order does not change synthesis.
4. Start a new discussion.

**Screenshot · Demo** supports a local image preview and manual transcription (PNG/JPEG/WebP, 5 MB maximum); automated OCR is not connected.

## Demo capabilities and limitations

- Real: editable inputs, sentence/clause heuristics, exact normalized deduplication, original-text tracing, claim inclusion controls, deterministic arithmetic, graph construction, all four factual verdict states plus opinion, dynamic shared evidence pool, inspection/navigation, responsive UI.
- Simulated: three bundled evidence fixtures, five staged progress messages, example-question support/refute arguments and synthesis. FRED-style unemployment numbers mirror the worked training example; Census-style income numbers are invented for demonstrating nominal/real differences. No claim is represented as verified public data.
- Unknown claims abstain. Changing a recognized claim invalidates its previous evidence unless the edited wording matches another fixture. No percentage is presented as calibrated confidence.
- Custom central questions intentionally receive no fabricated opposing cases or generated synthesis.
- Discussion and screenshot demos do not call live data connectors, trained models, LLM agents or automated OCR. Their calculations and cases still use the bundled fixtures.
- Demo text and images stay in the browser and are not retained across reloads. Only the **Single claim** tab sends text to the backend.

## Validation

```sh
npm run check
npx playwright install chromium
npm run test:browser
```

`npm run check` verifies generated contracts and formatting, then runs full-frontend lint (warnings fail), TypeScript across the whole app, 63 unit/render tests, and the production build. The tests cover request validation, response preservation, verdict mapping, evidence/provenance, review controls, graph references, filtering, shared-pool symmetry, unresolved claims, precision, annual observations, model separation, HTTP failures, cancellation, readiness and the original demo logic.

The lint gate covers every remaining source, test and configuration file, including the reserved navigation menu. The unused-template exceptions and import-traversal lint script were removed after the approved cleanup. The redundant `lint:all` alias was removed; use `npm run lint`.

Playwright runs seven workflows on desktop and mobile Chromium: the live review/map/drawer/Perspectives journey, edit/recheck and inclusion, failure/cancellation recovery, discussion demo, screenshot/manual transcription demo, reset behavior, and unresolved filters. Twelve screenshots per operating system protect the input, claim review, map, drawer, Perspectives and demo review. API interception supplies explicit test responses; these tests do not prove live FRED availability and do not provide any application fallback.

CI compares Linux screenshots in the pinned Playwright 1.64.1 Noble image, matching the package version. Windows references preserve the original pre-refactor appearance. Run the same container checks locally from the repository root:

```sh
docker build --target browser-tests -f apps/web/Dockerfile -t antagonist-browser-tests .
docker run --rm --init --ipc=host antagonist-browser-tests
```

`make test-web-browser` runs those two commands. CI uploads the HTML report and failure traces. Screenshot updates are an explicit review step (`npm run test:visual:update`), never part of CI; update Linux references inside the same pinned image and inspect the resulting changes before committing. `PLAYWRIGHT_BASE_URL` can point the suite at an already-running frontend instead of its temporary preview server.

The optional WebMCP tools (`analyze_demo_discussion`, `read_demo_analysis`) use the same React state and validate their inputs. They feature-detect browser support. The browser workflow is tested; the experimental WebMCP interface itself has not been exercised in a browser exposing that API.

Node 24.3.0 on this Windows host reported a native libuv shutdown assertion after Vinext finished exporting. Build with Node 22 LTS when using this environment.

## Reliability and maintenance

- `api/generated/` comes from the backend JSON schemas in `packages/contracts/schemas/`. Run `npm run contracts:generate` after updating the backend schema exports. `npm run contracts:check` fails on drift, including schema constraints that TypeScript cannot express. Backend contract tests separately check the schemas against Pydantic. The existing runtime field and evidence-reference guards remain in `api/contracts.ts`; generated types alone do not validate network responses.
- Requests have deadlines covering both headers and response bodies: 30 seconds for readiness, 90 seconds for analysis. Timeouts ask the user to retry; explicit cancellation remains distinct. No automatic POST retry or fixture fallback is added. Cancellation does not guarantee that server work stops.
- `state/workflow.ts` owns typed input modes, stages and coupled result/reset transitions. Presentation toggles remain local. Inline rechecking preserves original text and inclusion while replacing the complete verified receipt.
- `WorkspaceBoundary.tsx` catches client render failures and offers a reload. Reloading clears the in-memory workspace. Request errors remain in the input/editor. No telemetry service is introduced.
- `npm run format:check` enforces the existing formatter. Generated types have their own exact generation check and are excluded from formatting. `npm run format` applies formatting.

### Production-path smoke test

The existing desktop/mobile Chromium workflows and screenshot references are unchanged. One isolated smoke test additionally exercises the built Nginx frontend, its same-origin proxy, real FastAPI request/response validation, parser and verifier. Only retrieval and observation dependencies are substituted with explicitly synthetic test sources. This does not prove live RAG/FRED availability.

From the repository root:

```sh
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml up --build --abort-on-container-exit --exit-code-from browser
docker compose -p antagonist-frontend-check -f tests/frontend_integration/compose.yaml down --volumes
```

The isolated stack exposes no host ports, mounts no live data and needs no credentials. Its API entry point lives under `tests/frontend_integration/` and is absent from the production API image. CI retains its reports/logs. No additional browser engines or accessibility test framework were added.

### Dependency and image maintenance

`npm run audit:check` checks the complete npm dependency tree and rejects unexcepted high/critical advisories. React/RSC and Vite received patch updates; targeted overrides update `image-size`, `tinypool` and `esbuild` without replacing Vinext. Review/remove overrides when their parent dependencies incorporate the fixes. The schema generator is a development-only dependency.

There is one explicit, temporary exception in `scripts/audit.mjs`: [GHSA-vfj7-8cjw-p6xm](https://github.com/advisories/GHSA-vfj7-8cjw-p6xm) in `braces`, for which no patched version was available on 2026-10-17. It processes repository globs during builds and is absent from the shipped static/Nginx image. The exception expires on **2026-11-16**; it does not suppress other advisories. Do not expose development servers publicly or add untrusted glob inputs. This is a documented remaining dependency issue, not a zero-vulnerability claim.

CI also scans the shipped Nginx image with digest-pinned Trivy and fails on high/critical findings, including those without fixes. Node, Playwright and Nginx base images are pinned by digest. Review updates monthly and when advisories appear: resolve the desired tag with `docker buildx imagetools inspect`, update its digest, rebuild, run both browser suites, and rerun the container scan before committing. Keep the Playwright image version aligned with its npm package; review screenshot changes explicitly.

The checks are named `offline`, `frontend-browser`, `frontend-integration` and `frontend-security`. On 2026-10-17, GitHub returned HTTP 403 for branch protection because the private repository's current plan does not support it. Workflows run on push/PR, but required-check merge enforcement cannot be claimed until repository settings support and enable those checks. The work was developed on `refactor/canonical-frontend`; the [October 17 release record](../../docs/milestones/ms2/frontend-integration-2026-10-17.md) describes the publication scope and validation.

## Next integration boundary

Discussion extraction, opinion classification, competing interpretations, OCR, source fetching and generated perspectives/synthesis need backend development. The frontend controls are retained with their current capability boundaries. `demo/analysis.ts` owns the demo fixtures. The backend's searchable examples catalog is not yet connected to this interface; the original picker can be recovered from `a9f62a7:apps/web-legacy/src/components/ExamplePicker.tsx`.

## Counterpoint design

Antagonist uses a neutral, typography-led interface. The Perspectives screen centers the question above two equal argument columns, with an inline synthesis below. Citations and the shared-source control open an accessible evidence sheet without leaving the comparison. Limitations and the claim breakdown are available on demand. The three-step workflow is Discussion → Claims & evidence → Perspectives. Each claim shows its verdict, explanation and evidence together; original comments and detailed provenance stay available on demand. The evidence map remains available. Stage transitions, the evidence sheet, claim disclosure and swapping argument positions use restrained motion; reduced-motion preferences disable movement. The name in the app and page metadata is Antagonist.
