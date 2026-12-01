# What changed since main

Prepared December 1, 2026 for Harel's review. Development is paused. This is a
summary of the implemented candidate at the audit checkpoint, not approval to
merge or deploy it. **Subsequent release:** Harel authorized the fixes and
deployment; see the [release record](RELEASE_RECORD.md) for merged commits,
resolved audit defects and actual hosted results. The comparison below stays
pinned to the original audit baseline.

## Comparison target

- Latest fetched `origin/main`: `e72a3beee47f585a27e2e23b9f06835e6c294a66`.
- Working branch: `feat/ms4-frontend-cleanup`, published through
  `06bcd20067226560298e2a92f6a8362593bd65bc` (five commits ahead of main).
- Audit includes the uncommitted Phase 7 worker changes and their evidence.
- The subsequent MS4 document reorganization changes paths, not application behavior.

Before document relocation, the tracked diff contained 876 changed files,
189,585 added lines and 1,976 removed lines. Those totals include generated
schemas, fixtures, documentation and evidence; they are not a measure of code
complexity or independent validation. The audit also included the explicitly
selected local Phase 7 additions. Unrelated local experiment/audit files remain
outside the publication candidate.

## Product and frontend

The homepage keeps the clean visual style and provides editable examples. A
Discussion can be pasted as a batch; separate manual contribution entry is still
available. Original source text, author labels and reply ownership remain explicit.

Claim and Discussion open their evidence screens while processing, retaining
progress details and individual factual results. Optional recovery happens after
evidence is available; it does not trap the user on the input page. Users can
continue with unresolved parts clearly marked. Completed unaffected checks are
retained when another check is clarified through the new durable recovery path.
The audit found that a deadline in the initial synchronous analysis can still
hide an already completed check; this remaining gap is documented explicitly.

Evidence coverage, per-comment classification tags and organized detail drawers
were added. The redundant Claim evidence map was intentionally removed following
Harel's review. Assessment/Perspectives use the selected Option A presentation:
the arbiter finding first, followed by supporting/opposing cases and source-linked
details. A single Claim has its own short assessment instead of empty opposing
case panels. These are deliberate changes, not accidental deletion of those views.

## Grounding, verification and orchestration

- Shared typed preparation describes a check's measure, dates, calculation and
  exact observation requirements. It distinguishes missing context, unsupported
  calculations and provider/system failures.
- Retrieval recovery and a bounded Jev review path improve preparation without
  treating model confidence or ranking scores as factual truth.
- Range calculations support statements such as “highest since May”; this is
  numerical verification across the interval, not merely a prompt change.
- Durable Claim/Discussion jobs track source ownership, leases, revisions,
  budgets, cancellations and recovery. The cloud worker handles both job types.
- Discussion topic inference can propose a neutral comparison focus when no main
  post is supplied. It does not invent a participant or fill missing factual dates.
- Phase 7 removes idle sleeps between stages that have made progress and records
  timing. It does not introduce parallel verification or guarantee lower total
  model latency.

## Agents

Supporting/opposing cases receive source-owned claims, verification outcomes,
relationship gates and available ERE context. Stance and inflammatory language
are separate dimensions, so inflammatory comments are not silently discarded.
Computed coverage counts supply denominators; generated prose does not invent
these counts. Citation ownership and structured output are checked. The arbiter
compares the two cases. Unavailable generation stays unavailable, rather than
being presented as a factual result or substituted with a successful demo.

## ERE and retrieval ranking

Martin's pinned ERE work (`8787e1dd495e06fa63675d3421c25e0ad60bbc19`)
was selectively adapted for joint predictor selection, equations and long-run
summaries. The new v3 model receipt is additive. Frozen v1 reports, v2 paths,
legacy selection calls, research artifacts and the Vertex bundle pipeline remain.
ERE remains in-sample statistical context; it does not establish causality or
compute a general correlation verdict.

The actual reranker artifact now has an explicit compatible loading/document
policy, guarded ranking behavior and packaging for Cloud Run. Off/shadow/active
remain distinct. Shadow preserves the delivered order. The repeated 24-case
diagnostic improved five labeled top-one choices and worsened two; this does not
justify enabling active mode generally.

## Deployment and compatibility

Existing public routes and cloud service names are retained. New preparation,
assessment and model-context interfaces are additive, with shared Python schemas,
exported schemas, generated frontend types and runtime guards updated together.
Strict older readers still cannot be assumed to understand the new enum values
or model receipts: deploy compatible readers and workers together, then enable
new writers/flags.

Docker targets cover the web, API/workers, RAG, ERE and ML tooling. Pulumi adds
feature/configuration wiring while retaining the existing stores, service names,
buckets and pipeline resources. Cloud feature defaults remain conservative;
merging alone does not enable all functionality demonstrated locally.

## What is still not ready

The complete five-source live Discussion can exhaust its 250,000 input-token
envelope before case generation. Grounding and classification still have known
failures. Fresh negative probes also reproduced incomplete timeout/cancellation,
blocking storage, missing final stock-observation handling and partial-evidence
preservation. Hosted acceptance of the new ERE/reranker flow is outstanding, and main's
deployment workflows do not wait for the full Tests workflow. See the
[readiness audit](MERGE_READINESS_AUDIT.md) for evidence, severity and the exact
remaining decisions. Passing offline tests is not a claim that these issues are
resolved.

## Files and history

The 45 loose MS4 Markdown documents moved into this `documents/` directory.
Relative documentation links were repaired. Existing audit/evidence folders,
research plans, failed runs and author decisions were retained. The
[document register](DOCUMENT_REGISTER.md) explains which files to use now.
No production code was fixed during this audit, and nothing was pushed or merged.
