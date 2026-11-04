# Milestone 2 completion plan: Harel and Martin, including Pam's workstream

> **Archived planning and execution record — October 18, 2026.** The four-hour schedule, two-person assignments, Pam's availability and approval gates below belong to that sprint. They are not current task authority. Original results, authorship and then-open questions are preserved. Current proposed work and ownership are in the [November 4 MS3 draft](../ms3/PLAN_ms3_v2.md); operating instructions are in the [current setup guide](../../../README.md#setup-and-installation).

Prepared October 18, 2026. **Draft for review, pending the revised TA/professor instructions.**

This plan is for finishing the **milestone-two submission**, not the entire future product. It assumes two available implementers, Harel and Martin, and approximately four hours. **Pam is unavailable; Martin covers her runtime responsibilities.** Martin has undertaken the local startup/model acceptance below. Other assignments remain proposals unless their completion and review are recorded.

The original review added only this plan. The execution update below records subsequent work; the original schedule is not a record of completed tasks.

## Execution update: Martin, October 18

See [Martin's handoff to Harel](evidence/martin-2026-10-18/README.md) and the [acceptance summary](evidence/martin-2026-10-18/acceptance-summary.json) for commands, versions and evidence.

Martin ran the system on Windows using Docker Desktop Linux containers at checkout commit `9fa87067b6317848fca3441c6eb342a687160c7f`. He chose the original working directory, not a separate checkout/worktree. Existing font/snapshot changes and editor settings were left untouched and are excluded from this handoff. **This proves another-machine local execution, not clean-checkout acceptance.**

| Assignment | Recorded completion | Still open |
|---|---|---|
| M1 | Ingestion exited 0 after 893 seconds; API, RAG and web healthy; live API readiness passed. Release checkpoint downloaded, archive/manifest/seven file hashes verified, and active reranking demonstrated on five candidates. | Clean-checkout acceptance and validation of the final merged candidate. |
| M2 | Saved real retrieval evidence, completed the full 174-claim raw-text evaluation below, and recorded Martin/Harel's joint confirmation of the first 20 labels. Index reports 1,000 series and 1,288 chunks with catalog/encoder/document identities. | Independent annotation, broader semantics review, additional numerical/date examples and actual collection-name capture. Joint review with labels visible is not independent annotation; retrieval success is not verdict accuracy. |
| M3 | Read-only artifact mount verified; root credential file is ignored and excluded from the handoff. | Restart/index reuse, missing-model and other failure checks, broader credential review, runbook corrections and stale Makefile target removal. |
| M4 | Runtime/data evidence and this handoff prepared for Harel. | Harel's review, slide integration and reciprocal teach-back. |

Readiness, model hashes, read-only mount and multi-candidate ranking were rechecked before publication. No new independent quality benchmark, broad test-suite run, presentation rehearsal or submission freeze is claimed.

Integration update: Harel reviewed Martin's recorded evidence against the selected release's hashes, model/policy identities and retrieval results. Both handoffs are now combined, with original JSON captures preserved. The pending-review statements in the original handoff describe its publication time; slide integration, reciprocal teach-back and clean-checkout acceptance remain open. This merge is development integration, not milestone completion.

**Subsequent training/evaluation integration:** Harel's [containerization record](evidence/harel-2026-10-18/training-containers.md) adds a locked reranker-only CPU training job, exporter compatibility, root/Makefile cleanup and a clean source-worktree startup with a fresh isolated index and warmed model cache. It does not replace Martin's machine record or establish cold-machine acceptance. The obsolete training targets are now removed. Martin's evaluator, all 174 raw responses, scoring tests and completed joint-review sheet are preserved alongside that work. Broad model quality, restart/failure-injection acceptance, protocol completion, slides and submission remain open. The earlier execution table is a dated snapshot, not a claim those later tasks were already complete.

### Full golden raw-text evaluation: October 18

**Overall exact label accuracy: 1/174 = approximately 0.5747126436781609%
(0.57% rounded).** Every original golden sentence was submitted unchanged to
the live web -> API -> active RAG -> rule interpretation -> deterministic
verification pipeline. The dataset/check specifications were not supplied as
answers or interpretation hints, and no labels, aliases, grammar or weights were
changed to improve the measured result.

Evidence: [all 174 inputs, raw responses and metrics](evidence/martin-2026-10-18/golden-raw-text-live.json).
Reproduction from the repository root:

```powershell
python -m scripts.evaluate_golden --reference-date 2026-10-18 --output artifacts\golden-evaluation.json
```

The evaluator refuses to overwrite an existing report. The recorded run used
checkout `cffc0029bce9f9bb9179ffca3aac2dd99955d7c4`, Windows, client Python
3.14.6, and the existing Docker stack; runtime source is unchanged from the
accepted sprint base `9fa8706`. Run time was 12:22:19-12:34:46 UTC-03
(15:22:19-15:34:46 UTC), with explicit reference date `2026-10-18` and UTC
time zone. The evaluator's source hash is recorded in the JSON. This remains
the original working directory, not clean-checkout acceptance.

The frozen golden SHA-256 is
`2aacd2ea5cf61738ccca2a61bc83cad43af6f5a42c022ba5c0e5671f58a0af5a`;
checks SHA-256 is
`1d8a3c07c92cb2fe18ed04a25cc853890f9974451155c9f07e08acf82cd46420`.
The input hash and model/index identities were unchanged across the run.
RAG was active/available with model `cross-encoder-16cd8f0835fdc919`,
policy `preserve-rules-dollar-basis-v2`, 1,000 series and 1,288 chunks.
171 claim responses report applied reranking; the other three were separately
confirmed to be legitimate single-candidate skips (`M2` once and `PCE` twice),
not missing-model failures.

| Golden label | Claims | Exact matches | Interpretation abstentions |
|---|---:|---:|---:|
| SUPPORTED | 75 | 0 | 75 |
| REFUTED | 70 | 1 | 69 |
| NO_CONCLUSION | 18 | 0 | 18 |
| OUT_OF_SCOPE | 11 | 0 | 11 |
| **Total** | **174** | **1** | **173** |

- **Decided coverage:** 1/174 (0.57%); among the 145 factual supported/refuted
  gold labels, 1/145 was decided.
- **Accuracy on decided claims:** 1/1 (100%), with zero wrong decided verdicts.
  One answer is far too little coverage to describe the system as 100% accurate.
- **Interpretation abstentions:** 173/174, all with
  `UNRESOLVED_INTERPRETATION`. These count as incorrect in exact label accuracy,
  not as successful `NO_CONCLUSION` or `OUT_OF_SCOPE` predictions.
- **Request/response-validation errors:** 0/174. Every dataset ID appears once,
  in the original order; independent recomputation from all saved raw responses
  confirms 1/174.

Label mapping follows the golden contract: `in_scope` + `SUPPORTED`/`REFUTED`
keeps that verdict; `in_scope` + `INSUFFICIENT_EVIDENCE` maps to
`NO_CONCLUSION`; `out_of_scope` + null maps to `OUT_OF_SCOPE`. An `ambiguous`
or `not_verifiable` null verdict is a distinct `ABSTAIN`, not a golden label.
Errors would remain in the full denominator rather than being dropped.

**Why coverage is low:** the saved responses expose 141 unresolved
`interpretation` cases and 32 unresolved `series_id` cases. A separate check
with the actual deployed parser confirms 141 sentences do not match its
closed full-sentence grammar and 32 match a grammar but lack an exact reviewed
subject alias. For example, "the unemployment rate" is not the reviewed
"U.S. unemployment rate" alias. Semantic retrieval and neural ordering do not
authorize the rule grounder to adopt an unreviewed interpretation.

The only decided claim is `dgs30-2022-vs-2023`: "The 30-year Treasury yield was
lower on October 19, 2023 than on October 19, 2022." FRED returned 4.15% for
2022-10-19 and 5.11% for 2023-10-19 (acquired 2026-10-18T15:23:55Z);
the +0.96 percentage-point change correctly **REFUTES** "lower," matching gold.
The other 173 abstentions have no numerical observations or calculations.

**Joint review versus model accuracy:** Martin reports that Harel and Martin
went over the first 20 questions and confirmed all 20 existing labels.
The [joint-review sheet](evidence/harel-2026-10-18/golden-first-20-joint-review.md)
records **20/20 label agreement**, attributed to that confirmation, without
inventing observation values or item-specific rationales. On those same 20 raw
sentences, the application gets **1/20 (5%)**, abstaining on 19. Human agreement
does not establish successful parsing or 20/20 application accuracy.

This is a reused, team-authored regression/coverage evaluation, not an untouched
generalization benchmark or reranker top-1 score. Frozen labels were not freshly
revalidated against all current FRED observations; provider revisions remain a
limitation. The immediate product gap is interpretation/alias coverage, not a
demonstrated numerical-verifier error. Any future grammar/alias expansion needs
its own reviewed scope and tests, followed by a new run against unchanged
labels. No such product changes are included in this evaluation.

Evaluator validation:
`uv run --no-project --with pytest==8.4.2 python -m pytest -q tests\unit\test_golden_evaluation.py`
**passed: 15 tests**. These cover exact label mapping, abstention/error
denominators, unchanged sentences, sanitized failures and wrong decided
verdicts. Broader milestone gates, final CI and submission freeze remain open.

## 1. Starting point and scope

The working repository is `the-antagonist`, on `main` at:

```text
226512d95269b4413204cf0642b8ce1e8159e28c
```

The worktree was clean before this document. The [Actions run for that commit](https://github.com/harelgabainew/the-antagonist/actions/runs/39125988503) completed successfully. That establishes the recorded CI result, not another-machine acceptance or milestone submission.

The review covered the 69 existing Markdown documents under `docs/`, the evidence inventory and relevant recorded results, the root README, and the implementation/configuration behind the main handoffs. Current behavior is best described by the [technical architecture](../../architecture/current-technical-architecture.md), [pipeline walkthrough](../../architecture/claim-verification-flow.md), and [D22](../../decisions/D22-active-reranking-and-model-retirement.md). Older sections of the SRS, guide and tracker retain historical plans.

The [public MS2 instructions](https://harvard-iacs.github.io/2026-AC215/milestone2/), checked October 18, ask for reproducible environments, a containerized pipeline, basic data/version tracking, retrieval evidence for the LLM track, and a working UI/backend skeleton. Baseline training/adaptation is listed for vision/other teams. They also request execution evidence, a mockup, slides, a `milestone2` branch and full commit hash on Canvas. The published deadline is October 20, 10 PM ET. Evaluation includes a 10–15-minute presentation, group questions and individual checks spanning the repository. **The forthcoming course clarification takes precedence; our hybrid track and any additional requirements remain unconfirmed.**

The practical objective is: **another teammate can start the selected system, demonstrate real retrieval and a sourced claim result, explain its trained model and limitations, and reproduce the submission evidence.**

## 2. What already exists, and what actually remains

| Area | Current evidence | Remaining acceptance work |
|---|---|---|
| Single-claim application | Frontend → Nginx → API → RAG → grounding → FRED → deterministic verifier → evidence UI is implemented. | Teammate demonstration against the final candidate; capture a concise real example and a failure/abstention. |
| Metadata and retrieval | Pinned 1,000-series catalog; sentence chunking; 1,288 chunks reproduced on Martin's machine, with a saved real query/context result. | Complete semantics review and record the actual collection name; catalog/encoder/document versions are captured. |
| Trained model | MiniLM actively reranks up to five candidates. Martin verified release access, hashes, loading and applied ranking. Frozen EmbeddingGemma supplies vectors. The old logistic selector and verdict tree are retired. | Explain training and compare ranking honestly; recheck model availability on the final candidate. |
| Interpretation and arithmetic | Rules resolve supported subjects, dates and operations. Exact calculations, relative dates, annual completeness and abstention guards exist. | Review representative supported and unsupported inputs. Do not turn this into an unrestricted parser rewrite. |
| Containers and tests | Compose, uv/npm locks, test images, four CI jobs, browser checks and live smoke scripts exist. Martin's local startup, artifact restore and readiness passed. | Clean-checkout acceptance, restart/fallback checks, and final-candidate validation. |
| Evaluation | Source-separated experimental results and many regression checks are recorded. | Human review of labels/semantics; a clearly bounded acceptance sample; explicit distinction from independent generalization evaluation. |
| Submission | Extensive setup/architecture/release documents exist. | Reconciled current status, mockup reference, screenshots/logs, slides, cross-component rehearsal, frozen commit and submission receipt. |

Important limits to preserve:

- The reranker improves recorded challenge top-1 from **31/72 to 45/72** and team-golden top-1 from **64/131 to 72/131**, but official-excerpt top-1 falls from **8/21 to 7/21**. These are reused evaluations, not a new independent test. See [the active release report](reranker-active.md).
- Reordering does not recover a series missing from the candidate set. The grounder does not automatically accept the first result, so better ranking is **not demonstrated improvement in deployed verdict accuracy**.
- The 174 golden claims are team-authored. Their check specifications can express more than the live parser supports. Verifying their labels is different from successfully analyzing their raw text through the API.
- Discussion and screenshot modes are demos. Live Perspectives has shared evidence/navigation but no generated cases or synthesis. `services/agents/*.py` contains comments only; [its README](../../../services/agents/README.md) explicitly defers implementation.
- Live observations can change after FRED revisions. Reproducibility means traceable versions and correct arithmetic over the returned evidence, not a promise that future live values never change.

## 3. Concrete gaps found during this review

These are small, specific tasks rather than reasons to rebuild the application.

1. **Stale commands, resolved by the training-container work:** the retired `train`/`train-verdict` Makefile targets are removed. `train-reranker` and `test-training` now invoke the selected model's separate container workflow; no retired model services were restored.
2. **Checkpoint handoff:** at the original review, the selected checkpoint was local and ignored by Git. A fresh checkout can be healthy while reporting `reranker.available: false`. Export alone requires an existing trained checkpoint. **Recipient verification is now recorded:** Martin downloaded the [versioned release](https://github.com/harelgabainew/the-antagonist/releases/tag/series-reranker-v1), verified hashes and demonstrated active inference; see his handoff. The ignored weights remain outside Git.
3. **Training portability, implemented for model A:** `experiments/harel/semantic-grounding-2026-10/` now has a dedicated CPU `pyproject.toml`, `uv.lock`, Dockerfile and reranker-only entry point. See the [training guide](../../../experiments/harel/semantic-grounding-2026-10/TRAINING.md). The historical CUDA A/B/C/D recipe remains separate. `ml/Dockerfile` still packages the lightweight exporter/tests. The root environment placeholder is removed; component environments remain separate.
4. **Status drift:** `docs/team/README.md` still recommends finding active work by TODO markers and lists only seven decisions. The tracker dashboard still says the remote/artifacts are unrecorded. Some future pages say CI does not exist, and some grounding/model notes still describe retired classifiers. Add a clear current-status view and supersession pointers; preserve dated results.
5. **Evaluation acceptance:** `docs/research/annotation-protocol.md` is still a placeholder. Source-use review, independent human review and another-machine acceptance are not established by green CI.
6. **Presentation evidence:** the milestone directory has technical reports, but does not record a final slides/demo package, the confirmed MS1 mockup reference, team rehearsal or submission receipt. Check for existing material before creating replacements.

## 4. Parallel assignments and time budget

Each person receives approximately **150 minutes of focused work**, followed by shared integration/rehearsal. Build/download time is variable and must start early. These are planning estimates, not a guarantee that a cold machine or a new rubric fits four hours.

### Harel: model handoff, evaluation explanation and product demonstration

| ID | Budget | Work and deliverable | Acceptance / handoff |
|---|---:|---|---|
| H1 | 45 min | Confirm/export the selected MiniLM bundle; document an accessible transfer/restore route, hashes, required files and portable environment paths. Review the training recipe and distinguish it from inference. | Give Martin the complete artifact and exact restore instructions by minute 30. He can validate/load it without Harel's environment. A new training run must get its own identity; never edit hashes to impersonate the old weights. |
| H2 | 50 min | Document the agreed joint review of the first 20 golden labels; complete the short annotation protocol; summarize ranking, raw-text evaluation and coverage limits in the existing evaluation/model cards. | Joint label confirmation and the 174-case evaluation are recorded. Missing item-level evidence must remain explicit. Separate model ranking, parser coverage and numerical correctness; do not claim independent annotation. |
| H3 | 40 min | Capture the live UI workflow, its demo boundaries and a recorded real-run backup. Identify the submitted MS1 mockup and explain what changed. Assemble one small slide deck using Martin's runtime/data evidence. | A viewer can distinguish implemented features, demos and future work. Show the same actual source values/calculation as the API. Use a screenshot/reference for the mockup; no redesign. |
| H4 | 15 min | Reconcile the current-status entry points and assemble the submission evidence index. | Root README, current team/tracker view and milestone index agree with D22 and the final candidate; historical records stay historical. |

Primary locations: `ml/`, `apps/web/`, `experiments/harel/semantic-grounding-2026-10/`, `docs/research/` except the data card, and the project/status documents assigned in section 6.

### Martin: independent runtime acceptance, data semantics and live evidence

| ID | Budget | Work and deliverable | Acceptance / handoff |
|---|---:|---|---|
| M1 | 45 min | Start from a clean checkout on Martin's machine. Begin image/model downloads immediately. Check the base stack, restore Harel's bundle, verify model availability, and record machine/version/startup details. | Three runtime services healthy; ingestion exits 0; full API readiness succeeds; a multi-candidate search reports reranking applied. If the cold start takes longer, record the blocker rather than claiming acceptance. |
| M2 | 50 min | Review FRED catalog/chunk/observation semantics and Harel's reranker integration. Jointly review the first 20 golden labels with Harel; execute live comparisons and abstentions; record a real query→context result. | Joint review and raw-text results are recorded above. Complete remaining data/runtime checks. Explain exact/alias versus semantic retrieval and why golden-label verification is not parser accuracy. |
| M3 | 40 min | Complete Pam's runtime checks: restart/index reuse, read-only model restore, explicit missing-model fallback, credential boundaries and concise runbook corrections. Remove stale Makefile training targets. | Document observed results and limitations. Restore active mode before the final demo. Tests use a disposable setup for failure injection, not deletion/corruption of the working index. |
| M4 | 15 min | Deliver runtime/data evidence and slide bullets; review Harel's model/UI explanation. | Harel receives small sanitized artifacts and exact commands; data card and runtime handoff identify what Martin actually verified. |

Primary locations: `services/api/`, `services/rag_api/` except the model files reserved below, `infra/`, root runtime configuration, `golden_dataset/` if revalidation is needed, and the data/runtime evidence.

### Explicit coverage of Pam's responsibilities

| Pam workstream | Two-person execution owner | Reviewer |
|---|---|---|
| Environments, locked installs, images and Compose startup | Martin | Harel |
| Model bundle and training/inference dependency explanation | Harel | Martin |
| Networking, ports, volumes, index reuse and artifact restore | Martin | Harel |
| Credentials, logs, exposure and runtime instructions | Martin | Harel |
| Frontend image/build and UI/API path explanation | Harel | Martin |
| Clean-machine rehearsal and runtime acceptance record | Martin | Harel |

Pam is unavailable for this sprint. Martin retains **M1 and M3**, including runtime evidence, as well as his data/review tasks. No Pam review or sign-off is claimed. Reassign explicitly if availability changes; do not create overlapping runtime-file ownership.

## 5. Four-hour sequence and dependency checkpoints

| Elapsed time | Harel | Martin | Shared checkpoint |
|---|---|---|---|
| 00:00–00:15 | Confirm scope/owners and model path. | Confirm machine/key access; begin cold-start prerequisites. | Review new course instructions if supplied; freeze current contract/catalog/policies. |
| 00:15–01:00 | H1: artifact and reproduction handoff. | M1: clean-machine startup and artifact restore. | At minute 30, checkpoint access must be concrete. |
| 01:00–01:50 | H2: protocol, joint review, model report. | M2: joint labels, data review and live checks. | Record the agreed joint-review method and keep its conclusions separate from application results. |
| 01:50–02:30 | H3: UI evidence and slides. | M3: runtime acceptance and bounded cleanup. | Stop feature development at 02:30. |
| 02:30–02:45 | H4: status/docs and evidence index. | M4: runtime/data handoff and review. | Both branches ready for review; no unowned gaps. |
| 02:45–03:15 | Integrate reviewed commits; watch all CI jobs. | Run final-candidate smoke on independent checkout. | CI and live evidence identify the intended candidate, not merely an earlier branch. |
| 03:15–03:45 | Explain Martin's components, then rehearse together. | Explain Harel's components, then rehearse together. | Fix misleading explanations and record unresolved questions. |
| 03:45–04:00 | Freeze/submission steps if all gates pass. | Verify hash, artifact access and checklist. | Buffer; do not bypass failed gates to meet an estimate. |

Critical dependencies are checkpoint delivery → independent active-model proof, agreed labels → evaluation, and merged candidate → final validation → submission freeze. UI documentation and data/runtime work can otherwise proceed in parallel.

If only three hours are available, reuse existing permitted screenshots/reports and reduce slide polish and duplicate historical reruns. Keep independent startup, correct live evidence, reviewer understanding and final-candidate checks. If new mandatory features or long builds prevent those gates, record an incomplete milestone item and seek the course's scope guidance; do not relabel it complete.

## 6. File ownership and Git rules

Use two short branches from the **same agreed base commit**, for example `ms2/harel-model-demo` and `ms2/martin-runtime-data`. Martin chose to use his original local checkout, without a separate worktree; his publication branch starts at `9fa87067b6317848fca3441c6eb342a687160c7f`, matching `origin/main` when fetched for this handoff. Preserve unrelated local changes and commit only the intended handoff files. Do not switch branches under another person's working directory. The following is a one-writer allocation for this sprint:

| Writer | Files / areas |
|---|---|
| Harel | `apps/web/` application source/tests and README; `ml/` source and README; Harel's existing experiment; `docs/research/{annotation-protocol,model-card,evaluation-report}.md` |
| Harel | `services/rag_api/reranker.py`, `ranking_policy.py`; `tests/unit/test_reranker.py`, `tests/ml/test_reranker_export.py`, `tests/integration/test_reranker_runtime.py`; reranker smoke/evaluation scripts, only if a blocking defect is found |
| Martin | Remaining `services/rag_api/` source and README; `services/api/` source and README; `configs/`, `golden_dataset/`, related backend/retrieval tests; `docs/research/data-card.md` |
| Martin, covering Pam | `compose.yaml`, `Makefile`, `.env.example`, `infra/`, `.github/workflows/test.yml`, Dockerfiles, dependency manifests and lockfiles across components. Harel supplies needed dependency changes; Martin writes/locks them. No speculative upgrades. |
| Harel, after handoffs | Root `README.md`, `docs/README.md`, `docs/PROJECT_TRACKER.md`, `docs/SRS.md`, `docs/PROJECT_GUIDE.md`, `docs/team/*.md`, decisions index/current supersession notes, relevant future-status pointers, `docs/milestones/ms2/README.md`, final evidence index and slides |
| Harel | New model/UI/review evidence: `docs/milestones/ms2/evidence/harel-2026-10-18/` |
| Martin | New runtime/data evidence: `docs/milestones/ms2/evidence/martin-2026-10-18/` |
| Frozen by default | `packages/contracts/`, generated schemas/types, catalog bytes, chunking policy, verifier policy and selected checkpoint. If a necessary change arises, explicitly reassign affected files and coordinate producer/consumer updates before editing. |

Both evidence subdirectories now contain their recorded handoffs: [Harel's model bundle and checks](evidence/harel-2026-10-18/H1-model-handoff.md) and [Martin's runtime/model acceptance](evidence/martin-2026-10-18/README.md). Keep only small sanitized files there; place large/generated artifacts outside Git with an accessible versioned reference. Harel alone edits their shared index. Do not overwrite earlier dated JSON reports.

Workflow:

1. Fetch and inspect the remote; agree the base. If `main` advanced, review what changed before starting. Keep each person's uncommitted work intact.
2. Exchange file paths and handoffs, not edits to shared status documents. Request ownership before crossing a boundary.
3. Freeze contract v0.7.0 and the selected data/model policies for the sprint. This avoids parallel schema regeneration and semantic incompatibility.
4. Make small commits. Review each other's diff and relevant test evidence. Harel integrates into `ms2/release`, with runtime/data work first and the final documentation index last.
5. Run CI on the combined candidate and final live checks. Merge/rebase conflicts are resolved by the file owner and reviewed by the consumer; never blanket-accept one side or force-push shared history.
6. Only after acceptance, publish the reviewed candidate and freeze `milestone2`. If that branch already contains a submission, inspect it and agree an update instead of overwriting it.

Separate files reduce text conflicts; they do not eliminate integration bugs. Contract and artifact checkpoints are still required. Avoid running two Compose stacks with the root's fixed project name, ports and Chroma store on the same machine. A worktree isolates files, **not Docker resources**. Prefer Martin's separate machine; use the existing isolated frontend test stack for fixture failure tests.

## 7. Bounded evaluation and validation

### Human review within the time budget

The team chose a **joint review of the first 20 golden claims**, superseding the original proposal for 12 independently labeled examples. All 20 existing labels were confirmed together, with labels visible. Martin recorded that confirmation; individual observation values, acquisition dates and detailed rationales were not supplied and remain blank in the review sheet. This is a small acceptance audit, not independent annotation or a representative benchmark.

- Preserve original text, IDs, existing labels and check specifications in the joint-review sheet. Record any additional evidence or rationale only when actually reviewed; do not invent missing notes.
- Keep the joint confirmation separate from the application's result: first-20 raw-text accuracy is 1/20, despite 20/20 human label confirmation. All 174 original sentences were evaluated separately, without label rewriting or interpretation hints.
- Preserve ambiguity and provider-revision limitations. Previously evaluated team-authored examples remain reused material.
- Run retrieval/ranking and raw-text API checks separately. Report top-1/Recall@5 for eligible retrieval cases, raw-text decided coverage, wrong interpretations and incorrect decided verdicts. Report counts and denominators, not one blended accuracy.
- Do not silently normalize a golden sentence into a supported template and call that raw-language success. A normalized version can be a separate diagnostic.

Human review of existing official excerpts improves annotation trust but does **not** create an untouched test set. The SRS's 30–50 natural-claim target and broader independent generalization remain open unless actually collected and approved. If the new instructions require that dataset now, replace sprint tasks and extend/revise the schedule; do not present the joint 20-case review as independent validation. The CPU training smoke verifies packaging/execution only; it is not new model tuning or promotion.

### Required proof for the final candidate

| Check | Expected evidence | Owner |
|---|---|---|
| Current offline suites and frontend build | Passing relevant suites and all four CI jobs; explain skipped checkpoint/live tests | Harel coordinates |
| Clean startup and restart | Ingestion exits 0; complete index reused; versions/counts recorded; full analysis readiness passes | Martin |
| Actual model loading | Hash-valid checkpoint; `mode: active`, `available: true`, correct policy; multi-candidate request with `status: applied` | Harel supplies, Martin verifies |
| Real retrieval | Actual query, returned chunks/series, score types, catalog/encoder/document identity | Martin |
| Real numerical path | Supported and refuted predicates, justified abstention, correct exact observations/calculation/provenance | Martin |
| Current date logic | A historical reference-date example and monthly/daily or weekly ambiguity | Martin |
| UI interaction | Real submission, evidence drawer/map, edit/recheck, explicit demo/future boundaries | Harel |
| Failure behavior | Distinct invalid-request, unimplemented-input, provider failure and optional-reranker fallback behavior using existing targeted tests | Martin |
| Sharing and credentials | No keys in selected screenshots/logs/bundles; artifact/source access and attribution checked | Martin; Harel reviews |

Reuse [the test guide](../../../tests/README.md) and current scripts. Do not add a new testing framework or broaden browser/accessibility coverage. Existing recorded release counts are useful baselines, not a requirement to rerun every historical experiment.

For a candidate stack, these existing commands create new live records without overwriting historical reports:

```powershell
# From the repository root; Docker and the documented local .env are prerequisites.
docker compose up --build -d
docker compose ps -a
Invoke-RestMethod http://127.0.0.1:8001/ready
Invoke-RestMethod http://127.0.0.1:8002/api/v1/ready
python scripts/smoke_test.py --output artifacts/ms2-final/live.json
uv run --project services/api --locked python scripts/smoke_calculations.py --output artifacts/ms2-final/calculations.json
uv run --project services/api --locked python scripts/smoke_grounding_time.py --output artifacts/ms2-final/time.json
```

Use the current test guide for offline/browser commands and the [reranker guide](../../../services/rag_api/README.md#candidate-reranker) for actual-checkpoint tests. A reranker smoke command requiring an ignored experiment run cannot be assumed to work on a fresh checkout: deliver/recreate its inputs first. Exact-ID single-hit requests can legitimately skip scoring; use a multi-candidate query to demonstrate applied ranking.

If revalidating the 174 golden labels, Martin owns that operation: `golden_dataset.verify_claims` **rewrites the dataset labels**. Inspect and explain any diff caused by provider revisions; do not mix it with an unnoticed cleanup edit. Do not print `.env`, expanded Compose secrets or unsanitized HTTP credential URLs into submission evidence.

## 8. Submission package and shared understanding

Keep the package small: extend the existing milestone/evidence indexes and research cards rather than create another large specification.

Required contents of the proposed final package:

1. Exact prerequisites, root start/test commands, selected model restore instructions and versions.
2. Actual running-instance screenshot and sanitized ingestion/readiness logs.
3. One real query→context artifact and supported/refuted/abstention analysis examples.
4. Model identity, training recipe/data provenance, measured ranking comparison and known failures.
5. Actual UI/API screenshot or short recording, with the confirmed MS1 mockup/design reference.
6. Test/clean-machine record identifying commit, machine, commands, results and reviewer; explicit untested/blocked items.
7. One concise slide deck and a labeled recorded real-run backup.
8. Frozen submission branch/hash and receipt recorded after submission without changing the frozen tree to contain its own hash.

Suggested seven-slide rehearsal: problem and bounded scope; architecture; data/chunking; model and evaluation; containers/reproducibility; live claim/evidence demo; limits and next steps. Harel assembles the deck; Martin provides data/runtime figures and explanations. Split speaking time roughly equally when presenting as two people, and redistribute if Pam presents.

Each person must be able to answer these by navigating the code:

| Question | Files to explain |
|---|---|
| What happens when I press Analyze, and why are demos separate? | `apps/web/api/client.ts`, `state/use-live-workspace.ts`, `features/review/model.ts`, `demo/` |
| What do we store and what do we fetch live? | `configs/fred_catalog.json`, `services/rag_api/{ingest,chunking,chroma_store}.py`, `services/api/src/antagonist_api/observations.py` |
| Why are embeddings and the reranker different? What did we train? | `services/rag_api/{reranker,ranking_policy}.py`, `ml/src/antagonist_ml/training/export_reranker.py`, experiment `retrieval.py` and training provenance |
| Why does better ranking not automatically mean a better verdict? | `ml/src/antagonist_ml/inference/grounding.py`, API `orchestration/analysis_pipeline.py` |
| How do today/last month, missing values and percentage points work? | ML `inference/time_resolution.py`, `periods.py`, API `verification/quantitative_verifier.py` |
| Why can a healthy stack still lack neural ranking or live FRED access? | `compose.yaml`, RAG `/ready`, API health/readiness, artifact mount and runbooks |
| What do tests prove, and what remains unmeasured? | `tests/README.md`, `docs/research/evaluation-report.md`, CI workflow and actual run evidence |
| Which future files are inert, and why? | `services/agents/README.md`, discussion/multimodal placeholders, frontend capability table |

Harel should teach back ingestion, Chroma and runtime behavior. Martin should teach back model training/ranking, frontend contracts and the interpretation/verifier boundary. Include mistakes, debugging and tradeoffs, not just the successful path.

## 9. Approval gates and changes after the new instructions arrive

Before declaring MS2 complete, verify:

- [ ] Revised course instructions are mapped to deliverables; hybrid-track expectations are resolved.
- [ ] Harel/Martin assignments and Pam coverage are accepted; reviews are real, not inferred from commits.
- [ ] Independent startup and active-checkpoint proof succeed, or the incomplete requirement is explicitly recorded.
- [ ] Final-candidate CI and live smoke checks pass, with no unexplained failure.
- [ ] Evidence, current documentation, slides and demonstrated behavior agree.
- [ ] Both implementers can explain the full path; Pam also rehearses if participating.
- [ ] The intended `milestone2` commit is frozen and its full hash/receipt recorded correctly.

When Harel provides the new instructions, classify each change before editing code:

| New requirement | Decision to make |
|---|---|
| Trained model or training container specifically required | Confirm whether the accepted MiniLM reranker meets the task. If training packaging is required, Harel owns the A-only training entry point; runtime-file owner packages/locks it. Replace lower-priority work and measure duration. Do not rerun B/C/D or revive retired models. |
| Generative LLM or opposing agents required for MS2 | This changes the current scope materially. Define one bounded evidence-to-output contract, citation checks and a separate estimate before assigning implementation. Do not claim existing placeholders satisfy it. |
| Discussion extraction or OCR required | Define a minimal evaluated input mode and producer/consumer handoff; revise the schedule and file ownership. |
| Independent natural-data minimum required | Establish required count, sampling, annotation and held-out rules; budget the actual collection/review time. Existing templates/golden claims cannot substitute silently. |
| Cloud/VM deployment specifically required | Pam/runtime owner gets an explicit deployment task and resource/access plan; local Compose evidence alone is then insufficient. |
| Different submission/presentation format or deadline | Update the submission checklist and rehearsal allocation first. |

Unless promoted by those instructions, defer agents, OCR, discussion extraction, new providers, accounts, persistent history, semantic auto-selection, larger model experiments and infrastructure redesign. The core work for this sprint is reproducibility, focused corrections, review, evidence and understanding.

Source trail: [SRS phases/acceptance](../../SRS.md), [guide ownership and delivery](../../PROJECT_GUIDE.md), [tracker MS2-001–031](../../PROJECT_TRACKER.md), [team notes](../../team/README.md), [current release](reranker-active.md), [frontend release](frontend-integration-2026-10-17.md), [research](../../research/README.md), [startup](../../../infra/runbooks/startup.md), [tests](../../../tests/README.md). Original task IDs remain traceability references, not proof that their historical status tables are current.
