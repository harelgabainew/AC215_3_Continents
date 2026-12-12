# MS4 — implementation and evidence

**December 1 publication and Phase 7 start:** Phase 6 and its preceding candidate
are published as `06bcd20` on `feat/ms4-frontend-cleanup`; all exact-SHA CI checks
passed. See [publication](PHASE6_BRANCH_READINESS.md) and
[Phase 7 timings and remaining capacity blocker](PHASE7_LATENCY_REPORT.md).
Phase 7 changes are local. No main merge or cloud deployment occurred.

The following December 1 notes describe the earlier pre-publication checkpoints.

**Phase 6 local integration:** [Report](PHASE6_IMPLEMENTATION_REPORT.md),
[pinned branch review](PHASE6_ERE_BRANCH_REVIEW.md),
[reranker comparison](PHASE6_RERANKER_COMPARISON.md) and
[evidence](../evidence/phase6-2026-12-01/README.md). Cloud rollout/acceptance and an
exact-commit CI run remain separate from this local candidate.

**Phase 6 planning:** [ERE branch integration, numerical validation, reranker impact and cloud observability](PHASE6_IMPLEMENTATION_PLAN.md). Includes Martin's pinned `8787e1dd` change; proposed only, no runtime integration or cloud migration performed.

**December 1 branch preparation:** [Checks, publication scope and deployment handoff](PHASE5_BRANCH_READINESS.md). No commit or push yet.

**Latest review candidate:** Harel selected A. [Finding-first implementation and fresh validation](PHASE5_OPTION_A_IMPLEMENTATION.md) records the redesigned Assessment/Perspectives, prompt changes, preserved workflow and remaining classification limits. Implemented locally; awaiting his review, not pushed or deployed.

**December 1 Phase 5 local implementation:** [Cases, coverage and Claim assessment](PHASE5_IMPLEMENTATION_REPORT.md)
adds source-specific supporting/opposing cases, computed coverage, an arbiter
comparison and a durable two-sentence Claim assessment. The evidence-first and
optional recovery flow is preserved. Offline suites and bounded real-provider
checks passed after documented fixes; uncertain classification and general semantic
limits remain. Enabled locally for review, default-off for cloud; not pushed or
deployed. Earlier dated status notes below retain their historical scope.

**December 1 flow correction:** [Evidence before optional recovery](PHASE34_EVIDENCE_FIRST_IMPLEMENTATION.md)
records the restored initial Claim executor, direct Discussion submission and
one optional recovery round before agents. The subsequent
[Single Claim recovery increment](SINGLE_CLAIM_RECOVERY_IMPLEMENTATION.md) adds
the same optional post-evidence opportunity to Claim. Local implementation awaits Harel's review.

**UI restoration for review:** [Phase 3/4 navigation and presentation repair](PHASE34_UI_FLOW_RESTORATION.md)
records the local restoration of approved evidence views after Harel reported
blocked navigation. The [diagnosis](PHASE34_UI_FLOW_REGRESSION_DIAGNOSIS.md)
preserves the before-state findings. Backend grounding limitations remain open;
these local changes are not yet published or deployed.

**Start implementation here:** [MS4 execution checklist](MS4_EXECUTION_PLAN.md)
turns the audit/system plan into ordered coding steps with files, checks and
completion criteria. Harel accepted incremental delivery; remaining product
questions are raised at their relevant step, not as an upfront questionnaire.
Phases 0–2 and the early Discussion paste increment are implemented; the checklist
records their evidence and publication. Phase 3 now has a connected local implementation, but live acceptance remains open. The [implementation and validation report](PHASE3_IMPLEMENTATION_REPORT.md) records real clarification, the full range executor, selective evidence reuse, completed checks and the remaining review-policy blocker. It remains opt-in; its implementation is now published to the working branch (see the publication handoff below); the preserved [earlier checkpoint](PHASE3_IMPLEMENTATION_PROGRESS.md) is historical.

**November 30 publication:** [Phase 4 branch/local handoff](PHASE4_PUBLICATION_HANDOFF.md) records commit `210ff44`, passing CI and the running local UI. Harel subsequently requested removal of local daily limits; see the [capacity correction](PHASE4_CAPACITY_DIAGNOSIS.md). The earlier [bounded manual-review proposal](PHASE4_MANUAL_REVIEW_ALLOWANCE.md) is superseded for local manual use. [Phase 5 detailed implementation plan](PHASE5_IMPLEMENTATION_PLAN.md) is ready for Harel to review. No cloud deployment or new real-provider validation occurred.

