# Phase 6 - ERE integration, reranker effectiveness and observable execution

**Implementation authorized by Harel on December 1.** Local implementation and
validation follow the plan below; the [completion report](PHASE6_IMPLEMENTATION_REPORT.md)
is authoritative for executed evidence, limits and remaining cloud acceptance.
The original detailed checklist is preserved as the review baseline. Its unchecked
items are not all unstarted; several combine local work with still-pending hosted
release, independent evaluation or user review. No main merge/deployment/state
retirement was authorized or performed.

## Outcome and sequencing

The goal is to demonstrate that the optional models execute correctly, improve or
add defensible information to the actual product, and leave traceable results in
both agent context and the UI. A green readiness endpoint, changed ranking or
completed fit alone does not establish that outcome.

Recommended order:

1. Preserve the current Phase 5 candidate and reproduce failures with trace IDs.
2. Audit Martin's pinned changes and agree on compatibility and output meaning.
3. Validate the ERE numerical core independently, then integrate its contract and
   API/worker paths, then connect the agents and existing relationship panel.
4. Establish reranker artifact compatibility and measure off/shadow/active on
   identical cases, including final grounding/verification effects.
5. Validate both components together and prove independent fallback/rollback.
6. Verify hosted execution and Cloud Logging through a separately reviewed rollout.
7. Hand the measured stage timings and stable functional baseline to Phase 7.

Logging fields and trace propagation are designed in step 1, implemented with each
component, and verified in the cloud in step 6. Do not postpone observability until
we have to diagnose the final deployment. Do not optimize broad concurrency in
this phase; collect timings and fix execution defects that prevent correct work.

## What inspection established

The current branch is `feat/ms4-frontend-cleanup`, committed HEAD `afbe12b`, plus
the uncommitted [Phase 5 release candidate](PHASE5_BRANCH_READINESS.md). Comparing
only HEAD would omit the restored UI/recovery flow and new agent contracts.

Harel supplied commit **`8787e1dd495e06fa63675d3421c25e0ad60bbc19`**. Git identifies it
on **`origin/ERE`**, authored by Martin Mayer-Krebs. The merge base with our branch
is `e72a3beee47f585a27e2e23b9f06835e6c294a66`. It is one large commit, touching
143 files (2,895 insertions, 10,579 deletions), with 16 paths overlapping our
uncommitted tracked changes. Overlap is not a measured merge-conflict count;
shared-type consumers outside those files also require review.

| Area | Current implementation | Martin's pinned proposal | Integration consequence |
| --- | --- | --- | --- |
| ERE route | Narrow frozen v1; opt-in on-demand v2 | On-demand only; removes `ERE_ON_DEMAND` | Route migration must be explicit, including unavailable fallback |
| Inputs | One premise predictor and one target for on-demand | Up to three distinct predictors from jointly asserted, supported premises | Reconcile Jev graph, required factual checks and per-source ownership |
| Output | Detailed fit/selection metadata | Retained status labelled `relevant`, long-run direction/effect, equation, fitted sample and vintage | Review numerical meaning and retain diagnostics separately from concise UI |
| Stored results | Existing v1 and single-predictor v2 records | Removes old envelopes; changes `ere_live` under the same 0.10.0 outer contract | Direct adoption breaks old saved Claim/Discussion results |
| Research | Snapshot/selection tools and frozen artifacts | Removes loaders, runner and Vertex bundle pipeline | Preserve reproducibility and the dynamic-modeling research plan |
| Cloud | Existing bundle/pipeline resources and service | Removes resources; service uses FRED secret | Requires state-aware migration review, not routine source merge |
| Our new consumers | Recovery receipts, Claim assessment, source-owned cases and coverage | Branch predates these additions | Regenerate every affected schema and test every current consumer |

Martin's `docs/decisions/D23-on-demand-multivariable-ere.md` explicitly records
that older stored results will not validate and that cloud migration needs review.
Its test counts and live PCE/INDPRO fit are teammate evidence, not results rerun
here. It also records that live multi-premise Jev extraction, Docker CI and cloud
on-demand execution were not verified. Do not treat that decision as team approval.

