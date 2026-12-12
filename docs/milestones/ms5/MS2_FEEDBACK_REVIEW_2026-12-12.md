# MS2 feedback reconciliation for MS5

Reviewed December 12, 2026. This is a documentation review, not a new release,
model evaluation or confirmation of a course submission. Only MS2 feedback has
been supplied for this review; MS3/MS4 feedback remains to be reconciled.

## Sources and comparison boundary

- **Feedback:** Javier's email and grading comments pasted by Harel in this
  conversation, including the October 20 / November 2 annotations. No inference
  is made about an email being sent or a Canvas submission being completed.
- **Submitted MS2 snapshot supplied by Harel:**
  [`439dea90d0da467b50e04bd6d2910b4b7b3ee334`](https://github.com/harelgabainew/AC215_3_Continents/tree/439dea90d0da467b50e04bd6d2910b4b7b3ee334).
- **Compared main snapshot:**
  [`00094b1e746faf21abee816003dd487b24a7db64`](https://github.com/harelgabainew/AC215_3_Continents/tree/00094b1e746faf21abee816003dd487b24a7db64).
- **Local candidate:** `qa/final-submission-2026-12-12`, including the preceding
  [QA report](FINAL_QA_2026-12-12.md) and
  [AI-economy demonstration work](../../engineering/ai-economy-demo-2026-12-12.md).
  Those additions and this review are not yet committed, pushed or deployed.

The feedback praises the engineering foundation. The remaining lessons concern
submission provenance, a coherent demonstration, concise presentation and clear
model limitations. It does not request an architectural rewrite.

## What the submitted commit actually contains

The exact Git tree contains 288 files, including 32 Python files under `tests/`,
but **no `docs/` directory**. Its README explicitly says that `docs/`,
`experiments/` and `infra/` were excluded. Its 31 commit-pinned GitHub links point
to the older development revision
`bab12026eec0f66d0c7c6e62e29a10aac621819f`; ten link occurrences concern evidence.
The issue is a submission that depends on another revision, not a finding that
every old link is broken.

There **is a PowerPoint in that submitted commit**:
[Milestone 2 _ The_Antagonist_3_continents.pptx](https://github.com/harelgabainew/AC215_3_Continents/blob/439dea90d0da467b50e04bd6d2910b4b7b3ee334/Milestone%202%20_%20The_Antagonist_3_continents.pptx).
It contains 21 slides. Embedded images inspected from slides 10 and 12 show raw
Compose configuration, consistent with the code-screenshot feedback. Presence
does not establish that this was the final version requested after evaluation.
The separate [13-slide MS2 review deck](../ms2/presentation/README.md) is explicitly
an October 19 team-review draft; it must not be substituted as a verified final
submission.

## Improvement-by-improvement result

| Feedback | Verified response | Status and MS5 follow-through |
|---|---|---|
| Keep the presentation within 10–15 minutes; the observed talk took about 25 | The MS2 review guide budgets 12:15. The [MS4 guide](../ms4/presentation/README.md) budgets 14:15 plus buffer and explicitly says these are targets, not a completed rehearsal. | **Unverified execution.** A timing plan is an improvement, but does not prove the problem was corrected. Time the final recording against MS5's six-minute requirement. |
| Replace code screenshots with boxes and arrows | In the [MS4 deck](../ms4/presentation/ms4-submission-v1.pptx), slides 6, 7 and 10 contain native shapes and respectively 5, 3 and 3 connectors, with no embedded pictures. They explain request flow, grounding/recovery and durable processing. | **Addressed in later materials.** Reuse the explanatory approach. The December 1 deck is historical: its Cloud Run topology, shadow reranker and 50% coverage floor are not the current MS5 state. |
| Evidence should exist in the submitted branch | Main's compared Git tree contains 46 files under `docs/milestones/ms2/evidence/`, plus [versioned MS5 release evidence](evidence/release-2026-12-12/README.md). The submitted MS2 tree contained none of that documentation. | **Historical omission addressed on main; final packaging remains open.** The new QA/AI-demo reports are still local. Include the intended final evidence in the final submitted revision and label older receipts by their actual revision. |
| Upload the final slides and share the commit | A 21-slide deck is present at the supplied MS2 SHA. An organized historical MS2 draft and later MS4 submission deck are present on compared main. | **Partially verified.** Availability is established; which MS2 file was the requested final version and whether its follow-up link reached Javier are not. Preserve the graded snapshot and publish any follow-up separately. |
| Explain what a probabilistic forecasting layer adds | The [requested short note](../ms3/PLAN_ms3.md#javiers-requested-note-what-does-forecasting-add) already distinguishes historical verification, future prediction with uncertainty, generative explanation and causality. This review makes that note easy to find from MS5. | **Written explanation addressed.** Do not describe current ERE as a validated forecasting engine. Delivery of the note to Javier is unverified. |
| Demonstrate the API flow end to end in one run | [Hosted release receipts](evidence/release-2026-12-12/README.md) record authenticated Claim and Discussion completion, factual evidence, reports and successful reload. The [local QA](FINAL_QA_2026-12-12.md#2-fresh-qa-and-what-it-proves) separately records 11 actual-container HTTP integration checks and real-provider probes. | **Technical execution evidenced; final presentation still open.** Show one traceable request through the deployed UI/API to observations, verdict and saved report. Tests and disjoint screenshots do not substitute for the audience seeing the connected run. |

The reported component marks are Presentation **1.75/2**, Group Q&A **1.75/2**
and Overall execution/flair **0.75/1**. The explicit presentation deduction is
0.25 for duration and code-heavy slides. These excerpts do not establish the
complete MS2 grade or justify assigning additional unstated deductions.
The cancelled October 29 meeting adds no engineering requirement.

## Preserve the praised engineering

| Strength identified by Javier | Current evidence and interpretation |
|---|---|
| Modular components and reproducible environments | [Web](../../../apps/web/README.md), [API](../../../services/api/README.md) and [RAG](../../../services/rag_api/README.md) retain component boundaries and Dockerfiles. Python components use their own uv locks; the frontend uses its npm lock. Do not describe the JavaScript frontend as a uv environment. |
| Dependency healthchecks and reusable one-off ingestion | [Compose](../../../compose.yaml) still gates dependency readiness, uses the same RAG runtime image for ingestion and serving, and waits for successful ingestion before starting RAG. |
| DVC, golden cases, contracts and tests | [DVC setup](../../../.dvc/config), [golden cases](../../../golden_dataset/README.md), [contracts/examples](../../../packages/contracts/README.md) and the [test guide](../../../tests/README.md) make artifacts and boundaries inspectable. More test files alone do not demonstrate better interpretation accuracy. |
| Trained reranker plus deterministic verification | [Current architecture](../../architecture/current-technical-architecture.md) and the [verification flow](../../architecture/claim-verification-flow.md) retain this separation. Ranking selects candidate series; typed grounding and numerical calculations decide eligible historical facts. A ranking score is not a truth probability. |

The practical improvement is to connect these strengths to one visible user
result, with precise evidence links. Keep the implementation intact while making
it easier to inspect.

## The model-layer explanation to carry forward

For an argument such as “inflation rose, therefore unemployment will rise”:

- **Deterministic verification** checks the historical premise against the
  specified series, dates and calculation.
- **Probabilistic forecasting** would estimate a future outcome with uncertainty;
  an out-of-sample baseline comparison would test whether the proposed predictor
  improves forecasts.
- **Generative explanation** describes the evidence, disagreement and limits in
  readable language. It must not turn an unsupported link into a verified fact.

Current ERE supplies eligible fitted historical statistical context after factual
gating. It does not establish held-out forecast quality or a causal effect.
The written request for an explanation is therefore satisfied without claiming
that a forecasting product has been completed. The historical MS3 plan and its
finished audit remain unchanged.

## MS5 submission checks derived from this feedback

The [official MS5 rubric](https://harvard-iacs.github.io/2026-AC215/milestone5/)
assigns the repository **2.4 points / 10%**, evaluating technical depth, code
quality, at least 70% coverage, ML workflow validation, coding style and
structure. It requires submission of `main`, with setup, deployment, usage and
limitations documented. The video is **six minutes** and **50%**; the blog is
**30%**. Consequently, the old 15-minute presentation target is not the target
for the final recording.

Before claiming final readiness:

1. **Freeze one submission identity.** Record the full final main SHA and link
   the matching CI/CD runs. Verify the approved code, reports and evidence files
   exist in that Git tree. Local files and ignored `artifacts/` receipts are not
   available to the grader; publish appropriate sanitized evidence summaries.
2. **Check the README from that revision.** Its setup/deploy/example/limitations
   links must resolve there. Older evidence may remain linked when clearly
   dated; do not relabel it as execution of the new revision. Include the final
   presentation/video/blog locations once those deliverables actually exist.
3. **Capture one connected demonstration.** Show input, authenticated API job,
   source/series/period, numerical receipt, factual result, report and reload.
   Keep the same job identity throughout. Show the AI-economy Discussion only
   after its approved example is in the deployed revision. Preserve partial or
   unresolved results and label any replay or edited waiting interval honestly.
4. **Use current diagrams and timed delivery.** Explain GKE and the actual
   request path with boxes and arrows. Keep code available for inspection in the
   repo. Time the exported six-minute video; a written schedule is insufficient.
5. **Keep model claims within the evidence.** Distinguish coverage from semantic
   accuracy, development-set model gates from independent evaluation, and ERE
   context from forecasting or causation. Show a documented limitation as well
   as a successful example.

These are release and communication checks, not a recommendation for a major
refactor. They remain open until the corresponding final artifacts and execution
receipts exist.

## Review verification

The comparison used Git trees and exact-commit README content, current tracked
documentation/configuration, PowerPoint slide XML and selected embedded MS2
images. Slide structure was inspected; no new complete deck rendering or timed
team rehearsal was performed. Existing execution receipts were reviewed, not
rerun or relabeled as fresh live tests.

Local inspection records are in `artifacts/ms2-feedback-review-20261212/`.
They include the commit comparison and deck inspection. This review changes
documentation only; it does not modify application code, decks, historical
branches or the finished MS3 audit, and does not send anything to Javier.
