# The Antagonist — Living Project Tracker

**October 18 current implementation:** [D22](decisions/D22-active-reranking-and-model-retirement.md)
retires the logistic series selector and decision-tree verdict classifier.
MiniLM now actively reorders RAG candidates under a versioned rule/dollar-unit
policy; exact-ID/alias grounding and deterministic verification remain.
Contract v0.7.0 adds ranking provenance and removes the old shadow verdict.
See [validation and limitations](milestones/ms2/reranker-active.md). Earlier
dated entries below remain planning/implementation history; they do not describe
the current model inventory. Independent evaluation and team acceptance remain open.

**October 17 model handoff:** [D21](decisions/D21-shadow-series-reranker.md) and the
[shadow integration report](milestones/ms2/reranker-shadow.md) record A's trained
cross-encoder running optionally inside RAG. The default is off; shadow mode logs
alternative rankings without changing search responses or analyses. Local checks
passed: 61 RAG, 3,260 API/contract/verifier, five ML/export and two actual-checkpoint
tests; six searches, ten analyses and twelve concurrent requests preserved their
baseline behavior. [A/B/C/D experiment results](../experiments/harel/semantic-grounding-2026-10/README.md)
include regressions and unsafe interpretation errors. Automatic selection, B/C/D
deployment, independent human evaluation and Martin/Pam acceptance remain pending.

**October 17 frontend update:** `apps/web` is the canonical review workspace,
with live single-claim analysis, evidence inspection and explicit discussion/image
demos. The legacy frontend and approved unused components/dependencies were
removed after baseline checks; demos and the reserved navigation menu remain.
[D20](decisions/D20-canonical-frontend.md) and the
[release record](milestones/ms2/frontend-integration-2026-10-17.md) supersede earlier
frontend plans below. Generated perspectives, extraction and OCR remain backend
gaps. Broader team acceptance and milestone submission are still separate tasks.

**October 16 integration update:** [D19](decisions/D19-chunked-metadata-integration.md) combines sentence-chunked metadata retrieval with the pinned catalog and complete-chunk readiness checks. The analysis API continues to own validated FRED observation requests; the deterministic verifier remains authoritative. Earlier planning text below is historical where superseded.

**Version 1.0 · Baseline prepared October 4, 2026**  
**Repository:** `the-antagonist` · **Team:** Harel, Pam, Martin  
**Related:** [README](../README.md), [SRS](SRS.md), [project guide](PROJECT_GUIDE.md).

**2026-10-16 integration update:** The current implementation includes 1,000 FRED
series / 3,000 executable templates, live bounded observations, exact numerical
verification, expanded calculations, an optional series selector, and a
four-class verdict model running beside the authoritative verifier. See the
[complete change summary](milestones/ms2/integration-update-2026-10-16.md) and
[verdict model report](milestones/ms2/verdict-model.md).
Release checks: 3,203 API/contract/integration tests, 30 RAG tests, two ML
training/export tests, and 32 frontend tests passed; Docker images built.
All three live smoke commands passed: 13 catalog comparisons, six amount claims,
three original abstentions, 12 expanded-calculation cases and six shadow-model
cases covering all four labels. These are development checks, not human acceptance.
The Docker builds and offline suites also passed from a clean archive of the
staged source, without `.env`, model artifacts or local databases. The catalog
fingerprint was verified unchanged in that archive.
Human-reviewed evaluation, team acceptance, another-machine rehearsal and the
milestone presentation/submission remain pending. The dated notes and planning
tables below are historical context, not a claim that this implemented slice
is still a scaffold. The integration is prepared for `main`; Git history records
the publication commit.

**2026-10-15 implementation update:** Harel's branch `feat/unrate-first-example` now implements the bounded UNRATE live path: Martin's retrieval, rule grounding, official FRED observations, deterministic verification, frontend, Docker and tests. [Validation and recorded evidence](milestones/ms2/unrate-first-slice.md) and [D15 scope](decisions/D15-unrate-first-slice.md) supersede the scaffold-only baseline below for this slice. Reviewers: Martin (data/semantics), Pam (runtime). MS2-004/006/011/019–024 have implementation evidence for this subset and await review; the broader catalog, trained model, complete acceptance suite and second-machine rehearsal remain unfinished. No new commit/PR or teammate sign-off is claimed.

> This document follows the project across **all milestones**. It is a manually maintained team record—not an automatic GitHub monitor. Initial implementation tasks are **PLANNED**, not completed. The existence of a scaffold, specification, or prior prototype is not evidence that the new live pipeline works. Update a status only when the linked evidence supports it.

## Contents

