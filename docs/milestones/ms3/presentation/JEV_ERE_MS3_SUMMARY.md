# Milestone 3 Jev and ERE Integration

The Milestone 3 contribution extended The Antagonist from a bounded single-claim checker into an argument workflow: Jev extracts source-linked statements and asserted relationships, the existing numerical engine checks each eligible statement against FRED, and a guarded integration can attach a reproducible ERE statistical report.

The work spans model experiments, structured extraction, context resolution, retrieval integration, typed compilation, factual gates, contracts, evidence UI, scientific packaging, evaluation and operational instrumentation. The central design preserves three separate outputs: **what the speaker asserted, what the observations establish, and what the statistical model selected**.

This presentation reference covers the implemented Jev and ERE integration and its recorded November 4–11, 2026 evaluations. The source baseline is commit `b27cbb4`. Later cloud deployment is included as team system context; the integration built on an existing statistical prototype and the MS2 retrieval/verifier foundation.

# Presentation summary

**Suggested opening**

“In Milestone 2, the application checked one economic claim using metadata retrieval, a rule-based interpretation layer and deterministic calculations. My Milestone 3 work added Jev-based argument extraction and connected it to that existing evidence pipeline. A submission can now contain several claims, each with its own source text, interpretation, observations and verdict.

I also packaged the existing ERE prototype into a reproducible offline workflow and a lightweight report service. The API requests that statistical context only when the argument’s factual prerequisites pass and its exact metrics match the supported profile. The interface keeps the report separate from the individual factual results.

I evaluated the work at several levels: interpretation, argument structure, schema construction, independent arithmetic, offline regressions, live provider calls and browser integration. I also added bounded provider execution and traceable stage logs so failures and performance can be investigated.”

**The main additions to present**

- A bounded, source-linked argument graph instead of a single interpreted claim.
- Sequential Jev questions for extraction, context and precise numerical meaning.
- Independent factual results and explicit relationship gates.
- A reproducible ERE package, immutable report service and exact metric adapter.
- Coordinated backend contracts, generated frontend types, runtime guards and evidence panels.
- Layered evaluation and operational logging with explicit remaining limitations.

The contribution is the research and integration of these components. Jev is a hosted pretrained model; the original ERE method and the existing retrieval/verifier foundation are reused components. [MS2 architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/ms2-technical-architecture.md) · [Current argument architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/argument-verification-flow.md) · [ERE method and integration handoff](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/ERE_MARTIN_REVIEW.md)

# What changed from Milestone 2 to Milestone 3

The comparison below uses the documented pre-Jev baseline. Some pre-Jev improvements were already present by the November 4 code review; it should not be read as an exact inventory of a formally submitted MS2 commit.

| Area | Pre-Jev foundation | Milestone 3 addition |
| --- | --- | --- |
| Input | One claim through the live API | One person’s argument containing zero to six statements |
| Interpretation | Rule and compositional grounding over reviewed wording | Jev selections, source-context resolution and a deterministic native compiler |
| Relationships | No live argument graph | Source-linked premise/conclusion groups, connective spans and asserted relation types |
| Verification | Exact FRED calculations | Reused per eligible statement, with independent outcomes |
| Failure handling | Single claim outcome | Visible skipped, ambiguous and provider-error statements alongside completed results |
| Relationship assessment | No factual gate | Passed, failed, unresolved or unsupported factual prerequisites |
| Statistical component | No integrated ERE report | Frozen diagnostic attached to exact compatible passed relationships |
| Interface | Single-claim evidence | Parent argument, selectable subclaims, asserted links and separate statistical context |
| Contracts | Pre-Jev analysis 0.8.0 | Argument integration 0.9.0, then ERE envelopes in 0.10.0 |
| Validation | Existing numerical and parser regressions | Jev experiments, graph/schema evaluation, replay, live handoff and browser integration |
| Operations | Existing service setup and logging | Jev stage usage/timing, bounded sessions, cancellation and ERE status/provenance |

The metadata catalog, Chroma index, frozen embedding model, project-trained MiniLM reranker and deterministic verifier were reused. Jev did not replace FRED or acquire authority to determine numerical truth. The old runtime regex grounder was retired; historical reference copies remain for regression tests. Literal extraction, reviewed phrase matching and calendar helpers still use deterministic code. “Removed the old grounder” therefore does not mean “removed every regex.”

Discussion with multiple speakers, screenshot analysis, generated supporting/opposing cases and arbiter synthesis remain outside the implemented live path. [MS2 architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/ms2-technical-architecture.md) · [Current argument architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/argument-verification-flow.md) · [Shared contracts guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/README.md)

# System architecture

## Online application

```mermaid
flowchart TD
    U["Browser: one person's argument"] --> A["Analysis API"]
    A --> J["Jev: statements, spans and asserted links"]
    J --> C["Resolve each statement's source context"]
    C --> R["RAG: candidate series metadata"]
    R <--> X["Chroma: descriptions and embeddings"]
    R --> N["Optional MiniLM candidate reranking"]
    N --> G["Jev source and calculation choices"]
    G --> T["Typed compiler and eligibility checks"]
    T --> F["FRED: exact dated observations"]
    F --> V["Deterministic per-claim verdicts"]
    V --> Q["Relationship factual gate"]
    Q -->|Passed| M["Exact ERE metric and window mapping"]
    M -->|Compatible| E["Bounded ERE report client"]
    E --> S["Frozen ERE report service"]
    Q -->|Failed or unresolved| B["Statistical context blocked"]
    M -->|Unsupported| Z["Unsupported statistical context"]
    V --> UI["Selected evidence in the browser"]
    S --> UI
    B --> UI
    Z --> UI
```

