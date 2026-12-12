# Discussion Live: implemented workflow

**December 1 Phase 5 local implementation:** [Cases, coverage and Claim assessment](../milestones/ms4/documents/PHASE5_IMPLEMENTATION_REPORT.md)
adds source-specific supporting/opposing cases, computed coverage, an arbiter
comparison and a durable two-sentence Claim assessment. The evidence-first and
optional recovery flow is preserved. Offline suites and bounded real-provider
checks passed after documented fixes; uncertain classification and general semantic
limits remain. Enabled locally for review, default-off for cloud; not pushed or
deployed. Earlier dated status notes below retain their historical scope.

**November 30 Phase 4 local candidate:** [Discussion preparation v2](discussion-preparation-flow.md)
connects shared Claim preparation, source clarification, partial evidence, independent
or inferred comparison topics, selective reuse and hosted Claim dispatch definitions.
It is default off and tested offline; it is not deployed or real-provider accepted.
The legacy v1 workflow and dated observations below remain useful for old jobs.

**November 30, 2026 · local paste-intake increment, not deployed:** the Discussion
tab now defaults to a browser-only paste/review step. Users correct source
boundaries/authors, choose the supplied original main post, and explicitly select
within the existing five-source/token limits. The reviewed draft becomes the same
`DiscussionRequest` used by structured entry. No new backend endpoint, model-based
import, independent target or clarification contract was added. Original raw text
and draft ranges stay in browser memory; the job retains only submitted sources.
See the [implementation and validation record](../milestones/ms4/evidence/discussion-paste-2026-11-30/README.md).

**November 29, 2026 · enabled on the `dev` cloud stack; hosted acceptance open.** The
[deployment record](../milestones/ms4/evidence/discussion-cloud-deploy-2026-11-29/README.md)
has the settings and observed cloud state. Statements below about undeployed
infrastructure describe November 21.

**November 21, 2026 · bounded local preview enabled; cloud gates open.** See the
[current evidence](../milestones/ms4/evidence/discussion-live-integration-2026-11-21/release-followup/README.md)
for five actual jobs completing all 15 roles, separate review and retained wording/
interpretation limitations. This is not held-out accuracy or general acceptance. Infrastructure definitions are not a deployed
service. Existing Single claim remains; the demo tabs were removed from the input screen.

```mermaid
flowchart TD
  UI[Discussion Live: supplied post and comments] --> API[Job API: identity, input, idempotency, admission]
  API --> DB[(SQLite locally / Firestore in cloud configuration)]
  DB --> Dispatch[Local runner / Cloud Tasks outbox]
  Dispatch --> Worker[Private stage worker]
  Worker --> Jev[Jev: classification, exact spans, ownership, stance]
  Jev --> Verify[Existing argument pipeline for eligible source text]
  Verify --> RAG[Chroma metadata candidates + optional trained reranker]
  RAG --> Ground[Typed metric, date and unit grounding]
  Ground --> FRED[Live FRED observations + deterministic calculation]
  FRED --> Gate[Independent facts and relationship factual gate]
  Gate --> ERE[Eligible passed gate: frozen ERE context]
  ERE --> Record[All-source evidence record]
  Gate --> Record
  Jev --> Record
  Record --> Support[Vertex: supporting case]
  Record --> Oppose[Vertex: opposing case]
  Support --> Arbiter[Vertex: arbiter + original evidence]
  Oppose --> Arbiter
  Record --> Arbiter
  Arbiter --> Validate[Schema, source coverage, citation and narrow prose checks]
  Validate --> DB
  DB --> Poll[Owner-scoped polling and cancellation]
  Poll --> UI
```

The arrows describe dependencies; the current worker runs stages sequentially:
classify/verify each source, assemble, support, oppose, arbiter. Each completed
stage persists before the next starts. Classification and facts are visible even
when generation fails. A duplicate task cannot own a second active lease. A crash
after a reserved provider call leaves uncertain usage and does not blindly replay
inference. A reconciler repairs the enqueue/checkpoint gap. Cancellation, expiry,
lease checks and a source/configuration fingerprint reject stale completions.