**2026-10-15 model target correction:** Harel specified a four-class verdict model
and explicitly retained the deterministic verifier as the final authority during
evaluation. [D18](decisions/D18-verdict-model-target.md) and the
[verdict pilot report](milestones/ms2/verdict-model.md) document the trained
decision-tree baseline, 1,206 synthetic cases, shadow API integration, Docker
training and validation. The earlier series selector remains a helper.
Independent human evaluation remains pending.

**2026-10-15 calculations/model update:** [D17](decisions/D17-calculations-and-selector.md)
and the [implementation report](milestones/ms2/calculations-and-selector.md)
supersede the untrained-baseline status for this bounded pilot. Percent changes,
monthly year-over-year and complete annual means are implemented. The 288-case
synthetic dataset, grouped splits, trained/exported three-series selector,
retrieval comparison, inference integration and training Docker job provide
implementation evidence for MS2-015–018. Human/natural evaluation, broader scope,
team review, clean-checkout rehearsal and submission remain pending. Existing
PLANNED table rows below are historical until reconciled with team review.

**2026-10-15 expansion:** [D16](decisions/D16-fred-1000-examples.md) and the [1,000-series report](milestones/ms2/fred-1000-expansion.md) record Harel's authorized extension: 1,000 indexed metadata records, 3,000 executable templates, three reviewed natural-language series, quantity units, a development evaluation, and live numerical checks. No trained-model or held-out acceptance is claimed; Martin/Pam review remains pending.

