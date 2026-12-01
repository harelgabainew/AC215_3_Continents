# MS4 progress against the original plan

**Reconciled November 21, 2026 against published application commit
`56a0c2dc1eb31ebee19cc6f97c5f9619598394e1`.** All eight jobs in its
[GitHub Tests run](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/44906513031)
passed. This document does not mark MS4 complete, record teammate approval or
claim a cloud deployment. Original scope remains in [PLAN_MS4.md](PLAN_MS4.md).

## What we built

The separate **Discussion · Live** accepts one main post and up to four attributed
comments. Jev classifies and extracts each source. Eligible claims use the existing
RAG/reranker, typed grounding and deterministic FRED checks. Passed, compatible
relationships can receive the existing frozen ERE diagnostic. Separate supporting,
opposing and arbiter calls use Vertex **Gemini 3.8 Flash** and source-qualified
evidence. Opinions, false claims, unresolved assertions and reactions remain in
the record. Participants are supplied authors, not generated personas.

The API/worker persist stages, enforce ownership/idempotency/budgets and expose
polling and cancellation. SQLite runs locally; Firestore/Cloud Tasks/private-worker
definitions are prepared for cloud. Live uses the existing input/evidence/perspectives
design, with a real editable example. Discussion · Demo remains unchanged.

The maintained arithmetic evaluator and narrow `last month` grounding fix were
also integrated. The UI, contracts, Docker, CI, tests and operational guides were
updated. API, reranker and patched web images are published to the existing registry.
The running hosted application has not been upgraded to this integration.

## Original W0–W11 work packages

**Evaluation-set follow-up:** [40 fresh synthetic discussions](../../../../golden_dataset/discussions/acceptance-v1/README.md)
and 124 source annotations are now prepared with frozen hashes, a protocol, empty
independent-review records, a lexical overlap screen and provisional scorer.
These are author-proposed labels, not independent human acceptance. No paid model
run was performed; factual observations and exhaustive extraction labels still
need review/preparation. See [creation evidence](../evidence/discussion-acceptance-set-2026-11-21/README.md).

“Implemented locally” means the bounded implemented scope has evidence. It does
not imply independent model accuracy or completion of every original acceptance clause.

| Package | Current status | Completed work | Remaining from the original plan |
|---|---|---|---|
| W0 Decisions/baseline | Partial | Source/runtime baseline, participant/role decisions, provider and budgets, shared-project release target | Confirm MS4 leads/reviewers, authoritative lecture/mockup sources and full acceptance thresholds |
| W1 Contracts/extraction | Implemented locally | `discussion-1.0`, source IDs, Jev classification/extraction, generated frontend types/guards, uncertainty and overflow checks | Independent quality evaluation; ambiguous spans/stance remain |
| W2 Shared factual processing | Implemented locally | Reused argument pipeline, common time/budgets, source-owned results, optional ERE, partial failure/cancellation handling | Hosted recovery/isolation evidence belongs to W10; more semantic cases belong to W6 |
| W3 Live UI | Implemented locally | Separate Live input/API flow, all-source review, citations, edit/refresh behavior, desktop/mobile checks, runnable example | Independent usability/clean-machine acceptance; no social-media import or transcript parser |
| W4 Cases/arbiter | Implemented; bounded review only | Three Vertex calls, complete evidence registry, deterministic guards, rejected-output handling; final five cases completed 15/15 roles | Independent held-out semantic acceptance; fix/evaluate residual relation and stance wording. Completion is not correctness |
| W5 ERE improvement | Not implemented as new MS4 research | Reused existing in-sample service, integration/parity tests and two legitimate ERE runs | Scientific decision, temporal evaluator, leakage-safe transforms, matched baselines, MAE/RMSE, uncertainty evaluation, candidate promotion/rollback |
| W6 Jev/golden audit | Partial | Graph-aware evaluator, arithmetic, relative-date regression, development experiments; now 40 frozen synthetic acceptance candidates, 124 source annotations, protocol, overlap audit and provisional scorer | Independent human review, empirical factual/exhaustive extraction labels, routing audit and actual acceptance run. The original 60 development / 40 independently reviewed acceptance target is not yet established |
| W7 GenAI evaluation/defenses | Partial | Trusted/untrusted separation, input/output/citation/ownership checks, adversarial unit cases, separate agent review | Actual refusal training with before/after and over-refusal results; independent evaluation judge calibration/validation, bias/stability tests, human references. Product arbiter is not that judge |
| W8 Observability | Partial | Structured job/stage/version/usage logs, quotas, trace export, dashboard and two optional alert definitions | Data/model/system baselines, labeled quality monitoring, tested alert delivery and breach/recovery, complete parity audit and response ownership |
| W9 Tests/CI | Core delivered; audit gaps remain | Eight successful GitHub jobs, backend coverage above 50%, source/image audits, browser/HTTP/security checks, real failing scan followed by fix | Lecture-to-test matrix, scoped Python lint lane, intentional coverage-floor failure in isolated CI, verified branch protection/required-check enforcement |
| W10 Environments/release | Partial; applied to the dev cloud stack November 29, hosted checks open | One-command configured Compose, immutable artifacts, local cancellation/idempotency/restart, isolated test/evaluation stores, owner handoff, [cloud deployment record](../evidence/discussion-cloud-deploy-2026-11-29/README.md) | Second clean environment cold/cached reproduction; comprehensive environment parity; actual cloud auth/storage/queue recovery/cancellation and rollback checks |
| W11 Design/demo/submission | Partial | Architecture/contracts/component guides, diagrams, actual browser evidence, CI/QA records and repository navigation | Final consolidated design/rubric package and authoritative earlier mockup, MS4 slides/team rehearsal, frozen `milestone4` branch/full SHA and actual Canvas receipt |