The current adapter calls ERE only after a passed factual gate. Mapping refusals
and nonpassed gates exit before its `ere_relationship_completed` log. The RAG
reranker emits comparison/failure events, but early unavailable/skipped/busy paths
primarily update process counters. Those are concrete logging gaps to investigate
across the full pipeline, not proof that cloud logs are currently absent.

## Three meanings the product must keep separate

1. **Factual checks:** did each statement match its specified observations and
   calculation? One failed required premise blocks this asserted relationship's
   factual gate; it does not prove the opposite claim or falsify unrelated comments.
2. **Logical status:** do those facts establish the asserted inference? Current
   `assessment_status=not_assessed` does not itself indicate a broken ERE call.
   Passing prerequisites is not a logical proof. Contradiction/entailment or causal
   identification would require separate specified methods.
3. **Statistical context:** what was actually fitted, on which transformed series,
   controls, sample and vintage, and what did that procedure report? Predictor
   retention is not a correlation coefficient. A signed model effect is not causal
   evidence or a universal relationship direction. Not retained is not no relation.

Martin's proposed direction is based on summed predictor lag coefficients divided
by one minus summed target lag coefficients. We must verify its assumptions and
units before exposing it to users or agents. His code withholds the effect for a
nonpositive denominator; inspect stability and near-zero handling rather than
assuming that check is sufficient. The branch does not compare fitted direction
with the language of the argument. Do not silently add an agreement verdict.

**Recommendation for this increment:** make the tested model result useful and
visible while retaining those distinctions. If Harel wants an actual correlation
coefficient or explicit claimed-direction comparison, propose it as a separate,
labelled operation with fixed transformations, lag, window and uncertainty policy.
Do not invent a threshold or relabel an ERE selection score to fill the UI.

## 6.1 - Diagnose, reconcile and integrate ERE

### 6.1.1 Preserve a baseline and trace the exact failure

- [ ] Preserve the reviewed Phase 5 files, evidence, UI captures and current runtime
  identities. Use an isolated integration checkout after the baseline is recorded;
  do not merge into the current dirty working tree or overwrite local experiments.
- [ ] Pin both the full baseline candidate and Martin's exact commit. Read the whole
  diff, including deletions, locks, deployment workflows and generated schemas.
  Classify changes as adopt, adapt, preserve for compatibility, or defer, with reasons.
- [ ] Trace representative Claim and Discussion sources end to end: Jev link and
  premise IDs -> grounded check semantics -> factual receipts/gate -> ERE mapping
  -> API/worker configuration -> actual service call -> numerical fit -> validated
  attachment -> source-owned agent packet -> final response -> displayed panel.
- [ ] Reproduce the PCE/INDPRO example and an eligible CPI/UNRATE control. For each
  stop, record the first failing boundary and exact reason: no link, failed or
  unresolved prerequisite, unsupported structure/metric, disabled route, auth,
  acquisition, fitting, deadline, response validation, stale revision, or rendering.
- [ ] Inspect current local and deployed revisions/flags independently; historical
  documentation is not current cloud configuration. Inspect actual reranker
  readiness/manifest here too, without assuming the old v2/v3 fault persists.
- [ ] Fix confirmed small bugs with narrow reproductions. A change to statistical
  interpretation, eligibility or scientific method is a designed change, not a
  small bug fix. Record before/after evidence for each correction.

**Deliverables:** `PHASE6_BASELINE_DIAGNOSIS.md` and `PHASE6_ERE_BRANCH_REVIEW.md`,
with per-boundary traces, source/branch identities and unresolved questions.
**Exit:** every benchmark's failure has an evidenced boundary, or an explicitly
identified missing observation; no blanket diagnosis of "ERE is broken."

### 6.1.2 Agree on compatibility and validate the numerical core

- [ ] Recommended adoption: on-demand multi-predictor computation and concise
  result presentation, with a versioned report envelope and old-result readers.
  Separate runtime retirement of v1 from deleting historical code/artifacts or
  cloud resources. Preserve the dynamic-modeling study's reproducible inputs/tools.
- [ ] Before adopting a changed shape, specify old/new response compatibility,
  unknown-version handling, queued-work behavior and immutable saved-result reads.
  Do not make old results disappear, silently refit them, or change their meaning.
- [ ] Compare our core and Martin's core on identical recorded FRED observations,
  vintage, preprocessing and settings. Identify intended differences versus bugs;
  use tolerances declared before checking output, appropriate to the numerical stack.
