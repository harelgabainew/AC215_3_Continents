# The Antagonist — Milestone 3 Technical Progress

## From one quantitative claim to an integrated argument and evidence system

**Presentation source · prepared November 17, 2026 · inspected source: `b27cbb49a3b0cabb8be92c571f35996213f4e20e`.**

This document is the main source for generating the **MS3 technical progress presentation**. It covers the project’s progression from the MS2 foundation through the November 4 argument integration, November 6 ERE integration, November 11 cloud evidence, and November 12 CI repair. It includes slide content, speaker notes, diagrams, measured experiments, demo assets, technical detail and remaining work.

The earlier TA feedback supplies the narrative structure: motivation → architecture → data → retrieval → experiments → demonstration → decisions → next steps. The accomplishments and outstanding work below reflect **MS3**. The [official MS3 assignment][course] additionally emphasizes integration, tracked and reproducible training, serverless deployment, an automated ML workflow, monitoring and a documented working API. The presentation format is approximately 15 minutes plus questions.

**Evidence boundary:** this is a source and recorded-evidence review, not a new application, provider, training or cloud run. Historical measurements retain their dates and configurations. The comparison uses documented MS2 and pre-Jev behavior; an exact formally submitted MS2 commit is not established here. Existing MS4 planning is separate from this retrospective.

**Narrative:** “We connected natural-language argument extraction to independently checked economic evidence, added reproducible statistical context, and deployed the system with authenticated access and observable service boundaries.”

For a deeper account of the Jev and ERE integration contribution, use the companion [Jev and ERE integration deep dive](JEV_ERE_MS3_SUMMARY.md). This project-level source uses “we” for team progress and does not assign every component to one contributor.

---

## Presentation plan

Use the **On the slide** material for the slides. Use **Speaker notes** for delivery. Keep detailed evaluation caveats near their results; move implementation tables and additional experiments to backup slides.

| Slide | Topic | Target time |
|---|---|---:|
| 1 | Problem, audience and current scope | 0:35 |
| 2 | What changed from MS2 to MS3 | 0:45 |
| 3 | Local system architecture | 1:00 |
| 4 | Three data pipelines and versioning | 0:55 |
| 5 | Retrieval and the trained component | 0:55 |
| 6 | Retrieval experiments and chunking decision | 0:50 |
| 7 | Jev argument processing and contracts | 1:00 |
| 8 | Jev experiments and independent arithmetic | 1:05 |
| 9 | ERE method and integration | 0:55 |
| 10 | End-to-end recorded example | 1:25 |
| 11 | Cloud architecture and authentication | 1:00 |
| 12 | Vertex workflow and report promotion | 0:45 |
| 13 | Evaluation, tests and CI evidence | 0:55 |
| 14 | Monitoring and execution limits | 0:50 |
| 15 | Challenges and decisions | 0:40 |
| 16 | Next steps and remaining MS3 gaps | 0:30 |
| | Total speaking time + transition buffer | **14:05 + 0:55** |

### How the TA feedback is addressed for MS3

| Requested topic | MS3 treatment |
|---|---|
| Motivation and MVP | Retain the original problem and FRED boundary; explain the extension to one person’s multi-claim argument |
| Containers and flow | Show local Compose, then the separately deployed cloud topology |
| Data and versioning | Separate indexed metadata, request-time observations and frozen ERE histories |
| RAG and worked example | Explain the frozen encoder, cosine search, trained reranker, typed interpretation and actual calculations |
| Experiments | Present both gains and regressions; distinguish retrieval, interpretation, arithmetic and model-selection evidence |
| Demo/screenshots | Use recorded local ERE integration, cloud API response, pipeline and correlated logs |
| Challenges | Explain rejected model/prompt changes, metric mismatches, deployment constraints and CI repairs |
| Next steps | Start from the implemented Jev workflow, trained model, golden data and cloud services; identify their remaining evaluation and operational gaps |

---

## Slide 1 — Economic facts and explanations need different evidence

### On the slide

- Economic arguments often combine a numerical statement with an asserted explanation.
- The original MVP checked **one quantitative claim against FRED**.
- MS3 accepts **one person’s argument with up to six extracted statements**, checks eligible statements separately and exposes their relationships.
- Readers can inspect source data and interpretation; evaluators can inspect reproducible evidence.

**Key message:** correct numbers do not automatically establish a correct explanation.

### Speaker notes

The motivation is confirmation bias in economic claims: a reader may accept a persuasive explanation without checking the underlying measures, dates or arithmetic. We want to make those assumptions visible.

The application separates what was asserted, what official observations support, and what a statistical analysis contributes. It does not measure a person’s intelligence, political beliefs or credibility. Reducing confirmation bias remains an **unmeasured research hypothesis**; we have not run a user study showing that outcome.

The scope is deliberately bounded. “Single claim” is still the live UI entry point, but it now handles one person’s argument. Multi-speaker discussion and screenshot understanding remain demos or future work.

**Visual:** one argument branching into “source-linked statements,” “numerical evidence,” and “relationship context.”

**Sources:** [requirements and audience][srs], [current argument flow][flow].

---

## Slide 2 — MS3 connected and operationalized the evidence pipeline

### On the slide

| Area | MS2 / pre-Jev foundation | MS3 progress |
|---|---|---|
| Input | One bounded quantitative claim | Source-linked argument and independent subclaims |
| Interpretation | Reviewed deterministic grounding | Hosted Jev choices, context resolution and typed compilation |
| Numerical evidence | FRED observations and deterministic verification | Same evidence engine reused independently for each eligible statement |
| Relationships | No live argument relationship assessment | Asserted links and factual prerequisite gates |
| Statistical context | Separate research prototype | Reproducible ERE package → frozen service → guarded API/UI attachment |
| Delivery | Local Compose and evidence interface | Cloud Run, private Chroma, Firebase access, Vertex ERE workflow |
| Operations | Existing tests and service logging | Jev usage/timing, ERE states, cloud trace, expanded contract and CI checks |

### Speaker notes

We did not replace the whole system. We reused the indexed FRED catalog, retrieval infrastructure, trained MiniLM reranker, numerical verifier and inspectable evidence UI.

The main progression was from a single interpreted claim to a coordinated argument workflow, then from a scientific notebook to a reproducible and separately served report, and finally to cloud deployment with access control and operational evidence.

The selected MiniLM training and sentence-based chunking already existed in October. They should appear as the inherited trained component and data foundation, not as new November training accomplishments. The Jev model is hosted and pretrained; we designed and evaluated its questions and integration.

**Timeline for a backup strip:** October 15 catalog → October 16 chunking → October 17–18 model experiments and reranker activation → November 4 argument integration → November 6 ERE integration → November 9 pipeline run → November 10–11 cloud integration/evidence → November 12 CI repair. Commit dates and execution dates are distinct.

**Sources:** [MS2 architecture][ms2arch], [selected reranker record][ranking], [argument integration][argreview], [ERE application evidence][ere3], [cloud record][cloud], [tests][tests].

---

## Slide 3 — Local architecture: separate responsibilities, connected by contracts

### On the slide

```mermaid
flowchart LR
    User["Browser: React / TypeScript"] --> Web["Web container: Nginx<br/>host 5175"]
    Web --> API["Analysis API<br/>host 8002 / internal 8000"]
    API <--> Jev["Hosted Jev<br/>structured interpretation"]
    API --> RAG["RAG API<br/>host / internal 8001"]
    RAG --> Chroma["Chroma<br/>internal 8000 only"]
    Catalog["Pinned FRED metadata"] --> ETL["One-off ingestion<br/>clean, chunk, embed"]
    ETL --> Chroma
    API <--> FRED["FRED<br/>dated observations"]
    API --> ERE["Optional ERE service<br/>internal 8003 only"]
    Bundle["Validated frozen report"] --> ERE
    API --> Results["Independent facts + gates<br/>+ optional statistical context"]
    Results --> Web
```

