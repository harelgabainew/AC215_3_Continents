# Antagonist — Milestone 3 implementation plan

> **Historical October 23 plan.** Active planning is now the
> [November 4 draft](PLAN_ms3_v2.md), requested after Harel's audit. The priorities,
> assignments and dated gates below are preserved as original planning history;
> they are not current implementation instructions. The separate November 3
> [audit target](audit/README.md) remains pinned and unchanged.

**Prepared:** October 23, 2026  
**Working period:** October 23–November 12, 2026  
**Submission deadline:** November 12, 2026, 10:00 PM Eastern Time  
**Submission:** `milestone3` branch and full commit hash on Canvas  
**Status:** Agreed direction; implementation and evidence remain to be completed.  
**Open decision:** The Economic Relationship Engine's exact task, model family and evaluation design will be selected before implementation expands.

This plan replaces the proposed October 19–November 12 schedule. Planning dates use the team's calendar; the submission deadline above is explicitly Eastern Time. Requirements were checked against the [official MS3 guidelines](https://harvard-iacs.github.io/2026-AC215/milestone3/) on October 23.

## 1. Objective and completion criteria

By November 12, deliver a reproducible, deployed Economic Relationship Engine (ERE) with a tested prediction API, baseline evaluation and monitoring, integrated into Antagonist's evidence display. Add bounded multi-claim verification after the required workflow is working. Debate agents remain optional.

The required MS3 result is a traceable path from a versioned dataset to a trained artifact, evaluation report, cloud endpoint and user-visible result. The endpoint must execute the identified model; a placeholder response or health check does not demonstrate model serving.

Our completion criteria are:

1. A clearly specified economic modeling task, with a defensible baseline and a frozen evaluation protocol.
2. A completed, reproducible cloud training run, an automated workflow and linked experiment records.
3. A versioned model artifact loaded by an accessible prediction endpoint, with input validation and meaningful failure behavior.
4. A frontend view that explains the output, its data cutoff, units, provenance and limitations.
5. Passing relevant tests, documented logs and a second team member's reproduction of the submission candidate.
6. A complete submission package with evidence, instructions, slides and the exact submitted commit.

Successful evaluation does not require claiming that a complex model always beats its baseline. It requires a fair comparison, honest results and an explicit model-selection decision.

## 2. Starting point

The following describes source inspected on October 23. It is not a new production deployment or test-run record.

| Area | Existing foundation | MS3 work |
|---|---|---|
| Claim verification | Single-claim API, rule-based grounding, exact FRED observations and deterministic calculations | Preserve behavior; add a separate statistical-analysis contract |
| Retrieval | Metadata ingestion, Chroma, EmbeddingGemma and MiniLM reranking | Reuse where useful; decide hosting and persistence if this stack moves to the cloud |
| ML tooling | Containerized reranker training, locked dependencies, artifact export and validation | Reuse engineering patterns for ERE; add the selected task, dataset and cloud workflow |
| Frontend | Claim submission, evidence and calculation display | Add one focused ERE result view; expand to multiple claims only after the core path works |
| Discussion input | API currently rejects discussion requests; extraction and relationship modules are placeholders | Implement and evaluate bounded extraction if the schedule permits |
| Cloud infrastructure | Local Docker Compose, structured logs and runbooks | Add deployed prediction service, cloud training, pipeline and operational evidence |
| Debate agents | Future architecture notes | Optional prototype after required acceptance checks pass |

Useful implementation references:

