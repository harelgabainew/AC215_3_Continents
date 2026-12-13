# Antagonist — MS3 implementation plan, November 4 draft

## Implementation reconciliation — November 12, 2026

The [November 11 cloud record](evidence/cloud-deploy-2026-11-11/README.md)
supersedes the earlier unfinished-cloud status below: Pulumi deployment stacks,
Firebase sign-in/Hosting, Cloud Run API/RAG/ERE, Chroma VM/ingestion, correlated
Cloud Logging and a successful Vertex ERE snapshot/selection/validation pipeline
now have implementation and execution evidence. Cloud RAG runs with the trained
MiniLM reranker off; a cloud ERE diagnostic request is not recorded.

The pipeline publishes a fitted selection bundle, not evaluated forecasts or
a MiniLM training run. W&B tracking, Vertex MiniLM training, held-out ERE
evaluation/uncertainty, generated explanation and full operational/recovery
acceptance remain open. Source build commits and teammate approvals are not
inferred from image/run IDs. This documentation pass adds no new execution.
Earlier reconciliation notes and the original proposal below retain their dates;
the pinned November 3 plan and Harel's finished audit remain unchanged.

## Implementation reconciliation — November 6, 2026

The ERE diagnostic slice is now integrated through the application and UI on
contract 0.10.0: frozen seven-series histories → packaged notebook-equivalent
selection → internal read-only service → exact metric mapping after passed
factual gates → separate Statistical context. See the
[integration record](evidence/ere-stage3-2026-11-06/README.md) and
[Martin's review handoff](ERE_MARTIN_REVIEW.md) for implemented files, actual tests
and reproduction requirements. Monthly CPI growth and unemployment levels are
the current supported pair; ordinary YoY inflation does not match this report.

This supplements the earlier reconciliation below. The broader proposal's
chronological forecasting evaluation, uncertainty, generated explanation and
cloud workflow remain unfinished. The diagnostic does not validate the claimed
causal inference. Martin's review, remote artifact recovery and shared Sites
publication are separate from this implementation and its Git publication.
The original proposal and November 3 audit baseline remain preserved.

## Implementation reconciliation — November 4, 2026

This document retains the original MS3 proposal and its inspected pre-integration
baseline. The later [Jev integration plan](JEV_INTEGRATION_PLAN.md),
[current argument flow](../../architecture/argument-verification-flow.md), and
[implementation evidence](evidence/argument-integration-live-2026-11-04/README.md)
record the actual delivered slice and supersede the earlier route/module choices:

- One person’s argument stays in `input_type: single_claim`; discussion remains a
  separate demo/501 capability.
- Contract0.9.0 carries argument structure, statement executions, independent
  results and factual gates. No separate argument endpoint was introduced.
- Jev1.14.0 extraction/context/typed compilation replaced the production regex
  grounder. There is no flag-off regex fallback. Original baseline code links
  below are pinned to the planning commit for historical inspection.
- The parent/subclaim UI, selected evidence and whole-argument edit/recheck are
  implemented. Relationships remain unassessed; ERE, generated explanation, cloud
  delivery and fresh independent extraction acceptance remain unfinished.

The remaining ERE/research/cloud proposal below is still planning material.
Neither this reconciliation nor a passing local test establishes teammate
acceptance or completion of the whole milestone.


**Status:** Detailed proposal requested by Harel after completing his audit. Harel is the sole MS3 plan audit reviewer, and that audit is `Finished`. This plan remains a draft: audit completion does not settle its proposed method choices or establish implementation.

**Code baseline inspected:** `main` at `d6ea6dedde82f6060b07e41ca36a4470ca6e019a`. Source inspection establishes structure and behavior in code; it does not establish that services, tests or cloud jobs ran today.

**Review basis:** [Harel's completed audit](audit/audit-harel.md), including R1-01–R1-22, is the sole individual plan review. The supplied technical MS2 feedback and official course brief provide additional evidence. The [November 3 audited plan](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/docs/milestones/ms3/PLAN_ms3.md) remains pinned at `7e1eab07bfe02373d790da2467838245cfef8327`. No additional individual audits are required.

**Time constraint:** November 12, 2026, **10:00 PM ET**, according to the [official MS3 brief](https://harvard-iacs.github.io/2026-AC215/milestone3/). The earlier plan's 9 PM deadline was incorrect. Target an integrated release candidate by November 10, with November 11–12 for reproduction and fixes.

Paths in this document are repository-relative unless linked. **Existing** means inspected code; **new** means proposed work. Numerical scope limits and evaluation gates below are draft engineering choices, not measurements or additional statements attributed to Harel.

**Pre-implementation work requested November 4:** align the repository's Markdown
guides with the inspected implementation, current working allocation and this plan;
preserve historical evidence and the pinned audit target. The
[documentation map](../../README.md#documentation-maintenance),
[agent guide](../../../AGENTS.md) and [tracker](../../PROJECT_TRACKER.md#task-board)
record that preparation. This documentation work does not implement MS3 features.

## 1. The result we are building

Move Antagonist from checking one economic claim per request to analyzing a bounded economic argument: identify its claims and asserted reasoning, check eligible historical statements, assess which inference rules apply, obtain relevant empirical evidence, and explain what the evidence does and does not establish.

The central distinction is Harel's example: unemployment and inflation might both have changed as stated, while the claim that one caused the other remains unjustified. The product must preserve that distinction throughout extraction, calculations, statistical evaluation and presentation. Neither two supported premises nor a useful forecast establishes the asserted causal explanation.

### Required product behavior and dependency order

| Order | Required capability | Observable result |
|---|---|---|
| 1 | Argument extraction using Jev or a suitable alternative | Original source spans, atomic statements, premise/conclusion relationships, missing information and coverage are visible. This is required MS3 work. |
| 2 | Independent subclaim verification | Each eligible historical statement uses the existing retrieval, grounding, observations and deterministic verifier. Unsupported or ambiguous statements remain explicit. |
| 3 | Bounded inference assessment | Code distinguishes the speaker's asserted relation, an applicable reviewed rule, premise results and unanswered questions. |
| 4 | Economic Relationship Engine (ERE) | A catalog-wide eligibility workflow routes supported requests to evaluated forecasting and incremental-predictive-information capabilities. It explains unsupported operations and unavailable models. |
| 5 | Evidence-preserving explanation | A generated explanation cites the actual historical and statistical results, preserves their values and limitations, and identifies unresolved reasoning. |
| 6 | Integrated live experience | One browser request produces the related claims, inference assessments, applicable ERE outputs and explanation with traceable API/cloud execution. |

This is a product dependency order. Cloud setup, synthetic-data preparation and ERE method investigation proceed in parallel with extraction. Calling an external extraction model alone does not replace the project's own training workflow.

**Optional after required integration:** Supporting, Challenging and Judge agents. Possible Jev reuse for those agents remains a later discussion. Required explanation is a smaller, separate component and cannot be deferred with debate agents. Screenshot/OCR input, unrestricted debate, full ASPIC+ semantics, universal causal identification and automatic retraining are outside this MS3 proposal.

### What changes from the audited plan

- Argument extraction becomes required, rather than conditional on a forecast-only demo: [R1-04](audit/audit-harel.md#r1-04), [R1-10](audit/audit-harel.md#r1-10).
- ERE task/model selection becomes a bounded research deliverable. The fixed unemployment target, three-month horizon and XGBoost choice become candidates to evaluate: [R1-07](audit/audit-harel.md#r1-07), [R1-11](audit/audit-harel.md#r1-11).
- The workflow accepts catalog-wide requests and reports eligibility honestly. A declared first release of validated operations/artifacts replaces an implicit promise about every possible series: [R1-14](audit/audit-harel.md#r1-14).
- The three layer contributions remain required product goals; software delivery obligations are mapped separately: [R1-09](audit/audit-harel.md#r1-09), [R1-13](audit/audit-harel.md#r1-13).
- Pam owns cloud deployment; Harel and Martin share the remaining work. Dates start from November 4. The old submission checklist is not reproduced: [R1-18](audit/audit-harel.md#r1-18), [R1-19](audit/audit-harel.md#r1-19), [R1-20](audit/audit-harel.md#r1-20).

## 2. What the repository already implements

Preserve the working foundation. A directory, TODO or demo screen is not evidence that its planned capability exists.

| Area | Existing location | Verified baseline and consequence |
|---|---|---|
| Request handling | [API entry point](../../../services/api/src/antagonist_api/main.py) | `create_app` defines the active routes. `POST /api/v1/analyze` accepts the request schema's `discussion` value but returns HTTP 501 for it. Files under `routes/` are not the active implementation. |
| Single-claim flow | [AnalysisPipeline](https://github.com/harelgabainew/AC215_3_Continents/blob/c0897de/services/api/src/antagonist_api/orchestration/analysis_pipeline.py) | Resolves time context, retrieves candidates, grounds a claim, checks eligibility, fetches observations and verifies. Each call builds its own response envelope and analysis ID. |
| Grounding | [grounding.py](https://github.com/harelgabainew/AC215_3_Continents/blob/c0897de/ml/src/antagonist_ml/inference/grounding.py), [composition.py](https://github.com/harelgabainew/AC215_3_Continents/blob/c0897de/ml/src/antagonist_ml/inference/composition.py) | Reviewed rules, explicit series IDs and approved phrases interpret the claim. This is not a trained intent classifier. One claim can already involve multiple series or alternative reviewed readings. |
| Deterministic calculation | [quantitative_verifier.py](../../../services/api/src/antagonist_api/verification/quantitative_verifier.py), [compositional_verifier.py](../../../services/api/src/antagonist_api/verification/compositional_verifier.py) | Exact arithmetic and evidence validation already cover reviewed changes, comparisons and thresholds. Missing/ambiguous data can abstain. Causal language is not an arithmetic operation. |
| Historical observations | [observations.py](../../../services/api/src/antagonist_api/observations.py) | Fetches the points or complete annual windows required by a claim. It is not a long-history acquisition or training-dataset pipeline. |
| Retrieval | [retrieval.py](../../../services/api/src/antagonist_api/retrieval.py), [RAG service](../../../services/rag_api/README.md) | Metadata retrieval uses the pinned catalog, embeddings, Chroma and an active trained cross-encoder reranker. A relevance score is not a truth or causality score. |
| Catalog | [fred_catalog.json](../../../configs/fred_catalog.json), [shared catalog loader](../../../ml/src/antagonist_ml/catalog.py), [reviewed semantics](../../../configs/catalog.yaml) | 1,000 metadata records; numerical histories are not in the index. Frequencies include 502 monthly, 190 quarterly, 159 daily, 83 annual, 64 weekly and two NA records. Geography, units and adjustments differ. |
| Shared contracts | [models.py](../../../packages/contracts/src/antagonist_contracts/models.py) | Version 0.8.0. `claim_results` is a Python list, but there are no implemented argument-link, ERE or generated-explanation contracts. Decimal observation/calculation values are strings. |
| Argument processing | [discussion directory](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/services/api/src/antagonist_api/discussion) | Extraction, relationships, deduplication and evidence-graph files are placeholders. They are suitable extension points, not current functionality. |
| Frontend | [Workspace.tsx](../../../apps/web/features/workspace/Workspace.tsx), [workflow.ts](../../../apps/web/state/workflow.ts), [client.ts](../../../apps/web/api/client.ts) | Single-claim analysis is live. Discussion and screenshot flows use demo behavior. The client checks that the sole claim matches the complete submitted text. |
| Frontend validation | [contracts.ts](../../../apps/web/api/contracts.ts) | Explicitly expects schema 0.8.0 and exactly one claim. Adding backend lists will not make live arguments render. |
| Generation | [LivePerspectivesScreen.tsx](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/apps/web/features/perspectives/LivePerspectivesScreen.tsx), [agents directory](https://github.com/harelgabainew/AC215_3_Continents/tree/0dc571633e6d042c8a032e385db939a6a3936d94/services/agents) | Debate generation is not implemented. A separate faithful explanation component is needed. |
| Evaluation data | [grounding_development.json](../../../ml/data/evaluation/grounding_development.json), [evaluation README](../../../ml/data/evaluation/README.md), [golden dataset](../../../golden_dataset/README.md) | The grounding set has 30 development regression cases, not held-out multi-claim labels. The golden suite is useful existing regression coverage. Neither supplies ERE training targets. |
| Training | [reranker training project](../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md), [export_reranker.py](../../../ml/src/antagonist_ml/training/export_reranker.py) | A separate locked CPU project trains the reranker; immutable export/provenance patterns are reusable. There is no implemented ERE trainer, W&B integration or Vertex pipeline in the inspected production paths. |
| Local operation | [compose.yaml](../../../compose.yaml), [infra README](../../../infra/README.md) | Chroma, one-off ingestion, RAG, API and web are containerized with dependency health checks. DVC/GCS index storage is not a cloud model deployment. |
| Validation | [test guide](../../../tests/README.md), [CI](../../../.github/workflows/test.yml) | Offline, frontend, browser and isolated integration checks exist. The isolated browser/API test uses synthetic external dependencies; it does not establish live provider or cloud availability. |

**Reuse:** retrieval/reranking, reviewed semantics, time resolution, exact verification, evidence presentation, logging conventions, contract generation, container conventions and regression suites.

**Build:** extraction and inference representation, safe subclaim integration, numerical-history snapshots, ERE research/training/evaluation/serving, evidence explanation, live argument UI and cloud workflow. Current `ml/pyproject.toml` is lightweight; scientific/training dependencies need an explicit optional environment rather than being added indiscriminately to every API image.

## 3. Course engineering obligations and technical TA feedback

The course requires tracked reproducible serverless training, a staff-accessible serverless model/API, an automated ML workflow, accessible monitoring, and a documented/tested prediction API. Multi-GPU training is conditional. README instructions must cover reproduction, deployment, workflow invocation, API use and changes from MS2; evidence must show tracked training and a deployed response. These are delivery obligations, not a prescription for Jev, ERE or a particular economic target. [Official MS3 brief](https://harvard-iacs.github.io/2026-AC215/milestone3/).

| Engineering obligation | Proposed project implementation | Completion evidence |
|---|---|---|
| Tracked reproducible training | One actual ERE training run on Vertex AI, using the same locked entry point as local execution, tracked in W&B | Run ID, immutable inputs/config/code, metrics, trained weights and artifact hashes; another member can invoke it |
| Automated ML workflow | Vertex pipeline: prepare frozen data → train → evaluate/export candidate | Successful pipeline run with stage outputs and failure propagation |
| Serverless inference | A dedicated `services/ere_api/` Cloud Run service loading approved artifacts | Staff-accessible model prediction from the deployed revision, independently of a team laptop |
| Monitoring | Structured API/ERE logs with request IDs, versions, durations and failures | Saved Cloud Logging query and documented access |
| Tested API and reproduction | Typed ERE request/response, examples, contract/integration tests and runbooks | A second member calls the endpoint and traces its model/report; MS2 regressions remain intact |

These rows specify our proposed engineering choices. No cloud run, deployed endpoint or measured model quality is claimed by this plan.

### Javier's technical feedback, with its scope preserved

Javier's written MS2 feedback asks for a short explanation of what forecasting adds. It also says the evaluation did not show the API flow end to end in one run. The second point is a demonstration gap, not proof that the current single-claim API is disconnected. His feedback praises the modular services, reranker and deterministic verifier; there is no technical reason here to replace them. See the supplied-feedback record in [R1-21](audit/audit-harel.md#r1-21) and [R1-22](audit/audit-harel.md#r1-22).

The implementation of all three contributions below comes from Harel's product direction. Do not label the full scope as an explicit requirement of Javier's written email.

| Layer | Contribution and limit | Implementation boundary |
|---|---|---|
| Deterministic | Checks historical numerical assertions against observations, with precise units and periods | Existing verifier, invoked separately for each eligible subclaim |
| Probabilistic | Predicts a defined target with evaluated uncertainty; measures incremental predictive information on held-out data | ERE trained artifacts and versioned evaluation reports |
| Generative | Explains the evidence and unresolved reasoning without changing calculations or strengthening conclusions | New explanation component consuming typed evidence |

**Proposed short note:** Historical verification establishes whether particular numerical statements match the acquired observations. Forecasting adds an estimate of an unobserved target and evaluated uncertainty. A matched historical comparison can show whether a named predictor improved forecasts in the evaluated setting. The explanation connects those outputs to the user's argument, including disagreement, missing evidence and limitations. Predictive usefulness does not identify the cause of a historical event, and a forecast cannot replace a checked historical value.

## 4. Runtime design and boundaries

### One argument request

1. The browser submits the original text as `input_type: "discussion"` to the existing `/api/v1/analyze` route. Reuse the optional reference date/time zone; do not invent dates omitted from the argument.
2. A new `DiscussionPipeline` creates one analysis ID and one shared `TimeContext`. Extraction returns source-linked statements and asserted links.
3. Validate spans, IDs, references, limits and unsupported content. Preserve the original text separately from any normalized interpretation.
4. Retrieve candidates for each quantitative statement. Ground only through supported rules or an explicitly validated structured adapter. Ask for clarification or abstain where meaning is unresolved.
5. Verify eligible historical subclaims using the existing calculation path. Assign unique claim IDs before verification; preserve successes if another claim fails.
6. Assess each asserted inference against the bounded rule registry. Determine which ERE operation, if any, can address it. An unsupported causal assertion does not authorize choosing an arbitrary forecast instead.
7. Call the ERE service only for a supported task. Forecast requests use an approved artifact; incremental-information requests retrieve matching evaluation evidence. No fitting, all-pairs search or model selection occurs during analysis.
8. Assemble a typed evidence record and generate an explanation from it. Return the facts, statistical evidence, link assessments, coverage and open questions, even if explanation generation fails.
9. Render the response as a live argument analysis. Correlate the parent request with ERE and provider stages in logs.

### Preserve successful work and meaningful failure states

| Situation | Required behavior |
|---|---|
| Extraction service unavailable before any usable structure | Sanitized dependency error; no invented claims or demo fallback |
| Some text cannot be extracted or exceeds the supported argument limit | Partial coverage with source spans and reasons; never label it complete |
| Meaning is ambiguous | An open question tied to the claim/link; no confident verdict from a guessed interpretation |
| One historical data request fails | Per-claim execution failure; successful claims remain available |
| A historical statement is unsupported by arithmetic | Preserve the verifier's actual result and evidence; do not rewrite it to match a statistical model |
| ERE cannot support the request | Distinguish unsupported operation, insufficient history, missing artifact and unevaluated relationship |
| ERE times out | Preserve historical results; record `dependency_unavailable` for the ERE stage |
| Full model does worse than reduced/baseline | Return the measured negative result; this is successful evaluation, not a service error |
| Explanation fails validation | Withhold its prose and show the structured evidence plus an explicit explanation failure |

Proposed HTTP policy: 422 for invalid transport/schema input; 503 when an indispensable dependency prevents any usable analysis; 200 with `status: "partial"` and typed stage failures when usable results remain. Semantic unsupported/insufficient outcomes are successful assessments with reason codes, not fabricated numeric results. Define and test the exact policy before enabling the route.

The existing single-claim route behavior stays compatible. Its readiness probe must not suddenly depend on every new component. Expose argument/ERE capability status separately; distinguish process health, loaded-artifact readiness and temporary provider availability.

## 5. Argument extraction and bounded reasoning

### Provider selection: required capability, open vendor

Implement a provider-neutral `extract(text, context) -> ExtractedArgument` boundary. Jev is a candidate, not the name of the internal contract. TypeSafe's official documentation describes typed Choice, Score and Noul judgments; this does not itself demonstrate arbitrary claim-text/span extraction. Evaluate a candidate-span/classification design if using Jev, or select a structured-output text model that passes the same semantic tests. A schema-valid response is not proof of faithful extraction. [TypeSafe primitives](https://docs.typesafe.ai/primitives).

By the November 5 decision gate, compare a small number of feasible configurations on the development suite. Record provider/model identifier, schema/prompt version, latency, error rate, estimated cost and semantic scores. Choose one main implementation; avoid building a provider platform or training an extractor from scratch during MS3. Provider credentials stay server-side.

### Extraction representation

| Record | Required fields and invariant |
|---|---|
| Statement | Stable request-local ID; one or more exact source spans; verbatim text; separate normalized interpretation; type such as historical, forecast, causal or non-quantitative; negation/qualifiers; explicit or unresolved metric, geography, dates, units and quantity |
| Argument link | Stable ID; premise IDs; conclusion ID; source connective/span; asserted relation type and direction; no automatic acceptance of that relation |
| Roles | Premise/conclusion roles attach to the relevant link. An intermediate claim may be a conclusion in one link and a premise in another. |
| Coverage | Processed and unhandled source spans, reasons, overflow/partial flag and unresolved questions. Do not infer complete coverage from the extractor's own confidence alone. |
| Provenance | Provider/model, schema, prompt/policy versions, attempt status and elapsed time; no provider secret or internal chain-of-thought |

Specify span offsets as Unicode code-point offsets with half-open intervals into the exact server-echoed `submitted_text`. The current request validator strips leading/trailing whitespace: make this canonical-text rule explicit, retain the user's editor text separately, and highlight against the echoed text. Validate quoted substrings in Python and convert offsets deliberately in JavaScript. Test surrounding whitespace and Unicode; do not apply further normalization before checking offsets.

**Proposed initial bounds:** retain the existing 8,000-character input limit, support up to six substantive statements and twelve asserted links, and return explicit overflow. These replace the old unconfirmed three-claim assumption with a measurable proposal; freeze or reduce them after latency and quality measurements. A chain or shared premise should be representable within these bounds. Cyclic or otherwise unsupported reasoning structures remain visible with an assessment limit rather than being recursively evaluated without a bound.

Use the existing placeholders for real implementation:

- `services/api/src/antagonist_api/discussion/claim_extraction.py`: extraction interface, output validation and coverage.
- New `discussion/extraction_providers.py`: chosen provider adapter, bounded retry policy and versioned prompt/config access.
- `discussion/claim_deduplication.py`: repeated-mention grouping while preserving all source spans. Merge only when meaning, dates and qualifiers agree; disagreement is not duplication.
- `discussion/claim_relationships.py`: link validation, asserted types and rule assessment.
- `discussion/evidence_graph.py`: claim/link/evidence records using ordinary typed objects. No graph database is needed.
- New `orchestration/discussion_pipeline.py`: shared context, bounded orchestration and result assembly.

### ASPIC+-inspired subset

Borrow the distinction between premises, strict/defeasible inference and objections aimed at premises, conclusions or inference rules. The framework requires application-specific rules; it does not provide economic causal tests. This implementation is an application schema and reviewed rule registry, not a complete ASPIC+ reasoner. [Modgil and Prakken tutorial](https://research-portal.uu.nl/ws/files/6251168/ASPICtutorial.pdf).

Proposed registry: `configs/argument_rules.yaml`, versioned and reviewed. Each rule records its ID, permitted statement types, preconditions, checks, output strength, evidence requirements and unsupported cases.

| Rule/assessment category | First implementation |
|---|---|
| Reviewed arithmetic implication | Use existing exact calculations only when metric, units, periods and interpretation match. Strictness is conditional on those supplied premises and definitions. |
| Predictive inference | Attach a forecast or evaluated predictive-information report for the exact task; mark it defeasible and preserve uncertainty/coverage. |
| Historical causal assertion | Record the claimed cause/effect and assessed premises; return `needs_justification` and `causal_status: not_established` absent an implemented identification method. |
| Missing premise or ambiguous connective | Identify the unresolved link/question. Do not manufacture an implicit premise and attribute it to the user. |
| Conflict between statements | Preserve both statements and evidence. Flag a conflict only when their referents, periods and predicates are genuinely incompatible. |

Do not compute a percentage that the whole argument is true. A failed premise can weaken the presented argument without disproving its conclusion. An unsupported causal explanation differs from evidence that the causal claim is false. Full defeat semantics, preference learning and exhaustive logical closure remain outside scope.

### Connect extracted claims to the existing verifier safely

Add `discussion/claim_grounding.py` as a reviewed adapter. First use `ClaimGrounder` for atomic wording it already supports. For supported structured interpretations, validate source fidelity, candidate/catalog membership, metric definition, geography, periods, units, operation and alternative readings before constructing a `ClaimSpec`.

The current `claim_problem`/`check_problem` checks arithmetic eligibility; it does not prove an LLM's interpretation matches the source. Rephrasing arbitrary text into accepted grammar does not solve that problem. Mark a new structured grounding method distinctly and evaluate it independently. Unsupported meanings stay unresolved even if a JSON object can be formed.

Refactor a reusable internal claim-verification operation from `AnalysisPipeline` where needed, accepting the parent context and assigned claim ID. Keep its public single-claim behavior. Repeated calls to `analyze()` must not simply be concatenated: they currently create independent analysis IDs, contexts and the default `claim-1`.

Observation reuse must include acquisition/vintage identity. Existing IDs are `series_id:date`; two different snapshots for that series/date must not collapse into one observation. Deduplicate retrieval/provider work within a request where safe, while retaining evidence provenance.

## 6. Contracts and API integration

### Compatibility choice

Propose separate `ArgumentAnalysisResponse` and `ERERequest`/`EREResponse` schemas, initially version 0.1.0, alongside the existing single-claim 0.8.0 response. Dispatch on the request's `input_type`; the argument response also identifies `analysis_kind: "argument"`. Preserve the old single-claim runtime guard rather than relaxing it to accept arbitrary responses.

Define the new types in `packages/contracts/src/antagonist_contracts/models.py` and export them through `__init__.py`. Update the active FastAPI route's response declaration explicitly to describe both supported responses. Adding fields to a Python object without updating the response model can cause them to be discarded.

| Argument response part | Content |
|---|---|
| Envelope | Schema/kind, analysis ID, request correlation, original text, shared time context, overall execution status |
| Extraction | Source-linked statements/links, coverage and extractor provenance |
| Claim analyses | Statement ID, grounding/interpretation provenance, per-claim retrieval/reranking provenance, execution status, existing deterministic `ClaimResult` where applicable, reason codes |
| Link assessments | Link ID, asserted relation, matched rule or missing rule, premise-result references, empirical evidence references and unanswered questions |
| ERE results | Typed forecast/report outcomes, eligibility and separate model/data/evaluation provenance |
| Explanation | Validated evidence-linked prose, generation version/status and failure reason when unavailable |
| Open questions | Stable targets, missing fields and reasons; no unsupported conclusion hidden in generic warnings |

Wrap existing `ClaimResult` rather than forcing extraction or statistical outcomes into its `verdict`. For structured grounding, use the new wrapper's explicit provenance and leave the old `grounding` field unset if its `rule_baseline`/`fixture` vocabulary does not apply. Do not mislabel model-assisted interpretation as the old parser. `AnalysisResponse.model_version` currently means the reranker; extractor and ERE versions need separate fields.

### ERE interface

Proposed model-service endpoints: `POST /api/v1/relationships/analyze`, `GET /api/v1/capabilities`, and health/readiness endpoints. The application calls the service through new `services/api/src/antagonist_api/ere_client.py`; the browser continues using the main analysis API.

An ERE request identifies an operation (`forecast` or `predictive_information`), reviewed task/profile, target series/transform, predictor group when applicable, permitted horizon, origin/data cutoff, and parent analysis/claim/link IDs. Caller-supplied series IDs and fields must be validated against the selected profile; accepting arbitrary Python expressions or arbitrary feature definitions is unnecessary.

| ERE response part | Required meaning |
|---|---|
| Status and eligibility | Supported outcome or typed reason; distinguish data suitability from released artifact coverage |
| Task identity | Operation/profile version, target/predictors, units, transform, frequency and horizon |
| Temporal identity | Issue time, data cutoff, base period, target period, training cutoff and evaluation mode |
| Forecast | Estimated central value and interval when validated; nominal level, interval status and units |
| Predictive information | Full/reduced losses, paired count/dates, metric, validation/test split and report ID; historical scope separate from the current forecast |
| Provenance | Artifact/data/features/code versions, model family, report hash, revision policy and source references |
| Interpretation limits | Causality unestablished, unsupported directions or periods, uncertainty limitations and open questions |

Keep observed exact decimals and model estimates semantically distinct. Serialize numeric estimates as finite decimal strings with declared display precision; reject NaN/infinity, invalid units, reversed intervals and inconsistent dates. Internal estimators may use floats. Do not make decimal serialization imply exact prediction.

### Files that must change together during implementation

1. Python models and exports.
2. `scripts/export_contract_schema.py`, whose export list currently contains only the two single-claim schemas.
3. New schema files and representative success/partial/unsupported/error examples under `packages/contracts/schemas/` and `packages/contracts/examples/`.
4. `apps/web/scripts/contracts.mjs`, which also has an explicit two-schema list, and generated TypeScript outputs.
5. New argument/ERE runtime guards in `apps/web/api/contracts.ts` or a dedicated sibling module; preserve single-claim checks.
6. Backend/consumer contract tests and API/client deployment compatibility tests.

Do not edit generated TypeScript by hand. Any later change to shared single-claim shapes requires a deliberate version bump and coordinated release.

## 7. ERE research: resolve methods before full implementation

ERE is a workflow with numerical methods, data policies and evidence outputs; it need not be one monolithic learned model. The method decision must follow the empirical question.

### Questions the first version answers

| Operation | Question | Result/limit |
|---|---|---|
| Historical numerical check | Did the specified quantity change as stated over these periods? | Existing deterministic verdict and observations, subject to reviewed interpretation |
| Forecast | What does the selected model predict for a specified future target and horizon from an eligible origin? | Central estimate plus evaluated uncertainty, when supported |
| Incremental predictive information | Did adding this named predictor group improve out-of-sample forecasts of this target over the same evaluated dates? | Versioned matched full/reduced comparison |
| Inference assessment | What does the collected evidence justify about the speaker's asserted link? | Rule applicability and limits, including causal status unestablished |

A forecast of future inflation does not answer what caused inflation in an earlier period. Historical causal arguments can receive premise checks and applicable predictive context, with that mismatch clearly stated. In the initial UI, generate a forecast when it is explicitly requested in the submitted text. A separate predictive-context button would require a new typed action/request contract and is not part of this initial scope.

For this draft, “real-time” is provisionally interpreted as acquiring currently available data when needed, within declared cutoffs. Streaming and historical first-release reconstruction are not assumed. Confirm that interpretation at the method gate.

### Research gate: November 4–5

Harel and Martin share this investigation and record the decision in the
[open method decision record](ere-method-decision.md). Pam checks the chosen
training/serving resource requirements. The template's existence does not resolve
the gate. Use one short investigation, not an open model tournament.

| Decision | Required output before the first full training run |
|---|---|
| Task profiles | Exact target formula, units, frequency, horizon, origin and forecast question for each initial profile |
| Data transformations | When to use levels, differences, growth or rates; treatment of seasonal adjustment, missing values and incompatible definitions |
| Initial cohort | A preselected varied set of catalog series and directed relationships, including series outside the original four; rationale independent of observed performance |
| Model sharing | Per-series versus cohort/shared model; supported generalization and serving artifact lookup |
| Model family | One selected modest family and naive baseline(s), with runtime/dependency compatibility verified |
| Uncertainty | Interval construction, calibration data, reporting and release criteria |
| Evaluation | Exact time windows/folds, horizon-aware label exclusion, full/reduced feature groups and locked final holdout |
| Serving scope | Which tasks/artifacts/reports will be released, unsupported outcomes, latency budget and API examples |

**Concrete starting proposal for the investigation:** monthly observations, a one-period horizon, reviewed level/change/growth profiles, per-target models, and at least six targets with varied admissible unit classes. Include at least two beyond `UNRATE`, `CPIAUCSL`, `FEDFUNDS`, `INDPRO`, plus two predeclared directed predictor→target comparisons. The unemployment→inflation direction in Harel's example must be considered explicitly; the reverse direction is a different experiment. Select IDs and transformations after checking metadata/history. These are proposed pilot bounds, not a claim that six targets establish catalog-wide model validity.

Start with persistence and, where appropriate, seasonal persistence. Define each baseline in the exact target space: persisting an underlying level implies zero change, whereas persisting a growth rate predicts its last observed rate. Investigate a small autoregressive regularized model with intervals estimated from chronological out-of-sample calibration residuals, never training-fit residuals. Evaluate coverage without assuming independent errors or a guaranteed time-series coverage theorem. Retain shallow quantile boosting as an alternative if it better fits the chosen tasks and time available. Choose one learned family for the release. The old XGBoost quantile design is neither rejected nor preselected. Quantile models also require checking crossing and calibration; a quantile loss does not guarantee a valid interval. [XGBoost quantile example](https://xgboost.readthedocs.io/en/release_3.2.0/python/examples/quantile_regression.html).

### Catalog-wide eligibility, with honest coverage

Introduce `configs/ere.yaml` for versioned operation profiles and released coverage. `ml/src/antagonist_ml/ere/eligibility.py` evaluates any known indexed series/task against those profiles; it must not contain a hidden four-series whitelist disguised as a general workflow.

Eligibility has distinct layers:

1. **Identity and semantics:** catalog membership, unambiguous metric, relevant geography, known units/adjustment and reviewed transformation. Generic metadata geography is not automatically U.S. national coverage.
2. **Operation compatibility:** frequency/calendar, permitted horizon and lag structure, compatible predictor/target definitions. No automatic daily-to-monthly aggregation or interpolation without a reviewed policy.
3. **History suitability:** finite observations, required continuity, enough training/calibration/test history and overlapping predictor/target periods. Training needs full windows, not two endpoints.
4. **Information availability:** no future predictor or unobserved target label; explicit release/revision and cutoff policies.
5. **Released model/report:** matching artifact and evaluated scope. A statistically eligible series can still return `model_not_available`; an unevaluated relationship returns `relationship_not_evaluated`.

Reason codes include `unknown_series`, `unresolved_metric_definition`, `unsupported_operation`, `unsupported_frequency`, `unsupported_horizon`, `incompatible_series`, `insufficient_history`, `data_unavailable`, `model_not_available`, `relationship_not_evaluated` and `cutoff_not_supported`. Provider failures are execution errors, not statistical ineligibility.

The initial monthly profile may explicitly decline other frequencies. The architecture must permit additional profiles without rewriting the orchestrator. Current deterministic support also retains its own reviewed limits; catalog-wide ERE routing does not silently broaden the existing parser.

Publish three separate coverage denominators: metadata-profile eligibility across all 1,000 records; actual history checks among acquired series; released validated artifacts/reports. Distinguish `history_not_checked` from insufficient history. Do not fetch/train 1,000 models merely to populate a coverage table, and do not imply a six-series pilot measured every catalog history.

## 8. ERE data, experiments and artifacts

### Acquire histories separately from claim observations

Add `ml/src/antagonist_ml/ere/history.py` and a new `scripts/prepare_ere_data.py` command. They acquire bounded numerical histories and write immutable raw snapshots/manifests. Keep `ObservationClient.observations(claim)` focused on its existing exact claim requirements.

The acquisition layer must bound date ranges, retries and request volume; handle pagination and provider missing-value markers; preserve raw decimal values and dates; validate ordering/duplicates, units, frequency and realtime metadata; and report failures without replacing missing values with zero. Declare FRED-side transformations/aggregation explicitly, preferably acquiring native values and deriving features in shared code.

Store bulk responses/features under ignored `artifacts/ere/` locally and a versioned cloud location remotely. Commit small configuration/manifests and access instructions, not credentials or unbounded histories. Existing `data/index-backup.dvc` remains an index artifact; an ERE dataset needs its own manifest/pointer if DVC is used.

| Manifest | Required information |
|---|---|
| Raw snapshot | Series IDs, catalog hash, request bounds/parameters, acquisition times, source URLs, realtime intervals, raw file hashes, missingness and failures |
| Prepared dataset | Snapshot identity, task/transform versions, feature order/units, target formula, lag windows, eligible origins and exclusions |
| Split | Exact date windows, fold IDs, training/calibration/validation/test roles and per-origin label cutoff rules |
| Experiment | Configuration, random seed, code revision, lock/container versions, model/baseline definitions, tracking run ID and resource use |

Use a frozen revised-data snapshot for the first release unless the research gate chooses a feasible vintage-aware alternative. Label its historical evaluation **retrospective using revised data**. Fetching data today and imposing lags does not recreate what was known at past release dates. FRED's default realtime setting reflects today's information; historical information sets require explicit vintage treatment. [FRED realtime periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html).

At inference, record the newly acquired feature snapshot and verify compatibility with the artifact. A forecast origin, request timestamp, latest observed period, data cutoff and target period are separate fields. Unsupported stale/cutoff cases must be explicit. A historical replay uses saved out-of-sample predictions, never a current model trained on later outcomes.

### Chronological evaluation and matched comparisons

Implement reusable preparation, splitting and evaluation under new `ml/src/antagonist_ml/ere/`. Training and serving call the same transformation/feature code.

1. Freeze candidate task/cohort definitions, transforms, missing-data policy and splits before model comparison. Log excluded origins and denominators.
2. Use chronological expanding development folds and an untouched final test interval. For a forecast horizon `h`, include a training row only when its target outcome is available at that fold's fit cutoff. Filter by actual dates, not an assumed row offset when calendars are irregular.
3. Fit any scaler, imputer, feature selector or calibration procedure only on permitted data. Calibration must be distinct from the final test set. Future regressors cannot be supplied as if they were already observed.
4. Compare persistence with the learned target model. For predictive information, train a **reduced** model without the named predictor group and a **full** model with it, with otherwise identical target, eligible origins, folds, preprocessing rules and tuning budget.
5. Remove all declared transformations/lags of the named predictor group from reduced training. Do not zero a feature in the full model and call that a counterfactual intervention. Record remaining controls and correlated proxies rather than claiming complete causal isolation.
6. Save every evaluated origin's prediction, interval, target, fold, eligibility and failure. Compare full/reduced on paired origins; disclose exclusions instead of silently scoring different cohorts.
7. Select configurations using validation only, with a deterministic tie rule. Freeze artifact selection and interval policy before scoring the final holdout. A disappointing test result is reported, not tuned away.

| Measurement | Report and interpretation |
|---|---|
| Central forecast | MAE in target units, baseline and learned model, sample count and date range |
| Distribution/interval | Quantile/pinball loss where applicable, nominal level, empirical coverage, width, ordering failures and denominators |
| Incremental information | Paired `reduced_loss - full_loss` under a predeclared metric, both raw losses and results by fixed evaluation period |
| Coverage/reliability | Eligible/rejected origins, unavailable artifacts, prediction failures, inference latency and resource costs |
| Generalization | Per-target/profile results and declared cohort. Do not average raw MAE across incompatible units. |

Positive predictive improvement means better performance in that evaluation setting. Do not label it a probability of causality or statistical significance. Overlapping forecast horizons and serially dependent errors require care if formal uncertainty/significance for the comparison is later added. No significance claim is needed for this first descriptive comparison.

**Release gate:** freeze numeric interval-quality and model-selection criteria at the method decision, before final testing, with enough evaluation observations to interpret them. Invalid/crossed intervals cannot be served as valid. Weakly calibrated intervals must be labeled or withheld. A trained model may remain demonstrable as experimental even if a naive baseline wins, with that result disclosed; completion must still include at least one supported forecast with evaluated uncertainty and a completed full/reduced report. An all-unsupported service does not satisfy the product goal.

### Artifact identity and release

Add `training/train_ere.py` and `training/export_ere.py` under `ml/src/antagonist_ml/`, plus `ere/artifacts.py` and `ere/inference.py`. Reuse the existing reranker export's immutable-directory/hash-validation pattern, not its model-specific manifest.

An ERE artifact binds model files, task/profile and supported series, feature order/transforms, permitted horizons/origins, snapshot/split IDs, training cutoff, fitted preprocessing/calibration, evaluation-report hash, code/dependency versions and tracking run ID. Write the manifest only after all referenced files exist and validate. Serving checks hashes and compatibility before readiness.

The serving release points to an immutable approved artifact set and matching reports. No request downloads an arbitrary user-selected model, trains a new one or silently switches to a convenient fallback. A baseline result, if deliberately exposed, has its own method identity and cannot impersonate the trained model.

## 9. Synthetic argument data and extraction evaluation

Preserve `ml/data/evaluation/grounding_development.json` and its 30-case regression meaning. `tests/unit/test_grounding_evaluation.py` explicitly checks that dataset; changing its format would break an existing regression contract without measuring the new capability. Add companion data and a dedicated evaluator.

| New location | Responsibility |
|---|---|
| `ml/data/evaluation/arguments_development.jsonl` | Reviewed development arguments and labels for prompt/schema/provider work |
| `ml/data/evaluation/arguments_holdout.jsonl` | Frozen evaluation families not used for prompt selection or tuning |
| `ml/data/evaluation/arguments_manifest.json` | Dataset/schema versions, split hashes, family membership, generation provenance, reviewers and limitations |
| `scripts/generate_argument_cases.py` | Reproducible synthetic candidate generation from documented scenarios; generation does not automatically approve labels |
| `scripts/evaluate_arguments.py` | Scores saved or newly produced extraction outputs; separates provider failure, schema failure and semantic error |
| `tests/unit/test_argument_evaluation.py` | Meaningful checks on label alignment, split separation, denominator accounting and score calculation |

Each row records a case ID, source text, time context, scenario/template family, expected statements/spans, explicit and unresolved slots, premise/conclusion links and direction, expected coverage/abstention, provenance and label-review status. Numerical truth labels require source evidence or explicitly synthetic fixtures; generated economic narratives do not supply causal ground truth.

**Proposed initial size:** at least 30 development and 30 held-out reviewed arguments, with sufficient distinct families to keep template siblings and paraphrases in the same split. Expand if class counts cannot support interpretable reporting. This is a small engineering evaluation, not a claim of general language understanding. Harel and Martin cross-review labels; disagreements are resolved or explicitly marked ambiguous before using a case as a scored target.

Include simple and chained arguments, shared premises, repeated mentions, conflicting claims, true premises with unsupported causality, a false premise with a plausible conclusion, negation, direction reversal, missing dates/geography, percentage versus percentage points, seasonal/metric mismatches, limits/overflow and provider failures. Include paraphrases outside the old parser's grammar so the test measures useful new capability. Keep wording families separated across development and final testing.

Score the following separately:

- Statement precision/recall and source-span fidelity, with a declared matching rule that does not reward arbitrary ID choices.
- Premise/conclusion/link-type/direction accuracy, including missing and invented links.
- Preservation of dates, negation, quantities, units, geography and qualifiers; exact slot agreement where labels are unambiguous.
- Unresolved/unsupported detection and coverage reporting, including how much the system abstains.
- Grounding with oracle candidate series versus actual retrieval, so a retrieval error is not hidden inside an extractor score.
- Schema validity, provider failures, latency and cost. Report all attempted inputs, not just valid outputs.

Use the same provider and cases to compare a basic claim-list prompt with the argument schema where feasible. A claim-list baseline lacks links by design: report that structural difference rather than presenting it as a secretly measured superiority result.

**Draft release criteria to freeze on November 5:** all accepted records pass structural/source-reference validation; at least 90% statement/link precision and 85% recall on the reviewed held-out set; at least 95% preservation of explicitly labeled critical slots; no fabricated evidence, causal-proof assertion or silently dropped negation in the critical integration cases. Publish raw counts and class breakdowns alongside percentages. These proposed thresholds may be revised before final testing with written rationale, never quietly after inspecting the test results. Structural validation is necessary even when aggregate semantic targets pass.

If the held-out test drives another prompt/model change, it becomes development evidence. Version that iteration and create a fresh independent evaluation before claiming a new held-out score. Existing grounding/golden regressions remain separate from this suite, and neither suite is the ERE forecasting dataset.

## 10. Explanation and the live frontend

### Required explanation component

Implement new `services/api/src/antagonist_api/discussion/explanation.py`. Its input is the already assembled evidence record: original statements, checked interpretations, deterministic results, link assessments, ERE outputs, coverage and unresolved questions. It cannot call a calculator and replace stored results or invent a source.

Prefer structured generation with claim/link/evidence references and value placeholders. Resolve numeric placeholders from authoritative records in code. Validate that cited IDs exist and support the indicated topic, that dates/units/results match, and that unsupported stages are not described as completed. Any numerical prose emitted directly still needs exact-value checks. A valid reference alone does not prove the prose correctly interprets it, so include reviewed semantic-fidelity cases.

The explanation must distinguish observation from forecast, predictive evidence from causality, model estimates from exact calculations, and false statements from unresolved ones. It must identify when a report concerns a different period or predictive question. Return generation status and version separately from the verifier's own existing explanations. A deterministic evidence summary is a transparent failure fallback, not a successful generated-explanation result.

Use one selected generation provider and a bounded call. It may share a provider with extraction if that provider supports the required task, but a typed-choice model is not automatically a free-text generator. Optional agents in `services/agents/` remain outside this required component.

### Frontend work, including current single-claim assumptions

| Existing/new file | Planned change |
|---|---|
| Existing `apps/web/state/workflow.ts` | Add a typed live argument mode/result; current live mode is claim-only |
| Existing `apps/web/state/use-workspace.ts` | Replace/bypass discussion's local demo analyzer and simulated progress when entering the live argument flow; keep screenshot demo dispatch explicit |
| Existing `features/workspace/Workspace.tsx`, `LiveWorkspace.tsx`, `features/input/InputScreen.tsx` | Route discussion input into the actual argument workflow; preserve explicit screenshot demo behavior |
| Existing `apps/web/api/client.ts` | Add `submitArgument` with argument-specific validation and cancellation/error handling; preserve `submitSingleClaim`'s strict checks |
| Existing `apps/web/api/contracts.ts` and generated types | Validate new envelopes, IDs/spans, evidence references, estimates and partial results; do not relax the old exactly-one-claim guard |
| New `apps/web/state/use-argument-workspace.ts` | Request lifecycle, selected statement/link and invalidation of dependent results |
| New `apps/web/features/input/ArgumentInput.tsx` | Text/reference-time input, supported limits, loading, errors and retry |
| New `apps/web/features/arguments/ArgumentReview.tsx` | Original spans, interpreted statements, link list and open questions |
| New `apps/web/features/arguments/RelationshipEvidence.tsx` | Separate historical facts, forecast/uncertainty, predictive comparison and inference limitations |
| New `apps/web/features/arguments/EvidenceExplanation.tsx` | Validated generated explanation with links to authoritative records |
| Existing `features/review/model.ts`, `features/evidence/LiveClaimReview.tsx`, `LiveEvidenceMap.tsx` | Extract reusable presentation pieces where useful; do not force multi-claim results into single-claim assumptions |

A usable first layout can be a claim list plus selected claim/link details. A sophisticated graph editor is unnecessary. Distinguish the user's original wording from model interpretation and show unresolved meanings before the reader treats evidence as answering the intended question.

Display forecast target, horizon, units, observation/forecast boundary, cutoff, interval level/status, evaluated coverage and limitations. Full/reduced comparison is a separate historical-evaluation panel, not the difference between today's two forecast values. Two supported premises must not automatically produce a green causal link.

For this first version, editing the source argument reruns the whole analysis and invalidates all dependent link/ERE/explanation results. Do not silently carry results from an older interpretation onto edited text. Preserve old single-claim editing behavior in its own mode.

The browser currently uses a 90-second analysis timeout, and local Nginx a 120-second read timeout. Propose an application deadline below the browser timeout, initially 75 seconds, with bounded per-stage budgets and concurrency measured during integration. Existing 30-second provider calls multiplied across claims will not fit if run naively in series. Cache/deduplicate safe requests and limit parallelism; do not create unbounded fan-out. Browser abort alone does not establish server-side cancellation. Test server deadline enforcement and partial-result behavior before fixing final limits.

## 11. Training, cloud serving and operational handoff

### Packaging and local/cloud parity

The numerical logic lives in the shared ML package; the ERE service is a thin adapter. Proposed layout:

```text
ml/src/antagonist_ml/ere/
  history.py          # bounded acquisition and frozen-history access
  eligibility.py      # task/data/profile checks and reason codes
  features.py         # reviewed transforms and feature order
  splits.py           # chronological origins and label cutoffs
  evaluation.py       # baseline, intervals and paired reports
  artifacts.py        # manifest/hash/compatibility validation
  inference.py        # approved artifact + compatible features -> estimates
ml/src/antagonist_ml/training/
  train_ere.py         # actual fitting and tracked training outputs
  export_ere.py        # immutable deployable artifact bundle
services/ere_api/
  pyproject.toml, uv.lock, Dockerfile
  src/antagonist_ere_api/main.py
infra/ms3/
  pyproject.toml, uv.lock
  pipeline.py, submit_pipeline.py
  training-job.yaml, cloud-run.yaml
  README.md
```

These are proposed files; there is no implemented ERE service yet. New packages include the normal package initialization and tests. Keep estimator-specific adapters inside `ere/` if needed rather than importing experiment scripts at runtime.

Add locked optional ERE runtime/training dependencies in `ml/pyproject.toml` and a dedicated `ml/Dockerfile.ere` training target. The current ML image/exporter and lightweight API installation should not acquire cloud SDKs or training packages by default. `services/ere_api` installs the ERE runtime extra; the training image installs the additional training/tracking environment. Regenerate all affected uv locks and verify Python 3.13 wheel/runtime compatibility at the method gate. `infra/ms3` has its own locked cloud/pipeline SDK environment.

Proposed command interfaces to implement and document, not commands available today:

```text
python scripts/prepare_ere_data.py --config configs/ere.yaml --output <snapshot-dir>
python -m antagonist_ml.training.train_ere --config <frozen-config> --dataset <manifest> --output <run-dir>
python -m antagonist_ml.training.export_ere --run <run-dir> --output <artifact-dir>
```

Training must record a real parameter fit, not merely export existing weights or run a synthetic smoke. Distinguish diagnostic tiny runs from the release experiment. Local/cloud inference parity checks use the same approved artifact, input features and output tolerance.

### Cloud workflow owned by Pam

Pam owns the cloud project/region, service identities, image registry, versioned storage, secrets/access, Vertex execution, Cloud Run deployment, monitoring and rollback. Harel and Martin supply executable code, task/data/artifact contracts and small offline smoke inputs. Pam's handoff returns run IDs, immutable artifact URIs, service revision, invocation examples and log access.

Implement a Vertex pipeline using the locked component images: **prepare from frozen raw snapshot → train → evaluate/export candidate**. Parameters include snapshot/config hashes, code/image digest, seed and output location. Failed validation blocks candidate release. Cache only stages whose immutable inputs and code versions match; never cache a changing “latest” history fetch as if it were frozen. Pipeline authoring follows the [official pipeline guide](https://cloud.google.com/vertex-ai/docs/pipelines/build-pipeline), with exact SDK versions pinned during implementation.

The first successful tracked cloud run and the successful automated workflow may be the same execution. Log configuration, data/split identities, model/baseline definitions, training and evaluation metrics, per-origin output artifact references, resource use and final status in W&B. Record pipeline and training job IDs together. Define a deployment promotion step after artifact/report review; completing a training job does not automatically replace the serving model.

For serving, load and verify the approved artifact set at startup from versioned storage. Keep it read-only for requests; use temporary local storage only as a cache. Configure the server to listen on `0.0.0.0` and the provided `PORT`, with startup/readiness behavior matched to artifact loading. Follow the [Cloud Run container contract](https://docs.cloud.google.com/run/docs/container-contract); the current API's hard-coded local port and Compose-specific routing are not a ready cloud configuration.

Set measured CPU/memory, request concurrency, timeouts and maximum instances. Use a modest CPU configuration unless the selected model establishes a need for something else. Pam records expected training/deployment cost and a spending bound before repeated runs. Retain the previous approved revision/artifact pair for rollback.

### Explicit hosting scope

The required cloud deployment in this draft is the ERE prediction API. The existing web/API/RAG/Chroma stack may remain in local Compose for the integrated demonstration, calling that remote service. Staff must also be able to call the Cloud Run model endpoint without a running team laptop. Document this topology accurately; it is not a claim that the whole application is cloud-hosted.

Full-stack cloud hosting would require an additional decision about Chroma persistence, ingestion, image caches, proxy routing and identities. It is not silently included in the model-service task. In particular, `apps/web/nginx.conf` uses Docker's resolver and `api:8000`; deploying it unchanged is not a public cloud routing design.

For main API → ERE authentication, Pam must choose and document staff access and service invocation at the November 5 gate. An authenticated endpoint requires server-side identity-token acquisition from inside the API container and a supported staff invocation path. A deliberately public bounded endpoint is an alternative if agreed. Provider/cloud credentials never go in frontend bundles; do not assume credentials on the host automatically exist in containers.

### Observability and runbooks

Extend the current JSON logging conventions with parent request/analysis IDs, claim/link IDs, stage, status/reason, duration, artifact/data/report versions and provider failure category. Propagate correlation into ERE; a child service request ID may differ but must carry the parent ID. Do not log raw argument text, API keys or full provider URLs by default.

Add proposed `infra/runbooks/ms3-training.md`, `ms3-deployment.md` and `ms3-monitoring.md`. They specify exact commands, required identity/environment names, immutable artifact selection, redeployment/rollback, a saved Cloud Logging query, and how to diagnose extraction, history, artifact and timeout failures. Update root/component README documentation only when corresponding implementation exists, clearly distinguishing the MS3 changes from the MS2 baseline.

For future quality monitoring, define how prediction records join to realized target observations using task/origin/target/artifact identity. During MS3, historical evaluation and operational monitoring are available; a newly issued future forecast cannot already have observed real-world accuracy. Automatic outcome-triggered retraining is deferred.

## 12. Work packages and concrete acceptance

Every row below is planned, not completed. Harel and Martin share non-cloud delivery; choose one task lead and one reviewer at kickoff. Pam leads cloud work, with a second teammate exercising the handoff. Do not split implementation by stale owner comments from earlier milestones.

| Work package | Main locations | Dependency | Done when |
|---|---|---|---|
| A. Scope and contracts | `configs/argument_rules.yaml`, `configs/ere.yaml`, contract models/examples, method decision note | Baseline inspection and audit | Required argument shape, task profiles, provisional limits, model/evaluation decision and release policy are explicit |
| B. Extraction and synthetic evaluation | `discussion/claim_extraction.py`, provider adapter, argument datasets, `scripts/evaluate_arguments.py` | A's argument contract | Actual extraction preserves statements/links on reviewed examples; scores, failures and limits recorded |
| C. Multi-claim verification | New discussion pipeline/grounding adapter; existing retrieval/observations/verifier | A, B interface | One shared context; unique claim IDs; source fidelity checks; independent verified results and partial failures |
| D. Histories and ERE method | New `ere/history.py`, `eligibility.py`, `features.py`, `splits.py`; frozen manifests | A's research gate | Representative histories prepared; exclusions/cutoffs reproducible; scope beyond the old four considered and measured |
| E. ERE train/evaluate/export | `training/train_ere.py`, `export_ere.py`, `ere/evaluation.py`, `artifacts.py` | D | Real fitted model, baselines, held-out intervals/comparison, immutable artifact and report |
| F. Cloud workflow and service | `infra/ms3/`, `services/ere_api/`, new runbooks | Early schema/image smoke in parallel; E for release | Tracked cloud pipeline completes; staff call approved model; logs and rollback work |
| G. API evidence integration | `ere_client.py`, `claim_relationships.py`, `evidence_graph.py`, new response schemas | C, E/F service contract | Link receives applicable evidence with correct direction/time scope; causal limitations preserved |
| H. Explanation and frontend | `discussion/explanation.py`, new argument UI/state, client/guards | A fixtures early; C/G real integration | Live argument mode displays structured and generated results faithfully, including partial/error states |
| I. Integrated validation | New argument/ERE tests, existing CI/browser smoke, actual request trace | B–H | Required positive path and negative cases pass; single-claim regressions and reproduction checked |

### Contract between cloud and model/application work

Harel/Martin provide Pam: runnable image/entry point, locked configuration and data manifest, expected resource range, artifact/report schema, exit/failure behavior, and a tiny known input. Pam provides Harel/Martin: executable remote workflow, versioned outputs, endpoint/auth contract and correlation/log access. Validate this interface with a small smoke early; do not wait for final model quality to discover packaging/auth problems.

## 13. Schedule from the current state

Dates are November 2026. This is an aggressive proposal for roughly eight days of remaining work; feasibility depends on early method/provider decisions and verified cloud access. No passed date counts as completed work. If the team starts later, re-estimate the remaining gates rather than marking them done.

| Dates | Harel and Martin, shared | Pam, cloud | Gate and recovery |
|---|---|---|---|
| Nov 4 | Review this draft; define argument examples/contract; start extraction proof and ERE data/method investigation | Check project, permissions, budget, registry/storage and a minimal container/job path | Actual baseline and cloud access known; split task leads and reviews |
| Nov 5 | Freeze provider approach, first rule subset, ERE profiles/cohort/model/interval/splits, evaluation criteria; prepare small real histories and reviewed data | Freeze identity/hosting interface; compile/submit pipeline skeleton with diagnostic inputs | Decision note and executable component interfaces. If blocked, narrow supported operations/cohort or switch feasible provider before full implementation |
| Nov 6–7 | Complete extraction→subclaim path, ERE preparation/training/development evaluation/export, and argument UI from validated fixtures | Run actual tracked cloud training/pipeline; deploy an explicitly diagnostic candidate to staging and expose logs | Real subclaim results plus staging predictions. Candidate is not the approved release; no optional agent work |
| Nov 8 | Integrate link evidence and required explanation; score frozen argument holdout and ERE holdout; finish partial/error behavior | Promote the release artifact only after evaluation/report review; verify auth from API container, artifact loading, latency and rollback | One live argument traverses required layers. Feature freeze after this gate; any missing required layer is an explicit delivery risk |
| Nov 9–10 | Run regression/browser/integration checks, complete actual single-request demonstration, fix failures | A second member invokes workflow/service; verify reproducibility, monitoring and access | Integrated release candidate with measured limitations and reproducible instructions |
| Nov 11–12 | Reproduce from a clean checkout and fix blockers; preserve recorded evaluation and final scope | Check deployed revision/artifact/access and operational stability | Completion judged by evidence from the candidate; no untested feature expansion |

Product sequencing starts with extraction, while Pam's cloud work and the ERE investigation run concurrently. Shared ownership does not imply both people implement every file simultaneously: choose reviewable task boundaries, especially around shared contracts.

## 14. Verification and integrated demonstration

### Tests appropriate to the implementation

| Boundary | Proposed checks and locations |
|---|---|
| Source/graph integrity | `tests/unit/test_argument_extraction.py`: exact spans, Unicode/whitespace, IDs, negation, overflow, dangling links, repeated mentions and unsupported cycles |
| Semantic grounding | Extend reviewed grounding tests plus new adapter tests: unknown metric/period/unit stays unresolved; typed JSON cannot bypass eligibility |
| Discussion orchestration | `tests/integration/test_discussion_pipeline.py`: shared time/IDs, unique claim results, per-stage failures, no fabricated fallback, successful claims survive ERE failure |
| Contract boundaries | `tests/contracts/` and frontend guard tests: new schema examples, invalid references, finite estimates, units/date order, preserved single-claim compatibility |
| Data and eligibility | `tests/unit/test_ere_eligibility.py` and new history tests: frequency/unit/adjustment conflicts, missing periods, provider failures, unknown IDs and artifact/report coverage distinction |
| Forecast integrity | New `tests/ml/` ERE tests: feature/target cutoffs, no future labels, train-only preprocessing, chronological calibration, paired origins and removal of all declared predictor-group features |
| Artifact/service | New ERE service tests: hash mismatch, incompatible config, readiness, prediction parity, unsupported horizon/origin and no request-time fitting |
| Explanation | `tests/unit/test_evidence_explanation.py`: nonexistent evidence, changed number/unit/date, invented causal certainty, missing-stage claims and honest failure fallback |
| UI/integration | Extend `apps/web/tests/`, browser flows and `tests/frontend_integration/`: live discussion routing, claim/link selection, partial results, edits invalidate descendants, errors and actual API schema consumption |
| Existing behavior | Existing single-claim contract, grounding, observation, compositional, golden and frontend regression suites; RAG-specific checks when retrieval is changed |

Use saved synthetic/recorded inputs for ordinary CI, with provenance labeled. Tests that mock providers do not establish live-provider quality; a container build does not establish cloud deployment. Keep live service checks explicit and bounded.

Existing repository commands to use after implementation, from the root unless stated:

```text
uv run --project services/api --locked python scripts/export_contract_schema.py
uv run --project services/api --locked python -m pytest -q tests/contracts
docker compose --profile test run --build --rm api-tests
docker compose --profile test run --build --rm ml-tests
docker compose build web
```

Inside `apps/web`, run `npm run contracts:generate` and `npm run check`. Use the browser and isolated production-path commands in the [test guide](../../../tests/README.md). Add a dedicated ERE test target/environment to CI; do not silently install its optional scientific packages into unrelated default test jobs. New command names must be documented once implemented.

### Proposed acceptance demonstration

Harel left the exact demo open. This is a proposal to review after the ERE task decision, while retaining Javier's request for one actual integrated API run.

Choose an argument containing two checkable historical statements and an asserted relationship, plus an explicit forecast question for a released target/horizon. Use the unemployment/inflation direction from Harel's example if the selected profile supports it. Select periods by examining real data and state what the example illustrates; do not invent convenient observations or claim a handpicked demonstration measures general accuracy.

1. Submit that argument **once** through the live UI. Capture the canonical request and its analysis/correlation ID.
2. Show extracted source spans and the asserted relationship. Confirm the system preserved the intended direction and marked any unresolved terms.
3. Inspect each historical subclaim's actual observations, dates, calculation and verdict.
4. Inspect the applicable Cloud Run forecast and interval, model/artifact identity, plus the separately scoped full/reduced evaluation report. Show whether adding the predictor helped, hurt or remained unevaluated.
5. Show the generated explanation preserving the numerical results and explicitly retaining the limit on the causal assertion.
6. Follow the same parent ID through API and ERE logs. Save the sanitized request, response and corresponding logs together under proposed `docs/milestones/ms3/evidence/argument-run/`, with model/data/report identities.

The positive run must actually include extraction, historical checks, a deployed trained prediction with evaluated uncertainty, a completed predictive-information comparison, and generated explanation. A health check, separate component outputs or a mock response is not evidence that this path ran.

Also exercise small separate cases for missing dates, unsupported frequency/task, data-eligible series without a model, unevaluated relationship, extraction failure, ERE timeout and explanation failure. A case with two supported historical premises must leave an unestablished causal inference unestablished. A negative predictive result must remain visible as a valid result.

## 15. Decisions still open and scope recovery

The plan gives implementation locations and proposed defaults. The following are genuine research or team decisions, not blanks to fill with invented certainty.

| Decision | Proposed starting point | Evidence needed / deadline |
|---|---|---|
| Extraction provider and scope | Jev candidate-selection design or suitable structured-text alternative; six statements/twelve links | Semantic development results and latency; Nov 5 |
| Rule subset | Reviewed arithmetic, predictive inference, explicit unresolved causal assertions | Contract/examples and agreement on supported wording; Nov 5 |
| ERE meaning and methods | Current-data acquisition; first monthly profiles; bounded per-target pilot | History inspection, target-space baselines, one model family, calibration/splits; Nov 5 |
| Validated coverage | At least six proposed targets and two directed comparisons, selected before performance | Actual history eligibility, varied admissible cases and feasible training; Nov 5 scope, Nov 8 results |
| Quality/resource gates | Proposed extraction thresholds; measured interval/latency/release criteria | Freeze before final evaluation; no post-test threshold changes |
| Cloud access and hosting | Dedicated Cloud Run ERE; existing stack can remain Compose | Pam verifies staff access and container-to-service authentication; Nov 5 |
| Task leads and capacity | Pam cloud; Harel/Martin shared remainder | Team confirms concrete leads/reviewers and parallel work; kickoff |
| Final demonstration | One live argument including an explicitly requested forecast | Match to actual supported profile; Nov 8, executed by Nov 10 |

If the work exceeds capacity, reduce scope in this order: optional debate agents; elaborate graph/UI features; extra horizons/frequencies; number of model candidates/tuning runs; number of released target/relationship profiles. Preserve the generic eligibility path and disclose reduced coverage. Changes to the required minimum or evaluation protocol must be explicit, dated decisions.

Do not quietly make extraction conditional again, drop required explanation, substitute a forecast for causal identification, or turn failed training into a fabricated prediction. A reduced but complete argument→evidence→explanation path is more useful than many disconnected prototypes, but it still must deliver the required course training/deployment workflow and the three product contributions requested by Harel.

If ERE cannot produce a defensible supported forecast/report by the integration gate, record that as a blocker and discuss a revised minimum with the team and TA. Reusing the existing reranker for new cloud training could address part of the engineering requirement, but it would not fulfill Harel's ERE product goal and must not be presented as doing so.

Harel's sole plan audit is finished; further planning does not depend on other individual audits. The [discussion and decision record](audit/team-discussion.md) is optional and may capture discussions that actually occur. Revise this draft from decisions actually made, preserving Harel's original reasoning and the pinned review baseline. Research, evaluation and implementation gates above remain open until their evidence exists; audit completion does not imply team consensus or begin implementation.