- Startup order: **Chroma healthy → ingestion complete → RAG ready → API healthy → web**.
- Only Chroma mounts its database volume.
- Shared contracts are a package used by components, not a separate network service.
- Provider keys remain in the backend.

### Speaker notes

RAG identifies candidate economic measures. The API controls interpretation, eligibility, observation acquisition and verification. The web client renders the returned evidence and checks response consistency.

The optional ERE container loads a validated report read-only. It has no Jev/FRED keys and does not fit a model during a request. A report failure preserves completed factual results.

Local Compose and cloud have different routing and model configuration. The local reranker defaults to active when the selected weights are available; missing weights produce explicit retrieval fallback. Cloud reranking was off in the deployment record.

**Sources:** [Compose][compose], [current architecture][arch], [startup runbook][startup], [contracts][contracts].

---

## Slide 4 — Data: three pipelines with different purposes

### On the slide

| Data pipeline | Contents | Where and why |
|---|---|---|
| Retrieval metadata | 1,000 FRED series; titles, notes, units, frequency, adjustment and coverage | Git catalog → 1,288 Chroma chunks and embeddings; discover the right measure |
| Factual observations | Exact dated values required by the interpreted claim | Fetched from FRED during analysis; calculate and show provenance |
| ERE histories | Seven monthly series, January 2000–September 2025 | Frozen snapshot → offline statistical fitting → immutable serving bundle |

**Versioning:** Git identities and integrity checks + DVC Chroma snapshots + separately identified model and ERE artifacts.

### Speaker notes

Chroma stores descriptions and embeddings, not numerical histories. An embedding helps find what a series means; it is not a reliable representation of its exact values. Values are fetched when needed so the response can show explicit observations, dates, units and acquisition provenance.

“Live” means acquired at request time. It does not mean the application recovered an unrevised historical release. FRED data can be revised. The reference date interprets phrases such as “last month”; the acquisition vintage identifies the data request.

The catalog is pinned as `fred-popular-1000-2026-10-15` and acquired through an explicit refresh operation, not on startup. Collection identity changes with catalog, encoder and document/chunk-policy fingerprints.

DVC recovery has specific evidence boundaries: the October 19 GCS restoration succeeded for its committed Chroma snapshot. A larger November 4 candidate set was recovered through an isolated **local filesystem remote**; its GCS publication was not established. Do not present these as a single newly completed cloud recovery.

**Sources:** [data inventory][inventory], [data versioning][data], [data card][datacard], [restore runbook][restore].

---

## Slide 5 — RAG: retrieve meaning, then verify the interpretation

### On the slide

```mermaid
flowchart LR
    Q["Resolved statement"] --> Rules["Exact ID / reviewed alias"]
    Q --> Encoder["Frozen EmbeddingGemma query encoding"]
    Encoder --> Search["Chroma HNSW<br/>cosine distance"]
    Rules --> Candidates["Distinct candidate series"]
    Search --> Candidates
    Candidates --> Rerank["Optional trained MiniLM<br/>rerank first five"]
    Rerank --> Choices["Jev source choice<br/>then calculation choice"]
    Choices --> Compiler["Typed compiler<br/>eligibility checks"]
    Compiler --> Numeric["FRED values → deterministic verdict"]
```

- Encoder: `google/embeddinggemma-2`, pinned revision.
- Similarity: **cosine distance**, with smaller distance closer.
- Reranker: fine-tuned `cross-encoder/ms-marco-MiniLM-L6-v2`.
- Cosine distances, rule markers and reranker logits are **not truth probabilities**.

### Speaker notes

The encoder is frozen. The separately trained cross-encoder scores query/metadata pairs and reorders a candidate list. It does not compute a claim’s factual verdict.

Training used 1,430 positive queries with one positive and four hard negatives each: 7,150 pairs, three epochs, seed 42 and learning rate 2e-5. The selected checkpoint remains unchanged by the Jev integration.

Every retrieved series retains its metadata and original distance. Exact identifiers and reviewed aliases keep priority. The later policy also preserves explicit real-versus-nominal dollar meaning when appropriate alternatives exist.

Jev makes source and calculation choices in actual sequential calls. The compiler validates those choices against supported units, dates, operations and retrieved sources. A highly ranked candidate cannot authorize an unsupported interpretation by itself.

**Sources:** [RAG component][rag], [model experiments][models], [active ranking policy][ranking], [argument flow][flow].

---

## Slide 6 — Retrieval experiments: useful gains with visible regressions

### On the slide

**Historical October 18 evaluation: correct top-ranked series**

| Evaluation group | n | Retrieval baseline | Selected reranker + runtime policy |
|---|---:|---:|---:|
| Authored challenge | 72 | 31 | 45 |
| Team golden retrieval cases | 131 | 64 | 72 |
| Official release excerpts | 21 | 8 | 7 |
| Same excerpts with context | 21 | 9 | 8 |
| New diagnostic queries | 28 | 17 | 24 |
| Exact-ID / reviewed-alias controls | 6 | 6 | 6 |

**Conclusion:** keep the reranker as a bounded ranking aid; do not infer universal improvement or improved factual accuracy.

### Speaker notes

The trained reranker improved the authored challenge and team golden cases, while slightly regressing on the small official-text sample. Recall@5 did not change because the candidate set did not change. The 28 diagnostics informed the updated policy and are development cases; the official/context rows reuse the same excerpts. These rows should not be pooled into one “overall accuracy.”

For the TA’s chunking question, the actual policy repeats metadata headers and splits long notes at sentence boundaries, targeting 120 words of notes with one-sentence overlap. Short descriptions remain one chunk. The corpus has 1,288 chunks for 1,000 series; 131 series have multiple chunks.

We have functional ingestion/retrieval evidence, **not a controlled chunking-versus-no-chunking quality result**. Comparing whole text with 80/120/200-word policies remains a useful future experiment. We should not convert the TA’s example of roughly 70-word texts into a measured corpus statistic.

**Visual:** use this compact table, or the [historical retrieval comparison plot][retrievalplot] with its original date and evaluation labels.

**Sources:** [ranking recheck][ranking], [model evaluation and caveats][models], [chunking policy][chunkpolicy], [data inventory][inventory].

---

## Slide 7 — Jev: source-linked extraction connected to deterministic evidence

### On the slide

1. Extract zero to six statements and their source spans.
2. Identify statement attributes and asserted premise/conclusion relationships.
3. Resolve shared subjects and dates from the original argument.
4. Retrieve candidate series; choose source fields, then calculation fields.
5. Compile typed checks; verify each eligible statement independently.
6. Record factual gates; request ERE context only for an exact compatible passed gate.

**Contract progression:** 0.8.0 single-claim foundation → 0.9.0 argument results → 0.10.0 optional ERE envelopes.

### Speaker notes

The difficult integration work is preserving meaning across stages. A clause may inherit a subject or date from another clause. The system records original source spans and context edits rather than silently replacing the submitted argument.

A hypothetical or future statement can remain visible in the graph while being skipped for historical verification. Ambiguity, missing evidence and unsupported meaning remain explicit. One failed claim does not erase another claim’s completed result.

Relationship gates are prerequisite checks: passed, failed, unresolved or unsupported. Passing them does not prove logical validity, causation or explanatory strength. The bounded graph is ASPIC+-inspired representation, not an implemented general argumentation proof system.

The backend schema is the authority. Exported JSON schemas, generated TypeScript and browser runtime guards changed together. The UI now presents the parent argument, selectable claims, evidence and a separate statistical-context panel.

