# Discussion Live integration evidence

**Later November 21 follow-up:** see [the current release record](release-followup/README.md)
for the matching UI, real example, final five-job/15-role batch, residual quality
limits, enabled local preview, updated test/coverage/spend receipts and exact cloud
access blocker. The original handoff below is historical; its earlier disabled
generation status and measurements are preserved rather than rewritten.

**November 21, 2026 · integrated locally; semantic acceptance and cloud release open.**
Final offline tests and bounded live development runs are recorded below. The last
authority guard has offline replay evidence only, not a later paid full-job run.
Work remains on `feat/ms4-discussion-live`; no commit, push or cloud deployment
was performed. Existing dirty changes and historical experiments were preserved.
Use the [current workflow](../../../../architecture/discussion-verification-flow.md),
[implementation checklist](../../documents/DISCUSSION_LIVE_INTEGRATION_PLAN.md#16-implementation-checklist-and-acceptance-gates)
and [operations runbook](../../../../../infra/runbooks/discussion.md).

## Scope and authority

The user authorized the full saved integration plan, preserving Discussion · Demo
and adding Discussion · Live. Hosted generation uses Vertex `gemini-3.8-flash`;
the user approved a total US$5 Vertex validation cap and refreshed local Google
credentials. This is not approval of independent model quality or a completed
cloud release. Production discussion/synthesis remain explicit opt-ins.

Implemented: source-qualified contracts, Jev classification and exact binding,
existing per-source argument verification/RAG/FRED/ERE, source-preserving record,
support/oppose/arbiter roles, strict structured/citation validation, durable local
jobs, guarded Firestore/task adapters, leases/outbox/recovery, owner isolation,
budgets, bounded provider I/O, frontend polling/partial states/evidence, Compose,
Pulumi definitions, locked dependencies and measured CI coverage.

## Before and after

`baseline-manifest.json` preserves original HEAD/status, 74 focused source hashes
and the pre-existing tracked patch hash. `baseline-existing.patch` preserves that
patch. The first test attempt found a stale local API environment missing `jwt`;
its failure is retained. A locked API environment outside OneDrive restored the
baseline: **198 tests passed** (`baseline-restored-tests.txt`). The original venv
was not deleted. Prior relative-date/evaluation changes remain in the working tree.

The extractor's attribute prompt now receives persisted submission time context
instead of a hard-coded October date. Recorded argument arithmetic and ERE tests
continue to pass. Discussion introduces no new factual verifier or ERE fitting.
The three generative calls can reject prose without changing completed facts.

Live validation identified these integration issues; their original failed
attempts remain in the evidence:

1. Progressive UI evidence was incorrectly treated as frozen before assembly.
2. Vertex returned HTTP 400 for the original nested array cardinality schema.
   A component replay succeeded after omitting only provider-side cardinality
   constraints; strict server cardinality/citation checks remain. Google documents
   [schema-complexity constraints](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/control-generated-output).
   The exact provider message was generic, so the cause is inferred from that controlled comparison.
3. An arbiter's supported “fell by 2.2” was rejected because the cited calculated
   change was stored as −2.2. Numeric provenance now accepts the exact unsigned
   magnitude of a negative cited same-series calculated change, normalizes decimal
   formatting and checks explicitly approximate rounding. It does not prove the
   direction or meaning of prose. Source-bound unresolved numbers remain asserted
   text, not verified observations. See `arbiter-numeric-regression.json` and the
   final domain tests; arbitrary new arithmetic is not added by this allowance.
4. The original per-job 20,000-token output budget could not reserve a 4,096-token
   arbiter after 16,145 measured Jev/case tokens. It correctly stopped; the measured
   workload motivated a 32,768 job allowance while preserving the daily cap and
   separate US$5 ledger. The failed job is not modified or relabelled completed.
5. A normative output called a value preference “unverified”; a narrow rejection
   check and clearer prompt separate value positions from factual abstentions.
   Explicit prompt cardinalities now accompany the simplified provider schema.
6. The final descriptive report transferred official-data authority to an
   unresolved comment without citing the checked post. Source-local assessments
   cannot cite a different source; cross-source comparisons belong in global
   paragraphs with both citations. A final narrow guard rejects the two observed
   affected outputs in offline replay. This contains that failure pattern but
   does **not** close the general semantic release gate.

Provider defaults now match evaluation settings: 240 seconds, 4,096 output tokens
including reasoning and 65,536 conservative context units. Production feature
flags remain off. Runtime Docker copies were also narrowed to exclude development
labels/test data; those files are restored only in explicit test stages.

| Validation lane | Observed result / limit |
|---|---|
| Final backend after authority guard | API **3,990 passed**, ERE **90 passed**, RAG **87 passed / 2 opt-in skips**, with network disabled. Backend executable-line union **2,945/3,274 = 89.9511%**; shared ML/contracts separately measured. Final 302-file manifest matches the tested source. [Final receipt](../discussion-infra-2026-11-21/backend-coverage-20261121T104255Z/README.md). Earlier snapshots remain preserved. |
| Runtime images | Build07 API image and all four runtime artifact audits passed with exact first-party source correspondence. Development labels, examples and test fixtures are excluded from runtime images and restored only in test stages. This is image inspection, not a final paid job or cloud deployment. |
| Frontend offline + production HTTP fixtures | Pinned Linux build/check and **123 unit tests** passed; **28 browser cases** plus four explicit opt-in skips; **7 Nginx→real API/job-route fixture cases**; final focused desktop/mobile checks **8 passed**. External answers in fixture lanes are injected, not live-model proof. [Frontend validation](frontend-validation.md). |
| Bounded transport/auth | Actual ADC refresh succeeds; offline stalled-read/deadline/cancellation/no-retry tests pass. Local authorized-user ADC and Cloud Run metadata supported; other credential types fail closed. |
| Tiny Vertex probes | First 64-token probe incomplete, second successful. Both retained; availability is not report quality. |
| First integrated browser/provider job | `8d625921124d939450c2e787c63eef22`, one UI POST, real Docker/Nginx/API/stage runner/Jev/RAG/FRED/Vertex. Main unemployment claim REFUTED (13.2→11.0); undated claims unresolved, anecdote skipped, reaction retained. Both generation requests failed; arbiter unavailable. |
| All integrated attempts | **12 jobs, 54 sources retained** across development revisions; all jobs remain `partial`. Historical role slots: **22 completed, 8 rejected, 6 unavailable**. These counts include failures and are not an accuracy estimate or final-version success rate. [Machine-readable summary](validation-summary.json). |
| Final narrow guard replay | **12 saved role outputs**, zero provider calls: the descriptive support and arbiter now reject with `uncited_observation_authority_rejected`, empty narratives; the other ten remain accepted. Historical jobs are unchanged. This is component replay, not the runtime lifecycle, which would withhold arbiter after a rejected case. [Replay](offline-authority-guard-replay/README.md). |
| Cloud read-only inspection | GCP access works; current cloud reranker is off; Firestore/Cloud Tasks APIs disabled. Pulumi backend login is required before preview. No deploy or hosted job execution. |

The first provider run and its UI issue remain in `browser-live-01/` and
`docker-live-01/`. The initial frontend froze evidence revisions too early and
stopped accepting later progress; a regression fix now permits progressive changes
until assembly, then freezes the assembled evidence. `browser-live-01-inspection/`
reopens the same terminal job read-only with **zero submissions** and shows the
correct partial result. [Review](browser-live-01-review.md) distinguishes source
checks from absent generated prose. Later attempts remain in their separately
numbered directories; no failed attempt has been replaced by a successful rerun.

## Four representative later runs

All four selected historical jobs reached all three structurally completed role
outputs, while the jobs themselves remained partial. Structural completion is
not semantic acceptance. Read [the reports](REPORTS_FOR_REVIEW.md),
[semantic review](SEMANTIC_REVIEW.md) and [browser review](browser-live-final-review.md).

| Case / job | Observed behavior and limit |
|---|---|
| Descriptive, `5290d6a3135af48e1249952754033917` | Post REFUTED from UNRATE 13.2→11.0; undated matching comments remain unresolved, anecdote and reaction retained. Support and arbiter contain the authority-transfer defect now rejected by the final offline guard. Saved in `docker-live-06/`. |
| Mixed, `56da44e921e1bbe18b74781f8bd423d7` | Numerical decline and “problem solved” value judgment stay distinct. Undated facts remain unresolved; workplace experience does not become national evidence. Wording/citation follow-ups remain. Saved in `docker-live-05/`. |
| Normative, `9a4580e2eb72a3f88ac8adfa3140311f` | Employment versus price stability remains a value choice; the 2% factual premise remains unresolved. Conditional criteria are retained. Some classifier content-type labels are overinclusive. Saved in `docker-live-05/`. |
| ERE, `f118656446810a217b2c49e68745b62f` | Both facts SUPPORTED, gate passed, ERE completed: CPIAUCSL 255.802→257.042 (+0.48475%, above 0.4%); UNRATE 13.2→11.0 (−2.2 percentage points). Frozen report uses 302 observations/3 lags and does not retain the predictor. This is in-sample context, not causality or a new factual verdict. Actual ERE detail is visible in the expanded UI evidence. Saved in `docker-live-05/`. |

The local RAG readiness receipt records the active cross-encoder and populated
catalog. Cloud reranking remains off; local evidence does not establish hosted
reranker execution. Final runtime logs, source/image manifests, browser network
receipts and screenshots preserve the actual paths. A separate
[metadata-only trace set](../discussion-infra-2026-11-21/redacted-traces/README.md)
omits participant text and prose; it is neither anonymization nor quality acceptance.

## Evaluation, cost and remaining gates

[Protocol](EVALUATION_PROTOCOL.md) was written before the integrated provider runs.
These are known synthetic development cases, not independent acceptance labels.
Expected answers are never sent to production. Save all attempts and separately
review structural acceptance, attribution, status consistency, normative reasoning
and ERE limits. No product arbiter output is an independent score.

`vertex-validation-budget.sqlite3` is the single transactional validation ledger.
It reserves before every generation call, keeps uncertain calls charged, records
measured input/output (including reasoning) and stops before the approved cap.
Final accounted Vertex validation spend is **US$0.454416 of US$5**. This includes
conservative reservations for uncertain calls; it is not a billing invoice. The
[budget snapshot](vertex-validation-budget.json) and ledger retain component probes,
failed attempts and full runs. Jev and resource charges are outside this explicitly
Vertex-only ledger. Credentials were mounted read-only outside images; the exact
credential-byte scan found zero matches in the scanned evidence/source scope.
That scan is not a universal secret detector.

Paid validation has stopped. The isolated evaluation API/web/worker stack was
removed without deleting its volume; `jobs-final.sqlite3` is a consistent backup
with **12 jobs and zero active jobs**. The original local stack remains unchanged.
The final guard image was built and inspected, not started for another paid run.

Remaining release gates are independent semantic review/acceptance, a bounded
full-job validation of the final guard build, actual staging
IAM/queue/storage/recovery/rollback, alert ownership/thresholds and bounded
production rollout. The latest Pulumi access check still returned “this command
requires logging in”; Google authentication alone does not unlock its state.
No preview or apply occurred. No held-out accuracy, causal ERE validity,
production cloud reranking or completed MS4 submission is claimed.