- [ ] Audit frequency alignment and aggregation, stock/flow metadata, annualized
  flows and indexes, seasonal adjustment, missing periods, history bounds, model
  transformations, ADF handling, lag choice, controls, rank deficiency and finite
  outputs. Verify that labels describe the transformed series actually fitted.
- [ ] Verify coefficient ordering, equation rendering, target lags, predictor
  membership, duplicate/control overlap, long-run-effect arithmetic and sign.
  Test near-zero/zero/negative denominators, unstable dynamics, zero effect,
  nonfinite values, insufficient history and degenerate/collinear inputs.
- [ ] Keep diagnostics needed for reproducibility (fit/selection policy, window,
  transformations, data identity and numerical warnings) in a typed detailed
  record or immutable referenced receipt. A lean visible summary must not erase them.

**Decision when this step is reached:** show Harel the branch comparison and real
example outputs. Recommended choice is staged on-demand adoption, legacy read
compatibility and retained research artifacts. Confirm the exact user-facing meaning
of retention/direction; present any statistical design tradeoff with evidence then.
**Exit:** independent arithmetic/controlled fit checks pass; unstable/unsupported
cases abstain honestly; the new compatibility contract is reviewable.

### 6.1.3 Integrate contracts and both execution flows

- [ ] Update Python contracts, exports, every affected schema (including preparation
  sessions/recovery and Discussion jobs), generated TypeScript, runtime guards,
  API client and numerical service together. Do not accept the teammate's generated
  files wholesale; they do not include our latest Phase 3-5 extensions.
- [ ] Support the reviewed jointly asserted multi-premise form. Keep at most three
  distinct predictors unless separately justified; preserve all premise statement
  IDs even when a repeated series is deduplicated. Reject either/or, same-target,
  unresolved and unsupported derived-series structures explicitly.
- [ ] Test actual Jev extraction against that graph contract. The new ERE service
  accepting a list does not prove Jev creates the intended premises and link.
- [ ] Keep original factual checks authoritative and their measurement windows
  separate from estimation history. Model a different transformation only with
  explicit scope labels, not as direct verification of the original metric.
- [ ] Test Claim initial verification and post-evidence recovery, and each Discussion
  comment through the shared path. Never combine premises across participants just
  because the thread contains matching series.
- [ ] Recompute ERE only for affected evidence dependencies. Retain unchanged facts;
  invalidate affected relationship context, case coverage and generated reports
  together. Verify stale publication rejection, cancellation, timeouts, capacity
  and revision mismatch without losing usable evidence.

**Exit:** real API -> ERE -> saved response works for both modes; old saved reports
still open; service failure cannot change a completed factual result.

### 6.1.4 Give agents and users the same truthful result

- [ ] Inspect exact Claim, support, oppose and arbiter packets. Each ERE receipt must
  carry source/link ownership, all premise IDs, target/predictors, method/version,
  transformations, sample/vintage, outcome and limitations.
- [ ] Update the current prompts narrowly. They presently prohibit interpreting
  predictor retention as direction; a newly validated signed model quantity needs
  explicit scoped instructions. No inference from a boolean `relevant` field.
- [ ] Verify coverage counts, citations and fingerprints with the new receipt.
  Test positive/negative/undefined direction, unretained predictors and failed fits;
  agents must not describe skipped work as no correlation or opinions as failed facts.
- [ ] Inventory every relationship surface: Claim evidence/detail drawer, Discussion
  comment evidence, recovery evidence, Assessment and Perspectives citations.
  Show prerequisites, statistical result and inference limits separately.
- [ ] Preview only the affected relationship panel with completed, blocked,
  unsupported and failed examples. Preserve the approved input/live-evidence/
  one-round-recovery/agent flow and Option A layout; no new pre-analysis gate.

**Decision at this step:** Harel reviews the targeted panel/copy preview before
presentation changes. **Exit:** the actual saved receipt, agent interpretation
and displayed explanation agree; a completed fit no longer appears indistinguishable
from a request that never ran.

## 6.2 - Establish actual reranker value

### 6.2.1 Diagnose and repair artifact/runtime compatibility