**Sources:** [argument flow][flow], [refined extraction experiments][arguments], [shared contracts][contracts], [web component][web], [integration deep dive](JEV_ERE_MS3_SUMMARY.md).

---

## Slide 8 — Jev experiments: evaluate meaning before arithmetic

### On the slide

| Question | Recorded result | Interpretation |
|---|---|---|
| Did refined extraction improve the original ordinary graphs? | **33/49 → 47/49** | Better source/relationship extraction on reused cases |
| Did it transfer to reserved edge arguments? | **16/19** exact graphs, plus correctly handled overflow | Meaningful remaining relationship/span errors |
| Were reserved native schemas correct? | Jev **27/29** supported, **31/33** all outcomes; old grounder **24/29**, **28/33** on same inputs | Improved this authored reserved set |
| Did the whole reserved argument match? | **15/19** graph + all schemas | Stricter than counting individual fields |
| Did independent arithmetic agree for eligible saved schemas? | **144/144** | Conditional numerical validation, not language accuracy |

### Speaker notes

We tested alternatives rather than assuming a larger prompt or more calls would help. An extra relationship-review call reduced original graph accuracy to 45/49. A richer single-claim prompt also regressed on the old golden set. Focused sequential choices were retained.

The graph experiment used 30 development edge cases and 20 reserved cases, including overflow. These are related authored examples, not an independently sampled natural-language benchmark. A repeat got the same aggregate 47/49 score but different failing details.

The live FRED handoff reused saved Jev schemas; it made no new Jev calls. Of 210 statements from 112 argument inputs, 144 were executable, 29 abstained and 37 were skipped. Independent fraction arithmetic agreed with the verifier for all 144: 84 supported, 58 refuted and two insufficient-evidence outcomes caused by conflicting alternatives. Those outcomes are not 144 demonstrations of correct extraction.

A later 12-case natural-language probe measured Jev plus reviewed metric conventions at **12/12 total outcomes**, versus the old grounder’s **6/12** on the same candidate inputs. Supported meanings were **10/10 versus 4/10**; both handled the two required abstentions correctly. This was a new authored regression probe, not an untouched final holdout.

**Sources:** [argument experiments][arguments], [natural metric supplement][natural], [saved-schema FRED handoff][handoff], [additional Jev comparisons](JEV_ERE_MS3_SUMMARY.md).


## Slide 9 — ERE: turn the research prototype into a reproducible service

### On the slide

```mermaid
flowchart LR
    Hist["Frozen monthly histories"] --> Fit["Offline scientific package<br/>transform, select lags, eliminate blocks"]
    Fit --> Report["Profile + report + hash manifest"]
    Report --> Serve["Lightweight frozen-report service"]
    Facts["Independent factual results"] --> Gate["Passed prerequisite gate"]
    Gate --> Map["Exact metric / date mapping"]
    Map --> Serve
    Serve --> Panel["Separate statistical context<br/>relationship remains unassessed"]
```

- Reused the existing statistical prototype; packaged it into testable modules and immutable artifacts.
- Seven histories, **309 monthly rows each**; **302 common fitting rows**.
- Selected **3 lags**; CPI, oil and retail-sales blocks removed by BIC.
- Result: **in-sample predictor-selection context**.

### Speaker notes

The ERE work has three integration stages. First, validate and freeze source histories, make feature/selection logic reproducible and compare the packaged result with the notebook on the same snapshot. Second, load the finished report through a lightweight service that verifies hashes and internal consistency. Third, map verified application checks to that profile and render the response without changing factual results.

The statistical model is a single-equation dynamic regression of unemployment level on its own lags and predictor lags. It is not a full vector autoregression. ADF-based transformation checks, a common sample, lag selection and whole-predictor-block elimination make the procedure explicit.

The supported application profile is narrow: an explicit adjacent-month **CPIAUCSL percentage change**, followed by a **UNRATE level comparison**, within the fitted period. Ordinary year-over-year inflation is a different metric and does not match.

The model is fitted in-sample. No held-out forecast, calibrated uncertainty or causal effect is established. “CPI not retained” describes this model-selection result; it is not proof that inflation cannot affect unemployment.

**Sources:** [stage 1 scientific evidence][ere1], [stage 2 service evidence][ere2], [stage 3 integration][ere3], [ERE service][ereservice], [exact mapping implementation][eremap].

---

## Slide 10 — One recorded argument through the entire local system

### On the slide

**Input recorded November 6**

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

| Stage | Recorded outcome |
|---|---|
| Extraction and retrieval | Two source-linked statements; CPIAUCSL and UNRATE candidates |
| CPI calculation | `(257.042 − 255.802) / 255.802 × 100 ≈ 0.48475%` |
| Unemployment calculation | `11.0 − 13.2 = −2.2 percentage points` |
| Factual outcomes | Both statements **SUPPORTED** |
| Relationship gate | Factual prerequisites **passed** |
| ERE context | 302 fitting rows, 3 lags; CPI block **not retained** |
| Relationship assessment | **Not assessed**; no causal conclusion |

### Speaker notes

The first clause names an exact series, percentage change, threshold and two months. The second names unemployment and a decrease. Retrieval identifies series metadata; Jev and the compiler express the operations; FRED supplies observations; deterministic arithmetic tests the statements.

Both facts pass, allowing the adapter to examine the relationship’s exact metrics and window. It matches the supported ERE profile, so the API requests the frozen report and the browser presents it separately.

The report was fitted over August 2000–September 2025. A 2020 claim is being given retrospective context using a sample that includes later years. This is not a forecast made with only information available in June 2020.

The choice of exact series IDs makes this a clear integration demonstration, not a test of difficult natural-language retrieval. The natural-language quality experiments are separate.

**Demo visual:** show the claims and calculation first, then the Statistical context panel from the [recorded local browser screenshot][ereimage]. Use separate crops for readability and omit identifiers containing names. Keep the original evidence image unchanged.

**Backup contrast:** the earlier [failed-gate argument][argreview] refuted an inflation premise while independently supporting its unemployment conclusion. The failed relationship gate did not erase the supported conclusion.

**Sources:** [actual HTTP response][ereresponse], [browser integration evidence][ere3], [frozen selection report][erereport].

---

## Slide 11 — Cloud architecture: authenticated access and private downstream services

### On the slide

```mermaid
flowchart TD
    Browser["Browser on Firebase Hosting"] --> Login["Firebase Google sign-in"]
    Login --> Token["Firebase user ID token"]
    Token --> API["Cloud Run API<br/>JWT verification + email allowlist"]
    Browser -. "runtime app-config.json" .-> API
    API --> Jev["Jev / FRED<br/>keys in Secret Manager"]
    API -- "service identity token" --> RAG["Private Cloud Run RAG<br/>baked embedding model"]
    RAG -- "VPC access" --> Chroma["Private Chroma VM<br/>persistent disk"]
    API -- "service identity token" --> ERE["Private Cloud Run ERE"]
    GCS["Promoted frozen GCS bundle"] --> ERE
    Ingest["Cloud Run ingestion job"] --> Chroma
    Catalog["Pinned metadata in image"] --> Ingest
```

**November 11 evidence:** hosted sign-in/readiness, protected API routes, deployed services and one successful live factual analysis.

### Speaker notes

Cloud deployment is implemented, so it should no longer appear as an entirely future MS3 task.

The browser calls the API directly using runtime configuration. Firebase Hosting’s rewrite timeout is shorter than the application’s analysis budget, so the cloud route differs from the local Nginx proxy.