The API orchestrates the request. Jev is called from the backend, RAG returns metadata, and FRED supplies observations. The browser renders authoritative results and validates their relationships; it does not recompute verdicts.

## Offline ERE production and serving

```mermaid
flowchart LR
    F["Seven FRED histories"] --> H["Validated frozen snapshot"]
    H --> P["ADF transforms and common-sample lag selection"]
    P --> B["BIC predictor-block elimination"]
    B --> R["Report, profile and hash manifest"]
    R --> V["Artifact validation"]
    V --> S["Read-only ERE service"]
    S --> A["Optional context for eligible API requests"]
```

Fitting and serving are separate. A user request selects a compatible existing report; it does not download training histories, refit the model or produce a new forecast.

## Data and model responsibilities

| Component | Responsibility | Boundary |
| --- | --- | --- |
| EmbeddingGemma | Frozen metadata embeddings | No numerical verdict |
| Chroma | Search index for 1,000 FRED series and 1,288 metadata chunks | No observation histories |
| MiniLM cross-encoder | Project-trained relevance ranking | Scores are not truth probabilities |
| Jev 1.14.0 | Structured selections about source meaning and argument structure | No observed values or factual verdict authority |
| Typed compiler | Assemble and validate meaning in native contracts | A valid schema can still encode a mistaken interpretation |
| FRED client and verifier | Acquire exact evidence and calculate factual results | Current acquisition vintage may include revisions |
| ERE | Serve an offline fitted selection diagnostic | No causal or out-of-sample forecast conclusion |

Local Compose defaults to active reranking when compatible weights are restored. The recorded cloud deployment uses reranking off. These are different inference configurations. [Current argument architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/argument-verification-flow.md) · [Argument pipeline code](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/argument_pipeline.py) · [Metadata retrieval and reranking](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/rag_api/README.md)

# How the Jev research evolved

## First establish API fit

The initial experiment established that Jev could answer typed questions through the System One API. The application supplies choices; local code interprets the returned selections and assembles the result. Jev was not asked to emit an arbitrary freeform argument tree, and no Jev fine-tuning took place.

The first adapter compared six grounding slots on 30 original regression claims and 30 paraphrases. Jev improved the paraphrase result from 12/30 to 23/30 but fell from the baseline’s 30/30 to 24/30 on original cases. This exposed over-rejection of equality, unit and amount cases before integration. [First Jev experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-2026-11-04/README.md)

## Expand to retrieval and the native representation

The next experiment used actual Chroma retrieval and the trained reranker across the catalog. It introduced atomic model questions, explicit source-ID preservation, broader date and amount handling, and native `ClaimSpec` / `VerificationCheck` construction.

A grounder-first fallback experiment preserved baseline behavior and improved reserved synthetic cases to 37/40. That router was an offline experiment, not the eventual production design. The final application requires Jev and has no silent regex fallback. [Jev grounding v2](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v2-2026-11-04/README.md)

## Make dependent questions sequential

Version 3 replaced independently selected date components with complete source-date candidates, preserved signed amounts, unified calculation choices, and separated source selection from calculation selection. The second real API call sees the first call’s chosen values.

This improved exact golden interpretation from 90/174 to 140/174 and explicit-ID catalog results from 736/1,000 to 978/1,000. The reference labels and unsupported cases remained in the evaluation; errors were not removed to improve scores. [Jev grounding v3](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v3-2026-11-04/README.md)

## Separate interpretation from construction and eligibility

Version 4 made three stages observable: proposed meaning, typed object construction, and eligibility for historical execution. A richer prompt constructed 1,255 typed schemas without construction exceptions, but its golden exact score fell to 128/174. Some correct interpretations were rejected by eligibility, while some incorrect ones survived it.

The richer prompt was rejected as an overall replacement. The useful outcome was the separation of diagnostic layers. It demonstrated why schema validity, faithful meaning, executable scope and factual truth must be measured separately. [Jev layer separation experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v4-2026-11-04/README.md)

## Move from individual claims to arguments

The argument work added proposition counting, verbatim source spans, statement attributes, premise groups, asserted links, context inheritance and per-statement grounding. Refinement addressed zero-claim inputs, boundary punctuation, omitted subjects, complete inherited date ranges, OR groups, negation and comparison roles.

Reviewed metric conventions resolved an important natural-language failure: retrieving CPIAUCSL alone did not fully represent the project’s ordinary inflation interpretation. Missing reviewed alternatives were fetched through actual indexed lookups, then supplied with their transformations and source phrase offsets. The pipeline retained ambiguous readings together instead of silently choosing the easiest one. [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md) · [Reviewed natural language metrics](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md)

# How an argument becomes executable claims

## Source linked extraction

Jev first counts propositions. A greeting, request or bare series ID can produce zero claims. The runtime allows up to six statements, 240 source tokens and 8,000 input characters; overflow is explicit.

For each statement, the graph stores a stable ID, exact source text and character offsets, assertion mode, statement type, negation, and references to date/subject context. Links retain premise IDs, conclusion ID, premise combination, relation type, inference kind, polarity and connective span.

The representation is inspired by structured argumentation, but it does not implement an ASPIC+ proof engine. A represented causal assertion records what the speaker claimed; it does not certify that assertion. Arbitrary nested scope and multiple independent incoming arguments are outside the selected extraction design.

