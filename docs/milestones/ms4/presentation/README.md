# MS4 presentation and rehearsal guide

**December 3 review:** Harel asked to include his locally edited deck. Its 16
slides were rendered and visually checked, and the approved file is preserved
byte for byte (SHA-256 `51b2b9862eee2e09c1b744852ed6b2a3b5d388f305f62ea0aaa3472577b402cf`).
It remains the **December 1 release snapshot**, not an updated depiction of the
December 2 UI: slides 3–5 show the earlier layout; slides 9 and 13 describe the
then-shadow reranker, while cloud configuration now says active; slide 11 cites
the older measured CI/coverage. Do not present those as December 3 measurements.
See [current changes and validation](../documents/MAIN_SYNC_REVIEW_2026-12-03.md).
The original deck and historical speaker notes below retain their provenance.

Prepared December 1, 2026. The deck follows Harel’s supplied `ms3_v3.pptx` design: the original slide size, Arial typography, white background, navy headings, colored technical diagrams, course badge and footer. The original MS3 file is preserved.

**Deck:** [MS4 submission presentation](ms4-submission-v1.pptx). Fourteen core slides take 14 minutes 15 seconds, leaving 45 seconds of a 15-minute slot. Two appendices are for questions. Times are targets, not a completed team rehearsal.

The measured release baseline is main `6313b66bca879524395afeadd2a76761b3c3e2d8`, with runtime activation `5e96dad2aff81a74db856d7caa2c0bf6ed8b8413`. Final submission packaging and its exact branch/CI identity are recorded separately; earlier test results are not relabeled as new measurements.

Screenshots replay the saved December 1 real hosted receipts in the current local frontend. They contain the actual response content, with no new provider calls and no account header. This is presentation rendering, not a second live cloud test.

## Suggested team rehearsal

Assign speakers explicitly; no assignment or team approval is inferred here. A natural handoff is slides 1–5 (product and numerical example), 6–10 (architecture and models), and 11–14 (verification, operations and limits). Everyone should be able to explain the entire flow.

1. Run the full startup command in the root README after the one-time prerequisites.
2. Show the PCE/INDPRO numerical receipts, then explain why the factual gate does not prove “therefore.”
3. Show the false spending-increase comment, an unresolved interpretation, and preserved completed evidence.
4. Show the arbiter, both cases and the original-source evidence. Distinguish tone, stance and numerical truth.
5. Open the ERE equation and explain transforms, lags and the in-sample limit; explain why reranking stays shadow.
6. Practice without a fresh provider response using the retained receipts; label the replay honestly. Keep live latency outside the timed narration.
7. Time the complete talk and leave space for the instructor’s questions. A written script does not establish rehearsal.

## Slide notes and evidence

### 1. Milestone 4: The Antagonist

Target: 30 seconds.

We are building a way to understand economic arguments without the noise of a comment section. We check the numerical claims, preserve disagreement and uncertainty, and let the reader inspect the evidence behind a concise assessment. Today we will follow one example through the application, then explain the models and the engineering that make it run.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`

### 2. What changed since Milestone 3?

Target: 60 seconds.

Milestone 3 established extraction, verification, cloud services and a narrow statistical profile. Milestone 4 connects those pieces into a complete user workflow. A person can paste a claim or a discussion, see progress and facts, clarify a failed interpretation once, and read an assessment. The backend now preserves completed evidence through partial failures. ERE can fit eligible source-grounded relationships, and the reranker runs under observation. These are implementation advances; they do not establish independent model accuracy.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/documents/CHANGE_SUMMARY.md`

### 3. The user workflow

Target: 60 seconds.

The core navigation has three steps: input, claims and evidence, then assessment or perspectives. Discussion accepts a pasted thread rather than requiring a separate form for every comment. A suggested topic is derived when the original post is missing, but it is not attributed to a participant or used to fill in missing factual context. Evidence appears before any optional recovery. The screenshot shows the actual December 1 hosted Claim receipt, rendered locally for presentation without account details. Earlier MS2 implementation screenshots remain in the design record; their provenance must not be confused with the original MS1 mockups.

Evidence:
- `apps/web/features/input/ClaimRecoveryWorkspace.tsx`
- `docs/architecture/discussion-preparation-flow.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`

### 4. Claim: two facts and one asserted link

Target: 75 seconds.

The source sentence contains two factual statements and a therefore link. FRED observations show PCE falling from 13,812.8 to 12,249.2 billion dollars: a change of minus 11.32 percent. Industrial production falls from 96.392 to 83.6378, measured as an index. Both facts pass independently. Their conjunction does not prove the therefore inference. The factual gate allows eligible statistical context to run, and the Claim assessment explains both the verified facts and the remaining limitation. These observations are from the December 1 data vintage.

