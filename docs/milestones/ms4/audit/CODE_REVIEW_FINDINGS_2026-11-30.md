# MS4 audit: code, behavior and verification findings

**Reviewer of product requirements:** Harel, sole reviewer.  
**Investigation:** coding agent, November 30, 2026.  
**Source:** local `main`, `95c8ec376568dba8a514045e1c4b651d6b41eb9b`.  
**Status:** investigation findings for discussion; no implementation plan or fixes approved by this document.

This report follows [Harel's observations](audit-harel.md). It separates his requested product changes from implementation findings. Application code, configuration, experiment results and the earlier grounding/dynamic-modeling proposals were not changed. New evidence is in [the evidence directory](evidence/2026-11-30-code-review/README.md).

## What the investigation establishes

The system has substantial working infrastructure and automated tests, but several important user journeys stop short of the intended product. Its central weaknesses are recovery from incomplete grounding, the information hierarchy and usefulness of generated explanations, and the distinction between factual verification and statistical context. Passing infrastructure tests does not resolve these weaknesses.

The most concrete findings are:

- Claim and Discussion have separate public endpoints and result handling. Discussion reuses the argument verifier internally; it does not overwrite a Claim request through a shared endpoint.
- The factual gate works. A failed required premise blocks support for that particular argument as stated, while preserving independent factual results.
- The reported PCE → industrial-production refusal is the frozen ERE profile's eligibility rejection, before model execution. A broader mapper exists, but its use depends on configuration. ERE currently does not produce the positive/negative/no-correlation verdict Harel described.
- Clarification is a terminal label in the production flow, not an interactive recovery protocol. The experiments demonstrate alternatives; none has been integrated by this review.
- Discussion stages run sequentially within a job. However, historical runs spent most elapsed time generating the three reports, so parallelizing comment verification alone would not address all of the delay.
- The agent prompts and validators contain many useful evidence safeguards. A fresh controlled probe nevertheless accepted a correctly cited sentence that reversed its source's meaning. Structural acceptance is not semantic validation.
- The actual local reranker checkpoint fails current compatibility validation: its document format is v2, while the service expects v3. This blocks a meaningful current-checkpoint comparison.
- Fresh offline API, browser and ERE checks passed. The overall Windows frontend check failed during build shutdown; actual-checkpoint RAG tests also failed. Current cloud settings still require a successful authenticated read.

## F01 — Separate entry points, shared verification

**Covers MS4-21, MS4-24.**

| Mode | Public interface | Work and result |
|---|---|---|
| Claim | `POST /api/v1/analyze` | One person's argument; returns an `AnalysisResponse`. Other input types are rejected by this route. |
| Discussion | `POST /api/v1/discussions`, `GET /api/v1/discussions/{job_id}`, cancellation endpoint | Owner-scoped asynchronous job, attributed sources, progress, per-source evidence and three generated roles. |

Claim flow:

```mermaid
flowchart LR
    A[Original argument and time context] --> B[Jev extraction and asserted links]
    B --> C[Metadata retrieval and optional reranking]
    C --> D[Jev typed grounding and deterministic compilation]
    D --> E[FRED observations and independent fact checks]
    E --> F[Required-fact gate for each link]
    F --> G[Optional eligible ERE context]
```

Discussion calls the same `ArgumentPipeline` for eligible assertions from each source, with attribution and job-wide budget controls. Its job record, lease, input revision and citations are separate from the synchronous Claim response. Browser request cancellation, revision checks and stale-response guards protect the two flows. The fresh browser suite exercises job resumption, cancellation and rejected responses; unit tests also cover state transitions.

**Important limitation:** switching modes clears in-memory Claim results. Discussion stores an opaque job ID in session storage for resumption. This is not a user history feature or a list of previous analyses. Separate endpoints do not mean full independence: shared provider capacity and deployment resources can affect both flows.

Sources: [API routes](../../../../services/api/src/antagonist_api/main.py), [argument pipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py), [discussion engine](../../../../services/api/src/antagonist_api/discussion/engine.py), [job repository](../../../../services/api/src/antagonist_api/jobs/repository.py), [Claim state](../../../../apps/web/state/use-workspace.ts), [Discussion state](../../../../apps/web/state/use-discussion-workspace.ts).

## F02 — Grounding and clarification stop short of recovery

**Covers MS4-09, MS4-15, MS4-17, MS4-35.**

The current verifier asks Jev to choose a typed interpretation from retrieved metadata and supported operations. The deterministic compiler then decides whether that interpretation is executable. Jev's selected-answer confidence threshold is 0.65; this is neither factual confidence nor an independently calibrated accuracy guarantee. Retrieval ranking cannot add a calculation that the typed schema does not support.

For **“US inflation hits highest since May after prices climb 3.8% over the last year”**, the problems are broader than finding one FRED series:

- The measure, reference year/month and meaning of the percentage change must be grounded.
- “Highest since May” requires a range comparison over transformed observations. Production does not gain that operator merely because the LLM understands the words.
- A request to clarify should distinguish genuinely missing user information from a compiler/operator limitation or an extraction failure. Asking for dates already present in the source would be misleading.

The production flow returns the generic `no_schema`/needs-clarification result and offers editing/restarting. It has no typed question-and-answer continuation that preserves completed checks and invalidates only affected work. The frontend moves to Claims & evidence immediately on submission, before it knows whether grounding needs clarification. Harel's desired conversation on the input screen therefore requires a behavior change as well as presentation work.

The saved Discussion D02 experiment is particularly informative: another participant supplies an index and period, and the role agents can discuss that text, but verification does not adopt it as authorized context for the original claim. This is a separation between conversational understanding and executable evidence, not proof that the model failed to read the comment.

The earlier experiments also contain compound/shared-span extraction failures, vintage-sensitive results and budget failures. Consequently, one headline-specific wording fix would leave other failure modes untouched. The experimental ledger demonstrates retained checks and bounded clarification, but it remains development evidence with simulated answers in some cases, not production acceptance.

Sources: [grounding questions](../../../../ml/src/antagonist_ml/inference/jev_questions.py), [grounding compiler](../../../../ml/src/antagonist_ml/inference/grounding_compiler.py), [grounding investigation](../../../../experiments/harel/grounding-recovery-2026-11-29/README.md), [Discussion investigation](../../../../experiments/harel/discussion-recovery-2026-11-29/README.md), [experimental ledger](../../../../experiments/harel/discussion-ledger-2026-11-29/README.md). These experiments were inspected, not rerun or integrated here.

## F03 — The factual gate exists and must retain its precise meaning

**Covers MS4-18, MS4-22.**

A relationship has a gate over its required factual statements. For a supported positive `all_of` structure:

| Required checks | Gate | Meaning |
|---|---|---|
| All supported | Passed | The required facts passed; the inference is still not established. |
| A required fact refuted | Failed | The argument is not supported as stated; the failed statement IDs are reported. |
| A required check missing/unresolved | Unresolved | Evidence or clarification is still needed. |
| Structure outside supported gating | Unsupported | A limitation of this gate, not a judgment that the reasoning is invalid. |

A fresh controlled probe changed the premise to `REFUTED`. The gate became `failed`; the independently supported conclusion remained `SUPPORTED`. Removing the premise result produced `unresolved`. This is the correct distinction for the product: a false premise does not logically prove that its conclusion is false. There is no global rule that one bad fact erases every unrelated claim in a longer argument or discussion.

Sources: [gate implementation](../../../../services/api/src/antagonist_api/orchestration/argument_gate.py), [fresh controlled results](evidence/2026-11-30-code-review/controlled-probes.json).

## F04 — ERE profile selection explains the reported refusal

**Covers MS4-19, MS4-23.**

The exact text Harel copied matches the frozen mapper's `metric_mismatch` response: it requires adjacent-month CPIAUCSL percentage change as premise and a UNRATE level comparison as conclusion. PCE and industrial production cannot satisfy that profile. This refusal happens before an ERE model is called, so it is not evidence of a low correlation or a failed regression.

`ArgumentPipeline` selects the broader historical mapper only when `ERE_ON_DEMAND=true`; the code and API infrastructure default to false. The checked-in dev configuration does not enable that switch. The broader mapper supports a single eligible historical premise and conclusion with distinct resolved series. A fresh mapping-only probe confirmed that PCE → INDPRO is rejected by the frozen mapper and maps to predictor PCE / target INDPRO through the broader path. This probe did **not** fetch PCE data or fit a new model.

The broader path also requires an available compatible on-demand ERE service; changing one flag alone is not proof that it will work. The actual deployed flag, image and service capability remain unverified in this review because the cloud credential needs reauthentication. The user's error is strong evidence about that particular run, not a substitute for reading current deployment state.

What the model actually does:

1. Fetches historical series, aligns their calendars and checks data sufficiency.
2. Uses stationarity checks to choose levels or changes under the supported profile.
3. Fits an ARDL-style dynamic regression with target lags and predictor/control blocks.
4. Selects a common lag order, up to six, by BIC; removes predictor blocks only when removal strictly improves BIC.
5. Returns in-sample predictor-selection context and diagnostics.

The ADF `0.05` value is a stationarity-test threshold. It is **not a correlation cutoff**. The current report explicitly records `evaluation_mode=in_sample`, `direction_status=not_assessed`, and unevaluated uncertainty. It does not establish causality, a signed overall association, or held-out forecasting accuracy. Multiple lag coefficients also cannot safely be reduced to a positive/negative label without specifying the intended statistic.

For the broader service, the default fitting history begins in January 2000 and ends at the latest complete supported period. It does not fit a regression on just the March–April 2020 claim window. That distinction needs to be legible to the user. Forty-three current-code scientific tests and nineteen frozen-service tests passed offline; no fresh live FRED-to-on-demand-ERE run was performed.

Sources: [ERE adapter](../../../../services/api/src/antagonist_api/orchestration/ere_adapter.py), [mappers](../../../../packages/contracts/src/antagonist_contracts/ere_mapping.py), [live service](../../../../services/ere/src/antagonist_ere/live.py), [selection](../../../../ml/src/antagonist_ml/ere/selection.py), [API infrastructure](../../../../services/api/pulumi/index.js). Preserve the separate [dynamic-modeling research proposal](../documents/ERE_DYNAMIC_MODELING_PLAN.md); its proposed evaluation work has not become implemented behavior.

## F05 — Discussion classification is richer than two sides, but intake is narrow

**Covers MS4-02–05, MS4-10, MS4-24–27.**

The contract requires one main post and permits at most four comments. Character limits are 8,000 per source and 16,000 total; admission also applies the substantially tighter current token limits of 240 per source and 600 total. The interface requires separate attributed fields. A whole pasted thread is not automatically reconstructed into authors and replies, and screenshot/OCR input is not this live workflow.

Classification already separates several dimensions:

- Stance: supports, refutes, mixed, neutral or unclear.
- Content types: argument, fact, opinion, question and reaction; these can overlap.
- Relevance and inflammatory presence, including uncertainty.
- Original source, reply target and attribution/binding of extracted statements.

Here `refutes` means an expressed opposing stance, not a successful factual refutation. An opinion can also be inflammatory or contain a factual premise. Counting these as mutually exclusive buckets would misrepresent the data.

Stance is assessed against the main post, and the original whole main post is the fixed target for the cases. A reply's agreement with its parent is not automatically agreement with that target. There is no general mechanism for selecting a missing target, handling several independent disputes, or asking the user which issue to compare. Harel's concern about discussions without a clear main argument is therefore a real product/contract boundary.

Eligible own assertions go through verification. Quoted, rejected or merely attributed assertions are distinguished from the speaker's own claims; nonfactual contributions remain available for the agents. Both case builders receive the **full** evidence record. They do not receive only sources classified as supporting their assigned side. This is beneficial: each must acknowledge contrary facts and unresolved claims, rather than generate confirmation bias from a filtered packet.

The requested composition overview—opinions and inflammatory comments by stance—is not currently aggregated in the UI. The data model provides much of its input, but denominator, mixed/uncertain stance and overlap handling remain product choices. With a maximum of five supplied sources, such a display must describe that sample, not the entire social-media conversation.

Sources: [Discussion contract](../../../../packages/contracts/src/antagonist_contracts/discussion.py), [engine](../../../../services/api/src/antagonist_api/discussion/engine.py), [input UI](../../../../apps/web/features/input/DiscussionLiveInput.tsx), [generation evidence view](../../../../services/api/src/antagonist_api/discussion/generation.py).

## F06 — Serial scheduling is real; it is not the only latency source

**Covers MS4-28, MS4-29.**

The repository creates this order: classify source 1, verify source 1, classify source 2, verify source 2, and so on; then assemble, support, oppose and arbiter. It holds **one active lease per job** and selects the next pending stage. Thus the implementation is not a batch classification followed by parallel verification.

Independent source verification is a plausible concurrency opportunity. Supporting and opposing generation also share the same frozen evidence and need not inherently depend on each other; the arbiter does depend on both completed cases. However, the current lease, cumulative budget, cancellation, duplicate-delivery and result-revision machinery is built around sequential stages. Simply adding threads would bypass important guarantees.

The Jev client also has a process-local semaphore of three in-flight calls and rejects excess admission rather than waiting in a queue. More source concurrency could hit that boundary or consume shared budget sooner. No concurrency setting or speedup is selected by this report.

Evidence about where time goes:

- In six saved November 29 development runs, total elapsed time was 45.4–64.5 seconds. Recorded role-generation calls accounted for approximately **72–87%** of elapsed time. D04 did not complete an arbiter. These runs used experimental lexical retrieval, not the production vector store/reranker, so the percentages are not a cloud benchmark.
- The [historical cloud deployment record](../evidence/discussion-cloud-deploy-2026-11-29/README.md) describes a one-source job taking about two minutes. Its measured stages total roughly 62 seconds; dispatch gaps/retry consumed additional time. There were no comments to parallelize in that example.

The UI progress bar counts completed stages, not elapsed or estimated remaining time. A short classification and a long generation each count as one step. Processing details expose stage identifiers and technical outcomes; that explains part of Harel's confusion. It needs understandable progress semantics, but exact copy and layout remain undecided.

Sources: [repository scheduling](../../../../services/api/src/antagonist_api/jobs/repository.py), [Jev client](../../../../services/api/src/antagonist_api/extraction/jev_client.py), [progress UI](../../../../apps/web/features/discussion/DiscussionLiveWorkspace.tsx), [historical timing/outputs analysis](evidence/2026-11-30-code-review/historical-agent-review.json).

## F07 — Agent inspection: input, instructions, output and limits

**Covers MS4-05, MS4-16–17, MS4-20, MS4-24, MS4-32–35.**

The active implementation is [discussion/generation.py](../../../../services/api/src/antagonist_api/discussion/generation.py), not the retired `services/agents` scaffolds. The inspected prompt version is `discussion-grounded-roles-6`.

| Part | Actual behavior |
|---|---|
| Input | Original attributed sources, classifications, extracted/bound claims, factual results, observations/calculations, relationships and any ERE context, unresolved items and citation registry. |
| Source scope | Each contribution receives its own allowed citation IDs and checked observations; global comparisons may use multiple sources with their corresponding citations. |
| Support role | Strongest defensible supporting case, acknowledging failed/unresolved premises and opposing evidence. |
| Oppose role | Strongest defensible opposing case, acknowledging failed objections and supporting evidence. |
| Arbiter | Original evidence plus both completed cases; assess facts, disagreement, values and uncertainty without forcing a winner. |
| Provider | Checked-in dev profile: Vertex `gemini-3.8-flash`, temperature 0, 240-second generation budget, 8,192 maximum output tokens and 65,536-token context budget. These are configuration/code findings, not a fresh deployment read. |
| Tools/retries | No fact-fetching tools for these roles; no automatic generation retries. Truncation/tool-call/provider failures do not become accepted prose. |
| Output | One to three summary items, exactly one contribution per source, one to three conclusion items, citations and provenance. |
| Validation | JSON/schema, source ownership, citation coverage and selected numerical/status-language checks. Successful output still has `semantic_status=not_evaluated`. |

The prompt explicitly distinguishes opinions from failed checks, source quotations from verified evidence, unsupported engine structure from invalid reasoning, and ERE from causality. These safeguards should be preserved. They are instructions and partial automated checks, not proof that every sentence follows them.

**Fresh controlled counterexample:** the source says “Jobs should be prioritized.” A synthetic generator returned “The post argues that jobs should not be prioritized.” with that source's correct citation ID. The actual production validator accepted it as `completed`, with `semantic_status=not_evaluated`. A separate wrong-source-citation control was rejected. This demonstrates a specific semantic gap; it does not estimate how often the real model makes this mistake. See [probe code](evidence/2026-11-30-code-review/review_probes.py) and [results](evidence/2026-11-30-code-review/controlled-probes.json).

**Actual saved output review:** six real-provider development discussions contain seventeen completed roles. Their system prompt matches the current source. Visible summary-plus-conclusion lengths range from **127 to 193 words**, median **156**, excluding expanded contribution assessments. D02 repeats the headline's unresolved status and the other participants' contextual points in each role's summary and conclusion. D01 similarly repeats the unemployment finding. This is substantive evidence for Harel's repetition concern, rather than an inference from component length alone.

The wording also frequently uses “Participant post/c1” and series IDs. This is traceable but costly for readers. The current prompt permits up to six global paragraphs per role, and the renderer displays summary and conclusion separately. Both output design and screen hierarchy contribute to verbosity. The [saved input packets for D02](evidence/2026-11-30-code-review/D02-current-agent-inputs.json) allow inspection of exactly what each role is given; [the historical output analysis](evidence/2026-11-30-code-review/historical-agent-review.json) includes the displayed prose.

Claim does not invoke any of these roles, and its response contract has no case/arbiter field. Its “Compare the cases” destination explicitly says that generated cases are for Discussion. Harel's requested two-sentence Claim assessment is a new output requirement, not a broken invocation of an existing Claim agent. Its authority and behavior for incomplete evidence need to be agreed before implementation.

## F08 — Frontend findings and the decisions still needed

**Covers MS4-01, MS4-06–16, MS4-20, MS4-27, MS4-29–34.**

The fresh browser tests exercised the current built frontend at desktop and mobile sizes. I also inspected the saved screenshots. These use test responses; they establish rendering and interactions, not live model quality.

| Area | Confirmed behavior | Harel's direction / unresolved choice |
|---|---|---|
| Homepage | Logo/header plus a second large product heading and the supplied explanatory paragraph above input. Copy says users can paste a whole discussion and it tests every fact, exceeding the actual intake/eligibility boundary. | Move/reduce the repeated introduction; retain the clean white design. Exact wording/location remains open. |
| Claim example | Claim textarea starts with an example, but has no explicit load/reset-example control. Discussion does have a Load example button. | Add a discoverable Claim example action. |
| Reference date/time zone | Sent to the backend and used to resolve relative dates; these are connected controls. Discussion already collapses them under a disclosure. | Reduce unnecessary upfront decisions; do not discard time semantics without a replacement. |
| Clarification | Submission advances immediately; unresolved results appear on evidence page. Editing restarts analysis. | Keep clarification conversational on input before proceeding. Define treatment of partial success. |
| Claim evidence map | Separate Claim review/Evidence map tabs exist. | Harel requested removing the map. Preserve access to meaningful claim/link evidence. |
| Claim final step | Discussion-only notice; no generated Claim assessment. | Harel requested approximately two useful assessment sentences. |
| Discussion input | Manual main post and comment cards, authors and reply selectors. | Prefer whole-thread paste; attribution review and unsupported/missing targets require decisions. |
| Progress | Stage-count bar, technical details and partial/failed states. | Explain current work and remaining work in user terms. |
| Evidence page | Every contribution and factual status; classification, relationship, limitation and provenance disclosures. | Decide the primary question and exact keep/remove/default-detail list. This is not yet decided. |
| Perspectives | Original target, then both cases, then arbiter. Summary and conclusion shown for every role. | Arbiter first; a few informative sentences per role; preserve inspectable supporting evidence. |
| Citations | Labels such as `source · post` and `claim · post · C1`; drawers distinguish original assertion from data/check evidence. | Make that distinction understandable before users decode IDs or open a drawer. |
| Duplication | Target repeated; each role can assess every source; limitation/provenance material on both pages. | Define distinct purposes for evidence inspection and case assessment. Do not infer that every repeated element should be deleted. |
| Sidebar/history | No account history list. One job can resume from session storage. | Still an idea to scope, not an approved navigation feature. |

The mobile Perspectives screenshot is about 2,200 pixels tall even with short fixture text. The arbiter follows both cases. Real outputs reviewed in F07 are considerably longer than those fixtures. The screenshots support the information-hierarchy concern; they do not establish a measured usability score.

Screenshots: [Discussion input](evidence/2026-11-30-code-review/screenshots/desktop-discussion-input-example.png), [desktop evidence](evidence/2026-11-30-code-review/screenshots/desktop-discussion-evidence.png), [desktop Perspectives](evidence/2026-11-30-code-review/screenshots/desktop-discussion-completed.png), [mobile Perspectives](evidence/2026-11-30-code-review/screenshots/mobile-discussion-completed.png). These shorter paths duplicate the original browser artifacts to avoid Windows path-length access problems.

Sources: [input screen](../../../../apps/web/features/input/InputScreen.tsx), [Claim input](../../../../apps/web/features/input/SingleClaimInput.tsx), [Claim workspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx), [Discussion result rendering](../../../../apps/web/features/discussion/DiscussionResultView.tsx).

## F09 — Reranker effect and the actual checkpoint failure

**Covers MS4-36, MS4-37.**

The retriever searches metadata, not numerical observations. Exact IDs and reviewed aliases receive protected priority; semantic retrieval supplies other candidates. Claim grounding requests ten candidates.

The cross-encoder scores the first five records. Its policy preserves exact-ID/reviewed-alias matches and sorts eligible candidates using the real/nominal-dollar mismatch penalty and neural score. Remaining candidates stay outside that bounded reranking operation. It cannot introduce a missing series or supply missing dates or calculations.

| Mode | Downstream effect |
|---|---|
| `off` | No reranker scoring/order change. |
| `shadow` | Scores and logs comparison; retains original returned ordering. |
| `active` | Returns the bounded reordered candidates and reranking provenance. |
| Unavailable, busy or error | Explicit fallback to base retrieval; no invented score. |

Jev grounding receives candidate definitions and options. The question builder reconstructs metadata from the catalog; it does not treat neural ranking scores as truth probabilities. Reranking can change ordering and therefore influence interpretation, but it is not a deterministic “pick the first candidate and call it true” step. Typed grounding and numerical verification remain authoritative.

**Fresh artifact check:** `artifacts/series-reranker-v1` identifies weights `cross-encoder-16cd8f0835fdc919`. Its manifest declares `sentence-notes120-overlap1-v2`; current runtime expects `sentence-notes120-overlap1-v3`. `validate_artifact` raises `ValueError: Incompatible reranker manifest`. The two actual-checkpoint tests error during setup for this reason; the other 112 RAG tests pass. See [exact mismatch](evidence/2026-11-30-code-review/reranker-artifact.json).

The Python service defaults to `active` when no environment mode is set, whereas the cloud release configuration defaults to `off`. Cloud promotion requires a reviewed image/manifest/model identity. The November 29 deployment record says cloud reranking remained off; current cloud state has not been freshly confirmed. Thus this review establishes the code effect and local load blocker, **not** a measured current-cloud accuracy benefit from switching it on. Editing the manifest label alone would not validate the model against the new document representation.

Harel has further reranker ideas but has not described them. They are recorded as future discussion only; no use case or priority has been invented.

Sources: [reranker](../../../../services/rag_api/reranker.py), [release configuration](../../../../services/rag_api/pulumi/release-config.js), [question builder](../../../../ml/src/antagonist_ml/inference/jev_questions.py), [RAG test log](evidence/2026-11-30-code-review/rag-tests.log).

## F10 — Fresh QA results and their limits

**Covers MS4-38 and checks requested throughout the audit.**

| Check | Observed result | What it does not prove |
|---|---|---|
| Full API lane | Passed, exit 0; 5,307 tests in matching collection. | Fresh Jev/FRED/Vertex behavior or cloud configuration. |
| Frontend contracts, formatting, lint, TypeScript and unit tests | Passed; 134 unit tests. | Overall frontend build success. |
| Frontend build within `npm run check` | Build output produced, but process failed with Windows libuv assertion `!(handle->flags & UV_HANDLE_CLOSING)`, exit `-1073740791`, Node 24.3.0. | Root cause or a Linux/cloud failure. The overall command is failed. |
| Chromium browser suite, desktop/mobile | 26 passed, 4 skipped. | Skipped live Jev/FRED/ERE checks; model semantics. |
| RAG lane with actual checkpoint opted in | 112 passed, 2 setup errors from incompatible manifest. | Current-checkpoint quality or active-reranking acceptance. |
| Current scientific ERE lane | 43 passed in cached Linux dependency environment, network disabled, current repository mounted read-only. | Fresh live data/provider behavior or out-of-sample validity. |
| Frozen ERE service | 19 passed in Linux service environment with current service/contracts mounted read-only. | The broader on-demand service's complete live path. |
| Controlled gate/mapping/agent probes | Assertions passed, including reproduction of the accepted semantic reversal. | Real-model error frequency. |
| GitHub checks on this exact SHA | Tests run `46236068468` reports success, including frontend/backend/coverage jobs. | Product acceptance, actual local checkpoint compatibility or current deployed-image parity. |

Early native ERE test attempts were environment failures: one interpreter lacked the ERE package, and the ERE venv had missing/broken scientific/Pydantic dependencies. Supplying `PYTHONPATH` made eighteen of nineteen frozen-service tests pass, but the isolated-import test correctly ignores that variable. The current-source container run resolved that environment limitation and passed all nineteen. The failed attempts remain saved; they are not presented as application regressions.

Harel's concern about QA is justified as an acceptance gap, but “there are no tests” would be false. The repository has extensive automated testing and currently successful CI. The missing assurance is that representative complete user tasks, real grounding recovery, readable faithful agent explanations and actual deployment capabilities have been accepted together. Historical development runs and synthetically mocked browser responses serve different purposes and must remain labeled.

Evidence: [test logs and reproduction notes](evidence/2026-11-30-code-review/README.md), [GitHub check receipts](evidence/2026-11-30-code-review/github-checks.jsonl), [exact-SHA Tests run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46236068468).

## F11 — Deployment verification remains an explicit open item

Cloud reads stopped at credential reauthentication, before a resource response, including a final attempt against the correct project `the-antagonist-513806`, region `us-central1`. Harel said he would sign in and notify the agent. That statement is not confirmation of completed authentication. The final failure is preserved in [cloud-read.log](evidence/2026-11-30-code-review/cloud-read.log).

Pending authenticated checks are the active API and worker revisions, effective ERE mode/service capability, and RAG reranker mode/model readiness. No cloud setting was changed and no deployment was attempted. Checked-in defaults and the November 29 deployment record are useful evidence, but neither is a fresh read of the deployed runtime. This limitation does not block the local findings above.

## F12 — What must be discussed before writing the implementation plan

Harel has selected a direction: improve the frontend experience first, retain the clean visual design, keep evidence traceable, put the arbiter before the two cases, make explanations concise, and recover from ambiguity instead of ending at an opaque failure. These are his directions, not inferred team agreement.

The following choices remain open:

- What is the minimum useful information on each result page, and what moves behind inspection controls?
- Does MS4 require whole-thread paste only, or screenshot intake too? How should uncertain authors/replies be reviewed?
- How should a discussion without one clear target be handled, and how should mixed/opinion/inflammatory categories be summarized?
- What clarification questions can the user actually answer, versus failures that the system must diagnose or declare unsupported? How is partial success retained?
- What exact authority and evidence should a short Claim assessment have?
- What statistical quantity does “positive, negative or no association” mean for the desired ERE output, and what uncertainty/evaluation is needed before exposing it?
- Which agent semantic checks and representative user tasks constitute acceptance, beyond schema/citation validity?
- Which measured bottleneck is worth addressing first once current-cloud latency and budget behavior are known?
- Which issues are required for this milestone, and which remain follow-up work? Harel has not assigned his additional reranker ideas to either category.

This is a decision list, not a proposed schedule or implementation sequence. The existing grounding proposal remains unchanged. The next plan should be written after Harel reviews these findings and the remaining choices.

## Observation coverage

| Audit observations | Investigation coverage |
|---|---|
| MS4-01, 06–08, 11–14 | F08: presentation, examples, connected temporal controls, history and evidence map. |
| MS4-02–05, 10, 25–27 | F05/F08: product purpose, intake, target and classification boundaries. |
| MS4-09, 15 | F02/F08: actual grounding failure and missing clarification continuation. |
| MS4-16–17, 20, 24, 32–35 | F01/F05/F07/F08: role inputs, prompts, authority, validation, output and presentation. |
| MS4-18, 22 | F03: independent checks and factual gate reproduction. |
| MS4-19, 23 | F04/F11: frozen versus broader ERE mapping, statistical meaning and deployment uncertainty. |
| MS4-21 | F01: separate APIs, shared verifier, state and resumption limits. |
| MS4-28–29 | F06/F08: scheduling, measured historical timings and progress semantics. |
| MS4-30–31, 33–34 | F08: information hierarchy, arbiter order, citations and duplication. |
| MS4-36–37 | F09: reranker behavior, artifact failure and unspecified future ideas. |
| MS4-38 | F10/F11: fresh tests, CI and remaining acceptance/deployment checks. |