People are supplied authors, not generated personas. Their labels are not verified
identities. The three AI roles use fixed tasks; both case builders see the same
complete immutable evidence. The arbiter sees that evidence and both completed
cases. It is a product summarizer, not an independent evaluation judge.

Every source remains, including false assertions, unresolved anecdotes, opinions,
questions, irrelevant content and reactions. Stance describes the speaker's
position, not truth. Only exact source-span matches for confidently self-asserted
mentions receive attributed factual results. Other engine outputs remain explicitly
unbound; they do not become another speaker's evidence. Source citations establish
what someone said. Claim citations point to factual executions, which can abstain.
Relationships retain factual gates separately from ERE's narrow in-sample context.

Case membership uses uncertainty about the speaker's overall stance. A separately
uncertain proposition-to-target stance does not erase a clear overall position.
For mixed speakers, only confidently assigned individual points enter either case.
Both uncertainty levels remain explicit in the generation evidence packet; unknown
stance diagnostics still withhold assignment. This changes neither classifier
confidence thresholds nor factual verdicts.

The main target retains its full text and descriptive/normative/mixed/unclear kind.
Normative positions cannot become numerical verdicts. Generated reports must cover
every source and cite a source-qualified registry. Server validation rejects
invalid citations, wrong-source contribution citations, missing sources and some
observable numeric/status errors. Those checks **do not certify meaning**;
accepted roles retain `semantic_status: not_evaluated` until independent review.
Facts cannot be edited by any role.

Numeric checks establish cited provenance and limited explicit rounding; they do
not prove the direction or meaning of prose. A narrow authority check rejects
selected phrases comparing a contribution or conclusion with official/observed
data when no cited checked claim contains observations. That check does not prove
entailment, cover all paraphrases or validate summaries. The earlier guard rejected two observed
live outputs in offline replay. The subsequent prompt-6 batch completed all three
roles on five real-provider cases, with separate agent review supporting bounded
local preview. A residual stronger relationship paraphrase and minor calibration
errors remain documented. General, held-out and independent human acceptance remain open.

## Contracts and bounds

The asynchronous request sequence below separates the implemented local path
from the cloud adapters awaiting deployment. The POST acknowledges a persisted
job; it does not hold a browser connection open for all model calls.

```mermaid
sequenceDiagram
  participant UI as Discussion Live UI
  participant API as Job API
  participant Store as SQLite / configured Firestore
  participant Dispatch as Local dispatcher / configured Cloud Tasks
  participant Worker as Stage worker
  participant Engine as Jev + factual pipeline + optional ERE
  participant Vertex as Vertex report roles
  UI->>API: Submit attributed post/comments and idempotency key
  API->>API: Authenticate owner and check admission/budgets
  API->>Store: Persist immutable input and dispatch intent
  API-->>UI: Job identity and initial status
  Dispatch->>Store: Claim pending dispatch
  Dispatch->>Worker: Schedule work (cloud path uses private OIDC)
  Worker->>Store: Acquire lease and reserve stage budget
  loop Each supplied source
    Worker->>Engine: Classify and verify eligible text
    Engine-->>Worker: Facts, uncertainty and eligible ERE context
    Worker->>Store: Checkpoint source results
  end
  Worker->>Worker: Assemble all-source evidence registry
  loop Support, oppose, then arbiter
    Worker->>Vertex: Role instructions and source-qualified evidence
    Vertex-->>Worker: Structured candidate report
    Worker->>Worker: Validate schema, coverage and citations
    Worker->>Store: Persist accepted output or explicit failure
  end
  UI->>API: Poll job / request cancellation
  API->>Store: Owner-scoped read or cancellation update
  Store-->>API: Stages, results and terminal/partial status
  API-->>UI: Render facts and available reports with limitations
```

