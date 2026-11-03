# Antagonist — Milestone 3 implementation plan

**Team review draft · November 3, 2026 · Revised after MS2 feedback**  
**Delivery:** `milestone3` branch on GitHub; submit its **full commit hash** on Canvas.  
**Deadline:** [November 12, 2026, at 9:00 PM ET](https://harvard-iacs.github.io/2026-AC215/milestone3/). Have the submission package ready by **November 11**.  
**Status:** Proposed scope and assignments, not a record of completed work. At the first checkpoint, record what actually runs, with links. Intended repo location: `docs/milestones/ms3/PLAN.md`.

## 1. What we are delivering

**One economic forecasting task, one controlled comparison, and one working cloud prediction service.** The Economic Relationship Engine (ERE) will forecast the three-month change in U.S. unemployment. A separate historical evaluation will test whether adding inflation information improves that forecast. Antagonist will show both results without treating either as proof that inflation causes unemployment.

| Priority | Commitment | What counts as done |
|---|---|---|
| **P0 · Course requirements** | Tracked, reproducible cloud training; automated ML workflow; serverless model serving; documented monitoring; documented, tested API. | Staff can call the deployed model, trace the response to an artifact and run, find logs, and follow the README to reproduce the workflow. Submit code, evidence and slides. |
| **P0 · Team choices** | ERE experiment, a small results view, and Javier’s note on the probabilistic layer. | One supported request produces a real forecast. The view distinguishes the forecast from held-out evidence about inflation. The experiment and its limitations are documented even if the baseline wins. |
| **P1 · Conditional** | JEV: extract up to three claims and the reasoning connecting them, using an ASPIC+-informed representation. | Include only after the required workflow works. Compare against ordinary claim extraction on reviewed examples; otherwise document the design for MS4. |
| **P2 · Stretch** | Evidence-grounded Supporting, Challenging and Judge agents. | Not a promised MS3 demo. Prototype only after P0 acceptance, if P1 is usable and time remains before feature freeze. |

**Keep from MS2:** the single-claim FRED verifier, metadata retrieval, trained cross-encoder reranker, Docker services, health checks, DVC index, golden cases and existing tests. The reranker selects series; it does not forecast unemployment. Its metadata and labels are not the ERE training dataset. Do not rebuild or migrate the retrieval stack to demonstrate a forecast.

### Javier’s requested note: what does forecasting add?

> For “Inflation rose, so unemployment will rise,” the **deterministic layer** checks the historical premise against specified FRED observations. The **probabilistic layer** estimates a future unemployment change and expresses uncertainty; a held-out comparison tells us whether inflation improved similar forecasts beyond the other inputs. The **generative layer** explains these results, including disagreements and missing evidence. The predicted outcome may be plausible even when inflation adds little predictive value. None of these results, separately or together, identifies a causal effect.

Historical verdicts must remain available even when ERE fails or abstains.

### Immediate follow-up with Javier (separate from MS3 submission)

- [ ] Commit the **final MS2 slides** in a follow-up documentation commit without altering the graded MS2 submission. Open the deck from its commit-specific link to verify staff can access it.
- [ ] Publish the paragraph above in the milestone README or a linked short note. Send Javier the **deck permalink, full follow-up commit hash, and note link**. This hash identifies the MS2 follow-up; it is not the MS3 hash submitted on Canvas.

## 2. ERE: task, data and experiment

**Target:** For base month `m`, predict `UNRATE[m+3] − UNRATE[m]` in **percentage points**. The forecast issue date, data cutoff, base month, target month and training cutoff are distinct fields. The horizon is three calendar months from the base month, not three months from the HTTP request.

| Monthly U.S. series | Model input |
|---|---|
| [`UNRATE`](https://fred.stlouisfed.org/series/UNRATE) | Unemployment rate and lagged changes; also supplies the future training label. |
| [`CPIAUCSL`](https://fred.stlouisfed.org/series/CPIAUCSL) | Inflation = `100 × (CPI[m] / CPI[m−12] − 1)`; include its lagged values and changes as one feature group. Rising prices alone do not mean that inflation accelerated. |
| [`FEDFUNDS`](https://fred.stlouisfed.org/series/FEDFUNDS) | Effective federal funds rate and lagged changes. |
| [`INDPRO`](https://fred.stlouisfed.org/series/INDPRO) | Industrial production, transformed to growth with a documented interval. |

### The comparison

| Configuration | Inputs / prediction | Question answered |
|---|---|---|
| **No change** | Predict zero percentage-point change. | Does the trained model’s central forecast improve on persistence? |
| **Reduced** | Unemployment, federal funds rate and industrial production; **no CPI-derived inputs**. | What can we forecast without the factor named in the argument? |
| **Full** | Same inputs and training design, plus the inflation feature group. | Does inflation add predictive information beyond those other indicators? |

Use **one model family** for the two trained configurations: shallow XGBoost quantile boosting with quantiles `0.10`, `0.50` and `0.90`. Retrain the reduced model without inflation; do not set inflation to zero in the full model and interpret the result as an economic intervention. Use the same eligible months, folds, preprocessing policy and tuning budget for both. A single tracked cloud workflow can train both configurations.

### Data and time boundaries

1. Freeze a **revised-data snapshot** for MS3. Store raw responses durably; commit a manifest with series IDs, units, seasonal adjustment, retrieval timestamp, hashes and source revision. Label all backtests **retrospective**. Full [ALFRED vintage reconstruction](https://fred.stlouisfed.org/docs/api/fred/alfred.html) is deferred.
2. Inspect shared coverage, then freeze exact calendar dates, lag features, permitted publication delays, missing-data policy, and the training/validation/test windows **before** comparing results. Record excluded months and reasons. Never fill missing observations with zero or use a release not yet available at the live cutoff. Release lags alone do not undo historical revisions.
3. Use expanding chronological development windows and a locked final holdout. At every fit, exclude rows whose three-month outcome would not yet be observable. Fit learned preprocessing only on training data. Record overlapping horizons when interpreting results; monthly forecast errors are not independent trials.
4. Build training labels and score all configurations from the same frozen snapshot. Save per-origin predictions, outcomes, fold IDs and feature versions. Never label a backdated prediction from a model trained on later years as a forecast that was available then.

### Evaluation and serving decision

| Report | Acceptance rule |
|---|---|
| **Central forecast:** **mean absolute error (MAE) of the median forecast**, in percentage points. | Compare full and reduced with no-change on identical dates; report denominators. No-change is a point baseline, not an interval baseline. |
| **Inflation contribution:** mean pinball loss across the three quantiles. | Report `reduced loss − full loss` on the paired held-out dates. Positive means the full model did better in this evaluation. Include both losses and results by predefined period. Do not claim statistical significance or infer a direction of causation. |
| **Uncertainty:** empirical coverage and mean width of the nominal 80% interval. | Check quantile ordering and report failures. Before final testing, record the calibration/width criteria for a user-facing interval. If validation is inadequate, suppress directional claims and label or withhold the interval. |
| **Selection and negative results.** | Select the trained configuration by validation pinball loss; prefer the reduced model on a tie. Freeze the choice before opening the test set. If no-change wins on test MAE, say so in the UI and report; do not retune on the test set. A demonstrable trained forecast is not a claim of superiority. |

The **forecast** is per request. The **inflation comparison** describes historical held-out performance of the full versus reduced models; serve it from a **versioned evaluation report**, not the difference between two forecasts for a single month. Always return `causal_status: not_established`. Never display a “probability this argument is true.”

## 3. Training, deployment and the user-visible result

```text
Offline: FRED snapshot → versioned dataset → Vertex AI Pipeline: prepare → train → evaluate
                                            ↳ W&B runs + artifact hashes + evaluation report
Release: reviewed artifact + preprocessing + matching report → Cloud Run revision
Online:  Antagonist form → prediction API → versioned model → forecast + historical comparison
Existing historical claim → FRED observations → deterministic verdict (unchanged)
```

- **Training and automation:** Use the same locked entry point locally and on Vertex AI. Record code revision, data/split IDs, configuration, hyperparameters, seed, runtime, metrics and artifacts in W&B. Complete at least one reproducible cloud run and one successful automated workflow. Do not promote failed or unreviewed runs. Distributed or multi-GPU training is not planned absent a measured need.
- **Serving:** Deploy **one ERE service** on Cloud Run. Load the approved artifact and matching report from durable, versioned storage; verify checksums. Do not retrain on request. Staff must be able to call the endpoint without a team laptop. Document actual hosting for the frontend and existing services, access, redeployment and rollback. Bound instance count, compute cost, retries and request timeouts; use service identities rather than committed credentials.
- **Proposed contract:** `POST /api/v1/relationships/predict`. Example body: `{"task":"us_unemployment_change","horizon_months":3}`. Default to the latest eligible base month in the declared data version. Reject unsupported tasks or horizons. Historical demonstrations must use saved out-of-sample predictions or a demonstrably eligible artifact, not an unrestricted backdating parameter.
- **Response:** Return request ID, issue date, data cutoff, base and target months, median change and units, interval status and bounds when eligible, selected model/training cutoff, data and preprocessing versions, and report ID. Put historical comparison scores, dates and sample count under a separate `predictive_contribution` key. State the revised-data limitation. Distinguish invalid input, insufficient history and unavailable dependency/artifact; never substitute a fabricated value.
- **Minimal frontend:** One supported-task form or preset is sufficient. Show an observed-versus-forecast boundary, units, dates, uncertainty, comparison and source. Include loading, no-data and service-error states. **Neither JEV nor the agents are required to run this demo.**
- **Monitoring and tests:** Log request ID, model/data version, latency, status and failure stage; publish a saved Cloud Logging query. Test feature/label boundaries, leakage, removal of all CPI-derived features, quantile handling, save/load parity, schema validation, dependency failures and single-claim regressions. Smoke-test a deployed prediction and a sanitized failed request. Evaluate future forecast quality only once target outcomes exist; for MS3, document the join by base/target month and artifact ID rather than building automatic retraining.

### Demo acceptance test: follow one forecast request end to end

| Step | What the team shows in one uninterrupted run |
|---|---|
| 1. Submit | From the Antagonist form, submit the supported three-month unemployment task **once**. Show the outbound prediction request in the browser’s Network panel. |
| 2. Inspect the result | Open that request’s response. Point to the request ID, model version, target month and forecast in percentage points. Show the same forecast on the results screen; distinguish it from the historical inflation comparison. |
| 3. Trace it | Copy the request ID from that response into the saved Cloud Logging query. Show the matching deployed service revision, model version, status and latency. Do not issue a second request to obtain a convenient log entry. |

**Pass:** A teammate can follow the same call from the form to the deployed model and back, then locate its log. Save the sanitized request, response and matching log together under `docs/milestones/ms3/evidence/one-request/`; link this bundle from the README. Keep the failure example separate. A health check, a mock, or captures from different requests do not pass.

## 4. JEV: represent the user’s reasoning, not just their claims (P1)

**Design basis:** Modgil and Prakken’s [ASPIC+ tutorial](https://doi.org/10.1080/19462166.2013.869766) distinguishes premises from inference rules, strict from defeasible reasoning, and objections targeting different parts of an argument. We borrow those distinctions for extraction and evidence attribution. **This is our application schema, not a full ASPIC+ reasoner.** The paper does not supply an economic rulebook or a natural-language parser.

**Example:** “Inflation rose. Unemployment rose later. Therefore inflation caused the rise in unemployment.” JEV should record two premises, one causal conclusion, and the user’s link from both premises to that conclusion. Dates, geography and metric definitions remain open. Even if both changes are later verified, the **inference** still needs justification. A successful ERE forecast cannot fill that gap.

| Contract field | Producer and responsibility |
|---|---|
| `claims[]` | JEV proposes `id`, exact source span, role and claim type, preserving negation and qualifiers. Keep the calculator’s metric, geography, dates, comparison, aggregation and series-query fields; leave unstated values unresolved. |
| `inference_links[]` | JEV identifies premise IDs, conclusion ID, source wording and asserted relationship. A causal connective records **what the speaker asserts**, not an approved economic rule. |
| `rule_assessment` | Code checks each link against the permitted rule registry. Only validated rules get rule IDs. Approved arithmetic can be strict, conditional on compatible observations and units. A forecast is defeasible; an unsupported causal jump is `needs_justification`, not an accepted rule. |
| `evidence_links[]` | The verifier or ERE attaches an actual observation, calculation or report ID to a claim or inference it addresses. The extraction LLM does not invent evidence. |
| `open_questions[]` and `coverage` | Identify missing information, the target of each question, processed claims, skipped spans and per-claim errors. Unanswered does not mean false. |

**Implementation boundary:** At most three atomic claims, including substantive conclusions. Report overflow without silently truncating the argument. Validate IDs, spans and task eligibility before calling downstream services. Check eligible historical claims independently; preserve successful results on partial failure and never average verdicts into an overall truth score.

**Evaluation gate:** Use the same LLM and 20–30 independently reviewed, held-out arguments for ordinary extraction versus the structured prompt/schema. Score premise/conclusion identification, inference links, preservation of dates/negation/qualifiers, invented assumptions, coverage, abstentions and partial failures. Report counts and denominators, including cases where a correct link is absent from the baseline output. Do not claim the new schema is more accurate without results.

**Agents (P2):** A challenge must cite evidence and name its target: an ordinary premise (**undermining**), a conclusion reached defeasibly (**rebutting**), or the applicability of a defeasible rule (**undercutting**). A question is not automatically an attack, and an attack is not automatically a successful defeat. The supporting agent may find no defensible case; the judge summarizes facts, forecasts and unresolved reasoning without changing numerical verdicts. Defer formal defeat semantics, learned preferences and unrestricted debate to MS4.

## 5. Owners, checkpoints and recovery

Assignments are proposed for team review. Record a lead, cross-reviewer and evidence link for each deliverable. No past date is proof of completion.

| Lead | Responsibility | Cross-review |
|---|---|---|
| **Harel** | Forecast specification, training, evaluation and one ERE result view; coordinate slides. | Martin checks time semantics and interpretation. |
| **Martin** | FRED snapshots/provenance, contract and API integration; JEV only if scheduled. | Harel checks features/targets; Pam checks serving integration. |
| **Pam** | Vertex AI, W&B integration, pipeline, Cloud Run, permissions, budget and logs. | Harel checks model parity; Martin calls the deployed API. |
| **All** | Javier’s note, independent reproduction, evidence links, final slides and Q&A. | Each member explains a workstream they did not lead. |

| Date (2026) | Gate and action if missed |
|---|---|
| **Nov 3 · Scope and local test** | Close the MS2 slides-and-note follow-up above. Audit existing work. Confirm owners, coverage, windows, features, selection/calibration rules, contract and cloud access. Run a small local fit and artifact-load test. Keep the four-series task fixed rather than expanding scope. |
| **Nov 4–6 · Cloud and model** | Complete tracked cloud training and automated evaluation; obtain a real staff-accessible Cloud Run prediction with a matching artifact/report. If blocked, stop optional work. Reduce features or tuning first. If ERE is infeasible, consult Javier before switching to the MS2 reranker; that model still needs a new, evidenced MS3 training-to-serving workflow. |
| **Nov 7–8 · Integration and freeze** | Validate the results view, monitoring, tests and model comparison. A second member runs the single-request demo and checks the evidence bundle. Include JEV only if P0 is accepted and its own evaluation can finish before freeze; otherwise record deferral. No new features after Nov 8. |
| **Nov 9–11 · Submission rehearsal** | Reproduce from a fresh checkout, verify staff access, finish README/evidence/slides and pass the timed rehearsal below. Fix blockers only. Prepare the release candidate by Nov 11. |
| **Nov 12 · Submit** | Check the actual branch and full hash, verify evidence and access from that revision, then submit the full `milestone3` commit hash on Canvas by **9:00 PM ET**. |

**Not in MS3:** arbitrary FRED pairs or horizons; causal identification; a model tournament; full historical-vintage reconstruction; extensive significance testing or regime discovery; Kubernetes or a new queue; all-service cloud migration; automatic retraining/promotion; or a complete formal argumentation engine. A negative model result is not a reason to expand the project.

## 6. Submission checklist

Check items only against evidence from the submission candidate. Place sanitized files in `docs/milestones/ms3/evidence/`; store large datasets and weights in versioned artifact storage.

- [ ] README distinguishes MS3 changes from MS2 and includes exact instructions for training, tracking, running the pipeline, deployment, authenticated staff access, calling the API, logs and rollback.
- [ ] Data/split manifest, evaluation report, per-period predictions, trained artifact checksum and training/pipeline run IDs agree with the serving revision. Javier’s short note is linked.
- [ ] Commit both required screenshots: **the tracked W&B training run** and **the deployed response to the demo request**. Link the single-request evidence bundle, a separate sanitized failure and the test report. State what each item proves.
- [ ] A second team member reproduces the documented path and records the code hash, service revision, model hash, report ID, data version and any numerical tolerances.
- [ ] Commit the **final MS3 slides**. Use two box-and-arrow diagrams: **(1)** training → evaluation → approved artifact → deployment; **(2)** the actual route of the live request from form to forecast and its matching log. Include only the services that participate. Keep the MS2 reranker off the forecast path and raw code in the repo for Q&A.
- [ ] **Rehearse the actual demo with every speaker handoff**, timing from the first word through the close. Aim for **12–13 minutes**: problem (1), model and comparison (3), cloud workflow (3), live request and logs (3), findings and limits (2). Record the elapsed time. **Over 13 minutes: cut material and rerun**, preserving the end-to-end trace. The team presentation has a 15-minute limit; TF Q&A follows. Label any recorded fallback as recorded.
- [ ] From a **fresh checkout of the exact submission commit**, open every README evidence link, slides and runbook; make sure the evidence directory is in Git, not only on someone’s laptop or an older branch. Check external run/artifact permissions separately. Preserve the MS2 submission.
- [ ] Record whether JEV and agents shipped or moved to MS4. Submit the full `milestone3` commit hash on Canvas; record submission confirmation separately from the frozen commit.

### Repository starting points

These relative links assume the intended plan location. Verify them against the branch before submission: [verification flow](../../architecture/claim-verification-flow.md) · [analysis orchestration](../../../services/api/src/antagonist_api/orchestration/analysis_pipeline.py) · [grounding](../../../ml/src/antagonist_ml/inference/grounding.py) · [reranker training](../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md) · [Compose](../../../compose.yaml) · [frontend](../../../apps/web/README.md) · [tests](../../../tests/README.md).
