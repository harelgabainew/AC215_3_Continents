# MS4 — collected details

**November 21 status:** These dated requirement batches remain historical inputs.
Implementation and remaining original-plan work are reconciled in [STATUS_MS4.md](STATUS_MS4.md).
Core Discussion Live is now published; MS4 as a whole remains incomplete.

**Status:** Initial collection complete for planning; [MS4 implementation plan](PLAN_MS4.md) created at Harel's request on November 16, 2026.
**Started:** November 16, 2026.
**Source:** Harel's instructions in this conversation, with additional sources identified as they are supplied.

**Planning transition:** Harel explicitly requested the full plan after Batch 3. The dated batches below preserve the requirements and collection-stage statements as received. Open questions now have proposed defaults or decision gates in the plan; no team agreement or implementation completion is inferred.

**November 19 clarification:** the original one-organizer description below is
historical. Harel now requests two separate case-building roles and an arbiter.
See the dated follow-up at the end of this document and [decision D4](DECISIONS.md).

## Collection process

- Record each incoming batch below in order, preserving requirements, deadlines, priorities, constraints and source references.
- Keep confirmed requirements, suggestions and open questions distinct. Do not infer team agreement or treat earlier candidate scope as an MS4 requirement.
- Record corrections explicitly so superseded details are not mistaken for current instructions.
- Wait until Harel says he has finished providing details before creating the separate MS4 plan Markdown file.

## Initial instructions — November 16, 2026

- Prepare for MS4.
- Collect details across several conversation iterations in this Markdown file.
- Create the plan only after the input collection is complete.

## Incoming details

### Batch 1 — Discussion analysis and case synthesis

**Received:** November 16, 2026.
**Source:** Harel's description in this conversation.
**Status:** Proposed MS4 direction; detailed behavior remains to be decided. This is collected input, not an implementation plan or a verified course requirement.

#### Requested direction

1. **Implement the Discussion experience.** The existing frontend discussion is a coded demonstration. Make it a real, integrated workflow for a discussion containing comments from multiple people.
2. **Use Jev to classify the comments.** Identify whether comments support or refute the main argument, and whether they are opinions, inflammatory, or irrelevant. Harel explicitly left the exact classification behavior and categories open for further definition. These are proposed labels, not a finalized schema.
3. **Reuse the existing claim-processing system.** After classification, process the claims using the current argument/subclaim verification workflow, including applicable ERE insights. The current ability to decompose a complex argument and verify its subclaims is the starting point.
4. **Organize the supporting and refuting cases.** After claim processing, an agent gathers and organizes the supporting material and the refuting material into cases or summaries. Harel described one organizing agent handling both sides; separate agents for each side have not been specified.
5. **Pass organized material to an arbiter.** The arbiter should provide analysis and potentially a verdict. A final verdict is not yet a settled requirement. The supporting-case summary was explicitly mentioned in the handoff; the exact treatment of the refuting case and the arbiter's full input remain open.

#### Terminology and existing-system context

- "Jev" refers to the existing extraction provider, called "Jeff" in the spoken description. No provider choice for the organizing agent or arbiter has been specified.
- Comment classification and factual verification are separate stages in the described workflow. A comment's support/refute label does not itself establish its factual correctness.
- The [current argument flow](../../../architecture/argument-verification-flow.md) verifies one person's eligible historical subclaims independently. Its optional ERE report currently covers a narrow monthly CPI-growth/UNRATE profile and supplies in-sample statistical context; broader discussion handling does not automatically expand that coverage or establish causation.
- The current [frontend state flow](../../../../apps/web/state/use-workspace.ts) routes discussion through demo analysis, and the [API](../../../../services/api/src/antagonist_api/main.py) rejects multi-person discussion requests. Existing [agent files](../../../../services/agents/README.md) are scaffolds, not an implemented organization/arbiter workflow. Their earlier proposed design is background, not a newly agreed MS4 specification.

### Batch 2 — Official MS4 requirements and existing work

