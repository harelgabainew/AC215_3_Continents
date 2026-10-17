# The Antagonist: whole pipeline logic and flow

**Audience:** Harel and the project team. **Updated through:** reference-time grounding `ca25e86` and shadow reranker integration `6f27e45`, October 17, 2026.

This guide follows the implemented logic from preparing metadata to showing a claim's result. For containers, storage locations, interfaces and component responsibilities, read the [technical architecture](current-technical-architecture.md).

The main path is:

**Claim → find candidate series → interpret the claim → fetch the required FRED numbers → validate and calculate → show the verifier's result.**

If enabled, a learned verdict model also makes a prediction after verification. Its result is displayed separately for evaluation.

**Jump to:** [Preparation](#1-before-a-claim-prepare-the-searchable-metadata) · [Request flow](#2-one-user-request-the-decision-flow) · [Worked example](#3-worked-example-unemployment-increased) · [Calculations](#5-calculation-rules-with-examples) · [Outcome labels](#6-verdicts-abstentions-and-failures) · [Training](#7-the-separate-training-and-evaluation-flow).

## 1. Before a claim: prepare the searchable metadata

This is Martin's metadata/retrieval workstream, combined with the pinned catalog and ingestion checks added during integration.

```mermaid
flowchart TD
    FRED["FRED metadata API"]
    REFRESH["Explicit catalog-refresh command"]
    CATALOG[("Committed catalog<br/>1,000 series descriptions")]
    INGEST["Ingestion job reads catalog"]
    CHUNKS["Clean notes and make sentence chunks<br/>Repeat the series definition in each chunk"]
    EMBED["Pinned embedding model<br/>Text to vectors"]
    STORE[("Persistent Chroma index<br/>Metadata chunks and vectors")]
    READY["RAG readiness checks<br/>All expected chunk IDs present"]

    FRED --> REFRESH --> CATALOG
    CATALOG --> INGEST --> CHUNKS --> EMBED --> STORE --> READY
```

1. A developer explicitly refreshes the catalog when needed. FRED supplies series descriptions, including units, frequency, notes and available observation dates.
2. The catalog is saved in Git so the team uses the same metadata. Starting the app does not automatically replace it with today's popular-series list.
3. Ingestion compares the existing collection's chunk IDs with the expected IDs. A complete index is reused. Missing chunks cause the affected series to be rebuilt; unexpected chunks cause a failure.
4. Notes are cleaned and split into sentence-preserving chunks, targeting 120 words of notes with one-sentence overlap when it fits. Each chunk includes its series definition.
5. The frozen encoder turns each chunk into a vector. Chroma stores the text, metadata, vector and ID such as `UNRATE#0`.
6. RAG becomes ready when the expected chunk set is complete. The recorded current catalog produces 1,288 chunks for 1,000 series.

**No numerical observation history is needed for this index.** A series description tells us what a number would mean; it does not tell us whether a particular claim is true.

Sources: [catalog refresh](../../scripts/refresh_fred_catalog.py), [ingestion](../../services/rag_api/ingest.py), [chunking](../../services/rag_api/chunking.py), [Chroma storage](../../services/rag_api/chroma_store.py).

## 2. One user request: the decision flow

```mermaid
flowchart TD
    INPUT["User submits one claim"]
    REQUEST["Validate request<br/>Check configured model artifacts"]
    RETRIEVE["Retrieve metadata candidates"]
    GROUND["Build ClaimSpec<br/>Series, dates, operator and units"]
    RESOLVE["If needed: exact metadata lookup<br/>for a model-selected series"]
    CHECK{"Interpretation complete<br/>and calculation allowed?"}
    ABSTAIN["Return a reasoned abstention<br/>Skip FRED observations"]
    FETCH["Fetch two exact points<br/>or two calendar-year windows"]
    VERIFY["Validate evidence and calculate<br/>Support, refute or abstain"]
    RESULT["Authoritative verifier result"]
    ENABLED{"Shadow model enabled?"}
    MODEL["Predict four-class label<br/>Keep it in a separate field"]
    RESPONSE["Assemble typed response<br/>Evidence, calculation and provenance"]
    UI["Display verifier result<br/>Optional model under provenance"]

    INPUT --> REQUEST --> RETRIEVE --> GROUND --> RESOLVE --> CHECK
    CHECK -->|"No"| ABSTAIN --> RESULT
    CHECK -->|"Yes"| FETCH --> VERIFY --> RESULT
    RESULT --> ENABLED
    ENABLED -->|"Yes"| MODEL --> RESPONSE
    ENABLED -->|"No"| RESPONSE
    RESPONSE --> UI
```

Operational failures are a separate exit from this diagram: an unreachable or incompatible dependency produces an HTTP error, not a claim verdict. For example, invalid FRED payloads return 503, whereas a valid FRED response reporting a missing observation can lead to an evidence abstention.

### Step 1 — Submit and validate the request

The browser sends this through Nginx to `POST /api/v1/analyze`:

```json
{
  "text": "The U.S. unemployment rate increased from May 2024 to June 2024.",
  "input_type": "single_claim"
}
```

The canonical frontend's **Single claim** tab uses this endpoint; its discussion
and screenshot tabs run explicitly labeled browser demos instead. Readiness and
analysis requests have 30- and 90-second deadlines, respectively. Cancellation is
separate from timeout, and analysis POST requests are not automatically retried.

The text must contain 1–8,000 characters after trimming. Invalid requests return 422. A `discussion` input returns 501 because extracting multiple claims is not implemented. The validated `reference_date` and IANA `time_zone` anchor relative expressions. The API captures one clock value, returns its time context and resolved periods, and rejects ambiguous ranges or frequency mismatches before fetching observations. See [grounding time context](../milestones/ms2/grounding-time-context.md).

Models are loaded when the API starts. If a configured artifact could not be loaded or was incompatible, this request returns 503 before retrieval. Leaving a model path empty deliberately disables that optional model.

### Step 2 — Retrieve candidate series: Martin's runtime contribution

The analysis API calls RAG `/search` with the claim text and a default `top_k` of 5.

- A leading known series ID takes the exact lookup path.
- A reviewed subject alias is prioritized ahead of semantic neighbors.
- Other wording uses embedding similarity over metadata chunks.

Semantic search returns distinct series, represented by their closest chunks. It increases the number of chunks searched if necessary to find enough distinct series.

For the example, the reviewed alias points to `UNRATE`, with chunk `UNRATE#0`. The API checks the returned metadata, catalog fingerprint, embedding revision and document version. An incompatible retrieval response is a 503 failure.

The retrieved information says **“UNRATE is a candidate and this is its definition.”** It does not contain the May/June numerical evidence or a truth label.

When `RERANKER_MODE=shadow`, RAG also scores the claim against up to five original
candidate documents with the trained cross-encoder. It logs a proposed order,
preserving exact-ID/reviewed-alias priority, but returns the original candidates
unchanged. The grounder below does not select a series just because it ranks
first. This diagnostic branch adds no frontend fields or verdict authority.
See [implementation, timing and validation](../milestones/ms2/reranker-shadow.md).

### Step 3 — Ground the whole sentence

The grounder converts the sentence into a `ClaimSpec`. It requires a complete match to one of the supported sentence forms, so an extra clause or negation is not silently discarded.

For the running example, the important fields are:

| Field | Interpreted value |
|---|---|
| `series_id` | `UNRATE` |
| `geography` | `United States` |
| `period_a` | `2024-05-01` |
| `period_b` | `2024-06-01` |
| `operator` | `higher` |
| `unit` | `Percent` |
| `aggregation` | `Exact observation comparison` |
| `transformation` | `absolute_change` |
| `comparison_basis` | `point` |
| `claimed_quantity` | Empty: the claim states a direction, not an amount |
| `unresolved_fields` | Empty: the required interpretation is available |

Month names become the observation dates used by monthly series. An ISO date on a quarterly series selects its published quarterly observation; the system does not calculate that quarter from monthly data.

With the rule baseline, explicit IDs and reviewed aliases identify the series. If the selector model is enabled, non-ID subjects go through the guarded three-series classifier, including reviewed aliases. A prediction that conflicts with a reviewed alias is rejected. Explicit catalog IDs and the newly reviewed DGS30 Treasury aliases bypass the selector. The latter use exact rules because the trained pilot covers only the original three monthly series. Dates, operations and units still use rules in either mode.

### Step 4 — Require metadata evidence for the selected series

A selected ID must have a validated retrieval candidate. The system does not accept a model's series prediction without index evidence.

If a trained selection is otherwise complete but its series was absent from the initial candidates, the pipeline makes one extra exact-ID search. If that still does not supply the candidate, the interpretation remains unresolved. This is a narrow recovery step, not an open-ended search loop.

### Step 5 — Check that the requested calculation is allowed

Before requesting observations, the verifier's claim check examines unresolved fields, catalog membership, operator, units, aggregation, quantity and chronological dates. For example, annual averaging requires an explicitly reviewed monthly series.

If the interpretation or method is not usable, the pipeline returns an abstention with a reason and skips FRED observations. A sentence that the parser cannot understand is not declared false.

### Step 6 — Fetch only the required numbers

The analysis API's observation client calls FRED directly. The FRED key remains on the server.

| Calculation | Request A | Request B | Required evidence |
|---|---|---|---:|
| Exact-point comparison | Exact date A | Exact date B | 2 observations |
| Monthly year-over-year | Same month in the prior year | Stated month | 2 observations |
| Calendar-year mean | January–December monthly dates of year A | January–December monthly dates of year B | 24 observations |

For the example, the requests are bounded to `2024-05-01` and `2024-06-01`. They use FRED's original values mode, `units=lin`; our verifier performs the requested change calculation.

The client checks response shape, counts, duplicate/unexpected dates, valid finite decimal values, configured bounds and realtime dates. A FRED missing-value marker `.` becomes a missing observation value. The second request uses the first response's realtime interval, keeping the pair consistent even across a date boundary.

Each observation gets its source URL, units and series definition from the catalog, plus the acquisition time and FRED realtime interval. These values remain in request memory and are returned to the UI. Ordinary analysis does not write them to Chroma or a history database.

### Step 7 — Validate evidence and calculate: the deterministic verifier

The verifier requires the exact expected dates. It checks evidence count and unique IDs, series definition, missing values, numerical bounds and consistent provenance. Missing required observations lead to abstention. It never silently chooses the nearest available date.

Only then does it calculate. Source decimals become exact rational numbers, avoiding binary floating-point comparisons. For a direction claim, it checks whether B is greater than, less than or equal to A. An amount claim must also match the stated amount under the relevant unit/rounding policy.

The result contains a verdict, observations, calculation, explanation and any reasons. The explanation is assembled from the actual comparison; it is not generated by an LLM.

### Step 8 — Optionally run the verdict model

If enabled, the decision tree receives the interpreted claim, returned observations and a flag saying whether a valid calculation was available. It constructs 14 structured features and predicts `SUPPORTED`, `REFUTED`, `NO_CONCLUSION` or `OUT_OF_SCOPE`.

It does **not** receive the verifier verdict, explanation or reference label. It can also predict after an interpretation/evidence abstention. It does not run as a substitute for a failed FRED or RAG request.

The prediction goes into `claim_results[].verdict_model`. The already-computed authoritative `verdict` remains unchanged, including when the two disagree.

### Step 9 — Assemble and display the response

The API adds an analysis ID, versions, selected metadata chunk, grounding implementation, warnings and provenance. The frontend displays:

1. What the user wrote.
2. The verifier's result or clarification/evidence message.
3. How the system interpreted the claim.
4. The actual evidence rows and calculation.
5. Definition and provenance, including the optional shadow prediction.

The browser validates the response before mapping it into the review workspace.
Claims & evidence offers claim filters, original input, inline edits with
rechecking, inclusion controls, an evidence map and a detailed evidence sheet.
Perspectives preserves the selected shared evidence and navigation, but live
supporting/opposing arguments and synthesis require future backend work.

The UI does not recalculate the live answer. A network or HTTP failure displays
an operational error instead of a result. Live failure does not automatically
switch to fixture data. Opinion and Context-dependent remain demo classifications;
ambiguous live claims show Needs clarification.

Source of the orchestration: [analysis_pipeline.py](../../services/api/src/antagonist_api/orchestration/analysis_pipeline.py).

## 3. Worked example: unemployment increased

Claim:

> The U.S. unemployment rate increased from May 2024 to June 2024.

The [saved FRED response from October 15](../milestones/ms2/evidence/fred-1000-live.json) contains these values. They illustrate the calculation; a future live request can reflect revisions.

| Observation | Value | Meaning |
|---|---:|---|
| `UNRATE:2024-05-01` | 3.9 | May unemployment rate, in percent |
| `UNRATE:2024-06-01` | 4.1 | June unemployment rate, in percent |

```text
A = 3.9
B = 4.1

Claim condition: B > A
                 4.1 > 3.9  → true

Difference: B - A = 0.2 percentage points
Verifier result: SUPPORTED
```

Changing only “increased” to “decreased” makes the condition false and gives `REFUTED`. Claiming “was unchanged” also gives `REFUTED`.

For this direction-only statement, the verifier does not require an amount in the user's text. It still reports the numerical difference as evidence.

### Percentage points and percent change answer different questions

| Claim, using the recorded values | Calculation | Result |
|---|---|---|
| “UNRATE increased by 0.2 percentage points …” | `4.1 - 3.9 = 0.2` | Supported |
| “UNRATE increased by 5.13% …” | `(4.1 - 3.9) / 3.9 * 100 = 5.128205…`, rounded to 2 decimal places | Supported |
| “UNRATE increased by 0.2% …” | The relative increase rounds to 5.1% at the claim's 1 decimal place | Refuted |

The words after the number select the calculation. The verifier must preserve this distinction even though the underlying series itself is measured in percent.

## 4. How series selection makes decisions

| Situation | What happens |
|---|---|
| `UNRATE increased from May 2024 to June 2024.` | Exact ID, rule parsing, metadata evidence required |
| Reviewed unemployment wording, selector disabled | Reviewed alias plus rule parsing |
| Subject within the three-series pilot, selector enabled | Scope guard → embedding → linear classifier → confidence/margin checks → alias consistency check |
| Model selects a series missing from the initial candidates | One exact-ID retrieval attempt for that series |
| Similar metadata but no executable interpretation | Abstain; similarity alone does not choose a truth result |
| Wording changes the population, adjustment or meaning outside allowed rules | Remains unresolved or is rejected by the selector's scope guard |

This prevents “find something similar” from becoming “verify a different proposition.” It remains a bounded parser and pilot model, not general language understanding. Inspect [grounding.py](../../ml/src/antagonist_ml/inference/grounding.py) and [classifier_baseline.py](../../ml/src/antagonist_ml/baseline/classifier_baseline.py) for the exact allowed forms and scope guards.

## 5. Calculation rules with examples

Examples below illustrate executable forms, not promises of a particular verdict. Actual outcomes depend on the retrieved values.

| Type | Example | Rule |
|---|---|---|
| Direction | `GDPC1 increased from 2024-01-01 to 2024-04-01.` | Compare the two exact published observations |
| Equality | `UNRATE was unchanged from May 2024 to June 2024.` | Require exact equality |
| Alternative comparison wording | `UNRATE was higher in June 2024 than in May 2024.` | Same direction check after normalizing the dates |
| Absolute rate change | `UNRATE increased by 0.2 percentage points from May 2024 to June 2024.` | Require correct direction and exact difference |
| Count conversion | `PAYEMS increased by 87000 jobs from May 2024 to June 2024.` | Convert 87,000 jobs to 87 in FRED's thousands-of-persons units |
| CPI index change | `CPIAUCSL decreased by 0.131 index points from May 2024 to June 2024.` | Compare index levels and their difference |
| Relative percentage | `UNRATE increased by 5.13% from May 2024 to June 2024.` | `(B-A)/A*100`; positive baseline; half-up rounding to stated precision |
| Year-over-year | `CPIAUCSL increased year over year in June 2024.` | June 2024 versus June 2023, not a calendar-year average |
| Annual mean | `UNRATE annual average increased from 2023 to 2024.` | Compare the means of 12 monthly values in each year |

Absolute amount units are explicitly reviewed for the three pilot series. Relative percentage claims allow at most six decimal places. A zero or negative baseline produces an abstention for relative change. Absolute amount matching is exact after unit conversion; the percent rounding rule is not a general tolerance for all calculations.

Annual means are limited to UNRATE, PAYEMS and CPIAUCSL. Missing any required month produces an incomplete-period abstention. Annual means and percentage results use up to six decimals for display, while direction checks use the exact values.

A CPI index-level change is not automatically an inflation-rate claim. A quarterly or annual series ID refers to the provider's observation and definition; it does not authorize a new aggregation of other data.

Sources: [period expansion](../../ml/src/antagonist_ml/periods.py), [catalog unit mappings](../../configs/catalog.yaml), [verifier](../../services/api/src/antagonist_api/verification/quantitative_verifier.py).

## 6. Verdicts, abstentions and failures

There are two output vocabularies in the current code. They should not be collapsed into one.

### Authoritative result shown by the frontend

| Situation | API result | Main UI meaning |
|---|---|---|
| Valid evidence; stated condition holds | HTTP 200, `verdict: SUPPORTED` | Supported |
| Valid evidence; stated condition does not hold | HTTP 200, `verdict: REFUTED` | Refuted |
| Interpretation complete, but evidence/calculation cannot support a decision | HTTP 200, `verdict: INSUFFICIENT_EVIDENCE`, with a reason | Insufficient evidence |
| Unresolved interpretation, including many unsupported sentence forms | HTTP 200, `verdict: null`, `eligibility: ambiguous` | Needs clarification |
| Invalid request | HTTP 422 | Request validation error |
| Discussion input | HTTP 501 | Input type not implemented |
| Unavailable/incompatible RAG, FRED or configured model | HTTP 503 | Service not ready; no claim verdict |
| Proxy cannot reach analysis service | HTTP 502/504 | Connection error; no claim verdict |

The contract and UI also understand `out_of_scope` and `not_verifiable` eligibility states. The current quantitative pipeline's abstention helper emits `ambiguous` when fields are unresolved and `in_scope` with `INSUFFICIENT_EVIDENCE` otherwise. It does not consistently assign every unsupported raw sentence a separate authoritative `out_of_scope` state.

### Optional learned prediction

| Model label | Intended interpretation |
|---|---|
| `SUPPORTED` | The model predicts that the interpreted statement holds |
| `REFUTED` | The model predicts that it does not hold |
| `NO_CONCLUSION` | The model predicts that interpretation/evidence is insufficient |
| `OUT_OF_SCOPE` | The model recognizes a capability outside the supported method |

For example, an explicit causal sentence may remain “Needs clarification” in the main verifier result while the shadow model predicts `OUT_OF_SCOPE` using a causal-language feature. That is possible under the current contract and is not an override. Unknown wording alone is not guaranteed to produce `OUT_OF_SCOPE`.

The main badge remains tied to the verifier in all cases. Retrieval distance, selector scores and tree leaf scores are not presented as probabilities of truth.

Sources: [response models](../../packages/contracts/src/antagonist_contracts/models.py), [verifier abstention](../../services/api/src/antagonist_api/verification/quantitative_verifier.py), [live verdict display](../../apps/web/features/claims/LiveVerdict.tsx).

## 7. The separate training and evaluation flow

Training is outside the user-request path. It produces an artifact that the API can load later.

```mermaid
flowchart TD
    SOURCE["Recorded FRED observation pairs"]
    DATA["Generate labeled synthetic cases<br/>Mark invented mutations explicitly"]
    SPLIT["Audit grouped train / validation / test splits<br/>Keep related source evidence together"]
    TRAIN["Fit on training data<br/>Choose settings using validation data"]
    EXPORT["Export portable JSON artifact"]
    EVAL["Evaluate exported inference<br/>on held-out synthetic test data"]
    ENABLE["Configure artifact path<br/>Restart API to load it"]

    SOURCE --> DATA --> SPLIT --> TRAIN --> EXPORT --> EVAL --> ENABLE
```

For the selector, features are subject embeddings from RAG `/embed`, and the model is logistic regression. Its target is a series ID or rejection. For the verdict model, features are structured capability and arithmetic signals, and the model is a decision tree. Its target is one of the four verdict classes.

The verdict dataset has 1,206 cases derived from 36 recorded source pairs, with controlled variations such as opposite directions, wrong amounts, missing data and unsupported methods. Source-pair mutations and date families stay in one partition. Dataset audits reject evidence overlap across splits.

The verdict training pipeline uses the deterministic validator to determine whether calculation features are available; its verdict is not a feature. Reference labels are generated and audited separately. The model therefore learns from heavily structured evidence and policy signals.

The recorded result is 204/204 on the synthetic verdict test partition. Shared scenario templates and development-informed feature design limit what that score proves. An independent, human-reviewed set of raw claims with fixed evidence is still needed to measure the whole path: retrieval, interpretation, acquisition, calculation and model prediction.

See [training data](../../ml/data/training/README.md), [selector training](../../ml/src/antagonist_ml/training/train.py), [verdict training](../../ml/src/antagonist_ml/training/train_verdict.py) and the [evaluation report](../milestones/ms2/evidence/verdict-model-evaluation.json).

## 8. Follow a result back to its source

When debugging or presenting a result, inspect these in order:

1. **Original claim and interpretation:** did we choose the intended series, dates, unit and operator?
2. **Selected series and chunk:** which catalog definition supported that choice, and was the match exact, alias-based or semantic?
3. **Observations:** are all required dates present, with the expected units, source and retrieval interval?
4. **Calculation:** does the formula implement the interpreted statement, including unit conversion or percent rounding?
5. **Authoritative result and reasons:** did the condition hold, or why did the verifier abstain?
6. **Shadow prediction:** does the model agree, and which model version produced it?

This order separates a retrieval/interpretation mistake from an arithmetic mistake or a learned-model error. Start in the UI's **Interpreted as**, evidence table and **Definition & provenance** sections, then use the [architecture's code map](current-technical-architecture.md#components-and-their-boundaries) to find the responsible module.