Two kinds of identity are involved. The API verifies a signed-in user’s Firebase token and verified Google email against an allowlist. Separately, it obtains Google service identity tokens for the private RAG and ERE services. User tokens are not forwarded downstream.

Chroma has no application authentication of its own. It is behind a private VM address, VPC/firewall restrictions and a separate persistent disk. RAG owns retrieval; the API does not query Chroma directly.

The recorded cloud deployment has **MiniLM reranking off** because trained weights were not packaged there. The hosted screenshot establishes sign-in and readiness; the actual returned verdict is recorded in the API response, not that screenshot.

**Sources:** [cloud deployment record][cloud], [auth stack][authcloud], [web stack][webcloud], [RAG stack][ragcloud], [data stack][datacloud], [API stack][apicloud].

---

## Slide 12 — Vertex AI: reproducible ERE bundle production

### On the slide

```mermaid
flowchart LR
    Trigger["Explicit trigger<br/>Scheduler defaults paused"] --> Snapshot["snapshot<br/>FRED → frozen histories"]
    Snapshot --> Select["select<br/>offline scientific package"]
    Select --> Validate["validate<br/>serving loader + hashes"]
    Validate --> GCS["Immutable run directory in GCS"]
    GCS --> Promote["Explicit bundleRun promotion"]
    Promote --> Service["New ERE service revision"]
```

- Recorded run: **snapshot, select and validate all succeeded** on November 9.
- Reviewed in the November 11 cloud evidence.
- Same selected lag order and removed predictor set as the local report.
- Pipeline success and promotion are separate operations.

### Speaker notes

The cloud workflow reuses the scientific package rather than maintaining a separate cloud-only algorithm. Snapshot acquisition needs FRED credentials; selection runs from the frozen input; validation uses the same bundle rules as serving.

The report’s BIC differs from the local value only in the last floating-point digits: 470.45021472689746 versus 470.45021472689757. The exact-equality indicator is false and informational. We should say the selection decisions match, not claim byte-for-byte numerical identity between environments.

The successful pipeline produced a bundle and the ERE service logged its load after explicit promotion. That record does not include a cloud ERE diagnostic request.

This is an automated **ERE bundle-production workflow**. It does not demonstrate a cloud MiniLM training run, W&B experiment tracking, held-out forecasting or unattended monthly retraining. Scheduler is paused by default, and successful runs do not automatically replace the served model.

**Visual:** [actual Vertex pipeline console capture][pipelineimage].

**Sources:** [pipeline operation][vertex], [recorded pipeline JSON][pipelinejson], [cloud evidence][cloud].

---

## Slide 13 — Evaluation and testing cover different failure boundaries

### On the slide

| Layer | Dated evidence | What it supports |
|---|---|---|
| Language/model quality | Retrieval and Jev comparison tables | Measured behavior on named datasets |
| Numerical correctness | November 4: 144 eligible saved schemas, independent arithmetic agreement | Correct calculation conditional on compiled interpretation |
| Scientific reproduction | November 6: notebook/package parity on same snapshot; 43 scientific tests | Reproducible implementation of the selected method |
| Application integration | November 6: 3,664 API tests; real local Jev/FRED/ERE browser run | Regression checks plus one live integrated path |
| Cloud operation | November 11: authenticated FRED-backed API verdict and correlated trace | Dated deployed functionality |
| Latest CI repair checks | November 12: 174 registered files; 108 frontend tests; 20 browser and 6 integration checks | Recorded local validation of the repair |

### Speaker notes

These counts must not be added together as one accuracy score. Some suites overlap, and many use controlled fixtures. A fixture proves a boundary under its test inputs; it does not prove a provider is live.

The November 12 repair followed a GitHub run where data-integrity and frontend-security failed. Four already committed cloud JSON records were missing from the integrity registry. The runtime image also needed package fixes. We registered the evidence and patched the image without disabling either gate or adding an advisory exception.

The recorded repair validation passed integrity, frontend, browser and isolated integration checks. The pinned image scan reported zero high/critical findings. This does not establish a later green GitHub run or a fresh live deployment.

A numerical code-coverage percentage is not established by these records. The test counts demonstrate executed checks at named checkpoints, not a claim of complete coverage or production accuracy.

**Sources:** [test guide and November 12 repair][tests], [November 4 integration review][argreview], [ERE scientific evidence][ere1], [ERE live integration][ere3], [CI workflow][ci].

---

## Slide 14 — Monitoring: explain a request across services

### On the slide

**Recorded cloud request: one unemployment claim, November 11**

| Observation | Recorded value |
|---|---:|
| Authenticated analysis HTTP duration | About 1.6 s |
| API request event | 1,476 ms |
| Argument orchestration event | 1,469 ms |
| RAG search/request | 183 ms |
| Correlated log entries | 11 |
| Jev stages | 5 extraction + source + calculation |

- JSON logs, request correlation, provider stages, token/call usage and explicit error states.
- Liveness is separate from dependency readiness.
- Time/call budgets bound expensive or failing work.

### Speaker notes

The same request ID connects API and RAG logs. Structured fields show which stage ran, how long it took, which model/policy was used, and whether retrieval reranking or ERE attachment succeeded, fell back or was unavailable.

The trace is one measured request, not a p95 estimate or a load test. The readiness call took 50.8 seconds in a recorded cold-start observation. We need multiple requests and load conditions before claiming service-level performance.

Jev execution is bounded by three concurrent sessions per API process, 64 calls per analysis and a 180-second session budget. The overall pipeline has a 300-second budget; the API and browser allow 310 and 330 seconds. FRED has a 256-attempt cap. Optional ERE attachment shares a 10-second budget within the pipeline deadline.

RAG query text is logged as hashes/lengths; argument completion logs contain identifiers, counts and timing. These operational events do not include raw prompts or credentials. ERE emits bundle identity and completion status; its specific completion event does not include duration, while generic request logs do. The recorded cloud trace contains API/RAG activity and no ERE exchange.

Cloud Logging and built-in Cloud Run metrics are available. Custom dashboards, alerts and automated model-quality/drift monitoring are unfinished.

**Sources:** [recorded trace][trace], [cloud monitoring evidence][cloud], [argument execution limits][flow], [API component][api].

---

## Slide 15 — What did not work, and what changed

### On the slide

| Challenge | Evidence or failure | Decision |
|---|---|---|
| High template scores hid weak transfer | Tuned retriever reached 99.3% template top-1, but 14.3% on official excerpts | Retain existing encoder; use the selected reranker conservatively |
| More prompt content/calls did not guarantee better meaning | Richer grounding prompt and extra relationship review regressed | Keep focused stages and score meaning separately |
| “Inflation” did not identify the ERE metric | YoY inflation differs from adjacent-month CPI growth | Exact typed mapping with visible unsupported states |
| Cloud model startup and memory | Runtime downloads/rate limits; earlier 4 GiB ingestion failure | Bake frozen encoder into image; ingestion default increased to 8 GiB |
| CI found integrity/security gaps | Missing registry entries and image vulnerabilities | Register existing evidence and patch dependencies; keep gates enabled |

### Speaker notes

A key lesson is that correct arithmetic cannot rescue an incorrect interpretation. We therefore evaluated retrieval, source selection, calculation meaning and numerical execution separately.

Another lesson is that operational reproducibility involves more than a working notebook. We needed immutable inputs, a validated report format, a service with narrow responsibilities, typed adapters and independent evidence displays.

Cloud changes have tradeoffs. Baking the model increases image size and avoids runtime downloads, but we have not measured a controlled before/after cold-start improvement. Increasing ingestion memory addressed a recorded constraint; it is not a general performance benchmark.

**Sources:** [model experiments][models], [Jev experiment summary](JEV_ERE_MS3_SUMMARY.md), [ERE integration][ere3], [RAG cloud guide][ragcloud], [data cloud guide][datacloud], [CI repair][tests].

