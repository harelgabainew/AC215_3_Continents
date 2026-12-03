# MS4 presentation and rehearsal guide

**Refreshed December 3, 2026**, at Harel's request. The 16-slide deck preserves
the supplied MS3 template and slide order. Slides 3–5 now show the current
frontend; slides 9 and 11 report the current reranker status and tested code
baseline. The dated example results remain dated evidence.

All 16 slides were rendered and visually reviewed after editing. Package and
layout checks passed; native shape counts, slide count and speaker notes were
preserved. No application code was changed for this refresh.

**Deck:** [MS4 submission presentation](ms4-submission-v1.pptx). Fourteen core
slides target 14 minutes 15 seconds, leaving 45 seconds of a 15-minute slot.
Two appendices are for questions. This is a timing plan, not a completed rehearsal.

The implemented code baseline is `6da5ba22f7ca415bf9e219e99bf1c6da07b3f69a`.
[Full Tests on milestone4](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/47135642153)
passed on that exact revision. Backend coverage was **93.24% (5,243 / 5,623
lines)**. The slide-refresh commit changes presentation files only; its final
submission hash and CI are reported after publication, not guessed here.

Screenshots replay the unmodified December 1 hosted receipts in the December 3
frontend. Only recorded GET responses were served; no new analyses or provider
calls were made. These are current UI renders of dated real results, not fresh
cloud acceptance tests. The source captures are in [screens](screens/).

A separate authenticated, read-only cloud check on December 3 confirmed
`antagonist-rag-00014-fx7` ready with an available **active** reranker,
`cross-encoder-c870529a20a52977`. The graph on slide 9 is explicitly the
**December 1 diagnostic of the previous checkpoint**; it does not measure the
new release. The full local MS4 profile still intentionally uses shadow mode.

The original MS3 file and Harel's pre-refresh deck are preserved. The previously
reviewed MS4 deck had SHA-256
`51b2b9862eee2e09c1b744852ed6b2a3b5d388f305f62ea0aaa3472577b402cf`
and remains available in the parent commit. Its unchanged-review record in
[the synchronization review](../documents/MAIN_SYNC_REVIEW_2026-12-03.md) describes
the state before this authorized refresh.

## Suggested team rehearsal

Assign speakers explicitly; no assignment or team approval is inferred here. A natural handoff is slides 1–5 (product and numerical example), 6–10 (architecture and models), and 11–14 (verification, operations and limits). Everyone should be able to explain the entire flow.

1. Run the full startup command in the root README after the one-time prerequisites.
2. Show the PCE/INDPRO numerical receipts, then explain why the factual gate does not prove “therefore.”
3. Show the false spending-increase comment, an unresolved interpretation, and preserved completed evidence.
4. Show the arbiter, both cases and the original-source evidence. Distinguish tone, stance and numerical truth.
5. Open the ERE equation and explain transforms, lags and the in-sample limit; distinguish active cloud reranking from the local shadow profile.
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