1. [Dashboard and baseline](#dashboard)
2. [How to update this tracker](#maintenance)
3. [Decisions and confirmations](#decisions)
4. [MS2 task board](#task-board)
5. [Milestone checkpoints](#checkpoints)
6. [Integration and artifact register](#integration)
7. [Experiment and dataset register](#experiments)
8. [Risks and blockers](#risks)
9. [Meeting and daily updates](#updates)
10. [Future milestones](#future)
11. [Submission and change log](#submission)

<a id="dashboard"></a>
## 1. Dashboard and baseline

| Field | Current record |
|---|---|
| Product/repository identity | **The Antagonist** / `the-antagonist`; confirmed by Harel's latest instruction |
| Repository lifecycle | One repository for MS2 and all subsequent milestones |
| Current phase | Preparing/adopting the starter and MS2 implementation plan |
| Team roles | Harel: repo/model/frontend; Pam: environments/containers; Martin: data/RAG/Chroma |
| GitHub remote | **Not provided or verified** in this documentation pass |
| Current integration commit | **Not recorded** |
| Real Chroma metadata index | **Not recorded** (the only stored data; observations are fetched from FRED at analysis time — D14) |
| Trained model artifact | **Not recorded** |
| Real UI→evidence run | **Not recorded** |
| Clean-clone one-command run | **Not recorded** |
| Current blockers/decisions | D01–D09 below and D14 need team confirmation or implementation choices |
| Documentation state | Four draft documents prepared; team review/adoption still required |
| MS2 submission | `milestone2` branch; full commit hash on Canvas; published due time October 20, 2026, 10:00 PM Eastern Time; verify current announcements |
| Next checkpoint | G0: repository, owners, contracts, catalog/operation policy, and toolchain decisions |

### What the supplied starter establishes—and what it does not

| Evidence available | Status interpretation |
|---|---|
| Supplied starter archive and repository guide | Files available and structure inspected; not a verified remote repository |
| Typed contracts/API fixture/frontend shell | Present in starter; still synthetic/scaffold behavior |
| Starter validation report | Historical scaffold test report; not revalidation of new environments, Docker, FRED, Chroma, or training |
| Pipeline/ML command entry points | Present but intentionally not implemented in supplied starter |
| Dockerfiles, Compose, real locks, live adapters | Not supplied as completed implementations in that starter |
| Old hosted UI demonstration | Historical product concept; does not satisfy the new implementation's data/model evidence |

No percentage-complete estimate is initialized. Completion is based on reviewed tasks and passed gates, not number of directories or pages of documentation.

<a id="maintenance"></a>
## 2. How to update this tracker

### 2.1 Status vocabulary

| Status | Meaning |
|---|---|
| `PLANNED` | Defined work; not started or no reliable progress evidence recorded |
| `READY` | Owner, interface, prerequisites, and acceptance condition are settled |
| `IN_PROGRESS` | Active implementation with a branch/issue and dated update |
| `BLOCKED` | Cannot proceed; blocking condition and next action named |
| `IN_REVIEW` | Implementation/evidence available for a named review |
| `DONE` | Acceptance condition met, evidence linked, and reviewer signed off |
| `DEFERRED` | Explicitly outside this phase; not silently forgotten |

A proposal is not automatically `READY`. An artifact created by a script is not automatically `DONE`. A failed or ambiguous result stays visible.

### 2.2 Required update fields

For each active task, record owner, branch/PR or issue, most recent meaningful update, dependency/blocker, acceptance evidence, reviewer, and next action. Keep the main board compact; use the update log for detail or link to the GitHub issue after the remote exists.

Each owner updates their tasks when opening a PR, handing off an interface, changing a decision, or encountering a blocker. Harel coordinates the milestone view; Pam updates environment/run evidence; Martin updates data/index records. Everybody reviews shared-interface changes.

### 2.3 Definition of done

A task can be marked `DONE` only when its implementation or deliverable exists, its documented acceptance case passes, its versions/commands are recorded, a consumer can use it where applicable, and a second member has reviewed it. Pure documentation tasks need review/adoption, not fictitious runtime tests.

Implementation evidence belongs to a specific commit/run. If later changes invalidate it, rerun the check or record that the evidence is stale. Never keep an old green status to conceal a broken integration.

<a id="decisions"></a>
## 3. Decisions and confirmations

### 3.1 Confirmed direction

| ID | Decision | Basis |
|---|---|---|
| A01 | Product is **The Antagonist**; repository name is `the-antagonist` | User's explicit correction |
| A02 | Team member is **Pam** | User's explicit correction |
| A03 | Use one repository across all future milestones | User's explicit instruction |
| A04 | Rebuild frontend in the new repo; keep old demonstration unchanged | User's stated approach |
| A05 | Harel owns GitHub setup, model training, frontend/UI; Pam environments/Docker; Martin data/RAG/Chroma | Team division reported by user |
| A06 | MS2 is FRED-first and deliberately small; broader product remains planned | Previously accepted MS2 direction |
| A07 | Full product uses neutral evidence before Support/Refute agents and an evidence-constrained Arbiter | Previously agreed product design |
| A08 | Include a documentation area and personal experiment folders | User's explicit request |

### 3.2 Decisions to close

The entries below are **proposed or open**, not already approved agreements.

| ID | Question / current proposal | Decision participants | Closure condition |
|---|---|---|---|
| **D01** | Who owns API orchestration and numerical verification? Proposed Martin lead, Harel semantics/integration review; assess workload. | All three | Lead, reviewer, and scope recorded; associated tasks assigned |
| **D02** | Which catalog, period range, and operations are enabled? Start with one reviewed monthly indicator and exact point comparisons; grow to a small catalog. | Martin + Harel | Reviewed catalog and verifier policy version committed |
| **D03** | Which runtimes, dependency versions, and lock strategy? Preserve starter's compatible range until validated. | Pam + Harel + Martin | Clean install/build proof and actual lockfiles |
| **D04** | What is baseline B? Proposed fixed embeddings plus a trained linear selector and explicit parsing rules. | Harel + Martin | Training/inference contract, split protocol, and artifact format recorded |
| **D05** | Which examples are natural, team-authored, and synthetic? What remains held out? | Harel + all annotators | Origin schema, dev/test boundary, annotation instructions approved |
| **D06** | Where are models stored and how can teammates/evaluator access them permissibly? (Data: only the Chroma index, rebuilt by re-running ingestion — D14.) | Martin + Pam; Harel integration | Artifact access instructions, permissions review, hashes and restore test |
| **D07** | What does Javier expect of the hybrid trained-model contribution at MS2? | Team with Javier | Meeting note or course clarification recorded; plan adjusted if necessary |
| **D08** | Internal naming migration: keep legacy `ef_*`/`EF_*` temporarily or rename atomically? | Harel + Pam + Martin | One tested decision; no half-renamed imports/settings |
| **D09** | What resource/time bounds and demo hardware are reasonable after initial measurement? | Pam + Harel + Martin | Measured baseline, selected limits, and error behavior documented |
| **D14** | Ingest only metadata, straight into Chroma (no raw/processed/manifest files); fetch observations from FRED at analysis time; no point-in-time store. Proposed by Martin. | Martin + Harel + Pam | Team confirmation; contract change for `snapshot_id`/`snapshot` mode (MS2-004) |

**2026-10-04 update:** Harel recorded decisions D01 (Martin leads API + verifier), D08 (`antagonist_*` package names; env-var prefix still open), D10 (MS2 pipeline order), D11 (React + TypeScript + Vite), D12 (FRED-only MS2, restating A06), and D13 (rule-based reranking in MS2) in [`docs/decisions/`](decisions/README.md). Except D12, each awaits confirmation from the other listed participants before it counts as closed.

**2026-10-14 update:** Martin recorded [D14](decisions/D14-metadata-only-ingestion.md): the pipeline ingests only FRED metadata, straight into Chroma (no snapshots, manifests, or raw files); observations are fetched from FRED at analysis time and are not stored; point-in-time (vintage) tracking is out of scope. MS2-010/011 and related requirements were updated. Awaits Harel and Pam's confirmation; the contract change (`snapshot_id`, `snapshot` mode) goes through MS2-004.

Decision record template:

```text
Decision ID:
Date:
Status: proposed / accepted / superseded
Participants:
Question:
Selected option:
Alternatives considered:
Reason and evidence:
Affected requirements/interfaces/tasks:
Follow-up owner and review date:
```

<a id="task-board"></a>
## 4. MS2 task board

**Phase codes:** `C` = course-aligned foundation; `T` = additional team goal; `S` = stretch. These codes do not imply the course mandates every selected technology or safeguard. Dates refer to the proposed windows in the guide, not guaranteed completion dates.

### 4.1 Repository and contract foundation

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-001 | C | Create/adopt `the-antagonist`; fix product branding, Pam paths, ownership templates; verify remote access | Harel / Pam | A01–A05, D08 | PLANNED | Remote/commit recorded; stale links/names reviewed; import tests pass after any rename |
| MS2-002 | C | Review/adopt README, SRS, guide, tracker; map old specs to current/archived status | Harel / all | MS2-001 | PLANNED | Team review recorded; no conflicting active scope docs |
| MS2-003 | C | Close detailed ownership and first-scope/runtime decisions | Harel coordinates / all | D01–D04 | PLANNED | Decisions accepted with named leads and reviewers |
| MS2-004 | C | Freeze initial contracts, modes, API errors, manifests, and golden examples | Harel / Martin + Pam | MS2-003 | PLANNED | Executable schemas/examples/tests agree; producer/consumer approval |

### 4.2 Environment and runtime

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-005 | C | Validate runtime/dependency choices; generate real Python locks; coordinate frontend lockfile | Pam / Harel | D03 | PLANNED | Clean installs; manifests/locks committed; versions documented |
| MS2-006 | C | Build initial API, pipeline, frontend, and training-job container definitions | Pam / component owners | MS2-004–005 | PLANNED | Image builds and component start commands recorded; no secrets in layers |
| MS2-007 | C | Wire initial Compose networking and root startup command | Pam / Martin | MS2-006 | PLANNED | API/frontend shell and Chroma reachable; incomplete real mode still reports not ready |
| MS2-008 | C | Validate persistence, pipeline completion, readiness and artifact selection | Pam / Martin + Harel | MS2-007, D06 | PLANNED | Restart/restore tests; index/model compatibility and runtime FRED access checked |

### 4.3 Data and retrieval

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-009 | C | Review FRED catalog, definitions, approved periods/operations, provider-use notes | Martin / Harel | D02 | PLANNED | Candidate file replaced/supplemented by a reviewed version, not claimed downloaded by default |
| MS2-010 | C | Implement real **metadata** acquisition: fetch, clean in memory, write to Chroma; no raw files, manifests, or observation download (D14) | Martin / Pam | MS2-009, D14 | PLANNED | Actual provider run logs; record count in Chroma; missing-key failure test |
| MS2-011 | C | Normalize metadata and implement the analysis-time FRED observation client (exact series/date request) | Martin / Harel | MS2-004, MS2-010, D14 | PLANNED | Null/unit/date tests against recorded FRED responses; retrieval time and realtime range returned; failures raise operational errors |
| MS2-012 | C | Build metadata document policy, embeddings, and the Chroma collection (named after the embedding model) | Martin / Pam | MS2-011 | PLANNED | Actual index build; inherited context; pinned embedding revision/dimension |
| MS2-013 | C | Implement retrieval adapter and save a genuine query→context example | Martin / Harel | MS2-012 | PLANNED | Candidate IDs/context/scores saved; no fixture substitution |

### 4.4 Model and evaluation

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-014 | T | Define annotation protocol; collect separate natural/team-authored examples; freeze dev/test boundaries | Harel; all annotate / Martin | D05, MS2-009 | PLANNED | Origin/context fields; review record; actual counts; no test tuning |
| MS2-015 | T | Generate synthetic claims and re-executed mutations with family IDs and grouped splits | Harel / Martin | MS2-004, MS2-011, D04 | PLANNED | Generator command/data manifest; numerical and semantic audit; split-overlap checks |
| MS2-016 | T | Train/export one small supervised grounding baseline | Harel / Pam | MS2-015, MS2-005 | PLANNED | Reproducible training job; artifact/label map; preprocessing revision |
| MS2-017 | T | Compare baseline with retrieval; report metrics by origin and analyze errors | Harel / Martin | MS2-013–016 | PLANNED | Report with actual counts/metrics; coverage and limitations; no fabricated scores |
| MS2-018 | T | Implement/test inference loader behind `ClaimGrounder` | Harel / Martin | MS2-016, MS2-004 | PLANNED | Golden examples outside notebook; artifact/catalog compatibility validated |

### 4.5 Application and integration

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-019 | T | Implement approved numerical policy and deterministic verifier | Martin proposed / Harel | D01, MS2-004, MS2-011 | PLANNED | Support/refute/abstention tests; no invalid denominator/unit/period shortcuts |
| MS2-020 | T | Integrate retrieval, grounder, FRED observation client and verifier into real API mode | Martin proposed / Harel + Pam | D01, MS2-013, MS2-019; MS2-018 for trained mode | PLANNED | Real response plus failure modes; rule-vs-trained implementation identified |
| MS2-021 | C | Rebuild frontend shell and typed API boundary with explicit fixture behavior | Harel / Pam | MS2-004 | PLANNED | Local UI/API request; branding and status states correct |
| MS2-022 | T | Render actual interpretations, evidence, calculations, abstention and provenance | Harel / Martin | MS2-020–021 | PLANNED | Real input/output demonstration; disabled future controls; evidence not reconstructed from prose |
| MS2-023 | T | Connect full real-data vertical slice to selected one-command deployment | Harel coordinates / Pam + Martin | MS2-008, MS2-020, MS2-022 | PLANNED | First real end-to-end run recorded with compatible versions |

A rule-based first integration is allowed to unblock MS2-020, but its trained-mode acceptance remains pending until MS2-018 is connected. Marking a rule pipeline done must not conceal the unfinished model handoff.

### 4.6 Quality and submission

| ID | Phase | Task | Lead / reviewer | Dependencies | Status | Completion evidence |
|---|---|---|---|---|---|---|
| MS2-024 | C/T | Implement and run SRS acceptance tests AT-01–AT-14 as relevant components land | All, by component / cross-review | Incremental; final pass after MS2-023 | PLANNED | Actual test report with commands/environment, not just test names |
| MS2-025 | C | Check input boundaries, secret redaction, permissions, fixture isolation and deployment exposure | Pam / Harel + Martin | D06, MS2-023 | PLANNED | Sanitized security/privacy/source-use checklist and failure evidence |
| MS2-026 | C/T | Assemble run instructions, screenshots, logs, manifests, retrieval/model/result evidence | Harel coordinates / all | MS2-017, MS2-023–025 | PLANNED | Small permitted evidence package; no stale version references |
| MS2-027 | C | Run cross-component understanding walkthrough | All / each other | MS2-023 | PLANNED | Each member runs/explains another workstream; gaps recorded |
| MS2-028 | C | Prepare and rehearse 15-minute slides/demo and a backup recorded real run | Harel coordinates / all | MS2-026–027 | PLANNED | Rehearsal record; honest implemented/deferred distinction |
| MS2-029 | C | Clean-clone rehearsal, final checks, and submission-branch freeze | Pam / Harel + Martin | MS2-024–028 | PLANNED | Second-machine proof; `milestone2` points at intended evaluated commit |
| MS2-030 | C | Submit full hash on Canvas and record receipt/reference | Harel / team verifies | MS2-029 | PLANNED | Actual submitted hash and submission confirmation; no self-referential hash editing |
| MS2-031 | S | Optional bounded short-discussion extraction and claim list | Harel + Martin / Pam | Core G3 passed; explicit scope approval | DEFERRED | Original spans, supported limit, per-claim handling; no claim of complete extraction |

The `C/T` rows aggregate both course-aligned evidence and the team's additional vertical-slice goals. The formal requirements are in the SRS; the board is the execution view.

<a id="checkpoints"></a>
## 5. Milestone checkpoints

| Gate | Proposed window | Exit condition | Evidence link | State |
|---|---|---|---|---|
| **G0 — Agreement** | Oct 4–5 | Repo identity/owners/contracts/catalog-operation/toolchain decisions recorded | Not yet available | NOT PASSED |
| **G1 — Real data** | Oct 6–8 | Real metadata ingested into Chroma, with error tests; observation client fetches real values | Not yet available | NOT PASSED |
| **G2 — Real retrieval** | Oct 9–11 | Query retrieves source-linked context through a built Chroma index | Not yet available | NOT PASSED |
| **G3 — Real application slice** | Oct 12–14 | New UI/API shows correct evidence/calculation or justified abstention; baseline artifact demonstrable | Not yet available | NOT PASSED |
| **G4 — Reproducibility** | Oct 15–17 | Selected versions run from a teammate's clean checkout using the root command | Not yet available | NOT PASSED |
| **G5 — Delivery readiness** | Oct 18–19 | Tests, evidence, slides, reviewer understanding, and scope disclosures complete | Not yet available | NOT PASSED |
| **G6 — Submitted** | Oct 20 | Intended commit hash submitted and recorded against stable versions | Not yet available | NOT PASSED |

A date passing does not mark a gate passed. If a gate slips, record the blocker, adjust optional scope, and preserve the final integration/testing buffer.

<a id="integration"></a>
## 6. Integration and artifact register

### 6.1 Current compatible artifact set

The table below is the original planning register, not the current runtime
inventory. Current catalog/model identities are in the
[technical architecture](architecture/current-technical-architecture.md#8-compatibility-and-provenance)
and [shadow integration evidence](milestones/ms2/evidence/reranker-shadow-live.json).
The added artifact is `artifacts/series-reranker-v1/`, version
`cross-encoder-16cd8f0835fdc919`; it is exported locally and ignored by Git.

| Artifact | ID/version | Location/access | Verified by/date | Status |
|---|---|---|---|---|
| Code | Not recorded | Remote not provided | Not recorded | UNVERIFIED |
| Contract schema | Starter v0.1.0; adoption/revision pending | Supplied archive `packages/contracts/` | Structure inspected during documentation preparation | SCAFFOLD ONLY |
| Reviewed catalog | Not recorded | Planned `configs/` | Not recorded | NOT BUILT |
| Chroma index | Not recorded | `services/rag_api/chroma/` (the only stored data) | Not recorded | NOT BUILT |
| Embedding revision | EmbeddingGemma 2 @ `914f7f8` | Pinned in `services/rag_api/chroma_store.py` | Martin, 2026-10-14 | SELECTED |
| Grounding artifact | Not trained/recorded | Planned artifact storage | Not recorded | NOT BUILT |
| Verifier policy | Proposed point-comparison first | D02, SRS section 7 | Team approval pending | PROPOSED |
| Runtime image set | Not built/recorded | Pam's packaging work | Not recorded | NOT BUILT |

### 6.2 Integration event template

Copy one record for every meaningful handoff or end-to-end run:

```text
Integration event ID:
Date and operator:
Goal:
Producer and consumer:
Code commit / PR:
Contract version:
Catalog and index code commit:
Observation retrieval time(s):
Index/embedding revision:
Model or explicit rule-baseline revision:
Verifier policy revision:
Environment / machine / image IDs:
Command:
Input reference:
Observed output reference:
Expected outcome:
Pass / fail / partial:
Failures, warnings, or limitations:
Reviewer and sign-off:
Next action:
```

“Partial” is useful evidence, not a failure to hide. For example, real retrieval can pass while model loading remains unimplemented. Do not mark the entire pipeline ready from that partial result.

### 6.3 Handoff checklist

- [ ] Martin → Harel: reviewed catalog/schema and an observation client returning actual sample observations.
- [ ] Harel → Martin: loadable model/grounding interface and versioned label/preprocessing bundle.
- [ ] Martin → Harel: actual response contract with provenance and operational/semantic failures.
- [ ] All component owners → Pam: dependencies, start commands, mounts, ports, and readiness requirements.
- [ ] Pam → all: reproducible root command, persistence/restore, and troubleshooting instructions.
- [ ] Every lead → reviewer: one successful case and one failure case demonstrated.

These boxes start unchecked because adoption/integration evidence has not been recorded.

<a id="experiments"></a>
## 7. Experiment and dataset register

### 7.1 Experiment log

**Recorded October 17:** the [semantic-grounding investigation](../experiments/harel/semantic-grounding-2026-10/README.md)
tests A/B retrieval models and classical/neural C/D interpretation models with
recorded splits and actual FRED checks. A alone has an optional shadow loader;
the [runtime evaluation](milestones/ms2/reranker-shadow.md) rechecks 224 frozen
examples on CPU. These results supplement the original planned experiments
below; they do not complete a human-reviewed natural-language benchmark.

| Run ID | Hypothesis / comparison | Owner | Data/split | Result | Status |
|---|---|---|---|---|---|
| EXP-001 | Metadata retrieval can identify compatible indicators in the curated catalog | Martin | Not created | **Unmeasured** | PLANNED |
| EXP-002 | A trained selector improves or usefully complements retrieval under the same evaluation | Harel | Not created | **Unmeasured** | PLANNED |
| EXP-003 | Synthetic training generalizes to separately sourced natural claims | Harel + annotators | Not created | **Unmeasured** | PLANNED |
| EXP-004 | Explicit ambiguity/operation gates avoid invalid numerical verdicts | Harel + Martin | Test fixtures and real examples to be created | **Unmeasured** | PLANNED |

Experiment record fields: hypothesis; implementation/commit; catalog; data origins and split hashes; hyperparameters/seed; hardware/runtime; training command; metric definitions; measured results with counts; representative errors; artifact reference; interpretation; next action. An expectation belongs under hypothesis, not result.

### 7.2 Dataset origins and split tracking

| Dataset | Origin definition | Actual count | Split/family policy | State |
|---|---|---|---|---|
| Synthetic training claims | Generated from approved logical forms and real FRED observations (values + retrieval time stored per example; re-check before reporting — D14) | **Not recorded** | Group paraphrases/mutations/base observation family | PLANNED |
| Synthetic validation/test | Held-out grouped examples, not copies of training variants | **Not recorded** | Hashes and overlap audit required | PLANNED |
| Team-authored challenge set | Human-written by the team to resemble ordinary language | **Not recorded** | Label honestly; use as declared development/challenge data | PLANNED |
| Natural development set | Attributable source claims used for iteration | **Not recorded** | Separate from final test; context/permission documented | PLANNED |
| Natural held-out test | Attributable source claims not used for optimization | **Not recorded** | Independent review; frozen before final evaluation | PLANNED |

The initial 30–50 natural-claim target is a **planning target**, not a count. If fewer are collected, report the actual count and uncertainty. Do not fill a shortage with synthetic or team-authored examples labeled natural.

### 7.3 Result reporting checklist

- [ ] Origin, split, and sample counts are explicit.
- [ ] Retrieval and trained-model tasks are evaluated separately.
- [ ] Exact grounding and correct-evidence checks accompany verdict accuracy.
- [ ] Coverage and error among decided claims are reported together.
- [ ] No confidence number is described as calibrated without calibration evidence.
- [ ] Hyperparameter/model selection did not consume the held-out test.
- [ ] Limitations and representative failures appear alongside successes.

<a id="risks"></a>
## 8. Risks and blockers

These are anticipated risks, **not assertions that a failure has occurred**.

| ID | Risk / trigger | Owner | Mitigation / next action | State |
|---|---|---|---|---|
| R01 | Optional features displace the real vertical slice | Harel + all | Gate OCR/agents/extra providers and short-discussion mode | WATCH |
| R02 | API/verifier has no confirmed lead or overwhelms Martin | All | Close D01; pair or redistribute a bounded task | OPEN DECISION |
| R03 | Lockfiles/images differ from authors' machines | Pam | Early clean installations and second-machine startup checks | WATCH |
| R04 | Synthetic paraphrase/template leakage inflates results | Harel | Family-grouped splits, origin labels, overlap audit | WATCH |
| R05 | Natural evaluation lacks enough usable examples | All annotators | Start collection early; report actual counts; preserve source context | WATCH |
| R06 | Wrong unit, period, transformation, or indicator | Martin + Harel | Catalog rules, visible interpretation, abstention, targeted tests | WATCH |
| R07 | Provider, index, or model unavailable during demo | Pam + Martin | Recorded real run as labeled backup, explicit failure, no hidden synthetic fallback | WATCH |
| R08 | Source/data redistribution or credential constraints unresolved | Martin + Pam | Close D06 and provider-use review before sharing artifacts | OPEN DECISION |
| R09 | Old prototype/scaffold gets mistaken for live functionality | Harel | Mode labels; real run records; disabled future features | WATCH |
| R10 | Team cannot explain another component | All | Cross-review and walkthrough before rehearsal | WATCH |
| R11 | Model/index silently diverge | Martin + Harel + Pam | Collection name tied to the embedding model; readiness tests | WATCH |
| R12 | Anti-confirmation-bias benefit overstated | All | Separate intended design, technical proxy metrics, and human outcomes | WATCH |
| R13 | FRED revisions change a verdict between runs, or FRED is unreachable/rate-limited at analysis time (D14) | Martin | Show retrieval time and realtime range; treat fetch failures as operational errors; re-check value-dependent labels before reporting | WATCH |

Blocker record template:

```text
Blocker ID / related task:
First observed:
Observed failure (not speculation):
Who is blocked:
Evidence / log:
Current owner of resolution:
Next action:
Review date:
Fallback or scope change requiring approval:
Resolved at / by / evidence:
```

<a id="updates"></a>
## 9. Meeting and daily updates

### 9.1 Next team/TF discussion agenda

Confirm D01 ownership, approve the first catalog/operator subset, settle runtime/lock choices, and agree on the model/evaluation handoff. With Javier, clarify the hybrid MS2 training expectation and whether the proposed small natural evaluation set addresses his concern. No meeting time or booking is recorded here unless the team actually books it.

### 9.2 Meeting record template

```text
Meeting date / participants:
Purpose:
Demonstrated since last meeting:
Evidence or PR links:
Decisions accepted or changed:
Scope changes:
Questions left open:
Action → owner → target date → acceptance evidence:
Next integration checkpoint:
```

### 9.3 Daily update template

```text
Date / person:
Completed or materially changed:
PR/commit/run evidence:
What another person can now consume:
Current blocker:
Next concrete action:
Tracker task IDs:
```

Avoid updates such as “worked on model” without an artifact or next handoff. “Exported a loader that Martin can run against golden example X” is an actionable update.

### 9.4 Team understanding record

| Presenter | Component explained to reviewer | Reviewer | Evidence/date | State |
|---|---|---|---|---|
| Harel | Training, split discipline, inference, and frontend contracts | Martin or Pam | Not recorded | PENDING |
| Pam | Environments, images, Compose, persistence, readiness | Harel or Martin | Not recorded | PENDING |
| Martin | Source semantics, chunking, embeddings, retrieval, FRED observation client | Harel or Pam | Not recorded | PENDING |
| Rotating | End-to-end path outside each person's primary area | All | Not recorded | PENDING |

<a id="future"></a>
## 10. Future milestones

Later stages remain in the same repository. These are **candidate product work items**, not final assignments or verified course deliverables. Promote them only with an owner, scope, data, tests, and the current milestone rubric.

| ID | Candidate capability | Dependency / promotion gate | Status |
|---|---|---|---|
| FUT-001 | Stronger structured grounding / learned retrieval or reranking | Honest baseline and failure analysis; compatible artifact/contract migration | DEFERRED |
| FUT-002 | Discussion extraction, deduplication, source spans, evidence relationships | Stable single-claim path and annotated extraction tests | DEFERRED |
| FUT-003 | Shared-evidence Support/Refute agents and Arbiter | Immutable package; citation validation; no rhetorical override | DEFERRED |
| FUT-004 | Census/USAspending and other justified adapters | Provider-specific semantics, permissions, compatibility tests | DEFERRED |
| FUT-005 | Screenshot text extraction and correction flow | Input/privacy controls; extraction evaluation; no false image-forensics promise | DEFERRED |
| FUT-006 | Later course deployment, CI/CD, monitoring, artifact promotion/rollback | Current rubric reviewed; observed operational needs | DEFERRED |
| FUT-007 | Calibrated evidence reasoning and confirmation-bias evaluation | Appropriate labels/splits and, for human outcomes, a separate study plan | DEFERRED |
| FUT-008 | Accounts, evidence-linked discussion/comments, moderation | Public-deployment, privacy, and abuse controls | DEFERRED |

### Milestone record template

```text
Milestone:
Official requirements checked on / source:
Team scope accepted on:
Submitted branch / commit:
Catalog / data / index / model / verifier versions:
Release/evidence location:
Demonstrated capabilities:
Deferred capabilities:
Known failures:
TF feedback:
Decisions for next milestone:
```

MS1 artifacts should be preserved under their actual historical status. The next milestone does not justify editing the previously submitted proposal to make it look as though later decisions had already been made.

<a id="submission"></a>
## 11. Submission and change log

### 11.1 Final MS2 checks

- [ ] Official submission instructions/announcements checked again.
- [ ] Course-aligned foundation demonstrated with real data and real retrieval.
- [ ] Team's trained baseline and bounded verification goals delivered or scope adjustment recorded with Javier.
- [ ] Exact setup/run commands and selected artifact versions recorded.
- [ ] Logs/screenshots/examples sanitized and accessible to evaluator.
- [ ] README/SRS/guide reflect the implemented scope and genuine limitations.
- [ ] Final clean-checkout run matches the intended submission commit.
- [ ] `milestone2` branch preserves that commit.
- [ ] Full commit hash submitted on Canvas before the deadline.
- [ ] Submission confirmation recorded outside the frozen tree, or later documentation identifies the already frozen commit explicitly.
- [ ] Team has rehearsed and understands all components.

### 11.2 Submission record

```text
Milestone: MS2
Submitted branch: NOT RECORDED
Full evaluated commit: NOT RECORDED
Data/catalog/index/model/verifier versions: NOT RECORDED
Canvas submission time/confirmation: NOT RECORDED
Submitted by: NOT RECORDED
Verified by: NOT RECORDED
Evidence package: NOT RECORDED
Presentation date: NOT RECORDED
```

### 11.3 Change log

| Date | Change | Evidence/approval status |
|---|---|---|
| 2026-10-04 | Prepared documentation baseline with The Antagonist identity, Pam naming, one-repository lifecycle, FRED-first MS2 plan, explicit ownership decisions, and this tracker | Documents drafted; implementation and team adoption not marked complete |
| 2026-10-04 | Local repository scaffold created (comment-only placeholders, no implementation); Python sources moved into `antagonist_api`, `antagonist_pipeline`, `antagonist_ml`, `antagonist_contracts`; decision records D01, D08, D10–D13 added | Local files only: no git repo, commit, or remote. Decisions pending team confirmation as noted in each record |

Add subsequent entries with what actually changed and its decision/PR/run reference. Do not backfill imagined dates or claim an automation is maintaining this file.

### Source note

This tracker is initialized from the user's reported team decisions, the supplied starter/guide, the supplied MS2 assignment screenshots, and the companion specifications. It has not been synchronized with a live GitHub repository. The [official MS2 page](https://harvard-iacs.github.io/2026-AC215/milestone2/) was checked October 4, 2026; later course announcements may alter logistics. Planned task counts and targets are not course grading criteria.