---

## Slide 16 — Next steps begin from the implemented MS3 system

### On the slide

1. **Complete training evidence:** tracked MiniLM experiment, reproducible cloud training run and explicit model packaging/activation decision.
2. **Strengthen evaluation:** independently reviewed natural arguments; frozen golden expansion; report errors, abstention and uncertainty by stage.
3. **Evaluate ERE beyond in-sample selection:** temporal holdout, baselines, forecast uncertainty and profile coverage.
4. **Close operational gaps:** cloud ERE diagnostic trace, independent artifact recovery, dashboards/alerts and load testing.
5. **Extend functionality only with evidence:** grounded explanation and broader agents remain proposed.

### Speaker notes

We already have trained-model research, golden data, an argument-processing workflow, cloud services and a Vertex ERE pipeline. The next steps are to close their evidence and operational gaps.

The remaining course training requirements should be explicit: a hosted pretrained model and an ERE pipeline do not establish tracked MiniLM training. Likewise, a running report service does not establish a tested cloud ERE request.

Support/refute/arbiter agents, arbitrary discussion, screenshot understanding and saved analysis history are not completed live features. Their scaffolds or demo screens should not appear as MS3 achievements.

**Closing:** “MS3 connected language interpretation, independently checked facts, reproducible statistical context and cloud operation. The evidence shows which parts work under recorded conditions and gives us specific next experiments.”

**Sources:** [official MS3 assignment][course], [cloud limits][cloud], [research/model evidence][models], [agent status][agents], [maintained architecture][arch].

---

## Appendix A — Technical walkthrough and interfaces

### Full request sequence

```mermaid
sequenceDiagram
    participant U as Browser
    participant A as Analysis API
    participant J as Jev
    participant R as RAG
    participant C as Chroma
    participant F as FRED
    participant E as Frozen ERE service
    U->>A: single_claim text + reference context
    A->>J: Count, source spans, attributes, asserted relationships
    J-->>A: Bounded source-linked graph
    loop Each extracted statement
        A->>J: Resolve explicit shared subject/date context if needed
        A->>R: Resolved query and source-explicit candidates
        R->>C: Exact / alias / semantic metadata retrieval
        C-->>R: Candidate metadata and distances
        Note over R: Optional MiniLM reranking
        R-->>A: Distinct series + ranking provenance
        A->>J: Source choice, then calculation choice
        J-->>A: Structured selections
        Note over A: Typed compilation and eligibility checks
        alt Executable historical claim
            A->>F: Exact required observations
            F-->>A: Dated values and vintage provenance
            Note over A: Deterministic calculation and per-claim verdict
        else Unsupported, ambiguous or nonhistorical
            Note over A: Preserve statement and explicit skip/abstention
        end
    end
    Note over A: Evaluate factual prerequisites independently
    opt Passed gate + exact supported ERE metric/window
        A->>E: Typed diagnostic request
        E-->>A: Frozen report context or explicit unavailable/error
    end
    A-->>U: Argument, independent facts, gates, optional ERE envelopes
    Note over U: Runtime validation and inspectable evidence
```

### Main interfaces and ownership

| Interface or package | Responsibility |
|---|---|
| `POST /api/v1/analyze` | Live single-person argument analysis; discussion mode is not implemented |
| `GET /api/v1/health` | Process liveness; not proof of provider readiness |
| `GET /api/v1/ready` | Small dependency-backed live readiness path |
| `GET /api/v1/examples` | Example inputs; authenticated in cloud configuration |
| RAG `/search` and `/ready` | Metadata candidates and index/model readiness |
| Internal ERE service | Frozen report readiness and compatible diagnostic retrieval |
| `packages/contracts` | Canonical Python models, schema export, generated frontend compatibility |
| `ml/src/antagonist_ml/inference` | Extraction prompts, context and typed interpretation logic |
| `ml/src/antagonist_ml/ere` | Offline scientific acquisition, transformation, selection and reports |
| `services/api` | Authentication, provider clients, orchestration, verification and gates |
| `apps/web` | Argument workspace, evidence and runtime response guards |

A claim’s ERE attachment is a typed envelope with explicit availability/status, profile/run identity and interpretation limits. It is optional in contract 0.10.0. The browser must reject inconsistent associations rather than attaching a report to unrelated statements.

The factual gate supports bounded relationship forms. Unsupported OR/conditional or otherwise unhandled structures do not silently become supported conjunctions. Failed or unresolved prerequisites block statistical context while preserving all completed individual results.

Sources: [contracts][contracts], [flow][flow], [API][api], [RAG][rag], [ERE][ereservice].


## Appendix B — Model inventory and additional experiment results

### Which model does what?

| Component | Training/status | Runtime role | What it cannot establish |
|---|---|---|---|
| EmbeddingGemma-2 | Frozen pretrained encoder; revision `914f7f89142e33e77833254d9c9b90c3cef7303b` | Encode metadata and queries for cosine search | Claim truth |
| Selected MiniLM cross-encoder | Project fine-tuned October 17; selected ID `cross-encoder-16cd8f0835fdc919` | Reorder up to five candidates; active locally with weights, off in recorded cloud deployment | Correct interpretation or factual verdict by itself |
| Jev 1.14.0 | Hosted pretrained model; no project fine-tuning | Source-linked graph and structured semantic choices | Authoritative observations, causality or calibrated correctness |
| ERE dynamic regression | Fitted offline from a frozen seven-series snapshot | Serve reproducible predictor-selection context | Evaluated future forecasts, causal effects or quantified uncertainty |
| Alternative tuned retriever and extraction/eligibility classifiers | Research comparisons, not adopted | No production role | Deployed model quality |
| Older logistic series selector and verdict tree | Retired October 18 | No current production role | MS3 trained-component completion |

The encoder and reranker are different models. RAG’s original cosine distance remains separate from the reranker’s logit and policy version. The immutable selected-checkpoint manifest retains its original ranking-policy identity; the later real/nominal guard changed runtime policy, not weights.

The locked CPU reranker environment also has a real short training smoke: four queries, 20 pairs and six steps, with a separate diagnostic artifact and network-off replay. This is useful environment evidence; it is not a new full 1,430-query training run or a cloud training/W&B run.

### Training and evaluation data

| Dataset | Size and origin | Correct interpretation |
|---|---|---|
| Generated catalog examples | 3,000, three per series; no observations fetched | Metadata templates, not 3,000 observed-truth labels |
| Retrieval development corpus | 2,838 rows: 1,800 train / 494 validation / 544 test; 200 selected series | Training and controlled wording evaluation |
| Actual selected reranker training subset | 1,430 answerable queries / 7,150 pairs | Subset used for the selected training recipe |
| Housing family | 94 IDs excluded from supervised examples and negatives | A family holdout within this experimental design |
| Golden claims | 174 team-authored cases: 75 supported, 70 refuted, 18 no conclusion, 11 out of scope | Reused regression material, not an untouched final benchmark |
| Authored challenge | 112 cases, 72 answerable retrieval cases | Agent-authored language and ambiguity challenge |
| Official prose | 24 excerpts from four BLS/BEA releases; 21 single-target retrieval examples | Real source language, convenience sampled and agent annotated |
| Argument evaluation | Original 50 plus 50 edge inputs; separate natural-language supplement | Source-span, relationship and schema tests with documented development/reserved boundaries |

Repeatedly evaluated examples and copied datasets are not new independent samples. The retrieval experiment also documented 178 of 203 unique test series/date pairs in training and 30 development examples outside pinned coverage. Its results describe wording/family behavior, not temporal generalization.