Python validators reject duplicate IDs, overlapping or incorrect source spans, dangling references, self-inference and inconsistent groups. Structural validation protects traceability, although it cannot prove the model found every proposition. [Source linked extraction](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/argument_extraction.py) · [Shared contracts guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/README.md)

## Resolve inherited context without losing the source

A clause such as “and it fell over the same period” cannot be checked until “it” and “the same period” are resolved. Jev selects complete phrases from explicitly linked source text. The context record preserves the phrase, its offsets and its source reference.

A local renderer constructs a self-contained retrieval query while retaining the original clause. Ambiguous inheritance remains unresolved. This avoids checking a claim using dates borrowed from an unrelated clause. [Context resolution](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/argument_context.py)

## Retrieve candidates and ask precise questions

The API retrieves up to ten candidates per resolved statement. The reranker scores at most the first five initial candidates, subject to exact-ID and reviewed-alias priorities. Additional actual indexed lookups preserve explicit series IDs and missing reviewed metric alternatives.

Jev then makes two dependent selections:

1. **Source stage:** scope, metrics, periods, quantities and units.
2. **Calculation stage:** numerical operation, operand roles, comparison and definition compatibility.

An uncertain comparison target can trigger a focused role check. Source mention order is not automatically baseline/target order: “A was lower than B” differs from “rose from A to B.”

The compiler assembles the existing native contracts. Eligibility checks candidate membership, definitions, units, dates, unsupported qualifiers and relevant confidence selections. The 0.65 selection threshold is a policy guard; it is not a calibrated probability that the claim is true. [Two stage grounding](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/jev_grounding.py)

## Preserve independent numerical results

Only eligible, asserted historical numerical statements reach FRED. Hypothetical, alternative, forecast and non-numerical statements remain visible without historical fetching. Explicit negation is not silently converted into the opposite predicate.

FRED acquisition uses one current vintage per analysis, dated in America/Chicago. A user reference date anchors phrases such as “last month”; it does not request the data as originally released at that historical date. Missing exact observations remain missing, annual means require complete months, and reviewed alternative readings must agree.

A refuted claim does not stop other claims. Partial provider failures preserve successful results; total per-statement dependency failure returns 503. Interpretation uncertainty is distinct from factual refutation. [Argument pipeline code](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/argument_pipeline.py) · [API operation and authentication](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/README.md)

# Factual gates and the evidence interface

A factual gate checks the prerequisites of a supported positive `all_of` asserted inference. It considers both the required premises and the factual conclusion.

| Gate | Meaning | Effect on ERE |
| --- | --- | --- |
| passed | All required factual results are supported and extraction prerequisites permit gating | Check exact profile compatibility |
| failed | At least one required factual check is refuted | Block context |
| unresolved | Required evidence or extraction/context is insufficient | Block context |
| unsupported | Relationship structure is outside supported gating, such as OR or conditional structure | Explicit unsupported context |

A supported conclusion remains supported when its premise is refuted. A passed gate means the prerequisites survived checking; it does not establish the “therefore.”

The frontend now keeps the parent submission and its subclaims together. Selecting C2 opens C2’s interpretation, source observations, calculations and provenance. The evidence map distinguishes observed evidence from asserted links. Editing the parent reruns the whole analysis and hides its old results while editing; canceling restores the unchanged original result.

The ERE panel is separate and neutral. It displays completed, blocked, unsupported, unavailable or error states, with an expandable report when available. Browser guards validate graph ownership and ERE envelopes before rendering. All layers preserve `assessment_status: not_assessed` for the relationship. [Current argument architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/argument-verification-flow.md) · [Shared contracts guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/README.md) · [ERE statistical context UI](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/apps/web/features/workspace/ERERelationshipEvidence.tsx) · [Frontend argument workspace](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/apps/web/features/workspace/ArgumentWorkspace.tsx)

# Turning the ERE prototype into an application component

The statistical method began as an existing research notebook. The integration work preserved that method and original evidence while adding a reusable scientific package, reproducible artifacts, service boundary and application attachment.

| Stage | Added implementation | Why it matters |
| --- | --- | --- |
| Frozen data and scientific package | Bounded history acquisition, raw bytes, decimal preservation, explicit vintage, monthly validation, guarded transforms, reproducible selection | The same inputs can reproduce the calculation |
| Immutable artifacts | Snapshot and run identities, source and dependency hashes, manifest written last, refusal to overwrite | Incomplete or silently changed outputs cannot be treated as the same report |
| Lightweight service | Startup hash/semantic validation, readiness, capabilities and typed report endpoint | Serving does not require fitting dependencies or provider keys |
| API client and mapper | Exact verified metric mapping, shared budget, validated envelopes and failure isolation | Unsupported arguments do not receive misleading statistical context |
| Contracts and UI | Analysis 0.10.0, schema exports, generated types, browser guards and report details | Statistical evidence remains attached to the correct relationship |

The serving bundle contains `manifest.json`, `profile.json` and `report.json`. Raw histories are needed to reproduce fitting but are not required to serve the frozen result. Missing or corrupt artifacts leave process liveness available and readiness false.

The scientific environment is separate from the API and serving runtime. Production imports the promoted package, never the notebook or experimental answer specifications. Original local artifacts and later cloud-generated bundles have different identities; a committed manifest is not a downloadable copy of a complete dataset. [ERE frozen data and reproduction](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md) · [ERE report service evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md) · [ERE method and integration handoff](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/ERE_MARTIN_REVIEW.md)

# What the ERE model actually does