- [ ] Verify actual weights/tokenizer/config files, hashes, manifest, embedding
  revision, catalog fingerprint and chunk/document representation. Inspect local
  and deployed RAG images separately. A mode of `active` can still be unavailable.
- [ ] If incompatible, reproduce the precise mismatch with real-checkpoint tests,
  then restore a genuinely compatible model/representation pair or export one
  correctly. Never edit only a manifest label. Retraining is a separate measured
  proposal if restoration/export is insufficient.
- [ ] Test load and inference in the final RAG deployment target, not only Python
  unit tests or a model-build stage. Record readiness, startup time/memory and model
  identity; preserve exact-ID/alias priority and deterministic fallback.

### 6.2.2 Compare off, shadow and active through the whole pipeline

- [ ] Freeze a reviewed case manifest and expected metric/transform properties
  before tuning. Separate development cases from a reserved evaluation set; reused
  examples and synthetic controls must not be called independent acceptance.
- [ ] Use the same corpus, initial candidate pool, embedding, query, model weights
  and FRED vintage. First isolate reranking with recorded candidates; then run live
  end-to-end requests. Record initial/proposed/applied order and fallback reason.
- [ ] Cover ambiguous inflation measures, real/nominal spending, rate versus level,
  growth versus year-over-year growth, seasonality/frequency, explicit IDs, aliases,
  short/long paraphrases, negation, no relevant candidate, one candidate and errors.
- [ ] Measure relevant-series recall/rank and whether ranking was actually consumed
  by Jev; then measure correct grounding, unsafe confident grounding, abstention,
  completed correct factual verification, final verdict and latency. Include shared
  retrieval inside ordinary Claim, Discussion sources and recovery where invoked.
- [ ] Treat missing relevant candidates separately: reranking cannot recover a series
  absent from its pool. Repeated LLM output variation must not be credited to ranking;
  use paired repeated runs or replay to expose that uncertainty.
- [ ] Explain every changed final result. Require no new critical metric/ownership/
  factual errors on the declared checks. No measured benefit is an acceptable
  outcome: keep off/shadow rather than claim that loading weights improved truth.

**Decision after measured results:** show Harel the correctness, coverage, latency
and resource tradeoff, with a recommended deployment mode. No raw-logit threshold
or unreviewed training spend. **Deliverable:** `PHASE6_RERANKER_COMPARISON.md`.

## Shared validation cases and evidence

Freeze exact input text, expected graph/check semantics and source evidence during
6.1.1. The following is the minimum scenario coverage, not claimed gold labels:

| Scenario | Required demonstration |
| --- | --- |
| PCE falls >10%, therefore INDPRO falls, March-April 2020 | Factual receipts, correct route, actual fit or specific model limitation, matching agent/UI output |
| Adjacent-month CPI percent change -> UNRATE comparison | Existing supported control, before/after semantic compatibility |
| Year-over-year inflation -> unemployment | No relabelling as monthly inflation; any model context explicitly scoped |
| A and B therefore C; A/B/C therefore D | Real extraction, all required premises, correct joint request and attribution |
| Duplicate predictor / predictor also a control | Deduplicate model inputs without dropping statement provenance |
| Either/or / four distinct predictors / predictor equals target | Explicit ineligibility, no malformed or silently reduced model |
| One failed or unresolved prerequisite | Gate stops model work; independent factual evidence remains visible |
| No asserted inference / opinion / predictive claim | No invented historical eligibility or fabricated statistics |
| Positive/negative/zero/undefined model quantity | Independently checked arithmetic and honest wording; controlled data where appropriate |
| Short/gappy/collinear/unstable or mixed-frequency histories | Honest numerical abstention or validated aggregation, with diagnostics |
| Busy / timeout / FRED failure / invalid response / auth failure | Distinct machine outcomes, preserved evidence and observable logs |
| Recovery changes one premise / late result / reload old report | Correct dependent invalidation, no stale prose, compatible reads |
| Opposing, inflammatory and mixed Discussion comments | Source ownership survives ERE and agent construction |
| Reranker off/shadow/active, rule match and missing/busy model | Mode-specific ordering and fallback, tied to final grounding results |

Pair factual examples across Claim and a Discussion source. A controlled positive
statistical test is not proof of an economic relationship in live data. Record
failures and negative outcomes instead of replacing examples until they pass.