- [Verification flow](../../architecture/claim-verification-flow.md)
- [Analysis orchestration](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/services/api/src/antagonist_api/orchestration/analysis_pipeline.py)
- [Grounding implementation](https://github.com/harelgabainew/AC215_3_Continents/blob/7e1eab07bfe02373d790da2467838245cfef8327/ml/src/antagonist_ml/inference/grounding.py)
- [Existing reranker training workflow](../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md)
- [Compose services](../../../compose.yaml)
- [Frontend guide](../../../apps/web/README.md)
- [Test guide](../../../tests/README.md)

Existing claim examples, golden verdicts and metadata embeddings are not automatically an ERE training dataset. ERE needs observation histories and a task-specific target.

## 3. Scope and priorities

### P0 — Required project commitments

- One bounded ERE task using an explicitly selected subset of economic series.
- Dataset construction, baseline, trained candidate and chronological evaluation.
- Experiment tracking, reproducible cloud training and an automated ML workflow.
- A deployed model API with versioned artifacts, validation, tests and accessible logs.
- A minimal frontend integration showing a real model response and its limitations.
- Documentation, evidence, reproduction and submission preparation.

### P1 — Product extension, conditional on P0 progress

- JEV argument parsing for a maximum of three atomic claims per input in the first release.
- Exact source spans, per-claim verification, partial failure handling and coverage reporting.
- Separate display of factual assertions and claimed relationships.
- A small set of additional charts needed to explain those results.

At the November 1 checkpoint, the team decides whether P1 fits the remaining capacity. If P0 is behind, P1 moves to MS4 and that decision is recorded in the README.

### P2 — Optional stretch work

- Initial Supporting, Challenging and Judge agents using a shared evidence package.
- Additional ERE tasks, horizons or model families after the selected task is reproducible.
- Broader discussion extraction, interactive relationship graphs and advanced dashboards.

P2 is excluded from the required completion checklist. It starts only after P0 is accepted and P1's disposition is clear.

### Explicit boundaries

- Predictive relationships and correlations do not establish causation.
- Statistical predictions cannot replace deterministic historical verdicts.
- A general economic argument-understanding system is outside this milestone's commitment.
- Large model searches, distributed training and multi-GPU work require a measured need.
- Automatic retraining and automatic production promotion are optional; one reproducible workflow and a controlled deployment are sufficient for the planned release.

## 4. Course alignment

The official rubric calls for tracked, reproducible cloud training; serverless model/API deployment accessible to staff; an automated ML workflow; documented monitoring; and a documented, tested prediction API. Alternatives to some named tools are allowed. Multi-GPU training is conditional on applicability. Submission also includes repository documentation, running-system evidence and a 15-minute team presentation with Q&A. See the [course requirements](https://harvard-iacs.github.io/2026-AC215/milestone3/) for the authoritative wording.

Our chosen implementation direction is:

| Capability | Planned implementation | Evidence to retain |
|---|---|---|
| Cloud training | Containerized ERE job on Vertex AI | Job identity, configuration, logs and output artifact |
| Experiment tracking | W&B | Run link, configuration, metrics and artifact references |
| Automation | Vertex AI Pipeline for preparation, training and evaluation | Completed execution and component outputs |
| Serving | Cloud Run prediction service | Service URL, revision, model identity and example response |
| Observability | Structured application logs in Cloud Logging | Saved query and request/error examples |
| API quality | Versioned contract and automated checks | API specification, test report and request examples |

Any change of platform should be documented with the equivalent capability and reproduction steps. A local training script or CI unit-test run alone is not evidence of a completed cloud training workflow.

## 5. Work allocation

These are proposed assignments based on the existing workstreams, not confirmation of each person's availability. Resolve capacity and any reassignment at kickoff. Each deliverable has one lead and a reviewer from another workstream.

| Workstream | Proposed lead | Reviewer / support |
|---|---|---|
| ERE task, modeling and evaluation | Harel | Martin reviews data and interpretation |
| Historical data preparation and FRED provenance | Martin | Harel reviews feature/target construction |
| Prediction contract and API integration | Martin | Harel reviews model contract; Pam reviews deployment |
| Cloud training, pipeline, deployment and monitoring | Pam | Harel packages training; Martin checks service integration |
| Minimal ERE frontend | Harel | Martin checks evidence and error semantics |
| Bounded JEV, if scheduled | Martin | Harel reviews extraction evaluation and presentation |
| Reproduction, README, slides and rehearsal | All; Harel coordinates | Each person reproduces another workstream |

Harel's first frontend deliverable is one result view. Expanded charts and discussion UI must not displace modeling/evaluation work. If infrastructure capacity is unavailable, reassign that work immediately and cut optional scope.

Every task record should identify its lead, dependency, acceptance check, evidence link and current status. Team members review one another's work throughout the milestone.

## 6. Decisions due by October 25

Create a short decision record beside this plan containing:

| Decision | Required answer |
|---|---|
| Product question | What useful question will ERE answer for an Antagonist user? |
| Target | Which quantity or relationship is estimated, in what units? |
| Input universe | Which series, geography, frequency and historical interval are supported? |
| Time semantics | What information is available at the prediction cutoff, and what horizon is evaluated? |
| Model comparison | Which baseline and bounded candidate family will be compared? |
| Evaluation | Which chronological splits, primary metric and selection rule will be fixed? |
| Data vintages | Are we using a frozen revised dataset or reconstructing historically available information? |
| Interface | What request, response and failure states must the API and frontend support? |
| Deployment | Which components are hosted, where do artifacts/state live, and how does staff access the endpoint? |
| Capacity and cost | Who owns each workstream, and what training/serving budget limits apply? |

The architecture remains open until this discussion. Begin with one primary task, one frequency and one horizon. Record any later scope expansion with its reason and evaluation impact.

One possible research question is: **Does adding past values of X improve predictions of Y compared with using Y's history alone?** This is an option for discussion, not the selected model specification.

## 7. ERE dataset and evaluation

### Dataset construction

1. Select a small, justified group of FRED series for the chosen task.
2. Save immutable raw observation responses with series IDs, retrieval time and revision/vintage parameters.
3. Produce a cleaned table with documented frequency alignment, units, transformations and missing-value rules.
4. Construct features and targets using the declared prediction cutoff and horizon.
5. Save split boundaries, dataset hashes, configuration and source-code identity in a manifest.
6. Store large snapshots in versioned artifact storage; keep manifests and reproduction instructions in Git.

Document seasonal adjustment, any resampling, lag construction and the treatment of incomplete periods. Fit learned preprocessing on the training portion of each evaluation split. Preserve missing values as missing until an explicit policy handles them; missing observations cannot silently become zero.

FRED's default historical values can include revisions made after the date being studied. A revised-data experiment must be labeled as such. A claim about real-time historical forecasting requires vintage-aware data and publication-availability handling. [FRED real-time periods](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) explain the distinction.

### Evaluation protocol

- Define training, validation and final test intervals before model selection.
- Use chronological holdouts or rolling/expanding-window evaluation appropriate to the chosen task. [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) documents the temporal-ordering issue.
- Account for forecast horizon and overlapping targets when separating training from evaluation data.
- Compare the candidate and baseline on exactly the same eligible observations.
- Select a primary metric suited to the target; document its units and direction of improvement. For a numeric forecast, MAE is one possible choice, subject to the task decision.
- Retain per-period predictions, residuals, sample counts and exclusions, not just one average score.
- Use validation results for model selection. Keep the final test set out of tuning; label any later reuse honestly.
- Inspect meaningful subperiods and failure cases without treating small slices as conclusive evidence.

If prediction intervals are shown, define their method and evaluate their coverage. Otherwise show held-out error and limitations without inventing a confidence percentage.

**Acceptance:** Another team member can rebuild the dataset, reproduce the split and run the comparison. The report identifies the selected serving model and explains wins, regressions or a negative result. A trained candidate is still evaluated if a simple baseline performs better.

## 8. Training, tracking and automation

Keep reusable modeling code separate from experiment output and cloud configuration. Reuse the existing locked-environment and immutable-artifact patterns, while selecting ERE's dependencies for its actual needs.

The intended training path is:

```text
Versioned observations -> preprocessing -> training -> evaluation -> immutable artifact
                              |               |            |
                              +---------- W&B records -----+
```

Training configuration should include data identity, split policy, transformations, hyperparameters, seed, dependency lock, code revision and hardware/runtime information. W&B records should link to dataset and model artifacts without uploading credentials.

Implement a small local training run first, then execute the same entry point in Vertex AI. Validate that the resulting artifact loads through the serving code and gives consistent predictions for fixed examples.

Build a Vertex AI Pipeline with explicit preparation, training and evaluation components. Components exchange versioned artifacts or manifests. Failed steps must be visible, and a failed run must not replace the serving artifact. Production deployment follows an explicit selection step.

**Acceptance:** A completed cloud run and pipeline execution can be traced to their inputs and outputs. Reproduction commands and expected outputs work from the submitted source. Document numerical tolerance where exact bitwise reproducibility is unrealistic.

## 9. API and deployment

### Product boundaries

Maintain two clearly identified result types:

```text
Historical claim -> existing grounding -> FRED observations -> factual verification
ERE request -> task validation -> feature preparation -> trained model -> statistical output
```

The frontend may show both, but statistical output must retain its own meaning and provenance. ERE failure must not silently change a completed factual verdict.

### Proposed prediction contract

Use a separately versioned contract, with a proposed endpoint such as `POST /api/v1/relationships/predict`. Finalize its route and exact schema after the task decision; this endpoint does not exist yet.

The request should identify the supported task/series, prediction cutoff and permitted horizon. The service validates the allowlist, available data and required history rather than accepting arbitrary undocumented configurations.

The response should include:

- Result type and status.
- Prediction, units, target period and baseline comparison where applicable.
- Data cutoff, data version and relevant observation provenance.
- Model version, preprocessing version and evaluation-report reference.
- Limitations, including any revised-data assumption.
- Request/correlation ID.

Distinguish unsupported input, insufficient history and unavailable dependencies. Share the validated contract with frontend code and test malformed input, missing data and model-loading failures.

### Deployment sequence

1. Deploy ERE serving independently with a small trained model as early as possible.
2. Store model and dataset artifacts durably with checksums and explicit versions.
3. Connect the existing application to the endpoint and document the complete request path.
4. Decide separately which existing API/RAG/frontend components are also hosted for MS3.
5. Test loading, startup, readiness, bounded requests, redeployment and rollback to the prior artifact/revision.

The required hosted prediction endpoint must be accessible independently of a developer's laptop. If the presentation uses a local frontend or a partially hosted application, document that topology accurately. Full migration of every Compose service is not a prerequisite for the first deployed prediction.

Cloud Run's default writable filesystem is ephemeral. Model artifacts and persistent Chroma state need an explicit storage/hosting design; the local `hf-cache` and Chroma volumes are not a cloud persistence strategy. See the [Cloud Run container contract](https://docs.cloud.google.com/run/docs/container-contract#file_system). Do not assume an object-storage mount provides suitable database semantics.

Use runtime credentials and appropriate service identities. Keep secrets out of Git, image layers, browser bundles, logs and screenshots. Record environment variable names and setup instructions. Set bounded instance counts, training resources and a cost budget during setup.

**Acceptance:** A fresh deployment loads the intended artifact and serves a real prediction. Staff access, operational configuration, persistence, redeployment and rollback are documented and exercised.

## 10. Frontend and bounded JEV

### Required frontend increment

Add one focused ERE view using the real prediction endpoint. Show the selected series/task, data cutoff, prediction with units and period, baseline context, model identity and limitations. Include loading, unsupported input, missing history and service-error states.

Add a time-series chart only where it explains the task. Distinguish observed values from predicted values and show the prediction boundary. Any interval must correspond to the evaluated method. Keep the existing single-claim workflow usable.

### Conditional JEV increment

If scheduled, limit the first discussion input to three atomic claims. Return source spans and distinguish historical quantitative statements, forecasts, opinions and causal assertions. Oversized or partially handled input must report what was processed and what remains unsupported.

Validate extracted claims before verification. If an LLM performs extraction, test semantic fidelity, including negation, dates, geography, units and qualifiers. Schema-valid JSON alone is not evidence of correct extraction.

Run eligible claims independently, with bounded external calls and per-claim errors. Preserve duplicate attribution when deduplicating work. A failed claim must not erase completed results for other claims.

Present each assertion and its evidence separately. For an argument of the form “X increased, Y decreased, therefore X caused Y,” the first two statements may be verifiable while the causal link remains unsupported. Do not compute an overall truth score by averaging verdicts.

**Acceptance if included:** A held-out set of reviewed multi-claim examples measures extraction fidelity, processed coverage, abstentions and errors. Report all denominators and show a partial-failure example. Extend the frontend only to the bounded contract actually implemented.

## 11. Monitoring, reliability and testing

Track request ID, endpoint, status, latency, model/data identity and failure stage. Keep secrets and unnecessary raw user text out of logs. Provide a saved Cloud Logging query that follows a request from entry to result.

Operational checks should cover startup/model-loading failures, provider failures, request timeouts, error rate and representative latency. Historical FRED acquisition needs bounded timeouts and any retries must have a finite retry budget. External failure returns a clear unavailable state; it never becomes a fabricated verdict or prediction.

Model-quality monitoring starts with recorded offline evaluation. Forecast accuracy can only be updated after the target observations become available. Document that delay and how later outcomes would be joined to predictions. Automatic drift detection and retraining are optional.

| Test layer | What it establishes |
|---|---|
| Data and unit tests | Date alignment, feature/target boundaries, missingness, transformations and validation |
| Model/artifact tests | Save/load parity, version checks and training/serving feature consistency |
| API integration | Real serving code with controlled dependency responses, including failure paths |
| Existing regressions | Single-claim grounding, numerical verification and existing frontend behavior |
| Cloud smoke checks | Deployed artifact loads; prediction and sanitized failure paths work |
| Reproduction check | Another team member can execute documented steps from the submission candidate |

Add tests as each component is implemented. Use small fixtures for routine checks and separately identified live checks for provider/cloud behavior. A passing mocked integration test must not be presented as evidence of live FRED availability.

## 12. Schedule and decision gates

| Dates | Work and lead | Required checkpoint |
|---|---|---|
| Oct 23–25 | All: task, scope and contract decisions. Martin: data inventory. Harel: evaluation specification. Pam: cloud access, storage and budget setup. | Written task/evaluation decision, assigned owners, dataset schema and API contract draft. Cloud prerequisites tested. |
| Oct 26–29 | Harel + Martin: dataset, baseline and first trained model. Pam: training container and early serving deployment. | Versioned dataset, reproducible local run and first real prediction from Cloud Run. |
| Oct 30–Nov 1 | Pam + Harel: tracked Vertex training and automated workflow. Martin: API integration. | Completed cloud training, pipeline evidence and artifact identity visible in the API. Decide P1 scope. |
| Nov 2–5 | Harel: evaluation and minimal frontend. Martin: integration and any scheduled JEV. Pam: monitoring, restart and deployment checks. | Model comparison report and integrated frontend/API demonstration with documented logs. |
| Nov 6–8 | All: cross-workstream reproduction, error cases and regression fixes. | Required completion criteria pass. Scope freeze at the end of Nov 8. Optional work is accepted or explicitly deferred. |
| Nov 9–11 | All: clean reproduction, README, evidence, slides and rehearsal. | Submission candidate reproduced by a second member; evidence and links correspond to that candidate. |
| Nov 12 | All: final review, branch/hash verification and submission. | Full commit hash submitted before 10 PM ET; access and presentation material verified. |

Testing and documentation accompany each phase. The final period is for verification and presentation preparation, not the first attempt to deploy or integrate components.

### Recovery rules

- **Task still broad on October 25:** reduce to one target, one horizon and a small series set before adding architecture complexity.
- **Cloud path not working by October 29:** stop optional feature work and focus on a small trained model, access, packaging and serving.
- **Pipeline or serving incomplete on November 1:** defer JEV and all agents; finish the required ML workflow.
- **Candidate underperforms:** report the result, inspect implementation and choose the serving model using the predefined evaluation policy. Avoid repeated tuning against the final test set.
- **ERE is not feasible by November 1:** select a smaller trained ERE task first. A switch to the existing reranker as the milestone's primary model requires a documented project-scope decision and alignment with the TF; it is not an automatic completion claim.
- **No complete integrated demonstration by November 5:** stop new scope and resolve integration, observability and reproduction.
- **After November 8:** allow release-blocking fixes, evidence and documentation updates; defer feature additions.

## 13. Evidence, documentation and submission

Keep small sanitized evidence under `docs/milestones/ms3/evidence/`. Store model weights and bulk datasets in versioned artifact storage. Each evidence record should identify its command or procedure, timestamp, code revision, relevant data/model identity, outcome and limits.

The planned submission package includes:

- Task specification, data manifest and evaluation report with per-period results.
- Training configuration and completed cloud/pipeline execution references.
- Artifact manifest linking the serving model to its training run.
- Example API requests/responses and frontend captures for success and failure cases.
- Operational log examples, test results and an independent reproduction record.
- Redeployment, credential setup, troubleshooting and rollback instructions.
- README changes explaining the MS2-to-MS3 additions, actual deployment topology and deferred scope.
- Presentation slides and a short live-demo runbook.

Keep the `milestone2` submission record intact. Prepare `milestone3` from the intended reviewed implementation, and verify that all required source, training code, configs and documentation are included. Do not accidentally inherit an old branch's exclusions if they would make MS3 irreproducible. Check links and file availability on the actual submission branch.

Use a submission tracker with separate fields for commit hash, cloud service revision, artifact identity and data version. The Git commit alone does not identify independently stored model weights or a mutable service deployment.

## 14. Presentation and shared understanding

Suggested 15-minute allocation:

| Minutes | Content |
|---|---|
| 0–2 | User problem, MS2 foundation and specific MS3 increment |
| 2–5 | ERE task, dataset, baseline and evaluation results |
| 5–8 | Training, tracking, pipeline, artifact and deployment path |
| 8–12 | Live prediction and frontend evidence; one limitation or failure case |
| 12–15 | Design tradeoffs, monitoring, remaining limitations and MS4 priorities |

Each person should be able to explain the target and baseline, date splits, FRED revision policy, artifact provenance, training/serving consistency, cloud topology, credentials, logs and failure behavior. Rehearse navigating the relevant code and answering from understanding.

Prepare one primary live example and a clearly labeled recorded fallback with matching versions. An unavailable live dependency should be explained as such. Never present recorded output as a current live request.

## 15. Completion tracker

All items below start unchecked because this document records a plan, not new completion evidence. Add evidence links when checking an item.

### Required

- [ ] Task, scope, owners and model-evaluation decision recorded.
- [ ] Versioned dataset with documented date, revision and feature policies.
- [ ] Baseline and trained candidate evaluated under the fixed protocol.
- [ ] Completed reproducible cloud training run with tracking and artifact identity.
- [ ] Automated pipeline completed and outputs retained.
- [ ] Deployed model API serves real predictions and exposes model/data identity.
- [ ] Minimal frontend uses that API and communicates evidence and limitations.
- [ ] Logs, access instructions, failure behavior and operational limits verified.
- [ ] Relevant unit, integration, regression and deployed smoke checks pass.
- [ ] A second team member reproduces the submission candidate.
- [ ] README, runbooks, evaluation, screenshots and other evidence are complete.
- [ ] Slides and demo rehearsal are complete.
- [ ] `milestone3` contents, full commit hash, hosted access and submission are verified.

### Conditional and optional

- [ ] November 1 decision recorded: include or defer bounded JEV.
- [ ] If included: JEV extraction, partial failures, evaluation and UI accepted.
- [ ] If attempted: agents cite shared evidence, preserve deterministic results and can state that no supported case exists.
- [ ] Deferred items and their reasons are recorded for MS4.

The required project commitment is complete only when its implementation, evaluation, deployed behavior and reproduction evidence agree.
