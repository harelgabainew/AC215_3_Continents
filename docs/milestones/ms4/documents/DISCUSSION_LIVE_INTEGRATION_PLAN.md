# Discussion Live: end-to-end integration plan

**Publication reconciliation:** Main `56a0c2d` passed all eight GitHub Tests jobs.
The web runtime security correction supersedes the earlier web image/source-archive
recommendation; API/model images are unchanged. See [overall W0–W11 status](STATUS_MS4.md)
and [publication QA](../evidence/main-release-qa-2026-11-21/README.md). Cloud apply remains blocked.

**Prepared:** November 21, 2026.  
**Status:** Bounded local preview enabled after five final real-provider jobs, all 15 roles completed and separate review. Residual relationship/stance wording and interpretation limits remain documented. Tested images are published; hosted deployment is blocked by team Pulumi state/IAM access. See the [current release evidence](../evidence/discussion-live-integration-2026-11-21/release-followup/README.md) and updated I0–I9 table.  
**Authority:** After saving this plan, the user authorized full integration, selected hosted Vertex generation and approved up to US$5 of Vertex validation spend. These instructions do not establish independent semantic readiness or teammate approval.  
**Source basis:** Repository inspection on November 20, with documentation and experimental findings rechecked November 21. Checkout HEAD is `b27cbb49a3b0cabb8be92c571f35996213f4e20e`, with existing local modifications and untracked experiments. HEAD alone does not identify the inspected working tree. No new application/provider/cloud execution was performed to write this plan.

## 1. Outcome, scope and authority

Add a separate **Discussion · Live** experience that processes a supplied main post and attributed comments through Jev, the existing factual verification engine, eligible ERE context, two case-building roles and an arbiter. The final report must represent the whole discussion, including false, unresolved and non-checkable contributions.

**Preserve Discussion · Demo.** Also preserve Single claim and Screenshot · Demo. The latest user direction supersedes any earlier proposal to replace the discussion demo. Live execution must never fall back to demo content or simulated progress.

This is the detailed integration companion to [PLAN_MS4.md](PLAN_MS4.md), [DISCUSSION_DESIGN.md](DISCUSSION_DESIGN.md) and [DECISIONS.md](DECISIONS.md). Those documents preserve earlier requirements and decisions. This plan refines the discussion integration path; it does not silently complete or remove broader MS4 work such as ERE research, independent model evaluation or submission preparation.