The pilot is a **single-equation dynamic regression with target lags**, not a full multivariate VAR. It models unemployment using its own lagged values and candidate lag blocks from six other monthly series.

| Role | FRED series | Transformation in the recorded fit |
| --- | --- | --- |
| Target | UNRATE | Level |
| Claim predictor | CPIAUCSL | Monthly percentage change |
| Control | INDPRO | Monthly percentage change |
| Control | FEDFUNDS | Level |
| Control | RSAFS | Monthly percentage change |
| Control | BUSLOANS | Monthly percentage change |
| Control | MCOILWTICO | Level |

The frozen histories span January 2000–September 2025, with 309 observations per series.

The method applies an Augmented Dickey–Fuller test to each level series, using a constant, AIC autolag and a 0.05 threshold. When the level-series p-value is at least 0.05, it applies one monthly percentage-change transformation and retests. If the transformed series still has p ≥ 0.05, the run is rejected. Missing months, invalid percentage denominators, nonfinite or constant data, inadequate sample size and singular designs cause explicit failure.

Lag orders one through six are compared on the same 302 observations after the transformation and maximum-lag warmup. This common sample prevents a lower-lag candidate from being scored on a different set of rows. The lowest Bayesian Information Criterion, or BIC, selects the lag order. BIC balances fit against model complexity; it is not forecast accuracy.

The target’s own lags are retained. Whole predictor lag blocks are removed only when their removal strictly lowers BIC. Canonical variable order makes tie handling reproducible.

| Recorded selection step | BIC |
| --- | ---: |
| Full selected three-lag model | 505.477146 |
| Remove CPI block | 489.258312 |
| Remove oil-price block | 473.073732 |
| Remove retail-sales block | 470.450215 |

The final model selected three lags and retained industrial production, policy rate and business loans, alongside unemployment’s own lags. The fitted sample is August 2000–September 2025.

The original notebook computation and packaged implementation were rerun on the same frozen snapshot. Maximum coefficient, lag-BIC and removal-BIC differences were zero. This establishes algorithm parity on common inputs. CPI’s removal means that its lag block was not retained under this model and selection procedure; it does not refute an inflation claim or establish absence of a causal effect. [ERE method and integration handoff](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/ERE_MARTIN_REVIEW.md) · [ERE scientific selection](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/ere/selection.py) · [Frozen selection report](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage1-2026-11-06/selection-report.json)

# The exact bridge from Jev to ERE

The bridge uses the **verified typed numerical checks**, not the original words alone. This is the central protection against attaching a statistically different model to the user’s claim.

1. Jev identifies a premise, conclusion and asserted link.
2. Each claim is grounded and independently verified.
3. The relationship factual gate must pass.
4. The shared pure mapper checks exact metric definitions and dates.
5. The bounded client requests the compatible frozen report.
6. API and browser validators check IDs, metrics, gate, status and fitted coverage.
7. The UI displays the report as separate statistical context.

The initial profile accepts one premise and one conclusion. The premise must be a percentage change in `CPIAUCSL` between adjacent months, using level inputs. The conclusion must compare `UNRATE` levels between two ordered months. Each check must use a single resolved series and scale one, without a second metric, magnitude conversion or daily qualifier. Their combined month-start window must fit inside the report’s sample.

Ordinary year-over-year inflation is a different transformation. It is deliberately refused by this monthly-growth profile, even if the text uses the word “inflation.” Alternative CPI readings, multiple premises, reversed target/predictor roles and other series do not trigger an automatic fit.

A live test exposed an integration defect: a correct unemployment decline carried `direction: -1` and was initially refused. The mapper was corrected to accept rises and declines as predicates over the same signed metric, with backend and frontend regressions. The factual compiler and calculations did not need to change.

All links share a ten-second ERE stage budget within the remaining analysis deadline. Identical profile/metric/window requests can reuse one validated response within the analysis, with relationship IDs rebound and revalidated. Timeouts, malformed responses and unavailable bundles preserve completed factual results.

Even a completed response remains context-only and in-sample, with causation not established, direction not assessed and uncertainty not evaluated. [ERE application integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) · [Exact ERE metric mapping](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/src/antagonist_contracts/ere_mapping.py) · [ERE adapter and budget](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/ere_adapter.py)

# A recorded end to end demonstration

Use this November 6 local example to explain the entire connection:

> CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.

| Stage | Recorded outcome |
| --- | --- |
| Jev extraction | Two historical numerical statements and one asserted link |
| CPI observations | May 255.802; June 257.042 |
| CPI calculation | 100 × (257.042 − 255.802) / 255.802 ≈ 0.48475% |
| C1 | SUPPORTED because the change exceeds 0.4% |
| UNRATE observations | May 13.2%; June 11.0% |
| UNRATE calculation | −2.2 percentage points |
| C2 | SUPPORTED because the level fell |
| Factual gate | passed |
| ERE result | completed; 302 fitted monthly observations, three lags, CPI not retained |
| Asserted relationship | not_assessed |

**Suggested explanation while presenting**

“The historical numbers support both statements, so the factual gate passes. Their exact metrics match the pilot, which allows the API to attach its frozen report. That report did not retain CPI’s lag block in its fitted sample. The interface shows these as different findings: the two historical claims are supported, while the asserted ‘therefore’ remains unassessed.”

The report describes the entire August 2000–September 2025 fitted sample, including dates after the argument’s May–June 2020 window. It is retrospective context, not a forecast made in 2020 or a model fitted specifically to those two months. The recorded observations can also differ from later FRED revisions.

