# Antagonist — interactive MVP

The copied MVP keeps its complete review workspace while using the existing Antagonist API for single claims. Claim review, evidence map, filters, editing, inclusion, original input, evidence inspection and navigation are available for live results. Discussion and screenshot analysis retain their original demo behavior. The original MVP and the existing `apps/web` frontend are separate and unchanged.

## Current integration: single claim → Claims & evidence

The default **Single claim** tab sends `{ "text": "…", "input_type": "single_claim" }` to `POST /api/v1/analyze`. It checks `GET /api/v1/ready`, supports 1–8,000 characters, loading, cancellation and request errors, validates the schema `0.5.0` result and keeps the full response in memory. There is no fixture fallback.

A successful request opens the original **Claims & evidence** layout: question subtitle, Claim review/Evidence map tabs, All/With evidence/Unresolved filters, Edit and Include controls, verdict/explanation, compact evidence row and Original comment disclosure. Clicking the evidence row or map node opens the evidence drawer. Calculation, interpretation, per-observation provenance, processing versions and limitations are expandable. Decimal strings and missing values are preserved; calculations are displayed as supplied by the backend, never recomputed. Two observations use the paired layout; longer sets show every observation in a table.

Supported, Refuted and Insufficient evidence come from the verifier. Ambiguous interpretation shows **Needs clarification**. Explicit out-of-scope or not-verifiable eligibility is displayed if the API supplies it, but is never inferred from the shadow model. Opinion and Context-dependent remain demo-only labels. Experimental model predictions appear only in provenance, labeled evaluation-only, and never replace the verifier result.

**Edit** opens an inline editor. **Save claim** re-runs the existing API and replaces the claim/evidence together only when successful. Pending or failed drafts do not inherit the old verdict. Cancelling preserves the previous verified wording. The original input is retained separately for traceability. **Edit input** returns to the input screen with optional central question and source URL; these are local review context, not additional verification inputs. Source URLs are references and are not fetched. Changing input modes or reloading discards the live result; cancelling stops the browser from waiting but does not guarantee that the backend stops its work.

**Include** controls the shared evidence selection without changing the verdict. Evidence-map nodes trace the single submitted claim and actual observations; they do not imply that discussion extraction occurred.

**Compare the cases** and **Perspectives** remain accessible for live results. The original two-column case layout, shared-source inspector, Swap sides, limitations, Arbiter synthesis section, claim breakdown and navigation remain present. Each missing generator is identified in place. Included observations are available equally to both sides, but no supporting/opposing arguments or synthesis are fabricated. Original scripted Perspectives remain available in demo mode. WebMCP tools still operate on the demo only.

## Feature support and remaining backend gaps

| Feature | Current behavior | Backend gap |
| --- | --- | --- |
| Review, filters, evidence drawer | Live verdict/explanation/observations, full provenance and calculations | No new endpoint needed |
| Evidence map | Built in the browser from the real response and user context | No new endpoint needed |
| Edit and recheck | Save calls the existing single-claim endpoint | No separate edit endpoint needed |
| Include, shared-source selection, Swap sides | Local workspace controls; preserve the authoritative verdict | Agents still need to consume this selection |
| Original comment, question and source URL | Preserved locally; original text survives inline edits | URL fetching and source-content verification are absent |
| Supporting/opposing cases | Full UI retained with actual shared evidence and explicit unavailable state | Support and Refute agents are TODOs in `services/agents/` |
| Arbiter synthesis | Section and claim breakdown retained; generated synthesis unavailable | Arbiter is a TODO in `services/agents/arbiter.py` |
| Opinion | Existing demo behavior retained | No live opinion classifier |
| Context-dependent | Existing demo behavior retained; ambiguous live input shows Needs clarification | No comparison of competing interpretations/definitions |
| Discussion extraction/grouping | Existing discussion demo retained | API accepts only a single claim; extraction and source-span/dedup handling are not implemented |
| Screenshots | Image preview and manual transcription demo retained | OCR/image analysis and live discussion processing are not implemented |

Try: **The U.S. unemployment rate increased from May 2024 to June 2024.** A valid analysis can also report ambiguity or insufficient evidence; receiving an analysis does not mean that the claim was supported.

## Run locally

Use Node.js 22 LTS and npm, from `apps/antagonist-mvp`. The existing backend must be running at `http://127.0.0.1:8002`.

```sh
npm ci
npm run dev
```

Open http://127.0.0.1:5176. To check a built version, run `npm run build` then `npm start`. Both local servers forward `/api` to the backend. Set the server-side `API_PROXY_TARGET` environment variable before starting if the API uses another address. No FRED credentials belong in this frontend.

`npm start` uses Vite's local preview server and is not a production deployment. The static output is `dist/client`; a deployed host will need its own `/api` forwarding. Deployment and Docker routing have not been changed in this integration step.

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

`npm test` checks the live request contract, response preservation, verdict mapping, rendered evidence/provenance, restored review controls, graph layout and references, filters, inclusion/shared-pool symmetry and explicit Perspectives gaps. It also covers unresolved claims, missing and precise values, annual observations, shadow-model separation, validation, HTTP/network failures, incompatible responses, cancellation and readiness, and retains the original demo checks. `npm run typecheck` checks TypeScript. React server-rendering checks do not replace browser interaction or visual testing.

The optional WebMCP tools (`analyze_demo_discussion`, `read_demo_analysis`) use the same React state and validate their inputs. They feature-detect browser support. This environment had no supported browser/WebMCP context, so browser UI and WebMCP runtime checks were not performed.

Node 24.3.0 on this Windows host reported a native libuv shutdown assertion after Vinext finished exporting. Build with Node 22 LTS when using this environment.

## Next integration boundary

Discussion extraction, opinion classification, competing interpretations, OCR, source fetching and generated perspectives/synthesis need backend development. The restored frontend controls are not blocked by those missing capabilities. `lib/analysis.ts` still owns the demo fixtures; live results never pass through its calculations, scripted cases or synthesis. No backend, deployment or Docker routing changes are part of this integration.

## Counterpoint design

Antagonist uses a neutral, typography-led interface. The Perspectives screen centers the question above two equal argument columns, with an inline synthesis below. Citations and the shared-source control open an accessible evidence sheet without leaving the comparison. Limitations and the claim breakdown are available on demand. The three-step workflow is Discussion → Claims & evidence → Perspectives. Each claim shows its verdict, explanation and evidence together; original comments and detailed provenance stay available on demand. The evidence map remains available. Stage transitions, the evidence sheet, claim disclosure and swapping argument positions use restrained motion; reduced-motion preferences disable movement. The name in the app and page metadata is Antagonist.