### Additional model-selection evidence

| Comparison | Recorded result | Decision supported |
|---|---|---|
| Selected reranker versus baseline, challenge | Top-1 43.1% → 62.5%; Recall@5 79.2% unchanged | Useful reordering inside existing candidate coverage |
| Selected reranker versus baseline, golden retrieval subset | Top-1 48.9% → 55.0%; Recall@5 74.8% unchanged | Modest gain on reused authored material |
| Fine-tuned bi-encoder | 99.3% template-test top-1; 14.3% official-excerpt top-1 | Do not select a model using template score alone |
| Classical extraction/eligibility into deterministic verification | 29 numeric verdicts; 15 had wrong interpretations | Correct arithmetic can still check the wrong proposition |
| Neural extraction/eligibility into verification | 18 numeric verdicts; nine had wrong interpretations | This alternative did not earn deployment |

The selected-reranker paired, series-cluster bootstrap intervals for top-1 improvement were +7.9 to +31.9 percentage points on the challenge and −2.9 to +15.3 on golden. The golden interval includes no gain. These are descriptive convenience-sample estimates, not population guarantees.

### Jev iterations before argument integration

| Experiment | Recorded observation | What changed or was learned |
|---|---|---|
| Initial 30 original / 30 paraphrase comparison | Original: old grounder 30/30, Jev 24/30; paraphrases: old 12/30, Jev 23/30 | Jev improved the tested paraphrases while losing some original cases |
| Grounding v2 → v3 | Golden native-schema outcomes 90/174 → 140/174; old grounder 173/174 | Improved structured choices; old regression set still favored the old grounder |
| Catalog exact-ID sweep | 736/1,000 → 978/1,000 | Broader identifier grounding, not universal natural-language understanding |
| Richer v4 prompt | Golden 128/174, below v3’s 140/174 | Retain layer separation rather than the richer prompt |
| Refined argument graph | 93/98 ordinary graphs exact across original + edge sets; two overflows handled | Includes ten no-proposition inputs and reused/development cases |
| Selected edge schemas | 60/62 supported and 78/80 total | Aggregate includes development; reserved results are shown separately on slide 8 |
| Final edge + natural metric outcomes | 70/72 supported and 90/92 total, versus old 60/72 and 80/92 on the same inputs | Useful regression improvements; no untouched final holdout |

These denominators measure different tasks and must not be averaged together. “Exact graph” includes spans, statement attributes and links; schema correctness concerns executable meaning; arithmetic agreement begins after that meaning is already supplied.

Sources: [model research][models], [reranker release][ranking], [training environment][training], [data inventory][inventory], [Jev v1][jev1], [v2][jev2], [v3][jev3], [v4][jev4], [argument experiments][arguments], [natural metrics][natural].

---

## Appendix C — ERE method, integration changes and scientific limits

### What was integrated

The starting point was an existing research notebook. The contribution was to make its procedure inspectable, reproducible and compatible with the live application:

1. Validate FRED histories and acquisition provenance; freeze raw input files with hashes.
2. Move transformations, common-sample construction, lag selection and block elimination into the scientific package.
3. Record parameters, selected features, BIC values, coefficients and sample identity.
4. Compare notebook and packaged execution on the **same newly frozen snapshot**.
5. Produce immutable `manifest.json`, `profile.json` and `report.json` artifacts.
6. Load those artifacts through a lightweight internal service without scientific fitting or provider calls at request time.
7. Map exact compiled application checks to a supported profile.
8. Carry the result through contract 0.10.0, API error/budget handling and a separate browser evidence panel.
9. Reuse the scientific package in the cloud snapshot/select/validate workflow.

This does not claim invention of the original method or recovery of the notebook’s original uncommitted data vintage. The configured profile remains `experimental_not_released`; application integration and report serving do not establish independent scientific acceptance or general-purpose model coverage.

### Selected profile

| Role | Series | Transformation in the pilot |
|---|---|---|
| Target | UNRATE | Level |
| Focal predictor | CPIAUCSL | Monthly percentage change |
| Control | INDPRO | Monthly percentage change |
| Control | FEDFUNDS | Level |
| Control | RSAFS | Monthly percentage change |
| Control | BUSLOANS | Monthly percentage change |
| Control | MCOILWTICO | Level |

The procedure uses an ADF test with constant, AIC lag selection and α = 0.05. A series with p ≥ 0.05 is transformed once to monthly percentage change and tested again; if p remains ≥ 0.05, the run is rejected. Candidate lag orders are one through six and are compared on the same 302-row sample, after transformation and maximum-lag warmup.

The dynamic regression includes target lags and lagged predictors. Target lags remain throughout elimination. A predictor’s entire lag block is removed only when BIC strictly improves.

| Step in reviewed local selection | BIC |
|---|---:|
| Selected three-lag model before block removal | 505.47714581931115 |
| Remove CPI block | 489.25831184128856 |
| Remove oil block | 473.0737320708672 |
| Remove retail-sales block | 470.45021472689757 |

Retained predictor blocks: industrial production, policy rate and business loans. The same-snapshot notebook/package comparison recorded zero differences in coefficients, lag BIC and removal BIC. That validates implementation parity under these inputs; it is not held-out predictive validation.

### Application eligibility and failure handling

The initial adapter requires a passed gate with one premise and one conclusion, exact supported monthly metrics and an in-sample window. CPI must be adjacent-month percentage growth and unemployment must be a supported monthly level comparison. Unsupported alternatives, incompatible magnitude/comparison forms, daily windows and unresolved meaning do not enter this profile.

A real integration failure exposed a signed-metric mapping issue: a falling conclusion represented with `direction: -1` initially failed matching. The adapter and browser consistency checks were corrected and regression tested. This demonstrates why a matching series ID alone is insufficient; metric semantics must survive the complete contract path.

Equivalent diagnostic requests can share one retrieval within an analysis, with response identifiers rebound to the appropriate relationship. ERE receives a shared bounded budget. Missing configuration, unsupported mapping, invalid artifacts, HTTP failure and timeout have explicit outcomes; none rewrites the factual verdicts.

Even a completed diagnostic retains `not_assessed` relationship assessment and limits equivalent to in-sample, context only, causation not established and uncertainty not evaluated. This is the central scientific boundary to explain during questions.

Sources: [scientific evidence][ere1], [service evidence][ere2], [integration evidence][ere3], [selection report][erereport], [exact mapping][eremap], [pilot configuration][ereconfig].

---

## Appendix D — Data provenance and recovery details

### Metadata indexing

The pinned catalog contains 502 monthly, 190 quarterly, 159 daily, 83 annual, 64 weekly and two unspecified-frequency series. This catalog breadth does not establish that all natural-language names, arithmetic operations or ERE models are supported.

Cleaning removes HTML, links and selected boilerplate from the indexing representation while preserving the original catalog in Git. Each chunk repeats title, units, frequency and seasonal adjustment. Notes split at sentence boundaries with a 120-word target and one-sentence overlap if it fits; a long sentence is not split just to enforce the target. Empty notes still produce a header chunk.

Ingestion operates in batches of 32 series. A complete collection is reused without writes; partial ingestion resumes missing/incomplete series. Unexpected chunks fail validation. Readiness checks expected chunk identities, not merely a nonzero database count.

### Numerical evidence rules

The production observation client requests original units and parses decimal strings. FRED’s missing-value marker `"."` stays missing. It does not substitute nearby dates or treat missing values as zero. Calendar-year means require complete monthly inputs.

An analysis uses a consistent acquisition vintage, based on the current date in America/Chicago to avoid requesting a FRED “today” ahead of the provider’s local date. A narrow unsupported-ALFRED response can trigger one bounded current-only retry while preserving required provenance checks. Captured observations used in tests are not a runtime fallback if FRED fails.