A contrasting November 4 example had a refuted inflation premise and a supported unemployment conclusion. Its factual gate failed, but the conclusion kept its own supported verdict. That case demonstrates why claim truth and argument assessment cannot be collapsed into one label. [Recorded compatible live response](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/live-argument-http.json) · [ERE application integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) · [Saved schemas to live FRED](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-fred-handoff-2026-11-04/README.md) · [November 4 integration review](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md)

# Evaluation strategy

The evaluation separates errors that occur at different stages. A single overall accuracy number would conceal these differences.

| Layer | Question | Evidence |
| --- | --- | --- |
| Source interpretation | Did the selected series, dates, units and operation match the sentence? | Frozen reference meanings and exact-match scoring |
| Argument extraction | Were statement boundaries, attributes and relationships correct? | Complete-graph evaluation and edge cases |
| Construction and eligibility | Could the proposed meaning be represented and safely executed? | Compiler diagnostics and contract tests |
| Numerical verification | Did calculations and verdicts follow from the selected interpretation and observations? | Independent arithmetic and exact-response replay |
| ERE science | Did the package reproduce the specified method? | Same-snapshot notebook parity and scientific tests |
| Application integration | Were IDs, states, failures and selected evidence preserved? | Backend, HTTP and browser tests |
| Operations | Did live dependencies respond, and could requests be traced? | Live smoke records, readiness and Cloud Logging |

Evaluation inputs, requests, responses, source hashes, frozen labels and failed variants were retained in evidence archives. Benchmark labels were not supplied to production inference. Original parser tests remain historical regression protection; they do not become Jev accuracy measurements.

In interpretation tables, “supported reference” means the task permits a grounding interpretation. It does not mean the economic assertion is factually true. [First Jev experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-2026-11-04/README.md) · [Jev layer separation experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v4-2026-11-04/README.md) · [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md) · [Saved schemas to live FRED](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-fred-handoff-2026-11-04/README.md) · [Test guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/tests/README.md)

# Jev and argument evaluation results

## Single claim research

| Experiment and cohort | Jev exact result | Comparison or lesson |
| --- | ---: | --- |
| Initial original regression | 24/30 | Rule baseline 30/30 |
| Initial new paraphrases | 23/30 | Rule baseline 12/30 |
| v2 golden native interpretation | 90/174 | Full representation exposed more failures than the six-slot task |
| v3 golden native interpretation | 140/174 | Improvement over v2; rule baseline 173/174 |
| v3 explicit-ID catalog | 978/1,000 | Broad template compatibility, not unrestricted language coverage |
| v3 new stress cases | 23/24 | Rule baseline 10/24; agent-authored cases with explicit IDs |
| v4 richer prompt golden | 128/174 | Regression; richer prompt not selected |

Version 3 accepted none of 39 designated unsupported assertions across its noncatalog cohorts, but still emitted four incorrect interpretations of supported-reference claims. This is useful failure evidence, not a universal safety guarantee. The original and reused datasets were development/regression material. [First Jev experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-2026-11-04/README.md) · [Jev grounding v2](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v2-2026-11-04/README.md) · [Jev grounding v3](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v3-2026-11-04/README.md) · [Jev layer separation experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v4-2026-11-04/README.md)

## Argument graphs

The refined graph pipeline improved the original ordinary-graph result from **33/49 to 47/49**. Across the original 50 and 50 new edge cases, it produced **93/98 exact ordinary graphs** and correctly handled both seven-statement overflow inputs. The 98 include ten no-proposition inputs.

The 50 edge cases were split into 30 development and 20 reserved cases. The reserved edge subset yielded **16/19 exact ordinary graphs plus one correct overflow**, after graph selection had been frozen. Its examples still shared authored patterns with development data. One repeat reproduced 47/49 on the original set but changed which details failed, showing that equal aggregate scores do not guarantee stable per-case behavior. [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md)

## Per statement schemas

The selected complete-context edge workflow achieved **60/62 correct supported meanings**, and **78/80 total outcomes** including required abstentions and scope/type skips. The unchanged grounder, supplied the same resolved text and candidates, scored 56/62 and 74/80.

Within the preselected edge workflow, reserved schema results were **27/29 supported meanings and 31/33 total outcomes**, versus baseline 24/29 and 28/33. Requiring both an exact graph and every annotated native-schema outcome gave **15/19 reserved ordinary arguments**, compared with 30/30 development arguments, plus correctly handled overflow. Graph accuracy alone therefore overstates complete interpretation success.

Adding reviewed natural-language metric conventions produced **12/12 exact outcomes** on a new small probe, versus 6/12 for the old grounder. Across edge and natural cohorts, the final selected candidate achieved **70/72 supported meanings and 90/92 total outcomes**, versus 60/72 and 80/92 for the baseline.

That final candidate was chosen using observed regression results. There was **no new untouched holdout after final selection**. These results support a development improvement on the tested cases, not a general 98% accuracy claim across arbitrary economic language. [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md) · [Reviewed natural language metrics](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md)

# Numerical verification and application validation

## Saved schemas to real FRED

The November 4 handoff evaluated 112 argument inputs, accounting for 210 extracted statements: 144 eligible schemas, 29 grounding abstentions and 37 scope/type skips. No new Jev calls were made; the experiment continued from saved model outputs.

All **144/144 eligible schemas** reached the existing verifier, and **144/144 independent numerical checks** agreed. Outcomes were 84 supported, 58 refuted and two insufficient-evidence results caused by disagreement between reviewed series alternatives. Those two abstentions correctly avoided selecting a favorable interpretation.