Evidence:
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `artifacts/release-2026-12-01/cloud-claim-with-assessment.json`
- `services/api/src/antagonist_api/verification/quantitative_verifier.py`

### 5. Discussion: facts before competing cases

Target: 90 seconds.

The hosted discussion contains a main post and four comments. Five numerical checks yield four supported and one refuted result; one extracted statement is outside numerical verification. Tone and stance are separate dimensions: an inflammatory comment is not automatically excluded from a case, and uncertainty about which side it belongs to is retained. The case agents receive source statements, completed checks, factual gates and ERE context. Computed coverage supplies the counts. The arbiter receives both accepted cases and the evidence. All three reports completed in this example, while the overall job remained partial because some stance and span classifications were uncertain.

Evidence:
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md`
- `docs/architecture/discussion-verification-flow.md`

### 6. A request through the deployed system

Target: 75 seconds.

The browser signs in through Firebase. The API validates identity and stores durable work. Workers interpret and ground each eligible contribution: Jev handles extraction, while RAG retrieves metadata candidates. Typed specifications control the observation requests and deterministic calculations. The factual gate runs before optional ERE context. Claim gets a short assessment; Discussion gets two cases and an arbiter. Results and progress return through polling and can be reloaded. Chroma supports metadata retrieval; FRED supplies observations. Vertex generates reports and supported recovery proposals. RAG and ERE are private services; the website and API are the user-facing boundary.

Evidence:
- `docs/architecture/current-technical-architecture.md`
- `docs/architecture/claim-verification-flow.md`
- `docs/architecture/discussion-verification-flow.md`

### 7. Grounding and bounded recovery

Target: 75 seconds.

A fluent extraction alone is not enough to request the right observations. The interpretation must compile into a supported operation with a series, measure, dates and comparison. For the inflation headline, annual inflation and highest since May are separate checks. The range claim needs the whole relevant interval; we added a real range operation. A missing date can be clarified. An unsupported calculation remains unsupported, and a provider failure is not described as missing user context. Users first see available evidence. One explicit recovery attempt revisits unresolved parts, while evidence fingerprints retain genuinely unchanged checks and invalidate their dependencies when an interpretation changes. Users can continue with unresolved items clearly marked.

Evidence:
- `docs/architecture/claim-preparation-flow.md`
- `docs/architecture/discussion-preparation-flow.md`
- `packages/contracts/src/antagonist_contracts/models.py`

### 8. ERE: fitted context after the factual gate

Target: 75 seconds.

We integrated the teammate’s dynamic modeling work into a bounded service contract. A passed factual gate and eligible source-derived series are required. The model can use a target and up to three source-derived predictors, with configured economic controls. It aligns history, selects transformations, and uses BIC to select the lagged model. In the hosted PCE to industrial-production example, the fit used 315 monthly observations and two lags. PCE was retained with a negative long-run estimate, despite a positive first-lag term. That is a conditional in-sample model quantity, not a Pearson correlation or a causal conclusion. Forecast improvement and parameter uncertainty have not been evaluated by this run.

Evidence:
- `docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md`
- `ml/src/antagonist_ml/ere/multivariate.py`
- `services/ere/README.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`

### 9. Reranker: measured, but still in shadow

Target: 45 seconds.

The reranker scores the match between a claim and series metadata. It cannot decide factual truth. We fixed compatibility between the original model’s document format and the newer catalog. In a purpose-written diagnostic of 24 cases, 22 had a labeled acceptable series. Baseline top-one accuracy was 9 of 22; active reranking reached 12 of 22. Five cases improved and two regressed, with four missing-candidate cases. These are development diagnostics, not independent acceptance. The deployment therefore runs shadow mode: actual weights produce a proposed order and logs record differences, while the existing order remains applied.

Evidence:
- `docs/milestones/ms4/evidence/phase6-2026-12-01/reranker-measurements.json`
- `docs/milestones/ms4/documents/PHASE6_IMPLEMENTATION_REPORT.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`

### 10. Progress and results survive partial failure

Target: 60 seconds.

The browser submits work and polls its status instead of holding one long request open. The store tracks revisions, leases, cancellation and per-stage output. Workers process durable stages, and the frontend can reload the same result. A later provider error preserves a completed numerical check. A recovery answer invalidates changed dependencies rather than deleting all evidence. Both case writers consume evidence and computed coverage; the arbiter receives their accepted reports plus the same evidence. This keeps model-generated prose separate from the authoritative counts and calculations. Offline regression tests cover cancellation, lease conflicts, partial work, restoration and evidence retention.

Evidence:
- `docs/architecture/current-technical-architecture.md`
- `docs/milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md`
- `services/api/README.md`
- `tests/README.md`

### 11. Testing the integrated release

Target: 75 seconds.

We use several layers of evidence. Unit and contract tests cover deterministic logic. Browser tests check navigation, restoration, recovery, and responsive layouts with controlled fixtures. Container integration checks the real Nginx, API and ERE boundary. Pulumi tests check infrastructure configuration. Full CI runs all areas on branch pushes, and release workflows require successful Tests on their exact current main revision. The reviewed main passed all 19 jobs. Backend line coverage was 4,994 of 5,369 lines, 93.02 percent, above the course’s 50 percent requirement. Real-provider and hosted checks are separate bounded runs. These counts and coverage are engineering evidence, not model accuracy.

Evidence:
- `https://harvard-iacs.github.io/2026-AC215/milestone4/`
- `https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46714974660`
- `docs/milestones/ms4/evidence/release-2026-12-01/local-validation.json`
- `tests/README.md`

