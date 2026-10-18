# The Antagonist — Project and Implementation Guide

**October 18 environment update:** the selected model has a [locked reranker-only
CPU training container](../experiments/harel/semantic-grounding-2026-10/TRAINING.md).
Python environments are per component; the unused root `pyproject.toml` was
removed and there is no root `uv.lock`. Earlier proposed root-environment tree
entries below are superseded by the [current setup guide](engineering/environment-setup.md).

**October 18 current implementation:** [D22](decisions/D22-active-reranking-and-model-retirement.md)
retires the logistic series selector and decision-tree verdict classifier.
MiniLM now actively reorders RAG candidates under a versioned rule/dollar-unit
policy; exact-ID/alias grounding and deterministic verification remain.
Contract v0.7.0 adds ranking provenance and removes the old shadow verdict.
See [validation and limitations](milestones/ms2/reranker-active.md). Earlier
dated entries below remain planning/implementation history; they do not describe
the current model inventory. Independent evaluation and team acceptance remain open.

**October 17 reranker update:** the trained cross-encoder from Harel's
[A/B/C/D experiments](../experiments/harel/semantic-grounding-2026-10/README.md)
has an optional CPU shadow integration in RAG. It logs candidate-order comparisons
without changing the live analysis path. [D21](decisions/D21-shadow-series-reranker.md)
and the [integration report](milestones/ms2/reranker-shadow.md) refine the original
learned-reranker deferral below. Active selection and other experimental models
remain deferred; this is not broader milestone acceptance.

**October 17 frontend update:** `apps/web` is the canonical review workspace,
with live single-claim analysis, evidence inspection and explicit discussion/image
demos. The legacy frontend and approved unused components/dependencies were
removed after baseline checks; demos and the reserved navigation menu remain.
[D20](decisions/D20-canonical-frontend.md) and the
[release record](milestones/ms2/frontend-integration-2026-10-17.md) supersede earlier
frontend plans below. Generated perspectives, extraction and OCR remain backend
gaps. Broader team acceptance and milestone submission are still separate tasks.

**October 16 integration update:** [D19](decisions/D19-chunked-metadata-integration.md) combines sentence-chunked metadata retrieval with the pinned catalog and complete-chunk readiness checks. The analysis API continues to own validated FRED observation requests; the deterministic verifier remains authoritative. Earlier planning text below is historical where superseded.

**Version 1.0 · October 4, 2026 · Team: Harel, Pam, Martin**

**Repository:** `the-antagonist`, used for MS2 and every later milestone.  
**Read with:** [SRS](SRS.md), [project tracker](PROJECT_TRACKER.md), [root README](../README.md).

> This is the team's end-to-end project explanation and proposed execution plan. The core product direction, long-lived repository, fresh frontend, and high-level responsibilities come from the team's decisions. Detailed implementation choices, dates within the work plan, and the API/verifier ownership extension are proposals to confirm. Nothing below means that planned code, data, training, or deployment has already been completed.

## Contents