The full run fetched 259 distinct series/date points across 21 series, using 259 real FRED HTTP calls plus 163 same-run cached reads. Its 137 temporal comparisons, six level/threshold checks and one cross-series comparison did not cover every calculation family. Independent exact-fraction arithmetic checked the tested operations without calling the verifier’s arithmetic helpers.

This establishes arithmetic conditional on the emitted interpretation. It is not 100% end-to-end Jev accuracy. Amount changes and annual means received separate live integration checks. [Saved schemas to live FRED](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-fred-handoff-2026-11-04/README.md) · [November 4 integration review](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md)

## Recorded integration checks

| Checkpoint | Recorded results | Interpretation |
| --- | --- | --- |
| November 4 argument integration review | 3,548 API tests; 87 RAG tests with two skips; 76 frontend Node tests | Regression and integration evidence, including historical checks |
| November 4 actual-provider extension | Six submissions, nine eligible verified claims, nine independent arithmetic agreements | Small live smoke across several calculation types |
| November 6 ERE scientific container | 43 offline scientific tests | Feature, snapshot and selection behavior |
| November 6 ERE application | 3,664 API tests; 67 service tests | Includes overlapping shared checks; do not add as unique totals |
| November 6 frontend | 83 Node tests plus contract, format, lint, type and build checks | Schema and rendering behavior |
| November 6 desktop/mobile browser | 20 passed, four intentional live-provider skips | Workflow and visual behavior |
| Isolated browser → proxy → API → ERE | Six passed with synthetic external sources and artifact | Real internal HTTP integration without provider credentials |
| Actual browser → Jev/RAG/FRED → ERE | One desktop test passed without mocks | Complete local path for the compatible example |

Passing test counts are not line or branch coverage; no measured coverage percentage is established by these records.

The recorded suites exercise ownership, false passing gates, OR/negation handling, source spans, cancellation, partial dependency failures, exact ERE metrics, window coverage, response reuse, malformed replies and preservation of completed facts.

CI defines offline application tests, browser workflows, isolated frontend integration, dependency/container security, data integrity and ERE offline checks. A workflow file and a dated local pass do not establish a fresh successful CI run. These numbers are the historical checkpoints, not new runs performed for this document. [November 4 integration review](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md) · [ERE report service evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md) · [ERE application integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md) · [Test guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/tests/README.md) · [CI workflow](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/.github/workflows/test.yml)

# Monitoring and operational controls

## Implemented observability

The monitoring foundation is structured JSON logging with request correlation. A safe `X-Request-ID` is reused or generated, echoed to the caller, and forwarded to downstream RAG and ERE requests in the `X-Request-ID` header. Services record it as `correlation_id` in logs.

| Signal | Implemented fields or events | What it helps diagnose |
| --- | --- | --- |
| HTTP request | Path, method, status, duration and correlation ID | Failures and request latency |
| Jev stage | `jev_stage_completed`, stage, model, duration, cumulative call count and token usage | Slow or expensive extraction stages |
| Jev failure | `jev_stage_failed` with stage and model | Provider or response validation failure |
| Argument completion | `argument_completed`, analysis ID, statement count, result count, duration | Completed analyses and extracted/result volume |
| RAG search | Query hash/length, candidate IDs, match types, distances, retrieval/reranking time | Retrieval behavior and ranking fallback |
| Reranker readiness | Mode, availability, version and status counters | Missing weights, busy inference and fallback |
| ERE startup | `ere_bundle_loaded` or `ere_bundle_unavailable` | Exact report identity and artifact failure |
| ERE execution | `ere_analysis_completed` and API relationship completion events | Profile use, status and reason codes; HTTP timing comes from request logs |

Production logs exclude raw arguments, provider payloads, credentials and full sensitive URLs. The rich request/response archives used in controlled experiments are a different evidence channel from routine production logging. Current argument completion logging should not be confused with older single-claim pipeline test fixtures.

## Bounded execution

| Boundary | Implemented limit |
| --- | --- |
| Jev concurrency | Three sessions per API process |
| Jev per analysis | At most 64 calls within a 180-second session |
| Jev HTTP | Up to 30-second read timeout, five-second connect timeout, remaining session deadline, 2 MB response cap |
| Inference retries | No automatic retries that could repeat paid inference or alter selections |
| Analysis pipeline | 300-second cooperative deadline; API response timeout 310 seconds |
| Browser and proxy | 330-second analysis allowance |
| FRED acquisition | At most 256 HTTP attempts per analysis, including the narrow current-only retry |
| ERE | One shared ten-second stage budget, within remaining analysis time |

Cancellation stops subsequent provider work; an already running HTTP read can finish within its timeout. These are protective bounds, not measured throughput guarantees or distributed quotas.

## Health versus readiness

API liveness makes no external calls. API readiness runs a small actual Jev/RAG/FRED check, so a healthy process can still be unready. ERE readiness requires a valid loaded bundle, but optional ERE availability is not a prerequisite for core factual readiness. RAG readiness checks index completeness and reports reranker state separately.

The instrumentation supports investigation of latency, provider use and failure categories. It does not yet establish an automated model-quality monitoring system. [Jev provider adapter](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/extraction/jev_client.py) · [ERE adapter and budget](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/ere_adapter.py) · [Metadata retrieval and reranking](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/rag_api/README.md) · [API operation and authentication](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/README.md)

# Recorded cloud monitoring and deployment context