## Evidence and its limits

- [Final local validation](../evidence/discussion-live-integration-2026-11-21/release-followup/README.md):
  five authored cases, 22 sources, 64 stages and 15 completed roles. All jobs remain
  partial because interpretation uncertainty is retained. Two ERE diagnostics completed.
- [Separate semantic review](../evidence/discussion-live-integration-2026-11-21/release-followup/RELEASE_V6_SEMANTIC_REVIEW.md):
  bounded local preview accepted, with an actual stronger “led to” paraphrase of
  an unspecified inference and minor stance/value wording issues documented.
  No independent human/held-out acceptance or general causal reliability is claimed.
- All development attempts: 20 jobs, 91 sources; 43 completed, 10 rejected and
  seven unavailable role slots. Vertex accounted spend US$0.811574 of US$5;
  Jev/resource costs are outside that ledger. No additional paid run was made for this documentation update.
- [Publication QA](../evidence/main-release-qa-2026-11-21/README.md): 4,031 API,
  87 RAG and 90 ERE serving tests; two RAG opt-in skips. Scientific ERE 43,
  ML export 22, frontend 124 and HTTP integration seven passed. One local mobile
  test needed a retry, then passed three retries-disabled repeats; remote browser CI passed.
- Backend coverage: **90.0468%** of executable API/RAG/ERE serving lines in the
  recorded frozen-source receipt; shared contracts/ML are separate. Coverage is
  code exercised, not model accuracy. Current GitHub coverage gate passed.
- Initial CI detected vulnerable Nginx/libxml2 packages. The corrected web image
  has zero HIGH/CRITICAL findings in the recorded scan and the subsequent CI run.

## Original acceptance gates

| Gate | Status | Why |
|---|---|---|
| G0 Scope/feasibility | Partial | Provider works; scientific/refusal/judge decisions, sources and owners remain |
| G1 Contracts/protocol | Partial | Executable contracts, bounded development protocol and coverage denominator fixed; independent acceptance set/thresholds are unfinished |
| G2 Factual discussion slice | Passed for tested local scope | Real UI-to-provider flow, attribution and existing factual results preserved; limitations retained |
| G3 Cases/arbiter | Partial | Bounded local reports reviewed; original judge/refusal/independent acceptance scope unfinished |
| G4 ERE improvement | Open | No newly evaluated predictive improvement or promoted MS4 candidate |
| G5 Operations/CI | Partial | CI passes; three-layer monitoring injections, full parity, clean-machine and cloud rollback checks incomplete |
| G6 Release/submission package | Open | Main publication is not course submission; deck/rehearsal and submission receipt absent |

For the original R1–R7 mapping: R1 design is partial; R2 configured local application
works but clean-machine reproduction remains; R3 CI and R4 measured coverage are
delivered; R5 test guides exist but lecture mapping remains; R6 submission and
R7 final presentation/rehearsal remain open. The original plan distinguishes local
MS4 readiness from the broader requested cloud work; the cloud blocker does not
erase the local progress or complete the remaining scientific work.

## Where the planned documents are covered

Existing files can satisfy content requirements under different names; an absent
proposed filename alone is not proof of missing work. Conversely, a placeholder
does not satisfy an acceptance gate.