Milestone 3 established extraction, verification, cloud services and a narrow statistical profile. Milestone 4 connects those pieces into a complete user workflow. A person can paste a claim or a discussion, see progress and facts, clarify a failed interpretation once, and read an assessment. The backend now preserves completed evidence through partial failures. ERE can fit eligible source-grounded relationships, and the cloud reranker now applies a trained ordering while preserving protected identifiers. These are implementation advances; they do not establish independent model accuracy.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/documents/CHANGE_SUMMARY.md`

### 3. The user workflow

Target: 60 seconds.

The core navigation has three steps: input, claims and evidence, then assessment or perspectives. Discussion accepts a pasted thread rather than requiring a separate form for every comment. A suggested topic is derived when the original post is missing, but it is not attributed to a participant or used to fill in missing factual context. Evidence appears before any optional recovery. The screenshot shows the actual December 1 hosted Claim receipt, rendered in the December 3 frontend without account details. Earlier MS2 implementation screenshots remain in the design record; their provenance must not be confused with the original MS1 mockups.

Evidence:
- `apps/web/features/input/ClaimRecoveryWorkspace.tsx`
- `docs/architecture/discussion-preparation-flow.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`

### 4. Claim: two facts and one asserted link

Target: 75 seconds.

The source sentence contains two factual statements and a therefore link. FRED observations show PCE falling from 13,812.8 to 12,249.2 billion dollars: a change of minus 11.32 percent. Industrial production falls from 96.392 to 83.6378, measured as an index. Both facts pass independently. Their conjunction does not prove the therefore inference. The factual gate allows eligible statistical context to run, and the Claim assessment explains both the verified facts and the remaining limitation. These observations are from the December 1 data vintage, displayed in the December 3 interface.

Evidence:
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `artifacts/release-2026-12-01/cloud-claim-with-assessment.json`
- `services/api/src/antagonist_api/verification/quantitative_verifier.py`

### 5. Discussion: facts before competing cases

Target: 90 seconds.

The hosted discussion contains a main post and four comments. Five numerical checks yield four supported and one refuted result; one extracted statement is outside numerical verification. Tone and stance are separate dimensions: an inflammatory comment is not automatically excluded from a case, and uncertainty about which side it belongs to is retained. The case agents receive source statements, completed checks, factual gates and ERE context. Computed coverage supplies the counts. The arbiter receives both accepted cases and the evidence. All three reports completed in this December 1 example, while the overall job remained partial because some stance and span classifications were uncertain. The screenshot replays the unchanged arbiter output in the December 3 interface.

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

### 9. Reranker: active in the cloud

Target: 45 seconds.

The reranker scores the match between a claim and series metadata; it does not decide factual truth. The current cloud release applies the trained ordering, while exact identifiers and protected aliases retain their safeguards. A December 3 authenticated readiness check confirmed active mode and loaded model `cross-encoder-c870529a20a52977` on revision `antagonist-rag-00014-fx7`. The training and release workflow evaluates candidates, publishes the selected release, and loads it at service startup. The full local MS4 review profile uses shadow mode deliberately.

The chart is historical: in the December 1 diagnostic of the previous checkpoint, 24 purpose-written cases included 22 labeled acceptable series. Baseline top-one matching was 9 of 22; active reranking reached 12 of 22, with five improvements, two regressions and four missing-candidate cases. Those numbers are not an evaluation of the new cloud model and are not independent semantic acceptance.

Evidence:
- `docs/milestones/ms4/evidence/phase6-2026-12-01/reranker-measurements.json`
- `docs/milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md`
- `services/rag_api/README.md`
- `experiments/pam/reranker-vertex-ai/README.md`
- Local read-only receipt: `artifacts/ms4-slides-refresh-2026-12-03/reranker-cloud-check.json`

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

We use several layers of evidence. Unit and contract tests cover deterministic logic. Browser tests check navigation, restoration, recovery and responsive layouts with controlled fixtures. Container integration checks the real Nginx, API and ERE boundary. Pulumi tests check infrastructure configuration. Full CI passed on both main and milestone4 at code baseline `6da5ba22f7ca415bf9e219e99bf1c6da07b3f69a`. Backend line coverage was 5,243 of 5,623 lines, 93.24 percent, above the course's 50 percent requirement.

The refreshed local checks include 5,521 API tests, 207 frontend unit tests, 110 browser tests, 121 ERE service tests, 178 RAG tests, 11 HTTP integration tests and 102 Pulumi tests. Four browser live-provider and two default RAG opt-ins were skipped; real-checkpoint parity passed separately. The slide lists selected lanes rather than claiming an exhaustive total. Bounded hosted checks and real-model tests are different evidence classes. Test counts and coverage do not measure model accuracy or establish independent semantic acceptance.

Evidence:
- `https://harvard-iacs.github.io/2026-AC215/milestone4/`
- `https://github.com/harelgabainew/AC215_3_Continents/actions/runs/47135642153`
- `https://github.com/harelgabainew/AC215_3_Continents/actions/runs/47135620685`
- `docs/milestones/ms4/documents/MAIN_SYNC_REVIEW_2026-12-03.md`
- Local downloaded CI artifact: `artifacts/ms4-sync-2026-12-03/final-backend-coverage/summary.json`
- `tests/README.md`

### 12. Local containers and the hosted release

Target: 45 seconds.

The full local profile includes web, API, RAG, Chroma, ingestion, ERE, a Discussion worker and a Claim preparation worker. Credentials and released model weights are one-time prerequisites; routine startup is `just ms4-up`, as documented in the root README. In the deployed application, Firebase hosts the frontend, Cloud Run serves the application services, and Pulumi manages the infrastructure. API and worker use the same immutable image and compatible feature settings. RAG and ERE reject unauthenticated direct requests. The December 1 cloud logs recorded ERE execution and then-shadow reranking; the separate December 3 readiness check confirms that cloud reranking is now active. Deployment is additional evidence; the MS4 rubric primarily requires the integrated local/container application.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `infra/runbooks/startup.md`
- `apps/pulumi/README.md`
- `services/api/pulumi/README.md`

### 13. What the release does not prove

Target: 60 seconds.

The December 1 real cloud test exposes remaining limitations; the durations are historical examples, not new December 3 measurements. Claim evidence took 96.36 seconds, with substantial queueing, followed by 25.27 seconds for assessment. The five-source Discussion took 196.63 seconds. All numerical checks and reports completed, yet classification remained partial. Earlier latency work removed unnecessary stage waits, but did not establish a general end-to-end speedup. ERE is in-sample; the previous reranker checkpoint had diagnostic regressions, and the active release still needs broader evaluation. Upstream dependency advisories remain documented; the refreshed frontend audit found no unexcepted high or critical findings, and available fixes remain gated. We keep those findings visible. The next acceptance work should use independent cases and measure both quality and latency.

Evidence:
- `docs/milestones/ms4/documents/RELEASE_RECORD.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/cloud-validation-summary.json`
- `docs/milestones/ms4/documents/PHASE7_LATENCY_REPORT.md`
- `docs/milestones/ms4/evidence/release-2026-12-01/security-summary.json`

### 14. Milestone 4: evidence and next priorities

Target: 30 seconds.

The milestone delivers connected user flows, numerical evidence, bounded recovery, model context, agent reports and a tested deployment path. Our next priorities are independent semantic evaluation, better retrieval and clarification, and latency under realistic usage. We also need broader evaluation of the active reranker. The reader should always be able to distinguish what the data support, what a fitted model says, and what remains uncertain. We can now walk through the code or demonstrate the saved examples.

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