The [official MS4 brief](https://harvard-iacs.github.io/2026-AC215/milestone4/), checked November 20, emphasizes a locally integrated, containerized application, automated CI and tests, and at least **50% API/backend code coverage**. Full cloud deployment, scaling and deploy-on-merge are MS5 requirements. The requested Pulumi/cloud preparation remains included here, with local acceptance and hosted acceptance recorded separately. Submission instructions remain in the broader milestone plan and must be rechecked before submission.

Initial product scope is structured manual input: one main post, supplied author labels, ordered comments and optional reply references. A source URL is a reference, not an implemented scraping/import feature. Screenshot interpretation, social-media ingestion, generated human participants, expanded ERE models and a new agent framework are outside this integration increment.

## 2. Baseline and evidence boundaries

| Area | Inspected state | Integration implication |
|---|---|---|
| API | `POST /api/v1/analyze` implements one person's argument; discussion input returns 501. | Add a separate discussion API and preserve existing behavior. Placeholder discussion files are not implemented services. |
| Contracts | Live analysis contract 0.10.0, source-local statements/links, up to six statements and twelve links. | Introduce a discussion envelope with qualified references; retain validated nested analysis results. |
| Jev | Structured extraction and grounding; extraction has a 240 source-token selection bound. | Enforce actual per-source limits as well as discussion-wide limits. Do not silently truncate. |
| Time | Grounding has dynamic time context, but the extraction prompt contains a fixed `2026-10-18` forecast reference date. | Propagate persisted time context through extraction and grounding; test this separately from the earlier `last month` fix. |
| Verification | RAG ranks catalog metadata; typed grounding and deterministic code control numerical verdicts. | Reuse the production engine; scores and generated narratives cannot override facts. |
| ERE | Optional frozen in-sample report after a passed, compatible factual gate. | Preserve its exact eligibility, status and interpretation. |
| Frontend | `claim`, `discussion` and `image` modes; current discussion is a demo. Several branches treat every non-claim mode as a demo. | Add an explicit Live mode and audit every mode-dependent branch. |
| Execution | Request-bound analysis; no durable discussion jobs, status/cancel routes or job ownership. | Add checkpointed jobs with authenticated access. |
| Local/cloud | Compose uses Nginx; Firebase-hosted browser calls Cloud Run directly. Cloud reranking defaults off in infrastructure and was off in the dated cloud record. | Test both topologies and explicitly establish model availability in the target environment. |
| CI | Existing workflows build/test; they do not deploy services. Coverage reporting is not yet an established measured gate. | Extend CI and add coverage; record deployment triggers accurately. |

Primary implementation authorities are the [current architecture](../../../architecture/current-technical-architecture.md), [argument flow](../../../architecture/argument-verification-flow.md), [contract guide](../../../../packages/contracts/README.md), [API](../../../../services/api/README.md), [frontend](../../../../apps/web/README.md), [contribution rules](../../../../CONTRIBUTING.md) and [test guide](../../../../tests/README.md).

Experimental evidence is useful but not production acceptance:

- [Classification V3 findings](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-classification-v3-2026-11-19/FINDINGS.md): V3b recovered 83/83 expected spans in authored development cases, with extra mentions and classification errors remaining. These cases have been used for development.
- [Verification findings](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-verification-2026-11-19/FINDINGS.md): real provider checks and separate completed/blocked/unsupported ERE outcomes were observed. Preserve the original provider failure in the main-run denominator; a successful follow-up is separate evidence.
- [Synthesis findings](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-synthesis-2026-11-19/FINDINGS.md): three discussions, fifteen sources and sixteen mentions were retained; only one numerical verdict was established. The three synthesis examples produced no completed ERE computation.
- All nine final role outputs passed structural validation, but **every role and all three assembled reports need semantic revision**. Independent human acceptance remains pending. See the [semantic review](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-synthesis-2026-11-19/SEMANTIC_REVIEW.md) and [review copies](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-synthesis-2026-11-19/REVIEW.md).
- The synthesis run used local Ollama/Qwen2.5 14B. Nine full generations plus nine context probes took 1,571.992 seconds across three discussions. This excludes earlier interrupted trials and is not a production latency benchmark. The 146 passing offline experiment tests establish their recorded scope, not production readiness.

## 3. User workflow and interpretation rules

| Step | User experience | System responsibility |
|---|---|---|
| 1. Enter | Main post, comment cards, author labels, reply targets, reference date/time zone. | Validate size, identity and graph constraints; preserve exact text and ordering. |
| 2. Submit | Job identifier and actual processing state. | Freeze input revision, owner and effective time context; return promptly with 202. |
| 3. Understand | Stance, content properties and extracted propositions for each contribution. | Jev classification/extraction with explicit uncertainty and source attribution. |
| 4. Verify | Separate supported, refuted, unresolved, skipped and failed factual checks. | Retrieval/reranking, typed grounding, live FRED acquisition and deterministic calculations. |
| 5. Relationships | Factual gates plus optional ERE statistical context. | Preserve unsupported, blocked, unavailable and withheld states independently. |
| 6. Cases | Supporting and opposing interpretations with citations. | Separate role calls use the same complete immutable evidence revision. |
| 7. Assessment | Main positions, established facts, disputed assertions, reasoning limits and open questions. | Arbiter considers both cases and the original record; no forced winner. |
| 8. Inspect | Select a citation, source, claim or relationship. | Open exact text, observation, calculation and provenance; distinguish quoted assertions from verified evidence. |

Mandatory interpretation rules:

1. Retain the complete main target. A broad conclusion or normative question must not shrink into only its easiest numerical subclaim.
2. Retain every contribution, including opinions, anecdotes, falsehoods, reactions, insults and irrelevant comments. Inclusion does not make them factual evidence or require equal narrative space.
3. Separate **expressed stance**, **factual outcome** and **reasoning strength**. A supporting comment can contain a false claim; an opposing comment can fail to establish its objection.
4. Keep content properties and relevance separate. An inflammatory comment can still contain a relevant, checkable proposition.
5. Supplied author labels identify source participants, not verified identities. Supporting/opposing/arbiter are application-defined AI roles and may use separate calls to the same model.
6. Preserve unknowns. Missing dates, ambiguous references and failed bindings remain visible; matching numbers alone do not verify a different source's assertion.
7. Normative preferences are not true/false statistical claims. Lack of numerical evidence is not itself a rebuttal of a value judgment.
8. A factual gate or ERE result never establishes causation, a forecast, or overall relationship validity.
9. Code renders factual status, speaker identity and evidence metadata from validated records. Models write interpretations and select existing citation IDs; they cannot rewrite the record.

## 4. Proposed architecture and request sequence

```mermaid
flowchart TD
    UI["Discussion · Live"] --> API["FastAPI: auth, validation, job API"]
    API --> STORE[("Job and evidence store")]
    API --> DISPATCH["Durable dispatch intent"]
    DISPATCH --> QUEUE["Local dispatcher / Cloud Tasks"]
    QUEUE --> WORKER["Private discussion worker"]
    WORKER --> JEV["Jev classification and extraction"]
    JEV --> ENGINE["Shared verification engine"]
    ENGINE --> RAG["RAG and reranker"]
    RAG --> CHROMA[("Chroma metadata")]
    ENGINE --> FRED["Live FRED observations"]
    ENGINE -->|Eligible passed gates| ERE["Frozen ERE report service"]
    ENGINE --> RECORD["Complete immutable evidence revision"]
    RECORD --> SUPPORT["Supporting role"]
    RECORD --> OPPOSE["Opposing role"]
    SUPPORT --> ARBITER["Arbiter"]
    OPPOSE --> ARBITER
    RECORD --> ARBITER
    ARBITER --> RESULT["Validated report or explicit partial result"]
    WORKER -->|Checkpoints and usage| STORE
    RESULT --> STORE
    UI -->|Poll authorized status/result| API
```

```mermaid
sequenceDiagram
    participant U as Live frontend
    participant A as API
    participant D as Job store
    participant Q as Dispatcher
    participant W as Worker
    participant V as Jev / verification / providers
    participant G as Generation provider
    U->>A: POST discussion + auth + idempotency key
    A->>D: Atomically reserve job, input revision and dispatch intent
    A-->>U: 202 + job ID + status URL
    Q->>D: Recover pending dispatch intents
    Q->>W: Deliver bounded stage by job/stage ID
    W->>D: Claim lease and check cancellation/budget
    W->>V: Classify or verify eligible source
    V-->>W: Validated output or explicit failure
    W->>D: Persist checkpoint, usage and next dispatch intent
    Note over W,G: After evidence is frozen: support and oppose, then arbiter
    W->>G: Role + full evidence revision + citation registry
    G-->>W: Structured narrative
    W->>D: Validate and save role/result status
    U->>A: GET job status/result revision
    A->>D: Read only if requester owns job
    A-->>U: Actual progress, partial evidence or final report
```

Local topology is browser -> Nginx -> API, with container-network calls to the worker's dependencies. Hosted topology is Firebase Hosting/browser -> Cloud Run API -> Cloud Tasks -> private Cloud Run worker. Both use the same domain code, contracts and stage interfaces. Dispatcher/provider adapters and authentication differ and require their own tests.

## 5. Contract and API design

Propose an independent discussion schema family, initially `discussion-1.0`; finalize the version string when implementing. Keep `/api/v1/analyze` and its 0.10.0 browser validator intact.

| Method/path, proposed | Request | Response / behavior |
|---|---|---|
| `POST /api/v1/discussions` | Main post, attributed comments, reply IDs, reference date/time zone; authenticated owner derived server-side. | 202 with job ID, input revision, status URL and actual initial state. |
| `GET /api/v1/discussions/{id}` | Authenticated job lookup; polling must not start work. | Versioned status and available validated results; enforce owner and expiry. |
| `POST /api/v1/discussions/{id}/cancel` | Authenticated cancellation request. | Idempotent cancellation state; retain completed evidence. |

No automatic retry endpoint is implied. A deliberate rerun or generation-only retry needs defined cost, revision and evidence-reuse semantics before exposing it.

The contract needs:

- Job ID, authenticated owner association in storage, immutable input hash/revision and contract versions. Never trust a client-supplied owner UID.
- Exact source text, stable source IDs, source order, author labels, reply targets and documented normalization. Reject duplicate IDs, invalid/cyclic reply graphs and overflow.
- Whole main target; classification dimensions, extracted propositions, exact code-point spans, uncertainty and extraction completeness.
- Source-qualified references such as `(source_id, analysis_id, statement_id)` and equivalent relationship/evidence keys. `post / C1` and `comment_1 / C1` are different identities.
- Nested validated analysis responses, including empty-result/skipped/error outcomes. Do not rewrite IDs after validation without updating and revalidating every linked field, including ERE envelopes.
- Independent factual, binding, relationship, ERE, generation and overall job states. A processing status named `verified` must not be mistaken for a `SUPPORTED` verdict.
- Complete citation registry with explicit source-assertion versus verified-observation/calculation references. Repeated canonical claims retain all original mentions and do not count as independent corroboration.
- Generation model/prompt/settings provenance, input evidence revision, role output status, rejection codes and usage. Reject duplicate JSON keys, invalid/nonfinite values and unknown citation targets.
- Monotonic result revision so stale polling responses cannot replace newer UI state.

Keep Python code-point offsets aligned with frontend `Array.from(text)` behavior, including emoji. Update authoritative Python definitions, schema exports, generated TypeScript and exhaustive runtime guards together. TypeScript types alone are insufficient for network validation. Preserve legacy fixture readability while testing actual producer/consumer compatibility.

Use the existing Firebase-aware transport for authentication and sanitized errors. Add explicit 409 handling for idempotency conflicts and 429/Retry-After for capacity. Update CORS for `Idempotency-Key`; current configuration does not allow that header. Error responses must not manufacture verdicts or expose another user's job existence/content.

## 6. Production verification and source-context boundary

Refactor a small reusable seam from [ArgumentPipeline](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py), keeping the existing public route and Single claim semantics stable. Proposed components are a shared verification context and internal argument executor. Discussion orchestration calls them directly; it does not make HTTP self-calls to the public analysis API.

The shared context owns persisted reference time, deadline, cumulative usage, cancellation, provider provenance and bounded optional ERE work. Calling the existing `analyze()` repeatedly without this seam would reset clocks, identifiers and budgets per source.

Required safeguards:

- Fix the hardcoded extraction forecast date and pass effective time context explicitly through extraction and grounding. Worker retries must not reinterpret `last month` against a new date.
- Preserve original source text separately from any resolved text. Inherited context must identify its source and rule; permit only unambiguous, explicit context. Initial ambiguous cross-comment bindings stay withheld. If source publication timestamps are introduced, define how they affect interpretation; they cannot silently replace submission/reference time.
- The experimental classifier and single-person extractor can select different spans. Require exact compatible ownership/binding or an explicitly validated typed handoff; never fuzzy-match silently to obtain a desired verdict.
- Keep retrieval catalog checks, embedding/catalog/document identities, grounding eligibility, comparison definitions, units and deterministic arithmetic authoritative. A failed RAG dependency is different from a reranker warning that preserves retrieval order.
- FRED values remain fetched on demand; Chroma stores metadata/embeddings, not authoritative numeric histories. Record actual acquisition timestamps and realtime intervals. Reference dates do not request historical first-release data.
- Define acquisition-vintage behavior explicitly across a long job and retries, preserving the provider's returned provenance. Do not claim a transactionally atomic data snapshot. Reuse a verification result only when typed metric, geography, units, quantity, operator, periods, transformation and acquisition context match. Similar wording or nominal versus real measurements do not establish equivalent claims or a contradiction.
- Aggregate all paid work and HTTP attempts, including classification, verification, probes and any permitted repairs. Per-process semaphores do not enforce account-wide provider limits.
- Represent provider errors, abstentions, skipped work and budget exhaustion separately. Keep completed facts even when another source fails.
- Production must not import experiments, golden answers, test judges, the retired analysis pipeline or dynamic experiment loaders.

### ERE policy

Start with source-local asserted relationships. Reuse the existing factual gate, mapper and frozen report service. Current eligibility requires the supported explicit adjacent-month `CPIAUCSL` percentage-change premise and compatible `UNRATE` level-comparison conclusion. Ordinary year-over-year inflation and arbitrary cross-author combinations are not eligible by analogy.

Preserve passed/failed/unresolved/unsupported gates and completed/blocked/unsupported/unavailable/withheld statistical states according to the actual contract. Every relationship must remain visible even when it has no bound mention; source-qualify repeated `L1` IDs. The experimental renderer correction is behavior to reproduce in production-owned code, not an import.

Apply bounded ERE stage time within the job budget; preserve request/response correlation validation if cached reports are reused. Invalid responses, timeout or cancellation do not revise factual verdicts. Relationship validity remains unassessed. No request-time fitting, causal claim, expanded metric coverage or held-out forecasting is introduced here.

## 7. Durable jobs, budgets and recovery

Recommended cloud components: Firestore job/checkpoint storage, Cloud Tasks stage dispatch and a separate private Cloud Run worker entrypoint using the same locked production package/image as the API. Keep resources in the API Pulumi stack through a focused helper unless implementation reveals a concrete reason for a separate stack.

Proposed job states are `queued`, `running`, `completed`, `partial`, `failed`, `cancel_requested`, `cancelled` and `expired`. Define exact transition and terminal-result rules in the contract. Individual stages have separate statuses; `completed` must not hide a missing required case or rejected arbiter report.

1. Atomically reserve the owner-scoped idempotency key, validated input hash, job and dispatch intent. Same key/same input returns the same job; same key/different input returns 409.
2. Recover dispatch intents durably. Database writes and Cloud Tasks enqueue are not one transaction: use a saved pending/outbox record, deterministic task identity and a bounded reconciliation process.
3. Deliver bounded stages by identifiers and schema/revision references, not full discussions or credentials. Classification, individual source verification, support, opposition and arbiter are separate checkpoints.
4. Acquire stage leases transactionally; use attempt IDs, expiry/heartbeat and conditional writes to prevent duplicate/stale workers overwriting current results. Make provider calls outside transactions.
5. Persist successful stage results and cumulative usage before scheduling dependents. Resume compatible completed work; never restart the entire paid pipeline by default.
6. A crash after a provider call but before saving its response creates uncertain cost/output. Record the attempt as uncertain and apply an explicit bounded recovery policy. Do not promise exactly-once external generation.
7. Persist deadline, budget reservations/usage and cancellation. A restart cannot reset the allowance. Check cancellation before expensive calls and before committing output; bound already-running calls with timeouts.
8. Browser navigation or polling abort does not cancel the job. An authenticated server cancellation does. Preserve completed evidence and reject late state replacement.
9. Specify retryable transport failures versus nonretryable invalid/semantic outputs, maximum attempts/backoff and terminal exhaustion. Operator recovery must use the same accounting and authorization.
10. Preserve code/model/prompt/schema identities for in-flight jobs. A deployment resumes only compatible work; explicitly stop or migrate incompatible jobs.

[Cloud Tasks](https://docs.cloud.google.com/tasks/docs/common-pitfalls) can deliver duplicates and does not guarantee ordering. HTTP tasks have a maximum dispatch deadline of 30 minutes; each proposed stage must fit a deliberately smaller configured budget. [Task configuration](https://docs.cloud.google.com/tasks/docs/creating-http-target-tasks) and [Firestore transactions](https://docs.cloud.google.com/firestore/native/docs/manage-data/transactions) inform the recovery design.

Starting bounds are proposals, not measured capacity: **one post plus up to four comments, one active job per user, one active stage per worker and at most two workers**. Benchmark and revise before release. Set explicit source/aggregate input, extracted-claim, Jev-call/token, FRED-attempt, generation-token/attempt, response-size, stage-duration, job-lifetime and daily-spend limits. Existing per-source selection limits still apply; a character limit alone does not establish extractability. Reserve provider capacity for Single claim and enforce distributed admission/rate limits as worker instances scale.

Persist user text only with explicit retention/access policy. Bound record sizes and use versioned documents/subcollections; add private object storage only if measured payload sizes require it. Enforce expiry in application access checks. Firestore TTL cleanup is asynchronous and does not automatically delete child subcollections; design complete deletion explicitly. See [TTL behavior](https://firebase.google.com/docs/firestore/ttl).

## 8. Generation quality and model selection

Supporting and opposing roles receive the same complete evidence revision, including facts unfavorable to their assigned position, unresolved claims and non-factual contributions. They explain both strengths and limits. The arbiter receives both cases and the original record. No role can create observations, change a verdict or invoke arbitrary tools/URLs from discussion text.

The release-blocking semantic regressions are:

- Unresolved commenter numbers promoted to established facts.
- Wrong-speaker anecdote/claim attribution and incorrect stance assignment.
- Loss of reporting qualifiers such as `the commenter says`.
- A normative target relabeled mixed because a comment mentions numbers.
- Preferences discounted merely for lacking statistical proof.
- Conditional positions omitted or weakened.
- Incomplete citations and clarification language that invents which fields are missing.

Preserve the existing development reports and failed trials. Add fixed regression assertions where mechanical checks are possible, improve prompts/contracts as needed, and run separately reviewed semantic evaluation. Runtime structural validation is not a guarantee of faithful prose; automated semantic checks must have their own measured limitations.

Introduce a provider interface with a local Ollama development adapter and one selected hosted adapter for staging. Select the hosted model using bounded quality, latency, failure and cost measurements. Do not put laptop 14B weights or an Ollama/GPU dependency into the existing small API/RAG containers. Self-hosted GPU serving would be a separate scope decision.

Record model/version or digest where available, prompt/schema version, adapter version, generation settings, evidence hash, token usage and attempts. Count context probes separately if used. Do not silently truncate evidence to fit context; reject/partition through an explicitly evaluated policy. Limit repair calls and reject unknown citations/generated URLs. Render fixed identity/status fields from code.

Use separate feature gates for Discussion Live and synthesis. A facts-only internal checkpoint is useful but is not completion of the requested final workflow. If a required role fails, expose partial evidence and the failure; do not manufacture a substitute case or call an incomplete assessment a completed report.

## 9. Frontend implementation

Add `discussion_live` to workflow state with its own input, submission/status hook, result guard and workspace. Audit `mode !== 'claim'` and related branches in `workflow.ts`, `use-workspace.ts`, `InputScreen.tsx` and `Workspace.tsx`. Existing demo timers and fixtures must remain exclusive to demo modes.

Proposed input: main post plus ordered comment cards, stable source IDs, supplied author labels and reply targets. Duplicate display names must not merge people/sources. Validate locally for usability and again server-side for authority. Freeze the submitted revision; edits start a new revision and invalidate affected generated results.

Proposed workspace areas:

- Original discussion and attribution.
- Complete contribution/classification table, including non-checkable content.
- Source-scoped claims with factual results, calculations and uncertainty.
- All relationship gates and optional ERE context, including unbound records.
- Separate supporting/opposing case status and output.
- Arbiter report, citations, versions and exportable trace/report.

Reuse evidence-display patterns without forcing the entire discussion into the one-speaker `ArgumentWorkspace`. Citation clicks must distinguish source assertions from verified observations. Generated text and user input render as inert text/React nodes; evidence URLs come from a validated registry with safe schemes.

Use actual server-reported stages/counts. Do not invent percentages or copy demo progress. Polling uses backoff, stops at terminal states and can resume the same owned job after refresh. Late responses after edit, cancellation or mode switch cannot install into another revision. Handle session expiry, permission errors, busy states, empty results and invalid contracts explicitly.

Preserve Demo and Screenshot demo flows, labels, editing and demo tools. Add explicit network assertions that demo run/edit/case actions create no live analysis/generation jobs; distinguish any initial Single claim readiness call before switching modes. Test keyboard use, focus/error announcements, long text and safe layout; retain responsive behavior where practical.

## 10. Docker, local startup and environment parity

Keep the existing Chroma -> ingestion -> RAG -> API -> web dependency graph and optional ERE profile. Add an optional Discussion profile containing a worker, local store/emulator and local dispatcher. API and worker share the locked production package/image with different entrypoints. Only appropriate services receive provider credentials.

Use a local job repository/dispatcher adapter with the same contracts and recovery semantics. A Firestore emulator is the preferred store parity candidate; document its import/export and persistence limits rather than assuming it behaves identically to managed Firestore. Worker-restart recovery and store-restart persistence are different tests. Cloud Tasks delivery/IAM still require staging tests; a local dispatcher is not evidence of cloud behavior.

Local Compose currently permits operation without Firebase, so local job ownership needs an explicit design. Recommend a single stable, server-configured **development principal**, enabled only through an explicit local-only setting with loopback host exposure. This identity is never supplied by a request header/body and does not represent multiple authenticated users. Test that refresh, restart and cancellation retain that local owner. Multi-user isolation tests use distinct authenticated test identities, followed by real Firebase checks in staging. Hosted startup must reject the development-principal mode; disabling Firebase must never silently select it. Local Firebase sign-in remains an optional parity configuration.

Add a documented `just` startup target, exact name selected during implementation, that starts the configured local stack with one command after prerequisites/credentials are provisioned. Validate missing settings early. No new startup command is claimed to exist yet. Include explicit shutdown, logs, readiness, reset-with-data-preservation and reproduction commands in maintained runbooks.

Use component uv/npm locks; there is no root Python installation. Preserve `.dockerignore` exclusions for secrets, experiments and local artifacts. Model/catalog artifacts must be restored from versioned manifests/DVC locations or explicit build contexts, not copied accidentally from an experimental workspace. Record hashes, model revision, catalog identity and ERE bundle identity used by each run.

Liveness checks process health; readiness checks necessary configuration and dependencies without expensive generation. The current API functional `/ready` performs a real Jev/RAG/FRED analysis and should not become a frequent worker probe. Keep functional provider checks separately budgeted.

## 11. Pulumi, IAM and cloud release design

Proposed API-stack additions: a `discussion.js` resource helper for store configuration/indexes/retention, queue limits/retries, private worker, task invocation identity, provider secret bindings, reconciliation trigger and monitoring. Keep project-wide Firebase/Identity Platform ownership in the existing auth stack.

| Identity/component | Minimum responsibility |
|---|---|
| Public application API | Authenticate Firebase users, enforce owner/limits, read/write authorized job data and enqueue work. |
| Task invocation identity | Invoke only the private worker using the correct OIDC audience. |
| Worker identity | Access its checkpoints and configured provider secrets; invoke private RAG/ERE services as needed. |
| Reconciler identity | Recover bounded pending dispatch intents with narrowly scoped store/queue access. |
| Browser | Firebase sign-in and API calls only; no generation keys or direct job-store access. |

The worker must not inherit the public API's `allUsers` invoker grant. No downloaded service-account keys or fabricated user tokens. Server Firestore access uses IAM, so application-level UID ownership checks remain mandatory. Hosted discussion startup must reject missing/disabled authentication; explicit local development settings are a separate mode. Queue payloads/logs contain identifiers, not bearer tokens or full discussion bodies. Treat discussion content as untrusted data rather than instructions to change roles or call tools.

Use an isolated staging project where feasible. A stack named `dev` does not prove isolation; existing resource helpers contain fixed names. Preview resources and imports carefully to avoid replacing Chroma storage, existing identities or shared authentication configuration. New database creation/adoption needs an explicit ownership check; no destructive data migration is implied.

Cloud RAG currently defaults to reranking off. If active reranking is part of the release claim, restore the approved inference artifact, pin its identity, configure readiness and prove an actual applied-reranking event in staging. Metadata ingestion changes are conditional, not automatically required by discussion integration. When needed, follow data-image build -> explicit ingestion execution/validation -> RAG deployment. Pulumi defining ingestion does not execute it.

Current stacks publish mutable image tags but Cloud Run consumers already use digests. Preserve digest deployment; add source-commit/release metadata and tested-digest overrides so staging and production promote the same built artifact. Record contract, classifier/generator prompt/model, reranker, catalog and ERE bundle versions alongside images. Do not treat an image digest alone as proof of a source commit.

Current GitHub Actions run build/test checks on push/PR and do not deploy. Initially keep cloud promotion explicit and reviewed after gates pass. Any future deploy-on-merge workflow needs separately defined triggers, environment protection and credentials; it is not established by editing Pulumi files. Frontend Hosting deployment must include the same check/type/schema gates as CI, since the current Pulumi build path does not itself run all frontend checks.

ERE's offline Vertex pipeline, scheduler and frozen-bundle promotion remain separate from discussion requests. This integration neither starts training nor changes the scientific method by default.

## 12. File and component change map

All entries below are planned changes unless explicitly described as existing. Proposed filenames are not claimed to exist.

| Location | Intended work |
|---|---|
| `packages/contracts/src/antagonist_contracts/models.py`, proposed `discussion.py`, package exports | Authoritative discussion models, qualified references, job/result validation and compatibility. |
| `scripts/export_contract_schema.py`, frontend contract generator and generated schemas/types | Export new schemas and enforce drift detection; never hand-edit generated types. |
| `services/api/src/antagonist_api/orchestration/argument_pipeline.py` | Extract reusable execution/context seam with unchanged Single claim behavior. |
| Proposed `orchestration/verification_context.py`, `discussion_pipeline.py` | Shared context/budget, source orchestration, evidence assembly and stage boundaries. |
| `services/api/src/antagonist_api/discussion/` | Deliberately implement necessary placeholder areas: attribution, mention-preserving canonicalization, record and narrative validation. |
| Proposed `routes/discussions.py`, `jobs/`, worker entrypoint | Job API, UID authorization, repositories, dispatch adapters, leases/recovery and cancellation. |
| `ml/src/antagonist_ml/inference/` and appropriate new production modules | Date-aware extraction, classifier/role prompts and tested production logic; no experiment imports. |
| API provider clients | Hosted generation adapter, bounded calls, usage/error handling and service authentication. |
| `apps/web/state/`, `features/input/`, proposed `features/discussion/`, `api/` | Explicit Live mode, structured input, polling/revision handling, runtime guards and evidence/report UI. |
| `services/api/Dockerfile`, `pyproject.toml`, `uv.lock` | Shared worker build/entrypoint and locked store/queue/provider dependencies. |
| `compose.yaml`, `.env.example`, `justfile`, runbooks | Local Discussion profile, startup, configuration validation, logs and recovery commands. |
| `services/api/pulumi/index.js`, proposed `discussion.js`, stack README/config | Job infrastructure, identities/secrets, limits, monitoring, digest promotion and rollback. |
| `apps/pulumi/index.js` | Public capability configuration and validated frontend build/deployment. |
| Data/RAG build and Pulumi files, only if needed | Versioned reranker artifact delivery and verified serving configuration. |
| `tests/`, `apps/web/tests/`, `.github/workflows/test.yml` | Contracts, regressions, lifecycle/browser/integration tests and meaningful coverage. |
| Evaluation tooling and separately frozen discussion data | Development regressions, independent acceptance, explicit model/component metrics and provenance. |
| Maintained architecture, API/frontend/component READMEs and tracker | Update only when implementation/evidence warrants the claim. Preserve dated experiments and prior plans. |

## 13. Testing and before/after evidence

Capture baseline behavior before refactoring. Use fixed inputs, reference dates and recorded observations for deterministic comparisons; revised live FRED values must not masquerade as a code regression. Real-provider comparisons are a separate lane with actual acquisition provenance. Record all attempts and failures.

| Lane | Required assertions | Evidence class |
|---|---|---|
| Existing Single claim | Same factual behavior, context, abstentions, selected evidence, ERE boundaries and errors before/after internal refactor. | Offline/recorded baseline plus bounded live checks. |
| Contracts and arithmetic | Source/claim ownership, Unicode spans, reply graphs, duplicate keys, valid citations, decimal/unit calculations and impossible-state rejection. | Deterministic tests. |
| Runtime boundary | New worker/provider modules cannot import experiments, golden labels or retired pipelines. | Static boundary tests and import checks. |
| Durable lifecycle | Duplicate submit/delivery, outbox gap, crash recovery, leases, stale writes, cumulative budgets, expired jobs and cancel/complete races. | Store/dispatcher integration and failure injection. |
| Auth/security | Owner isolation, tampered IDs, expired/disallowed sessions, safe errors, no secrets in output and no HTML/URL execution. | API and browser tests; hosted IAM separately. |
| Frontend | Explicit modes, zero demo submissions, real progress, refresh/reconnect, invalid schema rejection, edit invalidation and evidence navigation. | Unit/state tests and browser tests. |
| Optional failures | RAG failure, reranker unavailable, FRED error, unsupported ERE, timeout, role rejection and arbiter failure preserve correct partial states. | Controlled integration tests. |
| Local full path | Built frontend/Nginx -> real API/worker -> actual Jev/RAG/FRED and eligible ERE/generation -> stored result -> UI. | Opt-in real provider Docker run. |
| Hosted path | Firebase/CORS, private task worker, downstream IAM, store access, queue recovery, artifact identities and rollback. | Separate authenticated staging run. |

Run relevant existing contract, argument-pipeline, ERE, authentication, retrieval and frontend suites. Extend the isolated frontend integration stack with production discussion routing and fake external boundaries; label it as offline integration, never live-provider evidence. Keep browser baseline updates explicit and reviewed. No new tests are required merely to save this documentation; implementation checks start with I0 below.

CI must publish at least 50% API/backend coverage per the course requirement. Follow the broader plan's declared serving-code denominator, include unimported production files, normalize paths and combine executable-line coverage rather than averaging component percentages. Report shared runtime code separately as needed and fail missing required reports. Experiment test counts or notebook-only coverage do not establish this gate.

## 14. Model evaluation and leakage controls

The existing authored discussions and golden argument cases have influenced development. Keep them as regression/development data; do not relabel them independent acceptance data.

Freeze a separately reviewed acceptance set before model/prompt selection. Split by whole discussion, source/paraphrase family and overlapping evidence/time-window family where relevant, not individual comments randomly. Audit exact/near duplicates and record dataset hashes and lineage. Training, prompt examples, production payloads and inference containers must not receive evaluation labels or expected answers. Access controls, explicit manifests and runtime import checks support this boundary. Once a held-out failure informs tuning, classify that material as development and preserve a fresh untouched evaluation tranche.

| Component | Measurements |
|---|---|
| Jev classification/extraction | Proposition precision/recall, exact span binding, source/quote attribution, stance/content labels, main-target kind, omissions/extras, ambiguity and overflow behavior. |
| Retrieval/reranker | Recall@k, MRR/NDCG on reviewed series relevance labels; retrieval versus reranked order; exact-ID bypasses and unavailable reranker states reported separately. |
| Grounding/verifier | Metric/date/unit/transform correctness, supported/refuted/abstain outcomes and independently audited arithmetic. |
| ERE | Eligibility/gate correctness, frozen-bundle/version parity, schema validation, failure isolation and offline/serving report parity; no forecast-accuracy claim. |
| Case roles/arbiter | Faithfulness, full-target preservation, source coverage, attribution, factual-status consistency, citation support, normative/conditional reasoning and uncertainty. |
| Whole discussion | Complete source retention, partial/failure rate, all-attempt completion rate, latency, tokens/cost and reproducibility across controlled repeats. |

Predeclare release thresholds, critical-error definitions, budgets and scoring denominators before acceptance runs. The critical regression set must show no observed unresolved-to-verified promotions, wrong-source attribution, invented numerical evidence or ERE overclaims before release; this is a bounded test result, not a universal guarantee. Report provider failures, abstentions, invalid outputs, rejected prose and unscored cases rather than dropping them.

The product arbiter is not an independent quality judge. If an LLM evaluator is used, keep it outside runtime decisions, validate agreement with independent human review and report disagreements/limitations. Save raw outputs, settings, scoring version and evidence hashes. Human acceptance remains a separate recorded gate.

## 15. Monitoring and traceability

| Layer | Signals and response |
|---|---|
| System/jobs | Queue age, stuck stages, leases, completion/cancellation lag, retries, duplicate suppression, provider errors and p50/p95 latency; alert on persistent failures and stalled work. |
| Cost/capacity | Calls/tokens, bounded cost estimates, uncertain attempts, exhausted budgets and per-user/global admission; enforce limits and an operator kill switch. |
| Retrieval/data | Catalog/model revision mismatch, empty retrieval, rank changes, reranker availability, missing/stale observations, binding/grounding failures; use fixed evaluation claims to distinguish changes in input mix. |
| Jev | Extraction/attribution regressions, clarification and unsupported rates, schema rejection and sampled review; counts alone do not prove accuracy. |
| ERE | Eligibility and status distributions, bundle identity/load failures, latency and contract errors; no interpretation as causal quality. |
| Generation | Citation/structure rejection, incomplete role outputs, truncation, factual-status language errors found in review and known semantic regressions. |

Structured logs link job, request, source, stage and attempt IDs, with code/model/prompt/contract/artifact versions and sanitized error codes. Keep high-cardinality identifiers in logs/traces rather than metric labels. Ordinary logs should not contain raw discussions, email allowlists, credentials or bearer tokens. Store authorized evidence separately and provide a redacted export for demonstrations/debugging.

A successful HTTP response and stable retrieval scores cannot establish stable quality. Combine dashboards with fixed canaries and periodically reviewed samples. Define alert thresholds, owner/runbook and sampling/cost budgets before enabling alerts. No dashboards or continuous semantic monitoring are claimed by creating this plan.

## 16. Implementation checklist and acceptance gates

Update this table as implementation proceeds, linking actual evidence. Use statuses such as planned, in progress, implemented locally, tested offline, verified with real providers, verified in staging and released. Do not collapse these into a single ambiguous `done` flag. The [experimental progress table](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-verification-2026-11-19/STATUS.md) remains historical experiment evidence.

| ID | Work package | Depends on | Exit evidence | Status, November 21 follow-up |
|---|---|---|---|---|
| I0 | Baseline and preserved experiments | Saved plan | Recorded scope/source evidence | Original baseline preserved; integration and security follow-up published on main at `56a0c2d`. |
| I1 | Temporal/source/status contracts | I0 | Contract/guard/date checks | Implemented and tested; all five final actual job contracts and exact source identities/targets checked. |
| I2 | Classification, verification, complete record and budgets | I1 | Ownership, facts, uncertainty and parity | Implemented; all 20 development jobs retain 91 sources. Partial interpretation remains explicit. No runtime experiment/golden imports. |
| I3 | Durable job API, worker, authorization and recovery | I1/I2 | Lifecycle, isolation, restart/cancel | Offline adapters and actual local cancellation/idempotency/restart passed; normal volume/jobs preserved in v6 upgrade. Hosted execution still unverified. |
| I4 | Generation and report evaluation | I1/I2 | Complete reports plus separate semantic review | Final fixed batch: 15/15 roles, 22 sources, 199 narratives reviewed. Bounded local preview enabled; residual stronger relation paraphrase and minor calibration errors documented. US$0.811574 accounted of US$5 across all attempts. No general/held-out/human acceptance claim. |
| I5 | Separate Live frontend | I1/I3/I4 | Real submission, evidence/partial/citations, Demo isolation | Matches existing three-step UI; real editable Load example; 124 unit/build checks and 10 final focused desktop/mobile tests passed, with actual-provider screenshots reviewed. Demo preserved. |
| I6 | Docker, CI and coverage | I2-I5 | Source-matched images/checks/full local path | API 4,031, RAG 87 (+2 opt-in skips), ERE 90 passed; recorded backend 3,076/3,416 = 90.0468%. All eight published-candidate CI jobs passed, including coverage and patched web security. Runtime/source/artifact audits passed. Both Discussion and ERE profiles included in startup. |
| I7 | Existing cloud infrastructure/IAM | I3/I6 | Actual preview and scoped provisioning | Definitions/mock checks passed. Existing project/state identified; user lacks team Pulumi access and required IAM/database permissions. No actual preview/apply. Exact owner handoff prepared. **November 29:** previewed and applied through deploy-on-merge with every flag on, by Pam's decision ([record](../evidence/discussion-cloud-deploy-2026-11-29/README.md)). |
| I8 | Hosted same-job, recovery and rollback | I4/I7 | Authenticated cloud receipts | Not executed; team-state/IAM access and provisioning required. Local evidence does not substitute. |
| I9 | Release and operating handoff | Local/cloud gates | Exact flags/versions/limits | Normal local preview enabled at 5175; original evaluation stack stopped with volume/ledger preserved. Tested images published to existing registry; no hosted release. Owner commands/rollback documented. **November 29:** Discussion and synthesis enabled on the `dev` stack from an image built from `main`, not the tested v6 image; hosted acceptance not run. |

See the [current release record](../evidence/discussion-live-integration-2026-11-21/release-followup/README.md),
[all-attempt summary](../evidence/discussion-live-integration-2026-11-21/release-followup/validation-summary-v6.json),
[semantic review](../evidence/discussion-live-integration-2026-11-21/release-followup/RELEASE_V6_SEMANTIC_REVIEW.md)
and [exact coverage receipt](../evidence/discussion-infra-2026-11-21/backend-coverage-20261121T122400Z/summary.json).
The [initial handoff table](../evidence/discussion-live-integration-2026-11-21/release-followup/initial-handoff-status.md)
and original evidence retain the previous measurements and failed attempts.
Local implementation, bounded agent-reviewed preview, held-out/human evaluation
and hosted release remain distinct. Defaults remain opt-in; this configured
local preview explicitly enables Vertex synthesis with an 8,192-token role cap.

Use a focused branch/checkpoint after inventorying existing changes. Do not discard, reset, commit or publish unrelated local work. Select leads/reviewers according to the [team map](../../../team/README.md) when work begins; this document does not invent new MS4 allocations or teammate approval.

## 17. Release, rollback and demonstration

Release order:

1. Record source revision/working-tree provenance, passing relevant checks, locked dependencies and image/artifact manifests.
2. Complete the full local Docker path and independent semantic gate for generated reports.
3. Provision isolated staging with Discussion and synthesis disabled. Review Pulumi preview for destructive/replacement changes before applying.
4. If data/RAG artifacts change, build/restore and explicitly validate ingestion before dependent serving deployment. Preserve prior collection/artifact identities.
5. Provision store/indexes, queue, identities, secrets, worker and reconciler; verify private access and compatible job schemas.
6. Deploy API, then compatible frontend; enable only in staging for bounded acceptance tests.
7. Demonstrate authenticated submission, checkpoint recovery, cancellation, partial failures, valid report/evidence rendering and rollback using the exact release images.
8. Enable for the existing small allowlist only after quality, operations and budget gates pass; observe before expanding access.

Rollback first disables new Live submissions and controls dispatch. Preserve saved evidence; drain, cancel or resume compatible jobs explicitly. Restore prior API/worker digests and frontend release with stored-schema compatibility. Disable synthesis separately when facts remain serviceable. Do not delete queues/databases as a rollback procedure or erase completed factual results. ERE bundle rollback remains its existing independent promotion operation.

The demonstration must show one continuous job from original UI input to final stored response and rendered result, with correlated stage logs. Show classification, candidates, actual reranking status, FRED calculation, relationship/ERE eligibility and role outputs. If no single case legitimately exercises every branch, use separately labeled complementary cases rather than manufacturing ERE/reranker activity. Include a source with a false or unresolved claim and a non-factual contribution so the report's distinctions are observable.

Deliverables include updated architecture/data-flow/sequence diagrams, API contract summary, UI screenshots, one-command local instructions, test/evaluation reports, coverage, release/rollback runbooks and a concise repository-navigation guide. Record source/image/model/data versions and known limits; demonstration screenshots alone do not establish integration.

## 18. Decisions to settle before dependent work

| Decision | Recommendation / current disposition | Needed before |
|---|---|---|
| Preserve Demo and add Live | Explicit user requirement; accepted scope. | All UI work |
| People and roles | Supplied participants; two separate case calls share evidence, then arbiter. | Contracts and prompts |
| Hosted generation model/provider | User selected Vertex Gemini 3.8 Flash and approved US$5 maximum validation spend. Local Qwen remains historical development evidence. | Independent hosted-generation acceptance remains open |
| Input/capacity/cost limits | Start with proposed five-source maximum and bounded concurrency; measure and enforce cumulative limits. | Paid multi-user runs |
| Persistence/retention | Firestore plus checkpointed stages recommended; finalize retention, deletion/export and payload sizing. | Persisting hosted user discussions |
| Local owner identity | Explicit isolated development principal recommended for local Compose; real Firebase identity in hosted environments. Validate fail-closed separation. | Job routes/local workflow |
| Staging isolation | November 21 user decision: use the existing shared Google project and team state; reviewed scoped resources/flags and existing ownership are required. No replacement state. | Actual cloud preview/provisioning |
| Reranker release requirement | Restore and prove active artifact if the release is presented as using learned reranking. | Hosted acceptance claims |
| Retry and uncertain cost | Bounded stage recovery; no blind whole-job or unlimited generation retries. | Worker implementation/release |
| Model thresholds and latency target | Predeclare after development benchmarks, before held-out acceptance. | Release evaluation |
| Leads/reviewers and promotion authority | Use existing team allocation and record actual agreements; unresolved here. | Assignments and cloud promotion |

These entries preserve the original decision register. The implemented bounds and storage defaults are recorded in the [current workflow](../../../architecture/discussion-verification-flow.md) and [runbook](../../../../infra/runbooks/discussion.md); remaining acceptance and staging decisions are tracked in I4 and I7–I9 above. The original sequence began with I0 followed by the temporal/contract work in I1.

## 19. Document maintenance

This file records intended integration, not a new deployed architecture. Update checklist rows with links to actual results; keep failures and prior evidence immutable. When implementation changes behavior, update the relevant maintained component guide and project tracker at that time. Preserve the pinned MS3 audit and historical plans.

The original November 21 documentation step created this plan only. The subsequent user-authorized implementation is tracked above and in the linked evidence; historical experiments remain unchanged. No cloud deployment or independent human acceptance is inferred from local implementation.

## 20. November 21 release follow-up

After the local handoff, the user explicitly requested completion of the remaining
validation, cloud provisioning/validation and release. Use the **existing shared
Google Cloud project and team Pulumi state**, not a new personal account/project
or replacement state. The existing project is `the-antagonist-513806`; checked-in
deployment references identify the Pulumi organization
`pamelafahimhlaing-gmail-com-org`. Google and Pulumi authentication are separate.
These instructions authorize the work; they do not establish that it has run.

The user also requested that Live match the existing application design and offer
a real runnable example. The implementation target is the existing Input → Claims
& evidence → Perspectives flow, familiar panels/drawers and an input-only Load
example action. Keep Demo and all factual/uncertain/opinion content intact.

| Follow-up | Current status | Acceptance evidence |
|---|---|---|
| Match existing UI and real example | Complete for bounded local preview; source-only Load example, no canned result. | Actual button submission, desktop/mobile screens, unit/browser/HTTP checks. |
| Correct generated evidence/attribution | Earlier factual-authority defect corrected in final inspected reports; residual relation paraphrase and wording limits retained. | Five jobs, 15 roles and separate semantic/UI review. |
| Bounded validation | Completed; all attempts preserved, US$0.811574 of US$5 accounted, original store/ledger retained. | Current release record and three predeclared continuation protocols. |
| Existing shared cloud infrastructure | Blocked externally: user lacks Pulumi organization access; Google identity lacks required IAM/database permissions. | Fresh permission/control-plane snapshot; no replacement state or actual preview. |
| Reranker/API/UI artifacts | Tested artifacts published into existing registry; normal local app upgraded. | Immutable artifact receipts and normal local readiness. Hosted reranker still off until authorized promotion. |
| Hosted persistence/auth/recovery/rollback/monitoring | Prepared in code/runbook; not executed. | Owner-run existing-stack handoff; requires actual cloud acceptance receipts. |

This follow-up retains earlier failures and measurements. Separate agent review
of bounded development outputs must not be described as held-out accuracy,
independent human acceptance or teammate sign-off. The broader MS4 evaluation work
remains distinct from release of a limited tested workflow.