1. [The project in plain language](#idea)
2. [Philosophy and boundaries](#philosophy)
3. [The full user journey](#journey)
4. [Architecture: full vision and MS2](#architecture)
5. [The actual trained model](#trained-model)
6. [Data and RAG](#data)
7. [What the agents will do later](#agents)
8. [Repository layout and documentation](#layout)
9. [Ownership, handoffs, and collaboration](#team)
10. [Exact MS2 implementation plan](#ms2-plan)
11. [Startup, environments, and configuration](#runtime)
12. [Testing, delivery, and presentation](#delivery)
13. [Future milestones and expansion rules](#future)
14. [Decisions, risks, and source basis](#references)

<a id="idea"></a>
## 1. The project in plain language

A discussion can contain several different kinds of statements at once: a numerical assertion, its opposite, repeated claims, a causal explanation, and an opinion. The Antagonist should not treat the whole discussion as one sentence and ask a language model whether it is “true.”

Instead, it asks: **What exactly is being claimed? What observations would test it? What do those observations establish? What is still uncertain?**

The full product transforms the discussion into an inspectable evidence structure. A reader can trace each factual assessment back to the original wording, the accepted interpretation, the source data, and the computation. Later, two constrained agents organize the strongest legitimate supporting and opposing cases from that shared structure. The Arbiter summarizes the evidence rather than choosing the most persuasive speaker.

The first implementation is deliberately narrower: one supported-form economic claim, a small FRED catalog, real metadata retrieval, a grounding baseline, a deterministic comparison, and a new UI showing the evidence. That is not a different product. It is the first working part of the same product.

### 1.1 A concrete example

Use a fictional series for this explanation only:

> Comment A: “The activity index was higher in June than in May.”  
> Comment B: “No, it fell over those same two months.”  
> Comment C: “That proves one particular intervention caused the increase.”

Suppose the **synthetic** test observations are 100 for May and 110 for June. The endpoint comparison supports A and refutes B. Those observations alone do not establish C's causal explanation. The system should expose that difference instead of counting two statements on one side and one statement on another.

This example is not a real FRED result. Real evaluation examples must carry acquired source records and actual period/series identifiers.

### 1.2 Why the name does not mean “always disagree”

The Antagonist challenges weak reasoning and incomplete evidence, not the user as a person. When the evidence supports the user's statement, the system should say so. When there is no legitimate opposing case, the Refute agent should say so. Forced disagreement would be just another bias.

The earlier “Evidence Forum” name and old hosted demonstration remain historical references. New product-facing material uses **The Antagonist**. The repository must not be named after one milestone because the code, experiments, and evidence will evolve in place.

<a id="philosophy"></a>
## 2. Philosophy and boundaries

### 2.1 Evidence before advocacy

The evidence layer runs before either side is constructed. It does not ask which result the user prefers. The same accepted claim definitions and evidence package are available to both agents. This reduces a design opportunity for side-specific selection; it does not prove that retrieval is complete or unbiased.

Neutrality is therefore an operational rule: the data search, catalog, checks, and source-quality rules do not change with a preferred side. We still evaluate catalog omissions, retrieval failures, and misleading interpretations.

### 2.2 Language, facts, and arithmetic have different jobs

The trained model learns language-to-structure mappings. The data layer supplies observations. The verifier executes explicit numerical rules. A language model may explain the result, but its fluency cannot repair the wrong indicator or override the calculation.

This gives us four distinct error questions:

| Layer | Failure question |
|---|---|
| Interpretation | Did we understand the metric, dates, aggregation, and comparison correctly? |
| Retrieval/data | Did we select compatible, complete, appropriately versioned evidence? |
| Verification | Did the implemented calculation match the accepted proposition? |
| Explanation | Did the displayed account faithfully reflect the actual records and result? |

The separation also gives the team separate tests and clear component handoffs.

### 2.3 Abstention is part of the product

“Not enough evidence,” “please specify the period,” “unsupported causal inference,” and “provider unavailable” are different outcomes. They must not be collapsed into “false.” A correct non-decision is preferable to a confident result obtained by silently changing the claim.

### 2.4 No people or political-position scoring

The system checks factual, descriptive claims within its supported methods. It does not rate a commenter's intelligence, infer political preferences, recommend political choices, or declare a policy or person an overall winner. A discussion synthesis can compare documented observations without becoming an endorsement or an automated persuasion mechanism.

### 2.5 The research claim remains modest

The product is intended to encourage inspection of counterevidence and uncertainty. Whether it actually changes human confirmation bias requires a separate, appropriately designed evaluation. Technical tests of evidence coverage or citation fidelity are not substitutes for that human-outcome evidence.

<a id="journey"></a>
## 3. The full user journey

### Step 1 — Receive the input

The eventual user can type a claim, paste a discussion, or submit a screenshot containing text. The original source content remains separate from normalized claims. User-submitted material is not automatically a trusted factual source.

**MS2:** support typed/pasted single-claim text. Keep screenshot handling disabled. Keep the old demonstration separate; it is a reference for the intended UX, not the new backend.

### Step 2 — Identify what can be checked

For a discussion, extract atomic assertions and retain the spans they came from. Separate observable quantitative assertions from opinions, forecasts, causal claims beyond the method, and ambiguous language. Preserve duplicate mentions rather than treating repetition as corroboration.

**MS2:** the mandatory path starts from one claim. A small short-discussion extractor is optional only after the complete single-claim path is stable. Do not advertise comprehensive thread understanding when only a splitter exists.

### Step 3 — Interpret the proposition

Determine the metric, indicator candidate, geography/population, periods, operator, units, and aggregation. For instance, a comparison of annual averages is not the same proposition as a comparison of December observations.

The model must expose unresolved fields. A high score for a keyword match is not permission to fill missing semantics silently.

### Step 4 — Retrieve relevant source context

Search the curated metadata collection to find potentially appropriate indicators. The retrieved context includes definitions, frequency, units, seasonal adjustment, and source/provider identity.

This is the initial RAG component: metadata ingestion, chunking, embedding, storage in Chroma, and query-to-context retrieval. It is not a free-form web search for a convenient conclusion.

### Step 5 — Retrieve exact observations

Once the indicator and period interpretation are accepted, request the corresponding numeric records directly from FRED's observations endpoint. These are not guessed by an LLM or read back from a generated summary. We do not keep a local copy of observations: FRED revises many series (the Chicago Fed NFCI is re-estimated weekly, GDP and payrolls are revised in later releases), and maintaining an up-to-date, point-in-time store is out of scope (D14). The response records the retrieval time and FRED's realtime range so the result is traceable.

### Step 6 — Verify the bounded quantitative claim

Check comparability and completeness, execute the enabled operation, and produce a result with the exact input records and calculation. Otherwise abstain or return an operational error, depending on the cause.

### Step 7 — Store an evidence package

Link claim ID, normalized interpretation, observation IDs, calculation, result, source metadata, and versions. Initially these can be structured response/file records. A separate graph database or trained graph network is not necessary.

### Step 8 — Construct opposing cases

In the later product, Support and Refute agents receive the same package. They identify legitimate arguments and qualifications while citing record IDs. They cannot introduce side-private data or silently revise the proposition.

### Step 9 — Synthesize without changing the facts

The Arbiter sees the original input, accepted claim interpretations, raw evidence, calculations, model caveats, and both cases. It explains what follows and what does not. If the discussion has no agreed central proposition, it summarizes claim-level findings rather than forcing a global label.

### Step 10 — Let the reader inspect and correct interpretation

The reader can inspect observations, change an ambiguous interpretation, or later challenge a claim with new evidence. New evidence enters the same validation pipeline and creates a new versioned result. Public commenting and account infrastructure are later features, not MS2 dependencies.

<a id="architecture"></a>
## 4. Architecture: full vision and MS2

### 4.1 Full-product logical architecture

```mermaid
flowchart TD
    INPUT[Claim, discussion, or screenshot] --> INGEST[Input normalization and text extraction]
    INGEST --> CLAIMS[Atomic claims and eligibility]
    CLAIMS --> GROUND[Claim Grounding Model]
    GROUND --> RETRIEVE[Neutral source and indicator retrieval]
    RETRIEVE --> CHECK[Exact observations and evidence reasoning]
    CHECK --> VERIFY[Deterministic operations where supported]
    VERIFY --> PACKAGE[Versioned shared evidence package]
    PACKAGE --> SUPPORT[Support agent]
    PACKAGE --> REFUTE[Refute agent]
    PACKAGE --> ARBITER[Evidence-constrained Arbiter]
    SUPPORT --> ARBITER
    REFUTE --> ARBITER
    ARBITER --> UI[Inspectable synthesis and evidence view]
```

This is a logical explanation, not a requirement to deploy one service per box. In implementation, candidate retrieval may precede final grounding so the parser can choose from the catalog. Full semantic parsing and retrieval can be iterative, but MS2 uses a bounded, explicit sequence.

### 4.2 MS2 deployment and request path

```mermaid
flowchart LR
    FRED[FRED metadata endpoints] --> JOB[Ingestion notebook: acquire, clean, embed]
    JOB --> CHROMA[Chroma collection]
    WEB[New web frontend] --> API[FastAPI]
    API --> RAG[RAG API: POST /search]
    RAG --> CHROMA
    CHROMA --> CAND[Candidate metadata]
    CAND --> MODEL[Grounding inference adapter]
    MODEL --> SPEC[Accepted ClaimSpec or unresolved fields]
    SPEC --> STORE[Exact observation request]
    FREDOBS[FRED observations endpoint] --> STORE
    STORE --> VERIFIER[Deterministic verifier]
    VERIFIER --> RESULT[Evidence and result response]
    RESULT --> WEB
```

Training is offline relative to web requests:

```text
Reviewed catalog + observations fetched from FRED (values and retrieval time stored with each example)
   → generated claims and verified labels
   → grouped training/development/test splits
   → baseline training and evaluation
   → versioned model artifact
   → inference adapter loaded by API
```

### 4.3 Runtime components

| Component | Responsibility | Lifecycle | Primary owner |
|---|---|---|---|
| `apps/web` | Input, status, interpretations, evidence/result display | Long-running development/static frontend | Harel |
| `services/api` | Validation, orchestration, inference adapter invocation, analysis-time FRED observation requests, verifier, response | Long-running HTTP service | Martin proposed; Harel integration review |
| `services/rag_api` | Metadata acquisition, cleaning, and embedding into Chroma (notebook, run beforehand); `POST /search` over Chroma | Long-running HTTP service | Martin |
| Chroma | Persistent metadata-vector retrieval, embedded in the RAG API (files in `services/rag_api/chroma`) | Library, not a separate server | Martin implementation; Pam runtime packaging |
| `ml` | Synthetic generation, baseline training/evaluation, artifact export, inference loader | Explicit training job; inference imported into API | Harel |
| `packages/contracts` | Agreed types and callable interfaces | Shared dependency, not a server | Harel coordinates; all producers/consumers review |
| `infra` / Compose | Images, environments, networking, storage, startup/readiness | Deployment configuration | Pam |

The API calls the RAG API over HTTP for retrieval and owns the FRED observation client. Neither may require training dependencies or trigger ingestion as a side effect. Training dependencies stay out of the API image unless needed for inference.

### 4.4 A compatibility envelope

A real analysis should identify a compatible set of artifacts:

```text
code commit
+ contract schema version
+ catalog version
+ observation retrieval time (FRED realtime range), per analysis
+ chunking policy version
+ embedding model revision
+ Chroma index/collection version
+ grounding artifact or explicit rule-baseline version
+ verifier policy version
```

A README saying “uses FRED” is not enough for reproducibility. A single data hash also cannot identify the model or vector space used.

The existing response schema carries some of these fields. Additional audit metadata should first live in versioned run manifests or be added through an approved schema revision. Do not claim that all fields are already implemented.

<a id="trained-model"></a>
## 5. The actual trained model

### 5.1 Core task

The model's main job is:

**natural-language claim + retrieved catalog candidates → structured, executable claim or unresolved interpretation.**

Its output is not simply “true” or “false.” The baseline can predict a FRED indicator and use explicit rules for dates/operators; the eventual model can learn more of the semantic representation.

A conceptual representation is:

```text
ClaimSpec = {
  metric, series_id, geography,
  period_a, period_b,
  aggregation, operator, claimed_quantity, unit,
  unresolved_fields, parser_version
}
```

Raw monetary or rate quantities should be extracted/normalized exactly where possible rather than regressed as approximate floating-point guesses.

### 5.2 MS2 baseline sequence

**Baseline A — metadata retrieval.** Martin embeds reviewed metadata; the query retrieves candidate series. This gives a measurable reference and fulfills the real retrieval path, but using a pretrained embedding model is not itself custom training.

**Baseline B — trained indicator selection.** Harel trains a small supervised component, such as a linear classifier over fixed embeddings, to select from the curated catalog. Use deterministic, documented date/operator parsing alongside it. Export the model, label map, feature revision, split information, and metrics.

**Later V1 — structured parsing.** Once failures are understood, fine-tune a transformer to extract/normalize semantic fields or rerank candidates. Do not add multiple heads merely to increase the architecture's apparent complexity.

The first real API integration may use Baseline A plus rules so data, UI, and containers do not wait for training. Harel's final MS2 baseline should then be loaded through the same interface and demonstrated if that team goal remains committed. The UI/run record must identify which implementation actually answered.

### 5.3 Minimal mathematics

For the simple supervised indicator baseline, let `e(x)` be a fixed embedding and `s` an allowed series:

\[
p_\theta(s\mid x)=\operatorname{softmax}(W e(x)+b)_s,
\qquad
\mathcal L_{series}=-\sum_i\log p_\theta(s_i^*\mid x_i).
\]

For a later parser, let `z` be the full executable interpretation, `D_t` the FRED observations as published at retrieval time `t`, and `V` the validated symbolic verifier:

\[
\hat z=\operatorname{Ground}_\theta(x,\operatorname{Retrieve}(x)),
\quad
E=D_t(\hat z),
\quad
\hat y=V(\hat z,E).
\]

The last step executes only when semantic and data preconditions pass. Otherwise it returns a non-decision or technical error. A normalized model score is not automatically calibrated end-to-end correctness.

Retrieval/model outputs and verifier outputs are different supervised targets. An operator classifier, a metric retriever, and a verdict classifier cannot be evaluated as though they were the same task.

### 5.4 Synthetic data generation

Generate from real observations fetched from FRED and approved logical forms, not from a request to an LLM to invent economic facts. Store the source observation values with their retrieval time, semantic form, expected indicator, operator, period, and generator version for each example. Because FRED revises series and we keep no local observation store (D14), re-fetch and re-evaluate value-dependent labels before reporting final metrics, and report how many changed.

Construct paraphrases and controlled modifications, then **re-evaluate** them. A changed date or number can still make a true claim. “Increased” and “decreased” do not form a support/refute pair when the values are unchanged. Unsupported/ambiguous examples need their own labels and handling.

Paraphrase augmentation must preserve metric, period, population, direction, and numerical precision. A sampled human audit can detect generation errors; it does not justify claiming all paraphrases are semantically guaranteed.

### 5.5 Split and evaluation design

Assign all paraphrases/mutations from one base logical claim/observation family to one split. Group template families where feasible, and report whether the test tests new wording, new periods, new indicators, or some combination. Catalog metadata at inference is permitted context; copied held-out answer labels are not.

Use three origin labels:

| Origin | Definition | Use |
|---|---|---|
| `synthetic` | Generated from known logical forms and observations | Primary baseline training and controlled tests |
| `team_authored` | Written by team members to imitate ordinary language | Development/challenge examples, labeled honestly |
| `natural` | Collected from an actual attributable discussion/article with source/context recorded | Separate held-out evaluation when available |

A planning target is **30–50 naturally sourced claims** for MS2, double-reviewed where feasible. The exact count is not an acceptance claim until collected. Freeze a development subset separately from the held-out test. All three members help annotation; Harel owns the evaluation protocol and report.

Report candidate retrieval accuracy, trained selection accuracy, semantic-field errors, end-to-end correctness with the right evidence, abstention coverage, and examples of failures. If synthetic accuracy is high and natural accuracy is poor, the correct conclusion is a generalization gap—not a successful production fact checker.

### 5.6 Model handoff

Harel delivers an artifact bundle with a loader, preprocessing/feature version, label map, data/split hashes, compatible catalog, seed/hyperparameters, measured metrics, and known limitations. Martin consumes the inference interface, not a notebook. Pam packages the inference runtime and validates mount/path compatibility. The reviewer runs a small golden set outside the training process.

<a id="data"></a>
## 6. Data and RAG

### 6.1 Why FRED first

The existing plan deliberately limits the first provider to FRED. It already fits the quantitative-economics domain and exposes metadata and numeric observation endpoints. [F1][F2] Census and USAspending remain future adapter targets; their inclusion in the full vision does not require implementing them before the first working path.

The supplied starter contains a **candidate**, not reviewed/downloaded, catalog with `UNRATE`, `CPIAUCSL`, `GDPC1`, and `FEDFUNDS`. Martin must check definitions, frequencies, permissions, and operation compatibility before use. These identifiers are not evidence that metadata has been downloaded.

For the first vertical slice, select one reviewed, uncomplicated monthly indicator and two explicit periods. Expand toward a small catalog only after acquisition, retrieval, and calculation work. Different frequencies and derived metrics must not be introduced without corresponding semantic tests.

### 6.2 The three data products

| Data product | Contents | Consumer |
|---|---|---|
| Metadata/catalog | Indicator identity, title/notes, frequency, units, adjustment, provider, approved operations | Retriever, grounder, UI |
| Analysis-time observations (not stored) | Exact numeric/null values, dates, units, retrieval time, FRED realtime range — requested from FRED per claim | Verifier, training generator |
| Labeled claim dataset | Text, logical form, provenance family, expected grounding, origin, split, source values with retrieval time | Training and evaluation |

Only the first product is acquired and stored by the pipeline, directly in Chroma. Observations are fetched from FRED when needed and are never persisted as a data release: keeping them current would mean re-downloading every revision, and point-in-time vintage tracking is out of scope (D14). Chroma holds vectors and metadata context for the first product; it is never a source of numeric values. The third product is not automatically supplied by government APIs; the team must construct and review it.

### 6.3 Chunking policy

For a short series description, one semantic document per series may be sufficient. Longer notes can be split into bounded chunks while copying the identifying metadata into every chunk. Document the tokenizer/size/overlap policy, including why it is appropriate. A chunk must not separate a number from the definition that makes it interpretable.

Metadata is the retrieval target. Numeric observations are requested from FRED by exact series ID and date. Retrieving a high-scoring paragraph does not certify that it is complete evidence for every quantitative claim.

### 6.4 The Chroma index is the only stored data

The pipeline fetches metadata from FRED, cleans it in memory, embeds it, and upserts it into Chroma by series ID. No raw downloads, normalized files, snapshots, or manifests are kept (D14). A failed run raises an error; it does not report success.

The index is identified by its collection name, which names the embedding model, and by the code commit that built it: that commit pins the model revision, the cleaning rules, and the document policy (`configs/chunking_policy.yaml`). Changing the embedding model requires a new collection. To rebuild the index, re-run ingestion; earlier index states are not kept.

The code commit belongs in Git. The Chroma directory and model weights stay in ignored local storage; a teammate rebuilds the index by running ingestion with their own FRED key.

### 6.5 Live observations, recorded runs, and fixtures

Real analysis requests observations from FRED at analysis time (`live` mode). The UI displays the retrieval time so readers know which published values were used. A later run may produce a different verdict if FRED revised the series; that is expected and disclosed, not a reproducibility bug. There is no offline observation replay.

For the demo, a saved real request/response can serve as a backup, explicitly labeled as recorded. It is not a data store and must not be served as a new analysis.

The scaffold's synthetic fixture is different: invented demonstration observations used to test the request/response boundary. It cannot count as retrieval evidence, real training data, or a real verification result.

### 6.6 Source access and permitted use

FRED's current API-key documentation states that requests require a key and describes application/user key requirements. The implementation must not assume that one developer credential may be redistributed to everyone. Each teammate configures their permitted credentials locally; public deployment requires a separate review. [F4]

Review underlying series restrictions before committing or distributing data. The FRED terms also require attribution/non-endorsement handling. Before public use, review the full current terms, source notices, application privacy/terms obligations, and allowed credential flow. [F3]

The required product notice should be shown when the FRED integration is used:

> This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.

This is a provider-required notice, not a claim of institutional approval. The project documentation does not grant data rights or provide a substitute for the team's provider-use review.

<a id="agents"></a>
## 7. What the agents will do later

### 7.1 Support and Refute

Each agent receives the same versioned evidence package and normalized proposition. Support explains the strongest valid case consistent with the verified records. Refute identifies genuine contradictory evidence, limiting assumptions, or unsupported inference.

A qualification does not always refute a statement. For example, a nominal increase can coexist with a different inflation-adjusted result; the agent must name the changed measure rather than pretend the original calculation failed.

Neither agent is forced to produce a case when none exists. Evidence quantity is not a vote, duplicated providers are not independent sources, and style is not a verification criterion.

### 7.2 Arbiter

The Arbiter receives both cases **and** the underlying records. It validates cited IDs and preserves deterministic results. Its output distinguishes decided claims, unresolved claims, context, and limits. It cannot infer causality from a time trend just because one agent argues for it.

A whole discussion may have several supported and refuted claims without one valid global verdict. If a central quantitative proposition is explicitly selected, it can be assessed on its own evidence. Otherwise the product should synthesize the claim map rather than vote on the thread.

### 7.3 Shared-evidence expansion

If an agent identifies missing evidence, it requests an expansion through the shared retrieval layer. The new evidence is validated and visible to both sides under a new package version. The future protocol must set time/tool/round limits. No side-private search and no unlimited agent loop are necessary for the core concept.

### 7.4 MS2 treatment

Record future interfaces in the architecture, but do not spend the critical MS2 path building prompts, agent infrastructure, or live debate UI. The current evidence response is the handoff object those future components will use. A disabled Perspectives tab is acceptable; an apparently functional but secretly scripted debate is not.

<a id="layout"></a>
## 8. Repository layout and documentation

### 8.1 Long-lived repository structure

The target layout retains the sensible boundaries from the starter and fixes the product/team naming. **Only the four primary Markdown documents are delivered in this documentation package.** The tree below describes adopted and planned code locations, not additional code generated by these documents.

```text
the-antagonist/
├── README.md
├── CONTRIBUTING.md
├── .env.example
├── .gitignore
├── .dockerignore
├── .editorconfig
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   ├── pull_request_template.md
│   └── CODEOWNERS                  # Real GitHub handles required before activation
│
├── apps/web/
│   ├── src/                        # New UI and typed API client
│   ├── package.json
│   ├── package-lock.json           # Generate for real; not included in old starter
│   └── Dockerfile                  # Pam, with Harel's build/start requirements
│
├── services/
│   ├── api/
│   │   ├── src/                    # Validation, orchestration, verifier, adapters
│   │   ├── pyproject.toml
│   │   ├── uv.lock                 # Resolve and commit
│   │   └── Dockerfile
│   └── rag_api/                    # FRED metadata → Chroma (notebook), POST /search
│       ├── chroma/                 # Ignored local persistence; the only stored data
│       ├── pyproject.toml
│       ├── uv.lock
│       └── Dockerfile
│
├── ml/
│   ├── src/                        # Generator, train/evaluate, inference loader
│   ├── pyproject.toml
│   ├── uv.lock
│   └── Dockerfile                  # Explicit training job; not a permanent server
│
├── packages/contracts/
│   ├── src/
│   ├── schemas/                    # Generated from executable definitions
│   ├── examples/                   # Synthetic examples clearly labeled
│   └── pyproject.toml
│
├── configs/                        # Reviewed catalog, parser/verifier/model policies
├── artifacts/                      # Model/evaluation run outputs, not code
├── infra/
│   └── runbooks/                   # Startup, restore, credentials, troubleshooting
│
├── experiments/
│   ├── harel/
│   ├── pam/
│   └── martin/
│
├── docs/
│   ├── SRS.md
│   ├── PROJECT_GUIDE.md
│   ├── PROJECT_TRACKER.md
│   ├── product/                    # Approved PRD/UI/scope material
│   ├── architecture/              # Component and contract detail
│   ├── engineering/               # Setup, dependency, validation notes
│   ├── team/                      # Component runbooks and handoff notes
│   ├── research/                  # Data/model cards, experiments, evaluation
│   ├── decisions/                 # Approved decision records
│   ├── meetings/                  # Team/TF notes and action items
│   ├── references/                # Source records and reading notes
│   ├── archive/                   # Superseded docs, clearly labeled historical
│   └── milestones/
│       ├── ms1/                   # Proposal and mockup record
│       ├── ms2/
│       │   └── evidence/          # Committed sanitized delivery artifacts
│       ├── ms3/
│       ├── ms4/
│       └── ms5/
│
├── tests/{unit,contracts,integration,e2e,smoke}/
├── scripts/
├── pyproject.toml                  # Integration/development environment
├── uv.lock
├── Makefile
└── compose.yaml
```

This is organization by function. The three experiment folders provide personal freedom without making production code person-dependent. Do not create an empty microservice for every future idea; future documents can exist before future code.

### 8.2 What belongs where

| Area | Put here | Do not put here |
|---|---|---|
| `apps/web` | Components, API client, UI tests, display logic | Source API secrets, model training, copied fixture “facts” |
| `services/api` | Request/response orchestration and serving logic | Training notebooks, uncontrolled downloads at import time |
| `services/rag_api` | FRED metadata ingestion, cleaning, retrieval, and its search API | Private experiment-specific logic needed by production |
| `ml` | Reproducible training/evaluation and inference code | Bulk weights committed to Git |
| `packages/contracts` | Shared boundary definitions | Frontend components or provider credentials |
| `configs` | Reviewed non-secret settings and allowed operations | Untracked hard-coded machine paths |
| `docs/research` | Interpreted findings, metrics, provenance, limitations | Fabricated scores or unreviewed output called a result |
| `experiments/<person>` | Hypotheses, scratch prototypes, reproducible investigations | The only implementation of a required runtime capability |
| `docs/milestones/ms2/evidence` | Small sanitized results, logs, run manifests, slides references | Secrets, unrestricted personal material, large provider dumps |

### 8.3 Personal experiment convention

Use a folder such as `experiments/harel/2026-10-08-series-baseline/`. Each experiment should include a short note with the question, data, environment/command, result, limitations, and next action. Large inputs/weights remain outside Git.

When an idea is selected, move reusable code into the appropriate package and add tests. Preserve the experimental record, but update production imports to use the package. A teammate must not need the author's private notebook session to run the application.

### 8.4 Document authority

The README is the entry point. The SRS defines testable behavior. This guide explains architecture and execution. The tracker states current work/status/evidence. Older PRD/SRS/TDD and proposal documents belong in `docs/product/` or `docs/archive/` after checking for scope/name conflicts.

Do not silently overwrite historical milestone evidence. Add a superseded notice and a link to the current document. In a conflict, the latest approved team decision and versioned SRS govern project behavior; official course instructions govern assessed requirements.

### 8.5 Naming migration from the starter

The old archive uses `evidence-forum-ms2-starter`, `experiments/pen`, a `PEN.md` workstream file, `ef_*` packages, and `EF_*` settings. This package fixes the current **documentation** naming but does not modify those code files.

Harel's migration PR should update the root identity, frontend/API title, README, workstream/experiment names, ownership templates, and any stale links. Pam reviews paths/runtime implications. If internal Python/import/environment prefixes are renamed, do it atomically with pyproject dependencies, package directories, tests, scripts, fixtures, and deployment configuration. Until then, explicitly documented legacy imports are safer than partially renamed broken code.

<a id="team"></a>
## 9. Ownership, handoffs, and collaboration

### 9.1 Confirmed division

**Harel:** create and organize GitHub; own model training/evaluation/inference; rebuild frontend/UI/UX; coordinate the shared contract and integrate consumers of the model.

**Pam:** own the runtime story: virtual environments, dependency pins/locks, Dockerfiles, Compose, networking, mounts, environment examples, and clean-start documentation. Every component owner supplies Pam with actual commands, dependency needs, input/output paths, and readiness requirements.

**Martin:** own metadata acquisition/preprocessing, source semantics, metadata documents/chunks, embeddings, Chroma, retrieval, and the analysis-time FRED observation client. Observations are not downloaded or stored (D14).

The API and deterministic verifier need a named lead. The proposed decomposition of Martin's broad “everything else” responsibility assigns them to **Martin**, with **Harel** reviewing numerical semantics and integration. This is a proposal to confirm in **D01**, not an undocumented workload transfer. Pair or reassign those tasks if Martin's work becomes the critical bottleneck.

### 9.2 Handoff matrix

| Producer → consumer | Required deliverable | Acceptance evidence |
|---|---|---|
| Martin → Harel | Reviewed catalog and normalized metadata schema; observation client returning exact sample observations with retrieval time; supported-operation notes | Harel can generate an example without guessing fields/units |
| Martin → API/UI | `SeriesCandidate[]` with metadata, score type, and series IDs | Same example query yields traceable context from Chroma |
| Harel → Martin/API | `ClaimGrounder` loader + model/label/preprocessing version bundle | Golden input produces a valid `ClaimSpec` outside training notebook |
| Martin/verifier → Harel/UI | `AnalysisResponse` with correct evidence/calculation or explicit reasons | UI renders without reconstructing facts from prose |
| Component owners → Pam | Build/start commands, manifests, mounts, artifact paths, ports, readiness criteria | Pam reproduces component without author's local environment |
| Pam → everyone | One-command start, environment setup, persistence and troubleshooting instructions | Another member runs the full selected mode from a clean checkout |
| All → evaluator | Sanitized logs/results, versions, slides, known limitations | Demo and repository agree; no placeholder is described as implemented |

### 9.3 Parallel work rule

The contract is the parallelization mechanism. Harel can render a labeled fixture response while Martin builds the real producer; Pam can containerize the API shell before the model is trained. But each fixture stays visibly synthetic and is replaced at integration—not silently retained as the happy path.

Agree on fields, modes, errors, and basic interfaces before independent coding. A contract change requires the affected producer and consumer to review the same PR.

### 9.4 Git workflow

Use `main` as continuously integrated development, with short task branches such as:

```text
feat/fred-metadata
feat/chroma-retrieval
model/series-baseline
ui/claim-evidence-view
infra/compose-runtime
```

Avoid permanent personal implementation branches that diverge for the entire milestone. Personal experimental code belongs in its folder and still uses reviewed changes when promoted.

Harel creates the remote, invites actual accounts, configures available review/check controls, and replaces placeholder CODEOWNERS handles. A CODEOWNERS template is not an activated permission policy. Repository visibility and review enforcement must be checked in the actual GitHub account rather than assumed from these files.

Create the submission `milestone2` branch from the tested commit. After submission, continue future work in this same repo. Keep submitted branch/tag references stable; record later fixes separately rather than rewriting the evaluated history without agreement.

### 9.5 Working cadence

Proposed cadence: a brief asynchronous daily update, two short integration checks per week, and the scheduled TF meeting. Each update says what changed, its PR/commit, what another component can now consume, and what is blocked. Timing is a team proposal, not an already booked meeting.

Each review should answer: Can I run it? What are its inputs and outputs? Which versions does it require? What fails? How is that failure shown? Shared understanding is an acceptance criterion, not a final-night presentation exercise.

<a id="ms2-plan"></a>
## 10. Exact MS2 implementation plan

### 10.1 What we promise for this phase

The course-aligned foundation is a reproducible, containerized data/retrieval workflow with version tracking, a real query→retrieved-context example, and basic UI/backend interaction. The supplied MS2 instructions also require run artifacts and a presentation. [C1]

**Our additional team target** is a bounded quantitative verification path plus a small trained grounding baseline. We separate that commitment from the published LLM-track requirements, and we confirm the hybrid assessment with Javier.

The target demonstration is:

> On a clean teammate checkout, start the selected versioned system with one root command, submit an in-scope claim, retrieve appropriate FRED metadata, load the grounding implementation, fetch exact observations from FRED, and show a sourced calculation/result or an honest abstention.

### 10.2 What does not belong on the critical path

No Census/USAspending ingestion, OCR, full thread reasoning, trained graph model, public accounts, or Support/Refute/Arbiter agents is required to make MS2 work. Preserve the design but leave these capabilities disabled. If core delivery is at risk, defer optional annual/percentage transforms and short-discussion mode before sacrificing provenance, tests, or honest failure behavior.

### 10.3 Work packages and completion conditions

| Package | Owner | Deliverable | Done when |
|---|---|---|---|
| WP1 — Repository/contracts | Harel; all review | Correctly named repo, docs, Pam paths, contracts, issues and workflow | Consumer boundaries agreed; stale names/links controlled; remote setup verified |
| WP2 — Runtime foundation | Pam | Real lockfiles, first Docker builds, shared mounts/network/readiness plan | At least API/frontend shell runs reproducibly; component requirements documented |
| WP3 — Real data | Martin | Reviewed catalog, metadata ingested into Chroma; analysis-time FRED observation client | Sample metadata/units/provenance reviewed; failed acquisition cannot publish readiness; observation fetch failures surface as operational errors |
| WP4 — Retrieval | Martin | Metadata documents/chunks, embeddings, Chroma index, retrieval adapter | One genuine query retrieves traceable context; code commit and embedding revision recorded |
| WP5 — Baseline model | Harel; all annotate | Generated dataset, grouped splits, trained selector, report, inference loader | Independent loading and golden-set tests pass; natural and synthetic results separated |
| WP6 — Verification/API | Martin proposed; Harel review | Numerical policy, verifier, real analysis orchestration | Correct source-grounded support/refute and abstention paths pass |
| WP7 — New frontend | Harel | Input/results UX, typed request/response handling, evidence view | Real backend results render; fixture/error states unmistakable |
| WP8 — Integration/delivery | Pam runtime; Harel coordination; Martin data | One-command system, clean-checkout reproduction, evidence package, slides | Second-machine rehearsal succeeds and each member explains another component |

### 10.4 Dependency sequence

```text
Name/ownership/contracts
      ↓
One reviewed catalog + real metadata in Chroma
      ↓
One real Chroma retrieval example
      ↓
One grounded claim + exact observations fetched from FRED
      ↓
One deterministic result/abstention in the new UI
      ↓
Trained baseline integrated through the same inference interface
      ↓
Clean, versioned one-command reproduction and delivery evidence
```

Runtime setup and frontend scaffolding run in parallel with data work. Containerization begins early; final Compose integration is not the first time services meet each other.

### 10.5 Proposed work windows

These are internal planning dates, not claims that work already occurred. Update the tracker if the team adopts different dates.

| Window | Exit target |
|---|---|
| **Oct 4–5** | Name/repo migration; D01 ownership; approved contracts; runtime/catalog/operator decisions; issue assignments |
| **Oct 6–8** | First real metadata ingested into Chroma; initial component images; initial labeled fixture UI/API boundary |
| **Oct 9–11** | Chroma retrieval with saved real input/output; training generator and split protocol; annotation underway |
| **Oct 12–14** | Grounding baseline report/loader; approved exact comparison and abstention tests; first real result in new UI |
| **Oct 15–17** | One-command integration; artifact compatibility; second-member reproduction; error/privacy checks |
| **Oct 18–19** | Scope freeze; logs/screenshots/retrieval examples; slides; cross-component rehearsal |
| **Oct 20** | Final clean-clone smoke test; preserve submission branch/versions; submit the full commit hash before the course deadline |

Confirm team capacity before treating each work window as a hard commitment. The critical path is data→retrieval→exact verification→UI integration; no amount of frontend polish compensates for a missing real data path.

### 10.6 Fallback order if time becomes tight

First remove short-discussion mode, extra indicators, nonessential styling, annual/derived operators, and optional model complexity. Keep a trained simple baseline rather than replacing all modeling work with an unreported LLM call. Keep point-comparison tests, provenance, and honest abstention.

If any assessed course requirement is threatened, discuss it with Javier and record the adjustment; do not declare a narrower scope acceptable on the team's own authority. A rule-based path can keep integration moving but must not be presented as the trained baseline.

<a id="runtime"></a>
## 11. Startup, environments, and configuration

### 11.1 Initial environment policy

The supplied starter declares Python `>=3.12,<3.14` and separate component manifests. Pam validates one actual runtime against Harel's selected ML dependencies before pinning it. Harel and Pam validate the frontend runtime/lockfile. This guide does not certify a particular GPU, dependency combination, or Node version.

Root tooling supports integration/tests; component environments package runtime dependencies. Real uv lockfiles are generated after resolving dependencies; repeatable workflows use locked installs. Harel generates the frontend native lockfile, with Pam reviewing its build/runtime fit. [T3]

The course screenshot's Python-container manifest wording should be applied sensibly: Python images use uv/pyproject, the frontend uses its native manifest, and the upstream Chroma service uses a pinned image/config. Confirm that interpretation with Javier if needed rather than adding meaningless Python manifests to a non-Python service.

### 11.2 Proposed one-command execution

`make run` is the target root interface, not a completed capability. After documented prerequisite installation, credentials/artifact access, and mode selection, it should build/start the chosen deployment. Metadata ingestion and real analysis both require network access and `FRED_API_KEY`: the ingestion notebook for metadata, the API for observations at analysis time (D14). An existing Chroma index and pinned model inputs can be reused without re-ingesting metadata.

A recommended startup dependency is:

```text
Chroma index filled beforehand by the ingestion notebook
      ↓
RAG API healthy (model loaded, index readable)
      ↓
API verifies compatible catalog/index/model/verifier configuration and FRED access (key present, provider reachable)
      ↓
Frontend can submit real analysis
```

Pam should use health and job-completion checks, not fixed sleeps. Compose differentiates healthy dependencies from one-shot services that have completed successfully. [T2] The application still needs clear runtime errors if a service fails after startup.

### 11.3 Fixture, live, and disabled modes

| Mode | Meaning | MS2 status |
|---|---|---|
| `disabled` | API exists but real analysis is not integrated | Existing starter option |
| `fixture` | Only an explicitly artificial contract sample works | Existing starter option; never delivery proof of RAG |
| `snapshot` | A real acquired observation release is replayed | **Dropped by D14**; still in the contract enum until the MS2-004 contract change |
| `live` | Chroma metadata index; observations fetched from FRED at analysis time | Planned primary real analysis mode (D14) |

The evidence package must show the actual metadata acquisition/indexing workflow and how it can be rerun or restored, plus real analyses with their observation retrieval times. A recorded run used as a demo backup must be labeled as recorded, never as newly fetched.

### 11.4 Configuration and artifacts

The adopted starter currently includes `EF_BACKEND`, `EF_SNAPSHOT_ID`, `FRED_API_KEY`, `CHROMA_HOST`, `CHROMA_PORT`, `CHROMA_COLLECTION`, and `API_TARGET`. These names are implementation inputs from the starter, not a mandate to keep the historic prefix forever. Its `.env.example` is not automatically loaded without runtime wiring.

Before integration, approve additional model/catalog locations and timeout settings. Document their consumers and defaults. Do not place secrets in frontend environment variables. Container-internal hostnames and ports are not necessarily browser-accessible URLs; Harel and Pam must test the actual proxy/network path.

### 11.5 Logging and persistence

Store model artifacts durably across container restarts. Persist Chroma with a documented mount. The API should not modify the Chroma index and does not persist fetched observations beyond the response (an optional short-lived in-process cache is not a store). Logs carry run IDs, stages, versions, durations, and reasons—not source keys or full private discussions.

Model training must be a separate command/job. The normal application startup restores a chosen artifact; it does not retrain just because somebody opens the site.

<a id="delivery"></a>
## 12. Testing, delivery, and presentation

### 12.1 Test strategy

Unit tests cover parsing/rules, arithmetic, missing data, and version validation. Contract tests cover producer/consumer shapes and prohibited evidence references. Integration tests cover a real Chroma index and inference adapter; observation-client tests use recorded FRED responses labeled as test fixtures. End-to-end tests cover the new UI/API or HTTP path through real observations fetched from FRED. Safety cases cover fixtures, secrets, unsupported inputs, and unavailable dependencies.

See **AT-01–AT-15** in the SRS for concrete acceptance scenarios. Their presence in a document does not mean they have been implemented. The tracker links each test result to a commit/run record.

### 12.2 Dataset/model evaluation is a separate test layer

A benchmark measures generalization; a unit test measures an implementation property; a clean-clone test measures reproducibility. Keep these evidence types separate in slides and progress reporting.

The held-out natural evaluation is not repeatedly used to choose templates or hyperparameters. Record which dataset split informed which decision. Error analysis on a test set turns it into development material for subsequent iterations unless a new held-out set is reserved.

### 12.3 MS2 evidence package

Prepare under `docs/milestones/ms2/evidence/` or a clearly referenced artifact location:

| Artifact | What it must establish |
|---|---|
| Environment/run instructions | A teammate can reproduce prerequisites and the selected startup mode |
| Running-instance screenshot | Actual local/cloud runtime; no screenshot of a planned architecture presented as execution |
| Index configuration | Collection name, embedding revision, document policy, and code commit actually used |
| Ingestion/index logs | Real pipeline execution, counts, validation, and completion |
| Retrieval input/output | Query and returned contexts with source/series identifiers |
| Real analysis examples | Supported/refuted/abstention outputs using approved semantics and observations |
| Baseline report/model reference | What was trained, on what split, with what measured results |
| UI/API evidence | Actual request/response interaction in the rebuilt frontend |
| Test/rehearsal report | Commands, environment, pass/fail outcomes, reviewer |
| Slides and submission record | Architecture, demonstration, limits, next iteration, evaluated commit/version references |

Provider content and user text included in artifacts must be reviewed for permitted sharing and privacy. Keep large files outside Git with accessible, versioned references.

### 12.4 Submission freeze without a hash paradox

Commit the documentation, code, and permitted evidence first. Run the clean-checkout test against that commit, create the `milestone2` submission reference, and obtain its full commit hash. Copy that exact hash to Canvas and the submission record outside the frozen tree, or clearly identify the previously frozen commit if subsequently documenting it in a new commit.

Do not repeatedly edit a file to contain its own final commit hash; each edit changes that hash. If a change is made after rehearsal, repeat the relevant checks and submit the new intended hash explicitly.

The published MS2 deadline is **October 20, 2026, 10:00 PM Eastern Time**, with a **15-minute team presentation plus questions** during the TF meeting. The supplied instructions require shared understanding of every component. [C1] Verify later Canvas/Ed announcements before submitting; no local-time conversion is assumed here.

### 12.5 Presentation plan

Suggested allocation: 2 minutes for problem/scope and architecture; 2 for environments/containers; 3 for data/RAG; 3 for trained baseline and evaluation; 3 for the real end-to-end demonstration; 2 for limitations, next steps, and reproducibility evidence.

Have a saved run available as backup, explicitly marked recorded. During a live provider failure, show the failure or present the saved run, labeled as recorded. Never switch to a synthetic answer without declaring it.

Every member should explain a component they did not lead: Harel explains the data/version flow, Martin explains model interpretation/limitations, and Pam explains the API/UI data path in addition to runtime setup. Rotate as needed so this is genuine understanding rather than three rehearsed sentences.

<a id="future"></a>
## 13. Future milestones and expansion rules

The same repo carries the project forward. The table is a **proposed product progression**, not a verified replacement for later course rubrics or a guarantee that every future feature fits the semester.

| Stage | Product/engineering focus | Gate before moving on |
|---|---|---|
| MS1 record | Preserve the submitted proposal and earlier UI concept as historical design evidence | Proposal/TF feedback documented; do not rewrite history |
| MS2 | FRED-first reproducible retrieval, bounded grounding/verification, trained baseline, new UI/backend | Real vertical slice, evaluation, clean run, and shared understanding |
| Proposed MS3 | Stronger grounding model, structured parsing, better serving/evaluation, limited discussion extraction | Baseline comparison and genuine improvement or justified reliability tradeoff |
| Proposed MS4 | Shared evidence graph, constrained opposing cases/Arbiter, fuller UI/API and tests | Agent citations, shared-package identity, and calculation fidelity tested |
| Proposed MS5 | Deployment reliability, monitored release/rollback, final evaluation/documentation/demo | Actual course infrastructure requirements met; reproducible deployed artifact |

Census/USAspending, screenshot extraction, additional claim classes, calibrated multi-evidence modeling, and public forum features enter only when there is ownership, data, tests, and capacity. They are candidates, not automatic checklist expansions.

Add a provider by implementing the adapter and comparability tests, not by changing the user-visible promise to “verify everything.” Add a new model by comparing it to the existing baseline, not by deleting the old results. Add a service when it solves a measured operational problem, not because the architecture diagram has another box.

<a id="references"></a>
## 14. Decisions, risks, and source basis

### 14.1 Decisions to close first

The tracker records the open decisions: API/verifier ownership; approved catalog and operation subset; actual runtime/dependency pins; baseline model choice; natural evaluation design; artifact access and permitted sharing; and what Javier expects for the hybrid model contribution. These must become named decisions with dates, not assumptions hidden in code.

### 14.2 Principal risks

| Risk | Practical response |
|---|---|
| Scope outgrows three people | Keep single-claim FRED path mandatory; gate extra providers, agents, OCR, and derived operators |
| Martin becomes a bottleneck | Confirm API/verifier allocation early; pair Harel on semantics/integration or reassign a bounded task |
| Synthetic language overfits | Group splits, separate origins, review natural examples, report failures without hiding them |
| Wrong indicator/period selected | Preserve semantic fields; require compatibility; abstain on ambiguity |
| Numbers correct but proposition changed | Show accepted interpretation and restrict operations; distinguish qualifications from refutations |
| Data/model/index drift | Compatibility envelope; collection named after the embedding model; explicit rebuild |
| Presentation relies on mock answers | Label modes; preserve real source run artifacts; test error/fallback behavior |
| Environment works only for author | Early Pam integration; real locks; second-machine checks throughout the milestone |
| Source or privacy restrictions overlooked | Review permitted artifacts and credentials before distribution/public deployment |
| Confirmation-bias claim overstated | Separate design intention, technical proxy measurements, and any eventual human study |

### 14.3 Source basis and evidence limits

**Project-derived:** the user's latest naming, all-milestone repository, roles, fresh frontend, documentation/experiment folders, and prior agreed FRED-first strategy. The supplied starter and guide were inspected to establish existing interfaces and scaffolding. No live remote GitHub repository was inspected or modified, and no new FRED dataset or trained model was produced while drafting this guide.

**Course-derived:** the user-supplied MS2 screenshots; the public MS2 page corroborates the requirement mapping and submission details. Baseline training is our explicit hybrid-project goal, not an additional universal LLM-track requirement invented by this plan.

**Proposed here:** work-window dates, detailed backlog, implementation gates, exact API/verifier lead, suggested baseline form, catalog size target, and annotation target. Approval is recorded in the tracker.

**External references checked October 4, 2026:**

- **[C1]** [AC215 Milestone 2](https://harvard-iacs.github.io/2026-AC215/milestone2/).
- **[F1]** [FRED series metadata](https://fred.stlouisfed.org/docs/api/fred/series.html).
- **[F2]** [FRED observations](https://fred.stlouisfed.org/docs/api/fred/series_observations.html).
- **[F3]** [FRED API terms of use](https://fred.stlouisfed.org/docs/api/terms_of_use.html).
- **[F4]** [FRED API keys](https://fred.stlouisfed.org/docs/api/api_key.html).
- **[T1]** [Chroma client/server](https://docs.trychroma.com/docs/run-chroma/client-server).
- **[T2]** [Compose startup dependency conditions](https://docs.docker.com/compose/how-tos/startup-order/).
- **[T3]** [uv locking and synchronization](https://docs.astral.sh/uv/concepts/projects/sync/).

The principle for the whole semester is simple: **add one real capability, connect it through a stable interface, reproduce it on a teammate's machine, and record what the evidence actually shows.**
