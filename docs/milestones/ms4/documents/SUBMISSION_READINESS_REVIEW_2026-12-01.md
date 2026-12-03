# MS4 submission readiness review

Reviewed December 1, 2026 for Harel. This is an engineering review, not a submission receipt or a reopening of his completed product audit.

**Follow-up:** Harel authorized these finishing actions. The
[submission packaging evidence](../evidence/submission-package-2026-12-01/README.md)
records the corrected full local startup, fresh-container Claim/Discussion checks,
current design document and MS3-style deck. The findings below retain the original
read-only audit state; they are not silently rewritten as a later passing audit.

**Decision: the implemented system has strong passing engineering evidence, but the submission package is not yet fully ready.** Close the reproducibility/documentation gaps below, then freeze the required branch and submit its exact hash. No new product feature is needed to close the identified packaging gaps.

Reviewed `main`: **`6313b66bca879524395afeadd2a76761b3c3e2d8`**. Local HEAD and remote main matched. This review changed no application code, deployment settings, branches or saved analysis data. It created this report and ignored local inspection receipts.

## Authority and scope

The [official MS4 brief](https://harvard-iacs.github.io/2026-AC215/milestone4/) is the submission authority. Its focus is an integrated local application, container packaging, design documentation, automated CI/tests, backend coverage of at least 50%, and reproducible test instructions. Cloud deployment is assigned to MS5; our successful cloud release is additional evidence, not a substitute for the local requirements.

The [course home page](https://harvard-iacs.github.io/2026-AC215/) adds relevant expectations: substantive modeling, staff access, and individual understanding of the complete project. AI assistance is allowed, but every member must be able to explain the implementation and design decisions. Curriculum topics are not automatically additional MS4 deliverables.

Submission requires a `milestone4` branch and the full commit hash in Canvas. The deadline is **December 1, 2026, 10:00 PM America/New_York**, equivalent to **December 2, 2026, 05:00 Asia/Jerusalem**. The evaluation includes a 15-minute team presentation and questions. These details were checked against the [live brief](https://harvard-iacs.github.io/2026-AC215/milestone4/), not inferred from an older project plan. Late-day availability was not verified.

## Requirement-by-requirement findings

| Area | Finding | Evidence and remaining work |
| --- | --- | --- |
| Component separation | Verified | React frontend in `apps/web`, API/RAG/ERE services, shared contracts, ML library and isolated experiments. Runtime image audits and code organization are covered by CI. |
| Architecture and technology explanations | Present; refresh the submission entry point | The design README contains component, technology, pattern and repository maps. Its detailed baseline is November 26. The current architecture and release record explain the newer implementation, but the reader must reconcile several documents. |
| Earlier design material and screen flow | Partially evidenced | MS2 UI captures and later live screens are committed. The design README explicitly says the submitted MS1 mockup is not established. Identify the actual earlier mockup or obtain TF acceptance of the retained MS2 screens; do not relabel real screenshots as original wireframes. |
| Data movement | Present | The design document diagrams catalog ingestion, metadata retrieval and verification. Update the diagram's current-path annotations for preparation, recovery and ERE v3. |
| Runtime interaction diagram | Present for legacy flow | The documented sequence follows `/api/v1/analyze` and ERE v1. Those interfaces remain supported. Add the enabled Claim preparation/worker/assessment path or clearly identify which current user journey the diagram represents. |
| Interface reference | Present but incomplete for new default flow | The design table omits `/preparations`, recovery/assessment actions and ERE v3. Current OpenAPI exposes the preparation and Discussion endpoints. Link/update the table using those actual contracts. |
| Connected user interface | Verified with bounded evidence | Local web/API/readiness/capability checks returned 200. Release receipts record real Claim and Discussion execution, saved result reload and hosted browser checks. Classification uncertainty remains visible. |
| Loading, empty/error states and responsiveness | Verified in automated suites | Full browser and HTTP integration jobs passed. Current flow preserves evidence/progress, optional recovery and visible partial results. Prior release mobile checks found no horizontal overflow. |
| UI/API demonstration material | Present | Versioned MS4 evidence contains live workflow images and reports, including current ERE-panel captures. The newest hosted screenshots are local only; selecting a small sanitized current demo set would make the submission easier to assess. |
| Containers | Verified for implemented components | Actual runtime images built during release; current full CI passes image builds/audits and the Nginx/API/ERE integration lane. Local web, API, RAG, Chroma, ERE and workers are running. |
| Local reproducibility | Gap in the primary documented path | The root quickstart launches the base stack, not the complete enabled release. See finding S02. An already configured laptop does not prove a fresh evaluator can reproduce it. |
| CI automation | Verified | The workflow runs full checks on every branch/tag push, including merged main, and filters PRs by changed area. Exact-main run 46714974660 completed all 19 jobs successfully. |
| Automated test layers | Verified | Unit, contract, integration, browser workflow, HTTP integration, data-integrity, infrastructure and coverage jobs passed. Real external-provider tests remain bounded/opt-in; offline CI does not claim general model correctness. |
| Backend coverage | Verified above threshold | Exact-main artifact reports 4,994 / 5,369 lines, **93.02%**. API 92.33%, RAG 96.41%, ERE 97.07%. Shared/runtime coverage is reported separately. |
| Testing instructions | Present | `tests/README.md`, `CONTRIBUTING.md`, `justfile` and the MS4 CI/testing guide describe tools, lanes and commands. The CI deck's older measurements need explicit historical labeling during presentation. |
| Staff access and substantive modeling | Supported | Private GitHub collaborators include `Jimachin` and `ac215harvard`. Harel confirmed during this review that the assigned TF has successfully signed into the hosted app. Actual own-model evidence includes the trained reranker artifact/inference and ERE fitting, beyond Jev/Vertex API calls alone. |
| Submission identity | Missing | Remote branch lookup returned `main` but no `milestone4`. No Canvas submission was inspected or performed. |
| Presentation readiness | Materials exist; rehearsal unverified | The application-design deck has 14 slides and 14 notes pages; the CI/testing deck has six slides and six notes pages. A final selection, timing rehearsal and shared code understanding have not been established by these files. |

This table maps repository findings to the [MS4 deliverables](https://harvard-iacs.github.io/2026-AC215/milestone4/); it does not replace the instructor's grading judgment.

## Specific gaps to close before freezing

### S01 — Required submission branch does not exist

Read-only `git ls-remote --heads origin main milestone4` returned only main. The current passing main SHA is a review baseline, not yet a submitted SHA. Finish any packaging corrections, create/push `milestone4` from that reviewed revision, let its full push CI finish, and use that branch's full 40-character hash in Canvas. Retain the submission receipt. No branch or Canvas action was taken in this review.

### S02 — A fresh reader will not start the same application we reviewed

This is the most important technical packaging gap:

- The root README instructs copying `.env.example` and starting plain `docker compose up --build -d --wait --wait-timeout 600`.
- With placeholder credentials used only to render configuration, that command selects `api`, `chroma`, `ingest`, `rag_api` and `web`. It does not select either worker or ERE, nor enable Discussion/preparation/assessment.
- `.env.example` explicitly sets `RERANKER_MODE=active`, overriding Compose's reviewed shadow default. The README likewise asks the reader to expect active mode. Current reviewed local and cloud runtimes use shadow mode.
- `.env.example` leaves preparation, report synthesis, Claim assessment and ERE model context disabled. The configured local runtime has them enabled through additional overrides and private local settings.
- The first-claim instructions refer to an Evidence map that was deliberately removed from the current Claim page.
- Separate runbooks explain parts of the required setup, but the root entry point does not provide a single coherent full-release launch path. The API preparation example explicitly selects `api web claim_preparation_worker`; it should not be mistaken for bringing up every Discussion component.

Correct the documented profile and non-secret defaults without turning off safeguards globally. Clearly separate one-time credentials/model restoration/ADC provisioning from routine startup. Supply one command that selects all intended services and matching worker settings. Verify it from an isolated checkout/configuration with preserved user volumes and jobs, then check both Claim and Discussion. Do not count a manually customized existing `.env` as the clean-start proof. Record the exact command and expected capabilities.

The previous release's passing container builds remain valid evidence of image construction. This gap concerns the evaluator's documented configuration and startup experience, not a claim that all container builds are broken.

### S03 — Current and historical documentation are too easy to confuse

The new release introduction is correct, but several detailed guides still describe superseded local/cloud states. The primary design README labels its November 26 content as historical, yet it remains the only consolidated seven-part design document. The new v3 slides are a release overview, not a replacement for its sequence diagram and interface table. In particular, the deck contains neither a preparation endpoint table nor a separately identified sequence diagram.

Refresh the submission-facing design guide with the current path and link its sections directly from the MS4 index. Preserve older diagrams and results as dated history. Reconcile the root usage instructions and documentation index: `docs/README.md` still presents old default-off/hosted-acceptance-open statements without the release's clear authority banner. Keep the six-slide CI deck's November figures dated or update them from the final CI artifact; do not silently present those old numbers as the new run.

The original mockup remains a provenance question. `docs/milestones/ms1/README.md` names two external proposal candidates and does not establish which was submitted. Confirm the original or identify the acceptable retained MS2 material with the TF. No missing historical artifact should be fabricated now.

### S04 — Finish the presentation and submission handoff

Select the 15-minute narrative and place detailed tests/contracts in an appendix as needed. Rehearse a true numerical check, a false claim, a partial/unresolved case, ERE limits and supporting/opposing reports. Every teammate should be able to navigate the code for these behaviors and explain why correlation/model coefficients do not establish causation. An existing deck and passing software checks do not establish that understanding.

TF website access is **user-confirmed**, not a new staff login performed by this review. GitHub access is independently confirmed through the collaborator list. The private model release exposes the ZIP and checksum assets to repository collaborators. Do not publish provider credentials to make setup easier.

## What was actually checked

- Re-read both supplied course pages and the official staff page; inspected current source/configuration, component guides, test documentation and presentation contents.
- Confirmed main's identity remotely and inspected [full main CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46714974660): 19 successful jobs, not a path-filtered documentation-only pass. Downloaded `backend-coverage-summary` and checked its embedded candidate revision.
- Inspected current Compose service states and called local web, API readiness, RAG readiness and Claim/Discussion capabilities. All five HTTP checks returned 200; RAG reported actual model availability in shadow mode. The Claim worker is running but intentionally has no Docker healthcheck, so it is not labeled healthy on that basis.
- Rendered the README's base configuration using `.env.example` with dummy keys. This was a configuration inspection, not a provider request or a stack restart. Compared its selected services/settings with the running release.
- Inspected the live local OpenAPI paths and the deployed API's Firebase/allowlist configuration. Confirmed GitHub teaching-account access and model release assets. No identities were impersonated and no new access was granted.
- Counted/read both actual PPTX packages and notes, rather than assuming their filenames establish completeness.
- Reviewed the same-day [release evidence](../evidence/release-2026-12-01/README.md). That batch completed a real Claim and Discussion, ERE calls, agent reports, browser checks and cloud log correlation. Those are explicitly reused release results, not new paid experiments during this audit. The final main follow-up changed documentation and its inventory only.

The full CI suite had already completed on this exact unchanged source. It was inspected rather than needlessly rerun. Raw current inspection receipts are local under `artifacts/ms4-submission-audit-2026-12-01/`; account-bearing configuration was not copied into this report. Earlier failed or partial release attempts remain in their original records.

## Limits to explain, rather than conceal

The live Discussion returned partial classification despite completing factual checks and all three reports. ERE supplies in-sample statistical context, not causal proof or established held-out forecast improvement. Reranking is shadow-only because the measured changes are not uniformly beneficial. The measured hosted Claim took 96.36 seconds for evidence and 25.27 seconds for assessment; the five-source Discussion took 196.63 seconds. Four internal worker 503 responses recovered, with their transient cause not established in the bounded logs.

Unfixed upstream security findings remain documented; none had an available fixed version in the reviewed deployed-image scans. The web scan passed its stricter zero-HIGH/CRITICAL gate. Independent semantic acceptance and broader model-quality evaluation remain open. Neither high coverage nor a successful cloud response establishes them.

These limits matter to the demo and technical explanation. The MS4 brief does not specify a new classification-accuracy or ERE forecast-improvement threshold, so this review does not invent one as a submission blocker. Equally, the release should not be presented as perfect fact checking or causal inference.

## Recommended finishing order

1. Fix the full-release quickstart and its shadow-mode/default-feature mismatch; verify an isolated local launch.
2. Reconcile the submission-facing design/usage guides, resolve the earlier-mockup provenance, and select a current screenshot/demo set.
3. Rehearse the chosen slides and demo with all three teammates. Present partial classifications and modeling limits honestly.
4. Freeze `milestone4` from the reviewed final revision, confirm its full CI result, then submit the exact hash on Canvas and retain the receipt.

The first two steps can be a small packaging pass. They do not justify redesigning the UI, broadening the model scope or starting another unrestricted provider batch before submission.