**Received and source checked:** November 16, 2026.
**Harel's instruction:** Cover all official MS4 requirements, recognizing that some work already exists.
**Official source:** [AC215 Milestone 4: Design & Development](https://harvard-iacs.github.io/2026-AC215/milestone4/).
**Status:** Requirements capture and preliminary repository mapping only. This does not start the implementation plan or declare the milestone complete.

#### Official requirements

- **R1 — Design:** prior UI mockups, screen flows, component/technical architectures, data-flow and sequence diagrams, endpoint/method/payload summary, separated frontend/backend/data-science organization.
- **R2 — Application:** connected local frontend/API/model; desktop usability, loading/error/empty states, E2E screenshot/demo; documented setup/usage/ports; containerized services; single-command startup without manual configuration.
- **R3 — CI:** automatic builds, linting and unit/integration/system tests on pushes/PRs, reporting results.
- **R4 — Coverage:** CI reports establishing at least 50% API/backend coverage; frontend/notebook coverage and mobile responsiveness optional.
- **R5 — Testing documentation:** strategy, tools and manual reproduction commands.
- **R6 — Submission:** `milestone4` branch; full commit hash submitted on Canvas by **December 1, 2026, 10:00 PM ET**.
- **R7 — Presentation:** 15-minute team slides presentation at the regular TF meeting, followed by Q&A; explain implementation, rationale and next steps. Everyone must understand the whole repository.

MS4 targets deployment readiness; full cloud deployment, scaling and deploy-on-merge belong to MS5. Project-specific departures should be discussed with the TF.

The R1–R7 identifiers below are local note references, not identifiers assigned by the course.

#### Preliminary mapping to the existing repository

**Inspection baseline:** `main` at `b27cbb49a3b0cabb8be92c571f35996213f4e20e`.
This assessment inspected source, configuration and dated records. No tests, current CI runs, services or live providers were exercised. Existing implementation and historical evidence are reusable inputs; final MS4 acceptance remains unverified.

| Reference | Existing work and evidence | Remaining gap or evidence limit |
|---|---|---|
| R1 — Architecture and organization | [Current architecture](../../../architecture/current-technical-architecture.md), [argument flow](../../../architecture/argument-verification-flow.md), [repository layout](../../../../README.md#repository-structure), and component READMEs describe actual frontend/API/ML/contracts responsibilities. The root README includes ingestion and request flow diagrams. | These describe the current one-person argument workflow. An MS4 design package covering the proposed discussion/classification/organization/arbiter flow has not been assembled. |
| R1 — UI history and flows | [Root walkthrough](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/README.md#claim-verification-walkthrough), [frontend guide](../../../../apps/web/README.md), and [MS2 screenshots](../../ms2/evidence/harel-2026-10-19/README.md) cover existing screens and evidence inspection. | The [MS1 record](../../ms1/README.md) still identifies unconfirmed external proposal/mockup candidates. Implementation screenshots must not be relabeled original wireframes. The authoritative earlier mockup needs identification. |
| R1 — Sequence and contracts | Runtime steps are documented in the argument guide; [API endpoints and payloads](../../../../services/api/README.md) and [shared contracts](../../../../packages/contracts/README.md) are available. | No runtime sequence diagram was found in the inspected Markdown/Mermaid/PlantUML sources; binary presentations were not exhaustively inspected. Flowcharts do not fill that gap. Discussion input is currently rejected, and its future interface is unspecified. |
| R2 — Connected UI and states | [SingleClaimInput](../../../../apps/web/features/input/SingleClaimInput.tsx), [ArgumentWorkspace](../../../../apps/web/features/workspace/ArgumentWorkspace.tsx), and the [API client](../../../../apps/web/api/client.ts) implement local argument submission, loading/cancellation, errors, empty extraction and evidence review. | The proposed discussion workflow is still a demo. Existing argument behavior does not establish discussion functionality or usability. |
| R2 — Containers and startup | [Compose](../../../../compose.yaml), the [justfile](../../../../justfile), component Dockerfiles, [setup guide](../../../../README.md#setup-and-installation), and [startup runbook](../../../../infra/runbooks/startup.md) provide the ordinary startup command and local addresses. Web is documented at `http://127.0.0.1:5175`; API documentation at `http://127.0.0.1:8002/docs`. | Initial provisioning requires Docker, backend keys, network access and restored weights for active MiniLM. ERE additionally needs a valid bundle, configuration and its optional profile. Healthy containers can still lack active model inference. A fresh MS4 reproduction and the treatment of initial provisioning remain to be established. |
| R2 — Demonstration evidence | [October 19 local UI/API evidence](../../ms2/evidence/harel-2026-10-19/README.md), [November 4 argument evidence](../../ms3/evidence/argument-integration-live-2026-11-04/README.md), and [November 6 ERE/browser evidence](../../ms3/evidence/ere-stage3-2026-11-06/README.md) contain real recorded runs and screenshots. | These are dated demonstrations of earlier scope. Some separate mobile/browser captures use controlled providers. None establishes the proposed MS4 discussion path or current service availability. |
| R3 — Build, lint and test automation | [Application CI](../../../../.github/workflows/test.yml) runs on pushes and pull requests, builds components and runs backend, frontend, browser and integration checks. [Frontend checks](../../../../apps/web/package.json) include formatting, lint, types, tests and build. Browser reports and integration logs are uploaded. | No fresh GitHub run was checked. No Python lint step was found in the inspected workflow/component commands. Standalone Vertex pipeline tests use a separate environment outside the main suites; optional live/checkpoint tests are not ordinary CI checks. |
| R4 — Coverage measurement | Executable tests exist across API, RAG, ML, ERE, contracts and frontend. The [November 4 review](../../../engineering/test-coverage-review-2026-11-04.md) describes test coverage in a qualitative sense. | No percentage measurement, coverage-report generation/upload or coverage gate was found in the inspected workflow, test configuration, component commands or dependency locks. That review explicitly distinguishes test counts from line/branch coverage. This requirement is not established by the existing test suites. |
| R5 — Test documentation | The [test guide](../../../../tests/README.md) documents tools, component suites, local commands, browser/integration execution, controlled dependencies and separate live-provider checks. November 12 local validation is recorded there. | Documentation and tests will need to reflect the final MS4 scope. Historical passing results do not establish a current run or tests for the future discussion/agent stages. |
| R6–R7 — Delivery and presentation | Earlier milestone records and the [MS2 presentation](../../ms2/presentation/README.md) provide historical examples. | An MS4 submission identity, Canvas receipt and presentation are not recorded in the inspected materials. Earlier artifacts do not establish these outcomes. |

#### Scope boundary for later planning

- Harel's discussion workflow from Batch 1 and the official requirements are separate inputs that both need to be accounted for.
- Existing components should be reused where they satisfy the final scope; the later plan should distinguish adaptation, missing work and fresh verification.
- The [November 11 cloud record](../../ms3/evidence/cloud-deploy-2026-11-11/README.md) remains useful operational evidence. It does not establish that every MS4 deliverable is complete, and the current cloud reranker limitation remains recorded.
- No schedule, implementation assignments, new code changes or acceptance decisions have been created from this mapping. Input collection remains open.

### Batch 3 — ERE improvement, monitoring, evaluation and engineering audits

**Received:** November 16, 2026.
**Source:** Harel's additional requirements and pasted checklist in this conversation.
**Status:** Requested work captured for the later plan. No audit, model improvement, monitoring rollout or evaluation is claimed complete by this entry. These are user-supplied requirements; the lecture-note sources have not yet been identified or checked.

#### ERE improvement

- Improve the ERE model as part of the next milestone.
- The specific improvements, model scope and success criteria have not yet been supplied. Do not select a method or treat the existing frozen diagnostic as an evaluated forecasting model by default.

#### Monitoring and production observability

The checklist item numbers below are retained from Harel's input; omitted numbers have not been filled with inferred tasks.

| Supplied item | Requested work |
|---|---|
| 2 — Data quality | Check monitoring for missing values, spikes in null values, schema changes and incorrect data types. |
| 2 — Model performance | Check monitoring for declining accuracy, precision or recall, and worsening calibration. |
| 2 — System health | Check monitoring for high latency, HTTP errors, low throughput, and excessive CPU or memory usage. |
| 3 — Feature computation and serving parity | Audit feature-computation pipelines. Compare offline evaluation on a fixed dataset with live serving-time behavior to prevent training-serving skew. |

These are three distinct monitoring layers. Existing logs or healthy services alone do not establish that all requested checks are implemented. Applicable models, metrics, baselines and alert thresholds remain to be defined.

#### Generative AI evaluation and guardrails

| Supplied item | Requested work |
|---|---|
| 4 — Output evaluation | Evaluate generated outputs for groundedness, factuality, policy adherence and task success. |
| 5 — Layered defenses | Implement system instructions, refusal training, and independent input/output checks as defense layers. |
| 6 — Sources and permissions | Validate citations against real sources and enforce permissions outside the prompt. |
| 7 — Judge evaluation | Validate and evaluate the LLM judge itself. |
| 8 — Jev golden-dataset flow | Audit the golden-dataset evaluation flow across both the Single-Claim and Multi-Claim models, tracing routing, claim decomposition, retrieval, citation validity and aggregation logic. |

- Preserve "Single-Claim" and "Multi-Claim" as Harel's supplied audit labels until their exact routes/models/evaluation entrypoints are identified. This entry does not establish that two distinct deployed models exist.
- The relationship between the LLM judge in this checklist and the product arbiter from Batch 1 remains to be clarified; do not silently treat them as the same component.
- Refusal training is a requested defense, not a claim that the team can train every hosted provider. The intended model and available training access remain unspecified.
- Citation validation and permission enforcement are explicitly independent responsibilities; prompt instructions alone do not satisfy the requested checks.

#### Testing, environments and CI/CD

| Supplied item | Requested work |
|---|---|
| 11 — Test adequacy | Validate that existing tests cover the required functionality against the lecture notes. |
| 12 — CI/CD operation | Verify that the CI/CD pipeline works properly. Workflow files or historical passing reports alone do not establish this. |
| 13 — Environment separation and parity | Investigate and audit development/production separation and parity, including configurations, secrets, data sources, container/runtime alignment and promotion gates. |

Harel's production and CI/CD audit requests are additional scope alongside the official requirements in Batch 2. Record the existing deployment behavior and any requested changes separately; the exact desired deployment automation has not been specified. The supplied checklist does not yet identify the lecture notes to use for the test comparison.

## Open questions

Recorded for later clarification; these do not prevent collecting the remaining details.

- How is the main argument identified: supplied with the discussion or extracted from it?
- What is the exact comment taxonomy? Can stance and content labels overlap, and how should comments containing multiple claims or mixed positions be represented?
- Which claims proceed to factual verification, especially within comments labeled opinion, inflammatory, or irrelevant? No automatic exclusion rule has been specified.
- What should the organizing agent produce, and what material should it retain from claim processing?
- Does the arbiter receive both organized cases, the supporting summary mentioned explicitly, the underlying evidence, or another defined input?
- Should the arbiter return analysis, a final verdict, or both? What would that verdict assess, and how would it relate to the independent factual verdicts and ERE context?
- Which original MS1/MS2 mockup or proposal is the authoritative source for the design deliverable?
- How should initial credential/artifact provisioning be documented and demonstrated against the startup requirement? This inspection does not settle that interpretation.
- What specific ERE improvements and success criteria are intended?
- Which components/models should each monitoring metric cover, and what baselines, evaluation labels and alert thresholds should be used?
- What exact models, routes and evaluation entrypoints do "Single-Claim" and "Multi-Claim" refer to in the Jev audit?
- Is the LLM judge an evaluation component, the product arbiter, or both, and what reference judgments will validate it?
- Which model is intended for refusal training, and what training access is available?
- Which lecture notes and versions should govern the functionality/test audit?
- What deployment automation and promotion behavior should the CI/CD audit assess beyond the currently implemented CI and deployment workflows?


## Follow-up - November 19, 2026: discussion roles and TA clarity

**Source:** Harel's conversation instructions and pasted TA feedback; the meeting
itself was not dated. **Status:** product direction approved for design; discussion
implementation and validation are pending.

- The intended input is a social-media-style main post with comments from multiple
  participants. Jev identifies stance and content properties, including arguments,
  opinion, inflammatory wording, irrelevance and reactions such as emojis.
- Eligible claims from the post and comments reuse the existing factual engine.
  ERE remains optional under the current factual gates and compatible profile.
- Harel explicitly requested **two agents**, one building the supporting case and
  one building the opposing case, followed by an arbiter. This supersedes Batch 1's
  one-organizer description; that text is preserved as the November 16 record.
- The TA asked who creates the people, how they differ, and what architectural
  logic makes them distinct. The agreed design explanation distinguishes supplied
  discussion participants from application-defined AI roles; it generates no
  fictional participants for the first version.
- Both case builders use the same evidence package. Their task instructions and
  output responsibilities differ. Separate calls may share a model; the provider
  is still undecided. No claim of multiple trained models is justified yet.
- Stance is independent of truth, inflammatory wording is independent of factual
  content, and a reaction can express stance without making an argument. Exact
  taxonomy and acceptance thresholds remain design proposals.
- The next planned implementation checkpoint is classification and attribution,
  before factual discussion integration and case generation.

Harel authorized creating the role/architecture design with "ok so lets do it".
See [DISCUSSION_DESIGN.md](DISCUSSION_DESIGN.md) and [DECISIONS.md](DECISIONS.md).
No teammate sign-off, new provider capability or completed discussion runtime is
implied by this follow-up.
