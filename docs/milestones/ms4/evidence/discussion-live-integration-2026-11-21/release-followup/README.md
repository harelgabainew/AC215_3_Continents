# Discussion Live: local release follow-up

> **Evidence availability.** The local filenames cited below identify materials outside Git. The [archive guide](../../../../../../archive/README.md#local-evidence) lists the corresponding public records and their limits.

**Later publication:** Application main `56a0c2d` passed all GitHub Tests jobs.
The [publication QA](../../main-release-qa-2026-11-21/README.md) records the subsequent
Nginx/libxml2 security fix. Earlier no-push statements and image identities below
describe the original follow-up checkpoint; they are not current publication status.

November 21, 2026. **The full bounded local preview is enabled at
http://127.0.0.1:5175. Cloud deployment is still blocked by team-state and IAM
access.** This record supersedes the earlier local handoff's disabled-generation
status; it preserves every earlier attempt and does not declare cloud or general
model-quality acceptance.

Open **Discussion · Live → Load example → Analyze live discussion**. The example fills
editable source text only. Running it makes a new request through the real
frontend, Nginx, API, durable worker, Jev, RAG/reranker, FRED, optional ERE and
Vertex roles. It does not load saved answers. The existing Discussion · Demo,
Single claim and Screenshot · Demo remain available.

## What changed and why

- Live now follows the existing **Your input → Claims & evidence → Perspectives**
  layout, cards and drawers. Nested extraction uncertainty remains visible even
  when source processing completed. See the [UI checks](frontend-ui-v2-validation.md).
- Generation receives source-local evidence, complete comparison citations and
  typed relationship information. The guards retain source ownership and factual
  status. Standard two-decimal display of a cited calculation result is allowed;
  wrong rounding, falsely exact rounding and invented observations remain rejected.
- The selected Vertex model is **`gemini-3.8-flash`**, with prompt
  `discussion-grounded-roles-6`. Jev **1.14.0** still handles classification and
  extraction. The supporting case, opposing case and arbiter are three separate
  generation stages, not three trained personas or a replacement for Jev.
- The evaluated configuration explicitly allows **8,192 output tokens per role**,
  including reasoning. The earlier 4,096 cap truncated an actual opposing report.
  The per-job output cap remains 32,768; normal daily quotas remain enforced.
  Code/configuration defaults remain 4,096 unless this explicit setting is supplied.
- `just discussion-vertex-up` now starts both Discussion and ERE. The Discussion
  ERE URL defaults to `http://ere:8003`; an explicit empty
  `DISCUSSION_ERE_API_URL` disables it. Normal Single claim defaults are unchanged.

The source/example and limit changes were recorded before their next calls in
[protocol 1](PROTOCOL.md), [protocol 2](PROTOCOL_V2.md) and
[protocol 3](PROTOCOL_V3.md). Raw generated outputs were not edited for acceptance.

## Final bounded development batch

Every row is a single actual browser submission with real providers, with its
own final JSON and screenshots. These are known development cases, not a held-out
test set. Both reviewing agents inspected the saved evidence separately from the
product arbiter: [semantic review](RELEASE_V6_SEMANTIC_REVIEW.md) and
[UI/report review](LIVE_UI_REVIEW.md).

| Case | Sources | Reports | Evidence and result |
|---|---:|---|---|
| Actual Load example | 5 | 3 completed | [Run](browser-live-example-v6-01/manifest.json): two supported post facts, refuted opposing numerical comment, unresolved and non-factual contributions retained; passed gate and completed ERE |
| Descriptive | 5 | 3 completed | [Run](browser-regression-descriptive-v6-01/manifest.json): original post refuted; undated comments stay unresolved; anecdote/reaction do not inherit the post's verification |
| Mixed factual/value claim | 5 | 3 completed | [Run](browser-regression-mixed-v6-01/manifest.json): unresolved numerical claims, the full “problem solved” target, acceptability criteria, workplace scope and reaction all retained |
| Normative | 5 | 3 completed | [Run](browser-regression-normative-v6-01/manifest.json): competing policy priorities remain substantive; the numerical premise is unresolved and the conditional criterion is preserved |
| ERE regression | 2 | 3 completed | [Run](browser-regression-ere-v6-01/manifest.json): both factual prerequisites supported, passed gate and completed frozen ERE; causation remains unestablished |

Totals: **5 jobs, 22 sources, 64/64 completed stages, 15/15 completed roles and
66/66 source-contribution entries**. The reviewers inspected 199 narrative items.
All five jobs correctly retain `partial` because extraction/interpretation
uncertainties remain. A completed role is not a new factual verdict or a semantic
quality certificate; stored `semantic_status` remains `not_evaluated`.
The five observed browser runs took 74–107 seconds; the actual Load example took
about 99 seconds. These single-job development timings are not a load-test SLO.

The example's live checks find CPIAUCSL monthly growth above 0.4% and UNRATE
falling from 13.2 to 11.0 between May and June 2020. The ERE result is the existing
frozen in-sample selection diagnostic: the CPI predictor is removed. It neither
establishes causation nor proves forecasting quality. Another submission can
produce different extraction/interpretation outcomes; the UI does not force ERE.

### Review disposition and remaining quality limits

The reviewers recommend enabling the **bounded local preview**. Source-local
verification, contrary facts, unresolved evidence, full source coverage and
noncausal ERE limits held across the inspected reports. This is not a claim of
perfect adherence, held-out accuracy, human approval or hosted release acceptance.

One residual error is explicit: the ERE regression's supporting opening says
“led to,” strengthening the recorded unspecified relationship. Its own conclusion
correctly says the inference is unspecified and causality unestablished; the
opposing case and arbiter retain those limits. The example arbiter also slightly
overstates disagreement over a single expressed policy priority. Other reviewed
imperfections include unqualified apparent-stance wording and redundant citation
IDs in normative prose. See the exact review locations before presenting model
quality. No captured text was rewritten or warning hidden.

Jev still produces partial classifications, ambiguous spans, unsupported engine
structure and clarification requests. Fixed canaries and independently reviewed
held-out discussion examples remain MS4 evaluation work. Do not treat job success,
coverage, schema validity or the product arbiter as an accuracy measurement.

## All attempts and cost

[Machine-readable summary](validation-summary-v6.json) includes the original
12 jobs and all 8 follow-up jobs: **20 jobs, 91 retained sources, 43 completed,
10 rejected and 7 unavailable role slots**. Earlier source-authority defects,
provider failures, rejected rounding and truncated output remain in the record.
The final 15/15 completion result does not replace this development denominator.

The original shared Vertex ledger accounts for **US$0.811574 of the approved
US$5 cap**, including conservative reservations for uncertain attempts. This is
not the final bill and excludes Jev and infrastructure charges. The database and
ledger were never reset. Explicit finite continuation policies preserve previous
counters and two prior policy definitions; after the batch there are zero active
evaluation jobs. The SQLite backup (`jobs-after-v6.sqlite3`), original ledger and
all worker receipts remain local evidence. The paid evaluation stack is stopped
after read-only screenshots; its named volume is preserved.

## Container, frontend and lifecycle checks

- Final frozen source: **4,031 API tests, 87 RAG tests and 90 ERE tests passed**;
  two documented artifact-dependent RAG checks were opt-in skips. Backend line
  coverage is **3,076/3,416 = 90.0468%**; shared contracts/ML are reported separately.
  See the [exact coverage summary](../../discussion-infra-2026-11-21/backend-coverage-20261121T122400Z/summary.json)
  and source/image correspondence files in the same directory.
- The last frontend correction passed **124 unit checks**, production build and
  **10 focused desktop/mobile tests**. Earlier broad browser, real HTTP-fixture
  and dependency-audit checks are separately dated in the
  [UI validation record](frontend-ui-validation.md); they are not relabeled as
  repeats on later source. Actual-provider desktop/mobile screens were reviewed.
- All four runtime image boundary audits passed; runtime/source comparisons match.
  Runtime packages exclude experiments, golden answers and evaluation payloads.
  [Compose checks](compose-ere-validation-20261121.json) cover normal/default,
  empty/custom ERE URL and Vertex configurations without exposing secrets.
- [Local cancellation/restart evidence](local-lifecycle/README.md) proves the
  tested cancellation, idempotency and process-restart path. The
  [normal preview upgrade receipt](local-preview-v6.json) records healthy services,
  enabled synthesis, the exact v6 image and the preserved cancelled job after
  upgrade. Existing local user jobs/usage were preserved, with a private backup.
  No new paid job was submitted to the normal store for this final readiness check.
  The [normal desktop/mobile UI check](NORMAL_PREVIEW_UI.md) confirms exact editable
  example inputs, enabled Analyze action and no unexpected browser errors, with
  zero submissions. It records the expected optional local config-file 404.

The normal API and worker use the same tested image:
`sha256:edfc443cb3c1c3acaafbf87f10df97b196721b8763ff892136b38716ef42e156`.
Local ADC is mounted read-only into the worker from outside the repository; it
is not in the image or browser. Local SQLite/development identity is not proof
of Firestore, Firebase multi-user isolation or Cloud Tasks behavior.

## Existing shared cloud project and exact remaining work

The configured project is **`the-antagonist-513806`**, using the existing six team
Pulumi projects and organization `pamelafahimhlaing-gmail-com-org`. Google CLI login
does not authorize Pulumi Cloud state. The user confirmed no organization access;
the current Google identity also lacks the required IAM/database permissions.
No replacement state, new project, impersonation workaround or service apply was
used. [Control-plane evidence](cloud-control-plane-20261121.json) records the check.

The tested API and web images are also [published under immutable references](release-artifacts/README.md)
in the existing registry, with a source-matched static frontend bundle for the
operator. Publication does not deploy them. The approved reranker image has been built, checked and published into the existing
registry; [model promotion evidence](rag-model-promotion/README.md) pins its digest.
The existing cloud index matches the local catalog/embedding identities, so this
model-only promotion does not require reingestion. The running cloud RAG still has
reranking off until an authorized operator applies and validates the promotion.

Use the [owner-run cloud handoff](../../../../../../infra/runbooks/discussion-cloud-handoff.md)
for exact existing-stack selection, immutable artifacts, permissions, preview,
disabled-flag provisioning, Firebase/OIDC tests, monitored enablement and rollback.
An already authorized teammate can perform it without granting this user blanket
Owner. No message or credential request was sent to teammates.

Remaining hosted gates are actual state-aware preview/apply, Firestore/Cloud Tasks/
private-worker provisioning, authenticated same-job execution, tenant isolation,
cancellation, duplicate/recovery behavior, persistence and rollback, then frontend
release and limited enablement. Existing dashboard/optional-alert definitions are
prepared, not newly deployed monitoring. Those cloud gates cannot be replaced by
the local tests above.

## Operation and monitoring

Restart this configured local preview with `just discussion-vertex-up`; use
`just discussion-status` and `just discussion-logs`. Stop with
`just discussion-down`, preserving volumes. The [runbook](../../../../../../infra/runbooks/discussion.md)
documents the configuration, secrets boundary, limits and recovery.

Structured events correlate job, source, stage, attempt and configuration IDs,
latency, safe error codes and provider usage. Watch stalled/failed stages,
generation rejection/truncation, budget exhaustion, unresolved source rates,
reranker readiness and ERE eligibility/service errors. Review fixed input outputs
and source-qualified citations to detect quality changes; operational dashboards
alone cannot detect narrative drift. Normal quotas remain 20 jobs/day, at most
2 active globally and one per owner, 30 generation calls/day, 1.5 million input
and 200,000 output tokens/day. These are workload limits, not a production dollar
guarantee. The US$5 ledger is specific to the completed validation runs.

No Git commit/push, new hosted release, teammate sign-off or milestone completion
is claimed by this record.

Final documentation checks found no missing relative targets among 406 links in
23 checked guides/reviews; [receipt](current-doc-link-check.json). Whitespace checks
passed. An [exact known-credential-byte scan](secret-byte-scan.json) of 7,093 changed
or untracked nonignored files found no matches and skipped no oversized file.
That scoped scan is not a universal secret-detection guarantee.