The later team deployment placed the API, RAG and ERE services on Cloud Run; Chroma on a Compute Engine VM; and the frontend on Firebase Hosting with Google sign-in and an API email allowlist. User Firebase tokens and backend Cloud Run service-identity tokens have different roles.

The November 11 record contains a real authenticated factual API request returning `SUPPORTED`, an API/RAG correlation trace, and an ERE pipeline run that executed November 9. The pipeline performed `snapshot → select → validate`, produced a new bundle and was followed by explicit promotion to the report service.

For the recorded one-claim request, the response took about **1.6 seconds**; logs recorded about **1,469 ms** for argument completion and **1,476 ms** for request completion. The preceding readiness request took **50.8 seconds** with a cold start. These are individual observations, not latency percentiles or an SLA.

The trace contains seven Jev stage events: count, spans, statement attributes, groups, joint relation, source and calculation. It connects those events to the RAG search through the same correlation ID. This demonstrates usable production instrumentation for that request.

The deployed RAG service had MiniLM reranking **off** because its image lacked the trained weights. The successful ERE pipeline and bundle-load event establish cloud artifact production and loading; the record does not include a cloud ERE diagnostic request.

Custom dashboards, alerting policies, automated drift monitoring, W&B tracking, a Vertex MiniLM training run and held-out ERE forecasting remained unfinished at this checkpoint. Cloud Run built-in metrics and structured Cloud Logging were available. [Cloud deployment and monitoring record](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md) · [ERE pipeline operation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/ere/vertexpipeline/README.md) · [Recorded cloud trace](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/request-trace-logs.json)

# Limits and next evaluation priorities

The implementation demonstrates a complete local path from an argument to factual checks and optional statistical context. Its strongest next evaluations concern the meaning and quality of those outputs.

- **Independent language evaluation:** collect naturally written, human-reviewed arguments, split by wording families and freeze a final test set before selecting prompts. Evaluate statement spans, attributes, relationships, native schemas, abstentions and factual results separately.
- **Error attribution:** distinguish absent retrieval candidates, wrong model selections, compiler/representation failures, eligibility rejections and unavailable observations. Preserve denominators for skipped and failed cases.
- **Repeatability and calibration:** repeat model runs on a fixed set and measure per-case variation; evaluate confidence calibration before treating selection scores as reliability estimates.
- **ERE predictive evaluation:** use chronological held-out evaluation, compare target-history/control baselines against models adding the claim predictor, prevent preprocessing/selection leakage, and evaluate uncertainty only if forecasts are introduced.
- **Broader statistical coverage:** add reviewed profiles with explicit transforms, periods and controls. The monthly CPI pilot cannot silently stand in for year-over-year inflation or the entire FRED catalog.
- **Operational monitoring:** turn existing logs into measured latency/error/availability baselines and tested alerts. Track data completeness/vintage issues, model quality on labeled samples and system health separately.
- **Release verification:** check the intended ranking configuration and exact artifacts in the deployment environment, then run a real cloud ERE request and independent artifact recovery.

These are next steps, not completed MS3 achievements. The existing diagnostic does not establish causal validity, effect direction, out-of-sample predictive improvement or calibrated forecast uncertainty. [Jev layer separation experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v4-2026-11-04/README.md) · [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md) · [Reviewed natural language metrics](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md) · [ERE method and integration handoff](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/ERE_MARTIN_REVIEW.md) · [Cloud deployment and monitoring record](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)

# Suggested presentation sequence and answers

## A focused eight minute segment

| Time | Topic | Main point |
| --- | --- | --- |
| 0:00–0:45 | MS2 to MS3 change | Extended one claim into a source-linked argument workflow |
| 0:45–2:00 | Architecture | Separate interpretation, numerical evidence and statistical context |
| 2:00–3:00 | Jev design | Typed sequential choices, context inheritance and guarded compilation |
| 3:00–4:00 | ERE integration | Reproducible prototype packaging, exact mapper and read-only service |
| 4:00–5:15 | Live recorded example | Two supported facts, passed gate, separate diagnostic |
| 5:15–6:30 | Evaluation | Graph/schema improvements, conditional arithmetic validation and real browser test |
| 6:30–7:15 | Monitoring | Correlated logs, stage timing/tokens, readiness and bounded execution |
| 7:15–8:00 | Limits | Narrow profile, independent language evaluation and held-out ERE work remain |

## Questions to prepare for

**Did you train Jev?**  
No. Jev 1.14.0 is a hosted pretrained model. The work designed and evaluated its structured questions, adapters and integration. MiniLM is the separate project-trained relevance model; the ERE pilot is a separately fitted statistical model.

**Why use Jev when the old parser scored better on the old golden set?**  
The old golden set heavily reflects reviewed parser behavior. Jev’s contribution includes richer argument structure and handling of tested paraphrases/context. The experiments also show regressions and remaining errors. The decision is not supported by claiming Jev wins every dataset.

**Does structured output prevent hallucination?**  
It constrains the answer space and makes validation possible. It does not guarantee faithful interpretation. Source spans, candidate checks, eligibility rules and independent numerical evidence provide additional safeguards.

**Does 144/144 mean perfect accuracy?**  
It means independent arithmetic agreed for all 144 eligible saved schemas. Extraction and schema accuracy are evaluated separately.

**Why can both facts be true while the relationship remains unassessed?**  
Two correct observations do not establish that one caused or explains the other. The factual gate tests prerequisites, and the ERE report describes model selection within a particular fitted sample.