## 6.3 - Observability and independent release

### 6.3.1 Prove traceability locally and in Cloud Logging

- [ ] Trace request/job -> source -> analysis/link -> ERE or RAG request -> attachment
  -> agent report using stable IDs across async workers and service boundaries.
  Verify context survives thread/background execution, not just synchronous calls.
- [ ] Log one bounded outcome for every attempt and skipped decision, including
  disabled/ineligible/blocked, unavailable/busy, invalid response, timeout and success.
  Include phase durations, route/method, image/model/manifest/policy identity and
  sanitized reason codes. Avoid raw comments, prompts, tokens, FRED keys or URLs
  carrying credentials. Keep high-cardinality IDs in logs rather than metric labels.
- [ ] ERE logs distinguish acquisition, preprocessing/fit, validation and attachment;
  log selected series, sample counts and result identity where appropriate. Reranker
  logs distinguish candidates scored, proposed/applied ordering, protected rule
  matches, bypass and fallback. Do not expose logits as truth probabilities.
- [ ] Supply concrete Cloud Logging queries and export actual entries for a traced
  successful and unsuccessful request per component. Confirm the logged revision
  and identity match the API response and saved evidence. A local JSON log is not
  cloud evidence; a direct ERE call is not a complete application-flow test.
- [ ] Add useful counters/views for eligible-versus-executed ERE, refusal/error reasons,
  reranker availability/application/fallback and durations. Inspect existing
  dashboards first. Alert-channel changes remain a reviewed operational step.

### 6.3.2 Release ERE and reranking separately

- [ ] Keep rollback identities and independent capability switches for new behavior,
  even if frozen ERE stops being used for new requests. Disabled or unavailable
  optional models leave factual analysis and evidence navigation usable.
- [ ] Inspect Docker targets, scientific/model dependencies, memory/deadline limits,
  secrets, IAM, API/private-worker parity and readiness probes with real images.
  On-demand fitting changes CPU/memory/FRED requirements; measure before sizing.
- [ ] Keep legacy storage readers before deploying new writers. Test saved Claim,
  Discussion and recovery objects, not just fresh endpoint payloads. Freeze/drain
  active jobs across runtime-identity changes; never clear durable state to upgrade.
- [ ] Review Martin's resource removals against actual Pulumi state. Recommended
  first integration retains existing bucket/artifacts/resources, without continuing
  obsolete scheduled work. If retirement is accepted later, prepare a separate
  preview, retention/state plan and rollback with the stack owner. Do not run the
  branch's `pulumi state delete` instruction as part of routine code integration.
- [ ] Run local/container regression and the appropriate hosted CI on exact commits.
  The deploy-on-main workflows make a merge a deployment decision, not just code
  sharing. Prepare a matched API/worker/ERE/web rollout and an independent RAG
  promotion; verify old/new combinations cannot silently misread records.
- [ ] With rollout authorized, run authenticated hosted Claim and Discussion checks,
  correlate cloud logs, and test disabling ERE and reranking independently. If cloud
  access or rollout is deferred, mark cloud acceptance pending, not complete.

**Decision at release:** review concrete results, mode recommendation, migration
preview and rollback plan. Code integration does not authorize destructive state
changes, a main merge or deployment. Existing bounded provider budgets remain in
force; prepare a stated live-case/call budget before new paid validation work.

## Completion gate and Phase 7 handoff

Phase 6 is complete only when ERE's numerical behavior, both application paths,
agent context, existing UI surfaces and logged execution agree; the reranker's
actual effect and chosen mode are evidenced; compatibility/failure tests pass;
and the declared release environment has its own acceptance evidence. If only
local completion is achieved, state exactly which cloud checks remain.

Provide `PHASE6_IMPLEMENTATION_REPORT.md`, immutable run/trace manifests, the branch
integration record, reranker comparison and release/rollback instructions. Record
first-useful-evidence time and stage p50/p95 where sample size supports them,
otherwise list observed durations. These measurements feed Phase 7; they do not
predict that latency work is already done or that the system is ready for main.

The separate [dynamic-modeling research plan](ERE_DYNAMIC_MODELING_PLAN.md) remains
preserved. Held-out forecasting/ECM studies are not silently folded into this phase.
A future merge still depends on full-system QA and the existing release checklist.