### What the recovery records establish

| Record | Established | Remaining limitation |
|---|---|---|
| October 19 GCS DVC restore | Empty independent cache/output restored seven files, 12,425,405 bytes; matching hashes; 1,000 series / 1,288 chunks; semantic behavior matched source index | Warm encoder cache, reranker off, no full live-app or cold-machine recovery |
| November 4 local DVC preflight | 265 files / 268 objects across newer index, model and historical-response candidates restored from an isolated filesystem remote; hashes matched | GCS inspection lacked credentials and returned 401; newer remote publication/recovery unverified |
| November 9 pipeline / November 11 record | New ERE bundle created in GCS and loaded after promotion | Not recovery of original local ERE artifacts or publication of the newer DVC candidates |

The committed pointer `data/index-backup.dvc` identifies directory MD5 `42008093737bbe982d1e755c7c496cc6.dir`. The configured `gcs` remote is `gs://dvc-the-antagonist/dvc`; there is no default remote. Encoder and reranker weights are not inside that Chroma snapshot.

The current integrity registry has **174 entries**; the November 6 record had 170. The November 12 local repair record validated all 174. This registry checks small versioned files and DVC-pointer bytes; it does not download remote artifacts or prove bulk-data recovery.

**Practical takeaway:** reproducibility identifies the catalog, chunk policy, encoder, trained weights, interpretation, observation vintage and statistical report separately. That makes changed results explainable.

Sources: [inventory][inventory], [versioning guide][data], [restore procedure][restore], [historical GCS restore receipt][dvcreceipt], [tests][tests].

---

## Appendix E — Demo plan and screenshot inventory

### Recommended 90-second demonstration

| Time | Action | Point to explain |
|---|---|---|
| 0–15 s | Show the two-clause CPI/UNRATE input | One argument, two independently testable statements |
| 15–40 s | Open C1 and C2 evidence | Exact values, percentage versus percentage points, separate verdicts |
| 40–60 s | Show the passed factual gate | Prerequisites are satisfied; relationship is still not proved |
| 60–80 s | Open Statistical context | Frozen report, sample/lag identity, CPI removal and scientific limits |
| 80–90 s | Show one request trace or pipeline image | Reproducible execution and operational visibility |

The recorded local browser evidence is the complete factual-plus-ERE demonstration. The cloud evidence separately demonstrates hosted access, a factual API response and the Vertex workflow. Do not splice them into a claim that a full cloud ERE browser run was recorded.

### Existing assets

| Asset | Use | Label to retain |
|---|---|---|
| [Local argument and ERE panel][ereimage] | Main application walkthrough; use readable crops | Live local Jev/FRED/ERE, November 6 |
| [Selected conclusion evidence][erec2image] | Independent numerical result | Live local browser, November 6 |
| [Earlier argument screenshot][argimage] | Failed premise with separately supported conclusion | Live local browser, November 4 |
| [Initial desktop integration][initialimage] | Argument workspace integration | Live local browser, November 4 |
| [Mobile argument view][mobileimage] | Responsive evidence UI | Recorded-provider replay, November 4 |
| [Hosted sign-in and readiness][cloudimage] | Authentication and configured frontend/backend | Cloud screenshot before claim submission, November 11 |
| [Vertex pipeline console][pipelineimage] | Completed snapshot/select/validate workflow | Run November 9, captured in November 11 record |
| [Cloud analyze response][cloudresponse] | Actual hosted verdict and observations | Live API request, November 11 |
| [Correlated cloud logs][trace] | Request and stage timing | One recorded request, November 11 |
| [MS2 running containers][ms2containers] | Historical local topology comparison | Rendered command output, October 19; not a fresh Docker Desktop screenshot |
| [Retrieval comparison plot][retrievalplot] | Trained-component evidence | Historical October model comparison |

For name-free slides, crop away account headers, avatars and profile identifiers containing names. Do not alter original evidence files. Avoid placing the entire tall ERE screenshot on one slide. Test snapshots under `apps/web/tests` are visual fixtures, not independent live execution evidence.

### Optional fresh demo preparation

These commands are an operator checklist, **not commands executed for this document**. Use the maintained runbooks for credentials and bundle setup. A live demo requires actual Jev/FRED access and an available, validated ERE bundle.

```powershell
# Inspect the local stack and recent logs.
docker compose ps -a
docker compose logs --tail 80 api rag_api ere

# Liveness and full dependency readiness have different meanings.
Invoke-RestMethod http://127.0.0.1:8002/api/v1/health
Invoke-RestMethod http://127.0.0.1:8002/api/v1/ready
```

For startup with ERE enabled, configure `ERE_API_URL=http://ere:8003` and the verified bundle path using the [startup runbook][startup] and [ERE guide][ereservice], then use their Compose commands. Check RAG readiness to establish whether selected reranker weights are available and applied.

If using recorded screenshots during the presentation, identify them as recorded evidence. If a new live run fails, preserve the failure and show the dated recording with its original scope.

---

## Appendix F — Monitoring and evaluation plan

### Implemented signals

| Signal | Diagnostic use |
|---|---|
| Safe `X-Request-ID` / `correlation_id` | Follow one request between API, RAG and ERE |
| HTTP method, path, status and duration | Identify failing routes and slow requests |
| Jev stage/model/duration/cumulative calls and tokens | Separate extraction, source and calculation cost/failure |
| RAG query hash/length, match type, distance, candidate and reranking information | Diagnose retrieval and model availability without logging raw text |
| Argument completion identity, statement/result counts and duration | Check orchestration completion and request shape |
| ERE profile/run/hash and availability/status codes | Identify which frozen report was loaded and why attachment succeeded or failed |
| Liveness versus readiness | Separate a running process from usable dependencies |

The request-ID validation accepts bounded safe values; otherwise a new identifier is generated. Error logging is sanitized. Logs should not expose provider payloads, secret tokens or raw prompts. Cancellation checks occur between provider operations; an in-flight call still depends on its transport timeout. Reranker inference has a bounded lock wait but no hard cancellation of a running inference.

### What to add next

| Evaluation/monitoring need | Proposed measure | Why it matters |
|---|---|---|
| Natural-language meaning | Strict source span, graph, full-schema and interpretation-plus-verdict scores | Field averages can hide a wrong proposition |
| Abstention quality | Wrong acceptance, unnecessary abstention and unsupported-case counts | Coverage must be balanced with unsafe interpretation |
| Retrieval | Top-1, Recall@5, real/nominal and family-specific failures | Ranking gains cannot fix missing candidates |
| ERE evaluation | Temporal holdout, simple baselines, forecast errors and interval coverage | In-sample selection alone cannot establish predictive value |
| Operational performance | p50/p95 latency, timeout/error rate, cold/warm split, concurrency | A single fast trace is not a service-level result |
| Provider usage | Calls/tokens and failed-stage rates per completed analysis | Understand cost and capacity |
| Reliability | Dependency alerts, ERE unavailable rate, reranker fallback rate and recovery drills | Expose degraded modes and restoration gaps |
| Data/model changes | Version-specific quality runs before promotion | Separate revised observations from model or policy changes |

These are **proposed measurements**, not existing dashboard results. Thresholds and release criteria should be chosen and documented before evaluating a new candidate.

Sources: [flow][flow], [API][api], [RAG][rag], [ERE][ereservice], [cloud logs][cloud].

---

## Appendix G — Questions likely to come up

**What is actually new in MS3?**  
Source-linked argument extraction, independent subclaim orchestration, factual gates, typed ERE attachment and UI, reproducible ERE packaging, cloud deployment/authentication, Vertex bundle production and supporting evaluation/monitoring. Catalog ingestion, embeddings, trained reranking and deterministic factual verification were inherited and integrated.