Polling occurs throughout the run. Cancellation is cooperative; completed facts
remain and stale stage completions cannot overwrite cancellation. The diagram
shows successful progress; failures and uncertain reserved calls retain the
explicit lifecycle states described above.

`discussion-1.0` is independent of nested argument contract `0.10.0`.
Python contracts are exported to JSON Schema, generated TypeScript and strict
frontend guards. Input permits one main post plus four ordered comments, six
mentions per source, 240 classifier tokens per source and 600 total; overflows are
explicit. Reply references must identify earlier sources. One active job per owner,
two global active jobs and twenty daily jobs are the initial admission defaults.
Each job also has cumulative provider/token/request limits. These are work bounds,
not production dollar guarantees. The approved US$5 Vertex development validation
ledger is separate from production and from Jev/resource charges.

Local jobs share a SQLite volume; cloud configuration uses a named Firestore
database with bounded documents, expiry and index exclusions. Default retention is
seven days; logical expiry is enforced even before physical cleanup. Browser
session storage holds only the opaque job ID. Owner export includes the full
submitted text and is not a redacted demonstration export.
The evaluation-only [trace exporter](../../scripts/export_discussion_trace.py)
can produce a separate metadata report: aliases replace source identities,
free text is omitted, and only allowed statuses, catalog series, dates, usage
and model/code identities remain. This is not an anonymity or semantic-quality
guarantee. See the [script guide](../../scripts/README.md).

## Files and operation

| Concern | Source |
|---|---|
| Input, polling, results, evidence and role cards | `apps/web/features/discussion/`, `features/input/DiscussionLiveInput.tsx`, `state/use-discussion-workspace.ts` |
| Shared types and invariants | `packages/contracts/src/antagonist_contracts/discussion.py` (exported through the authoritative models/package surface) |
| API/auth and job lifecycle | `services/api/src/antagonist_api/routes/discussions.py`, `jobs/` |
| Worker/local runner | `services/api/src/antagonist_api/discussion_worker.py` |
| Classifier prompts/decoding | `ml/src/antagonist_ml/inference/discussion_classification.py` |
| Binding, evidence assembly and role handoffs | `services/api/src/antagonist_api/discussion/engine.py` |
| Provider/schema/citation/role validation | `services/api/src/antagonist_api/discussion/generation.py` |
| Shared reference time, deadline and reservations | `services/api/src/antagonist_api/orchestration/verification_context.py` |
| Single-person executor reused internally | `services/api/src/antagonist_api/orchestration/argument_pipeline.py` |
| Packaging | `compose.discussion.yaml`, optional `compose.vertex.yaml`, API Dockerfile |
| Isolated paid evaluation | `compose.discussion-evaluation.yaml`, `scripts/evaluate_discussion_live.py`, `scripts/discussion_validation_budget.py` |
| Cloud definitions | `services/api/pulumi/discussion.js`, `discussion-config.js` |
| Metadata-only trace export and image data audit | `scripts/export_discussion_trace.py`, `scripts/audit_runtime_artifacts.py` (evaluation/CI only) |

Start with [the runbook](../../infra/runbooks/discussion.md) for commands, credentials,
limits and rollback. Normal Compose defaults preserve the existing application;
Discussion and synthesis are explicit opt-ins. Runtime code does not import
experiments or golden labels. Evaluation inputs and expectations are kept separate.

Structured logs connect job, stage, source, attempt and revision IDs with usage,
latency and safe reason codes. Model quality needs fixed development/held-out
evaluation plus review; queue health does not measure factual or narrative quality.
Cloud alerts, broader semantic evaluation, staging recovery and hosted release are
separate recorded gates in the [integration plan](../milestones/ms4/documents/DISCUSSION_LIVE_INTEGRATION_PLAN.md).