**November 30 Phase 4 start:** Harel authorized local integration with Phase 3
quality limitations retained. The revised [Phase 4 plan](MS4_EXECUTION_PLAN.md#phase-4--share-preparation-across-claim-and-discussion-then-prepare-cloud-execution)
orders the shared source contract, durable jobs/budgets, clarification UI, focus,
cloud execution and acceptance. [Grounding failure register](PHASE3_GROUNDING_FAILURE_REGISTER.md)
indexes all recorded Phase 3 attempts and the 24 diagnosis excerpts, separating
fixed defects from open failures. [Phase 4 implementation report](PHASE4_IMPLEMENTATION_REPORT.md) records connected v2 preparation, topic generation/review and private cloud execution definitions. Offline checks are complete; Harel deferred real-provider checks. Cloud defaults and deployed services are unchanged. The [4.1 checkpoint](PHASE4_IMPLEMENTATION_PROGRESS.md) is historical.

**November 30 grounding review:** the [Phase 3 diagnosis report](PHASE3_GROUNDING_DIAGNOSIS_REPORT.md)
contains 24 authentic release excerpts, current-code replay and live local retrieval
evidence, Jev schema alignment, prior-experiment findings and the proposed recovery
logic. It is for Harel's review before implementation; historical model receipts,
fresh retrieval and proposed behavior are explicitly separated.

**November 30 audit:** [Harel's MS4 audit](../audit/audit-harel.md) is Finished,
with Harel as the sole reviewer and all 38 observations preserved. The
[code/test findings](../audit/CODE_REVIEW_FINDINGS_2026-11-30.md) are ready for his
review before planning or fixes; unresolved deployment checks and product choices
are explicit. The completed MS3 audit remains unchanged.

**November 30 plan for review:** [Product and reliability implementation plan](MS4_AUDIT_IMPLEMENTATION_PLAN.md)
addresses all 38 audit observations with ordered work packages, shared-contract
dependencies, proposed decisions, acceptance checks, rollout/rollback and explicit
milestone cutoff options. It is a proposal for Harel, not implementation approval;
earlier plans and audit evidence remain preserved.

This documentation publication includes the audit narrative/findings and the
referenced grounding and dynamic-modeling plans. Raw audit receipts and the three
November 29 experiment directories remain local; links into those paths in the
preserved reports are evidence locations, not files available on GitHub yet.

**November 26 CI follow-up, published November 28 as pull request #30:** the
[CI/testing guide](../ci-and-testing/README.md) now maps the MS4 requirements to
actual checks and local commands. The workflow changes run every Tests area on
each branch/tag push, including branches without PRs and final merged commits;
PRs retain changed-area filters. Offline reranker environment checks also cover
relevant pushes to every branch. Workflow regression tests protect these rules.
Its first GitHub runs, a branch push and a pull request run on `d1ca91e`, each
passed 19 of 19 jobs; the run on `main` after the merge is not recorded here. The
[v3 slides](../ci-and-testing/ms4-ci-cd-testing-v3.pptx) describe the new trigger
rules. The historical run/coverage records below remain unchanged.

**November 26 application design record:** [Application design](../application-design/README.md)
consolidates the user interface screens and flow, solution and technical architecture,
data flow, a sequence diagram, the API contract summary and code organization
(deliverable 1), with [slides and speaker notes](../application-design/ms4-application-design-v2.pptx). The
screens are captures of the running frontend; the MS1 mockup is still not in the
repository. It summarizes the linked architecture guides and adds no new test result.

**November 26 CI and testing record:** [CI and testing](../ci-and-testing/README.md)
documents the CI setup, automated tests and test documentation (deliverables 3, 4
and 5), with [slides and speaker notes](../ci-and-testing/ms4-ci-cd-testing-v2.pptx).
The [coverage record](../ci-and-testing/coverage-2026-11-26.md) comes from a full
Tests run on `main` at `6cbe4cf`: 19 of 19 jobs passed and backend line coverage was
95.1% against the 50% floor. Offline checks only; no live-provider, model-quality or
cloud result is implied.

**November 21 acceptance-set preparation:** [40-case discussion candidate](../../../../golden_dataset/discussions/acceptance-v1/README.md)
now has 124 sources, a frozen protocol/label guide, separate inputs/annotations,
review records, overlap checks and provisional scoring. See [creation evidence](../evidence/discussion-acceptance-set-2026-11-21/README.md).
No model run or independent human approval is implied; W6/G1 remain partial.

**November 21 current status:** [MS4 completed work, original-plan gaps and teammate deployment request](STATUS_MS4.md).
Discussion Live is published with passing CI; ERE research, independent evaluation,
production monitoring, cloud validation and submission work remain partial/open.
This does not change existing team assignments or the finished MS3 audit.

**November 29 — Discussion cloud deployment:** Discussion, dispatch and synthesis are
enabled on the `dev` API stack (pull request #31; decided by Pam, not reviewed by
Harel). See the [deployment record](../evidence/discussion-cloud-deploy-2026-11-29/README.md).
The cloud-blocked statement in the November 21 note below describes that date.
Hosted acceptance checks and reranker promotion have not run.

**November 21 — Discussion Live follow-up:** the bounded local preview is enabled
at http://127.0.0.1:5175, with the existing design, editable Load example and three
Vertex report roles. [Current evidence](../evidence/discussion-live-integration-2026-11-21/release-followup/README.md)
records five actual development jobs: 22 sources, 64 stages and 15 completed roles,
including two completed ERE diagnostics. Partial interpretations and documented
relation/stance wording limitations remain. No held-out or human acceptance is inferred.
Final offline checks: 4,031 API, 87 RAG and 90 ERE tests passed; two RAG opt-in skips;
90.0468% backend line coverage. All 20 development jobs and failed/withheld roles
remain in the denominator. Vertex validation accounts for US$0.811574 of US$5;
the isolated paid stack is stopped, while the normal local preview remains running.
Start with the [workflow](../../../architecture/discussion-verification-flow.md) and
[updated status table](DISCUSSION_LIVE_INTEGRATION_PLAN.md#16-implementation-checklist-and-acceptance-gates).
Tested artifacts are published to the existing registry. Cloud deployment remains
blocked by team Pulumi state/IAM access; the [owner-run handoff](../../../../infra/runbooks/discussion-cloud-handoff.md)
records exact remaining work. Main publication and the later web security fix are complete at `56a0c2d`; all GitHub Tests jobs passed. No new hosted release occurred.

**November 21 — integration plan:** start with the [full Discussion Live integration plan](DISCUSSION_LIVE_INTEGRATION_PLAN.md)
for the proposed workflow, contracts/API, durable jobs, frontend, Docker, Pulumi,
testing, evaluation, monitoring and release/rollback gates. It preserves
**Discussion · Demo** and adds a separate **Discussion · Live**, superseding older
replace-demo proposals. Its local implementation and remaining release gates are
tracked in the status table; its original
documentation step did not itself establish generated-report readiness.

**November 19:** [The first Jev argument baseline](../evidence/jev-baseline-2026-11-19/README.md)
adds a repeatable graph-aware evaluator and records local integration evidence.
This starts W6; it does not complete discussion evaluation or assign team ownership.

**Next discussion milestone:** start with [participants, AI roles and architecture](DISCUSSION_DESIGN.md)
and the [decision record](DECISIONS.md). Harel selected two separate case builders
sharing the evidence package, followed by an arbiter. The first implementation
checkpoint is a classification/attribution experiment. The design includes a short TA explanation and
proposed role inputs, outputs, decision rules and evaluation checks.

**November 19 discussion experiment:** [the isolated implementation and first live run](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-classification-2026-11-19/README.md)
classify six synthetic discussions through real Jev, with frozen development
labels, source attribution, bounded calls and 27 offline checks. Stance matched
19/24 comments; all 23 expected proposition spans were recovered with four extra
mentions and one attribution error. Content-taxonomy mismatches and uncertain
stance need review. This is not independent acceptance evidence; no production
discussion endpoint, case builder, arbiter or UI was added.

**November 19 discussion v2 comparison:** [the follow-up experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/ms4-discussion-classification-v2-2026-11-19/README.md)
aligns classification definitions and improves attribution/metadata handling.
Both versions were run on the same 14 discussions and 56 comments: stance matches
improved from 47/56 to 53/56, and exact content-type sets from 22/56 to 46/56.
The 38 offline checks passed. V2 remains experimental: source-boundary and
missing-context failures persist, including a regression on an original span.
The original cases and results are preserved; no production discussion capability
or independent human-reviewed acceptance result is claimed.

**November 19 evaluation integration:** the [before/after record](../evidence/evaluation-integration-2026-11-19/README.md)
documents promotion of independent change arithmetic and evaluator safeguards
into maintained test tooling. Personal experiment evidence is preserved. Relative
date handling, model behavior and production monitoring are unchanged.

**November 19 relative-date follow-up:** [the narrow integration record](../evidence/relative-month-integration-2026-11-19/README.md)
documents adding `last month` to the active source choices, preserving source
and reference-date provenance. This is a separate application change after the
evaluation-only integration; broader Jev functionality remains planning work.

**November 16, 2026:** Harel requested the [full MS4 plan](PLAN_MS4.md) after
providing the three batches preserved in [MS4 notes](MS4_NOTES.md). The plan covers
discussion classification and verification, supporting/refuting case organization,
arbiter analysis, ERE improvement, evaluation/guardrails, monitoring, testing/CI,
environment parity, delivery evidence and the course requirements.

The plan contains proposed designs, work packages, dependencies, acceptance gates
and a working schedule. Model choices, numerical limits and MS4 owner assignments
remain explicit decisions; they are not inferred team agreement.

Existing code and dated evidence are distinguished from proposed work and unverified
acceptance. Creating the plan records no new application execution or completed
MS4 submission. Start with its baseline and decision register before implementation.

The earlier placeholder suggested broader argument coverage and constrained debate.
The [November 4 MS3 draft](../../ms3/PLAN_ms3_v2.md) remains historical planning
context; its optional agent scope is not the authority for Harel's new MS4 input.