| Planned document | Current coverage / gap |
|---|---|
| APPLICATION_DESIGN | [Implemented discussion flow](../../../architecture/discussion-verification-flow.md), integration plan, component guides; final submission consolidation and mockup provenance remain |
| DECISIONS | [Updated dated decisions](DECISIONS.md); remaining D6–D11 choices explicit |
| ERE_DECISION | No new MS4 scientific method/promotion decision recorded |
| EVALUATION_PROTOCOL | Three bounded development protocols plus a frozen prospective [acceptance protocol](../../../../golden_dataset/discussions/acceptance-v1/PROTOCOL.md); human ratification, complete oracles and actual acceptance execution remain |
| JEV_EVALUATION_AUDIT | Evaluator and baseline findings exist; consolidated complete routing/golden audit still needed |
| JUDGE_VALIDATION | Not delivered; no validated independent automated judge |
| MONITORING_SPEC | Runtime instrumentation and [Discussion operations](../../../../infra/runbooks/discussion.md); complete measured three-layer specification remains |
| TEST_MATRIX | [Test guide](../../../../tests/README.md) exists; lecture/requirement traceability matrix remains |
| ENVIRONMENT_PARITY | Scoped image/model correspondence and lifecycle receipts; complete environment audit/clean-machine/rollback evidence remains |
| Presentation / SUBMISSION | No final MS4 deck, rehearsal, frozen submission identity or Canvas receipt recorded |

## What to do next

1. Agree MS4 leads/reviewers; independently label/adjudicate the frozen 40-case
   candidate and complete its factual evidence before inference or further tuning.
   Address the observed wording/attribution weaknesses using development data and
   score extraction, facts and report faithfulness separately (W0/W6/W7).
2. Start the separate ERE research decision and leakage-safe temporal comparison;
   keep the existing diagnostic until a new candidate meets declared criteria (W5).
3. In parallel with those decisions, have the authorized deployment teammate
   complete the cloud steps below, then test real hosted operations (W8/W10).
4. Close lecture/mockup/design/clean-machine gaps and prepare the MS4 deck,
   rehearsal and actual milestone submission record (W9/W11).

These are recommended next actions, not newly assigned teammate responsibilities
or authorization to spend beyond the existing validation cap.

## What to ask the teammate who owns Pulumi

**November 29 update:** the resources in step 4 and the apply in step 5 happened
through pull request #31, with every flag on in one step; see the
[deployment record](../evidence/discussion-cloud-deploy-2026-11-29/README.md). The
reranker promotion in step 3, the validation in steps 5 and 6 and the receipts in
step 7 remain open. The message and steps below are the November 21 text.

Suggested message to send yourself (not sent by the assistant):

> Please help deploy the MS4 Discussion Live integration in our existing project
> `the-antagonist-513806`. The application code is on GitHub main at `56a0c2d`, and
> all Tests jobs passed. My Google login does not give me access to our Pulumi
> organization `pamelafahimhlaing-gmail-com-org`, and my account lacks the IAM/database
> permissions needed for the new worker. Please either run the existing-stack
> deployment using your authorized account, or grant my own Pulumi account access
> and arrange the required scoped Google permissions. Please do not share tokens
> or create a new project/state. Follow `infra/runbooks/discussion-cloud-handoff.md`,
> preview first, and preserve existing services, data, auth and rollback identities.

Concrete operator work, in order:

1. Use the **existing** `antagonist-rag/dev`, `antagonist-api/dev` and
   `antagonist-web/dev` stacks, with read/decrypt access to referenced
   `antagonist-data/dev`, `antagonist-auth/dev` and `antagonist-ere/dev`.
   Select stacks; do not initialize replacement state.
2. Check permissions to enable required APIs, create the named Firestore database,
   queue, Scheduler and private worker, and manage the scoped project/service-account/
   Cloud Run/Cloud Tasks/Secret Manager IAM bindings. The prior probe found missing
   project IAM update/database-create permission; resource permissions must be
   checked at the correct resources. Blanket Owner is not the requested solution.
3. Preview RAG promotion with the published approved model image, test in shadow
   mode, then activate after readiness/search parity. Reuse the matching existing
   Chroma index; no model-only reingestion is required.
4. Preview API/worker/database/queue/IAM resources with admissions, generation and
   dispatch disabled and reconciliation paused. API and worker use the same tested
   image. **Stop if preview deletes the old managed image or replaces existing
   services/repository/secrets**; review its state-aware retention transition first.
5. Apply the reviewed plan, validate real Firebase ownership/private task OIDC,
   persistence, duplicates, interruption/recovery, cancellation and expiry. Configure
   Vertex `gemini-3.8-flash`, `global`, explicit 8,192 output-token cap; use worker
   service identity, not exported personal credentials. Preserve remaining shared
   validation allowance for any paid cloud tests.
6. Deploy the compatible frontend through the existing Firebase Hosting stack,
   run one authenticated end-to-end discussion, verify active reranking/eligible
   ERE, rehearse rollback, then enable the limited workflow and tested alert routing.
7. Return the actual preview/apply records, image/revision/config identities,
   hosted test results, rollback result and monitoring owner. These receipts—not
   a successful `pulumi up` alone—close the cloud gates.

Exact commands, permissions, image digests and rollback safeguards:
[operator handoff](../../../../infra/runbooks/discussion-cloud-handoff.md).
Local app: http://127.0.0.1:5175; restart configured containers with
`just discussion-vertex-up`. This document update changes no infrastructure.