**Did you train Jev?**  
No. Jev is hosted and pretrained. The trained project component is the selected MiniLM reranker; ERE is a separately fitted statistical model.

**Why use Jev if the old grounder did better on the old golden set?**  
The existing golden set reflects reviewed deterministic behavior. Jev adds tested paraphrase handling, source-linked multi-statement extraction and context resolution, but it also makes errors. The choice cannot be justified by claiming it wins every dataset.

**Why store descriptions in Chroma and fetch values separately?**  
Descriptions identify candidate measures. Exact dated numerical values require source observations, units, vintage and deterministic calculations.

**Why not let the top-ranked series decide the answer?**  
Ranking is relevance, not verified meaning. A wrong series can produce perfectly correct arithmetic for the wrong proposition.

**Did chunking improve quality?**  
The repository establishes working sentence-based indexing and retrieval, not a controlled quality improvement over whole documents. A fair ablation remains to be run.

**Does 144/144 mean perfect accuracy?**  
No. It means independent arithmetic agreed for 144 already supplied eligible schemas. Extraction and semantic correctness have different evaluations.

**Can both statements be true without the explanation being established?**  
Yes. Factual gates check prerequisites. The statistical report adds limited model-selection context; neither proves a causal relationship.

**Why does ordinary inflation fail ERE matching?**  
The first profile uses month-to-month CPI percentage growth. A year-over-year inflation rate is a different transformation.

**What if ERE is slow or unavailable?**  
Its bounded optional attachment returns an explicit state. Completed factual results remain intact.

**Is the trained reranker running in the cloud?**  
It was off in the November 11 deployment because the trained weights were absent. Local active-model evidence does not establish cloud inference.

**Is cloud deployment done?**  
Services, hosted sign-in, a real factual API response and the ERE pipeline have dated evidence. Cloud ERE request validation, tracked MiniLM training, operational recovery and dashboards/alerts remain open.

**What should “agents” mean in this presentation?**  
The implemented Jev workflow is a bounded sequence of structured model calls orchestrated by application code. Support/refute/arbiter agents and broader autonomous analysis are not implemented live features.

**What have the tests proved?**  
Named regression and integration properties under their inputs, plus specifically recorded live checks. They do not establish complete language accuracy, user impact, future availability or a code-coverage percentage.

---

## Source map for slide generation

Use these sources for attribution and verification. Repository links are relative to this folder and refer to the inspected checkout; the commit at the top identifies this review’s baseline. Dated evidence records remain authoritative for what actually ran.

| Area | Primary sources |
|---|---|
| Motivation and requirements | [SRS][srs], [official MS3 assignment][course] |
| Current and historical system | [current architecture][arch], [argument flow][flow], [MS2 architecture][ms2arch] |
| Runtime components | [API][api], [RAG][rag], [web][web], [contracts][contracts], [ERE service][ereservice] |
| Data | [inventory][inventory], [versioning][data], [data card][datacard], [restore][restore] |
| Model experiments | [semantic grounding][models], [selected reranker][ranking], [training environment][training] |
| Jev research | [initial grounding][jev1], [v2][jev2], [v3][jev3], [v4][jev4], [arguments][arguments], [natural metrics][natural] |
| Numerical and local integration | [saved-schema handoff][handoff], [argument review][argreview], [ERE stages 1][ere1], [2][ere2], [3][ere3] |
| Cloud | [deployment evidence][cloud], [data][datacloud], [RAG][ragcloud], [API][apicloud], [auth][authcloud], [web][webcloud], [pipeline][vertex] |
| Quality and operations | [tests][tests], [CI][ci], [startup][startup], [recorded trace][trace] |

[course]: https://harvard-iacs.github.io/2026-AC215/milestone3/
[srs]: ../../../SRS.md
[arch]: ../../../architecture/current-technical-architecture.md
[flow]: ../../../architecture/argument-verification-flow.md
[ms2arch]: ../../../architecture/ms2-technical-architecture.md
[compose]: ../../../../compose.yaml
[startup]: ../../../../infra/runbooks/startup.md
[contracts]: ../../../../packages/contracts/README.md
[api]: ../../../../services/api/README.md
[rag]: ../../../../services/rag_api/README.md
[web]: ../../../../apps/web/README.md
[inventory]: ../../../data-inventory.md
[data]: ../../../../data/README.md
[datacard]: ../../../research/data-card.md
[restore]: ../../../../infra/runbooks/restore.md
[dvcreceipt]: ../../ms2/evidence/dvc-restore-2026-10-19.json
[chunkpolicy]: ../../../../configs/chunking_policy.yaml
[models]: ../../../../experiments/harel/semantic-grounding-2026-10/README.md
[ranking]: ../../ms2/reranker-active.md
[training]: ../../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md
[retrievalplot]: ../../../../experiments/harel/semantic-grounding-2026-10/results/retrieval-comparison.png
[jev1]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/jev-grounding-2026-11-04/README.md
[jev2]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/jev-grounding-v2-2026-11-04/README.md
[jev3]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/jev-grounding-v3-2026-11-04/README.md
[jev4]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/jev-grounding-v4-2026-11-04/README.md
[arguments]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md
[natural]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md
[handoff]: https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-fred-handoff-2026-11-04/README.md
[argreview]: ../evidence/argument-integration-review-2026-11-04/README.md
[argimage]: ../evidence/argument-integration-review-2026-11-04/live-argument.png
[initialimage]: ../evidence/argument-integration-live-2026-11-04/browser-desktop.png
[mobileimage]: ../evidence/argument-integration-live-2026-11-04/replay-mobile.png
[ere1]: ../evidence/ere-stage1-2026-11-06/README.md
[ere2]: ../evidence/ere-stage2-2026-11-06/README.md
[ere3]: ../evidence/ere-stage3-2026-11-06/README.md
[ereservice]: ../../../../services/ere/README.md
[eremap]: ../../../../packages/contracts/src/antagonist_contracts/ere_mapping.py
[ereconfig]: ../../../../configs/ere_pilot.yaml
[erereport]: ../evidence/ere-stage1-2026-11-06/selection-report.json
[ereresponse]: ../evidence/ere-stage3-2026-11-06/live-argument-http.json
[ereimage]: ../evidence/ere-stage3-2026-11-06/live-ere-argument.png
[erec2image]: ../evidence/ere-stage3-2026-11-06/live-ere-c2.png
[cloud]: ../evidence/cloud-deploy-2026-11-11/README.md
[authcloud]: ../../../../services/auth/pulumi/README.md
[webcloud]: ../../../../apps/pulumi/README.md
[ragcloud]: ../../../../services/rag_api/pulumi/README.md
[datacloud]: ../../../../services/data/pulumi/README.md
[apicloud]: ../../../../services/api/pulumi/README.md
[vertex]: ../../../../services/ere/vertexpipeline/README.md
[pipelineimage]: ../evidence/cloud-deploy-2026-11-11/vertex-pipeline-run.png
[pipelinejson]: ../evidence/cloud-deploy-2026-11-11/ere-pipeline-run.json
[cloudimage]: ../evidence/cloud-deploy-2026-11-11/web-app-signed-in.png
[cloudresponse]: ../evidence/cloud-deploy-2026-11-11/analyze-response.json
[trace]: ../evidence/cloud-deploy-2026-11-11/request-trace-logs.json
[tests]: ../../../../tests/README.md
[ci]: ../../../../.github/workflows/test.yml
[agents]: ../../../../services/agents/README.md
[ms2containers]: ../../ms2/evidence/harel-2026-10-19/running-instances.png