**What does CPI not being retained mean?**  
Removing its lag block improved BIC in this model and sample. It is neither a factual refutation nor proof of no causal effect.

**What happens if ERE fails?**  
The user keeps the completed factual results and receives an explicit statistical-context error or unavailable state.

**What monitoring is complete?**  
Stage and request logs, correlation, usage/timing fields, readiness and execution bounds are implemented; a cloud request trace was recorded. Custom quality dashboards and alerts remain future work.

**Suggested closing**

“My Milestone 3 work connected natural-language argument extraction to inspectable numerical evidence and reproducible statistical context. The system preserves the boundaries between those outputs, exposes uncertainty and failures, and gives us a testable foundation for broader evaluation.”

# Implementation reference

| Responsibility | Primary source location |
| --- | --- |
| API routes and HTTP behavior | `services/api/src/antagonist_api/main.py` |
| Jev sessions and wire validation | `services/api/src/antagonist_api/extraction/jev_client.py` |
| Argument prompts and extraction | `ml/src/antagonist_ml/inference/argument_prompts.py` and `argument_extraction.py` |
| Source inheritance | `ml/src/antagonist_ml/inference/argument_context.py` |
| Jev meaning and compiler | `ml/src/antagonist_ml/inference/jev_grounding.py` and `grounding_compiler.py` |
| Retrieval and observations | `services/api/src/antagonist_api/retrieval.py` and `observations.py` |
| Numerical checks | `services/api/src/antagonist_api/verification/` |
| Orchestration and factual gates | `services/api/src/antagonist_api/orchestration/argument_pipeline.py` and `argument_gate.py` |
| ERE metric mapping | `packages/contracts/src/antagonist_contracts/ere_mapping.py` |
| ERE attachment and client | `services/api/src/antagonist_api/orchestration/ere_adapter.py` and `services/api/src/antagonist_api/ere_client.py` |
| Scientific package | `ml/src/antagonist_ml/ere/` |
| Frozen service | `services/ere/src/antagonist_ere/main.py` |
| Canonical contracts | `packages/contracts/src/antagonist_contracts/models.py`, `argument.py` and `ere.py` |
| Browser runtime guards | `apps/web/api/contracts.ts` and `ere-contract.ts` |
| Parent argument and report UI | `apps/web/features/workspace/ArgumentWorkspace.tsx` and `ERERelationshipEvidence.tsx` |
| CI and test evidence | `.github/workflows/test.yml` and `tests/README.md` |

Contract changes require synchronized Python models, exported JSON schemas, generated TypeScript and runtime guards. Python projects use their own locked uv environments; frontend dependencies use npm’s lock. No root Python installation or production import from experimental runners is required.

# Source index

The links below are pinned to the inspected source commit. Experiment results, local integration checks and cloud observations retain their individual dates and scope.

1. [MS2 architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/ms2-technical-architecture.md)
2. [Current argument architecture](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/architecture/argument-verification-flow.md)
3. [First Jev experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-2026-11-04/README.md)
4. [Jev grounding v2](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v2-2026-11-04/README.md)
5. [Jev grounding v3](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v3-2026-11-04/README.md)
6. [Jev layer separation experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/jev-grounding-v4-2026-11-04/README.md)
7. [Initial argument decomposition](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-2026-11-04/README.md)
8. [Refined argument and schema evaluation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/README.md)
9. [Reviewed natural language metrics](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-decomposition-v2-2026-11-04/NATURAL_METRICS.md)
10. [Saved schemas to live FRED](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/experiments/harel/argument-fred-handoff-2026-11-04/README.md)
11. [November 4 integration review](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/argument-integration-review-2026-11-04/README.md)
12. [ERE frozen data and reproduction](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage1-2026-11-06/README.md)
13. [ERE report service evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage2-2026-11-06/README.md)
14. [ERE application integration evidence](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
15. [ERE method and integration handoff](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/ERE_MARTIN_REVIEW.md)
16. [Cloud deployment and monitoring record](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
17. [Argument pipeline code](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/argument_pipeline.py)
18. [Jev provider adapter](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/extraction/jev_client.py)
19. [Shared contracts guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/README.md)
20. [Exact ERE metric mapping](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/packages/contracts/src/antagonist_contracts/ere_mapping.py)
21. [ERE adapter and budget](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/src/antagonist_api/orchestration/ere_adapter.py)
22. [Test guide](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/tests/README.md)
23. [ERE statistical context UI](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/apps/web/features/workspace/ERERelationshipEvidence.tsx)
24. [ERE scientific selection](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/ere/selection.py)
25. [Recorded compatible live response](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage3-2026-11-06/live-argument-http.json)
26. [CI workflow](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/.github/workflows/test.yml)
27. [Metadata retrieval and reranking](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/rag_api/README.md)
28. [Source linked extraction](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/argument_extraction.py)
29. [Context resolution](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/argument_context.py)
30. [Two stage grounding](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/ml/src/antagonist_ml/inference/jev_grounding.py)
31. [ERE pipeline operation](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/ere/vertexpipeline/README.md)
32. [API operation and authentication](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/services/api/README.md)
33. [Recorded cloud trace](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/request-trace-logs.json)
34. [Frozen selection report](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/docs/milestones/ms3/evidence/ere-stage1-2026-11-06/selection-report.json)
35. [Frontend argument workspace](https://github.com/harelgabainew/AC215_3_Continents/blob/b27cbb49a3b0cabb8be92c571f35996213f4e20e/apps/web/features/workspace/ArgumentWorkspace.tsx)