### 12. Local containers and the hosted release

Target: 45 seconds.

The full local profile includes web, API, RAG, Chroma, ingestion, ERE, a Discussion worker and a Claim preparation worker. Credentials and released model weights are one-time prerequisites; routine startup is one command. The submission packaging pass reconciles that full profile with the root instructions. In the deployed application, Firebase hosts the frontend, Cloud Run serves the application services, and Pulumi manages the infrastructure. API and worker use the same immutable image and compatible feature settings. RAG and ERE reject unauthenticated direct requests. Cloud logs confirm actual ERE execution and shadow reranking. Deployment is additional evidence; the MS4 rubric primarily requires the integrated local/container application.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `infra/runbooks/startup.md`
- `apps/pulumi/README.md`
- `services/api/pulumi/README.md`

### 13. What the release does not prove

Target: 60 seconds.

The same real cloud test exposes the remaining limitations. Claim evidence took 96.36 seconds, with substantial queueing, followed by 25.27 seconds for assessment. The five-source Discussion took 196.63 seconds. All numerical checks and reports completed, yet classification remained partial. Earlier latency work removed unnecessary stage waits, but did not establish a general end-to-end speedup. ERE is in-sample, and the reranker has regressions. Security scans retain upstream findings for which no fixed version was available in the reviewed scan; available fixes are gated. We keep those findings visible. The next acceptance work should use independent cases and measure both quality and latency.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `docs/milestones/ms4/documents/PHASE7_LATENCY_REPORT.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/security-summary.json`

### 14. Milestone 4: evidence and next priorities

Target: 30 seconds.

The milestone delivers connected user flows, numerical evidence, bounded recovery, model context, agent reports and a tested deployment path. Our next priorities are independent semantic evaluation, better retrieval and clarification, and latency under realistic usage. The reader should always be able to distinguish what the data support, what a fitted model says, and what remains uncertain. We can now walk through the code or demonstrate the saved examples.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/documents/SUBMISSION_READINESS_REVIEW_2026-12-01.md`

### 15. Appendix · API contracts

Appendix; outside the timed talk.

These paths are read from the current API OpenAPI schema and executable routers. Claim preparations and Discussions are separate resources with separate IDs. Both consume shared contract models. Use expected revisions for continuation, preserve source ownership and distinguish lifecycle state from factual verdict. See the API component README for request details and the contract guide for schema export and generated frontend types.

Evidence:
- `artifacts/ms4-submission-audit-2026-12-01/current-api-paths.json`
- `services/api/README.md`
- `packages/contracts/README.md`

### 16. Appendix · Code and demonstration guide

Appendix; outside the timed talk.

Use this map for questions. The frontend lives in apps/web; the API and workers in services/api; contracts in packages/contracts; metadata retrieval and reranking in services/rag_api; ERE serving in services/ere, with model code under ml/src/antagonist_ml/ere. Infrastructure is defined in the component Pulumi projects. Run the documented test lanes and inspect their scope before claiming live coverage. Suggested demonstration: a supported PCE/INDPRO argument, the false spending-increase comment, an unresolved interpretation, then the arbiter and source evidence. All teammates should rehearse this navigation. This document does not attest that a team rehearsal has happened.

Evidence:
- `tests/README.md`
- `CONTRIBUTING.md`
- `docs/architecture/current-technical-architecture.md`
