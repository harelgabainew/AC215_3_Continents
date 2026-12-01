# Pre-merge and deployment audit

**December 1, 2026 — development paused; no push, merge or deployment.**

**Recommendation: hold the merge/release decision.** The functional regression
suites and container builds pass, and no unexplained removed capability was found
in the checks below. However, the current web security gate fails, the full live
Discussion can exhaust its budget before reports finish, and targeted failure
probes reproduced evidence-preservation, timeout and aggregation defects.
Hosted acceptance of the new features is outstanding. This is not an unconditional
release sign-off.

## Scope and evidence standard

Comparison: freshly fetched `origin/main` at
`e72a3beee47f585a27e2e23b9f06835e6c294a66`, against
`feat/ms4-frontend-cleanup` at `06bcd20067226560298e2a92f6a8362593bd65bc`
plus the local Phase 7 candidate. Main is an ancestor, five commits behind this
branch. Isolated worktrees captured main and the exact candidate before the
documentation moves; application checks ran against that fixed candidate.

This audit reviews executable code, schemas, tests, runtime images, live local
services, current deployed service identity and actual Pulumi previews. Current
test results are separated from earlier same-candidate paid-provider receipts.
The audit did not alter production behavior, model weights, frozen labels,
provider allowances, user sessions, cloud configuration or deployment state.

Portable receipts are indexed in [the evidence record](../evidence/merge-audit-2026-12-01/README.md).
Full local logs, original source hashes, before-state documentation and the raw
diff are in `artifacts/merge-audit-2026-12-01/` (ignored local artifacts).

## Findings requiring a decision or follow-up

### A01 — High: the current frontend security gate fails

The exact built web runtime image reports **two HIGH package findings** for
`CVE-2026-124709`: `libcrypto3` and `libssl3` at `3.5.9-r0`, with `3.5.9-r2`
listed as fixed. The existing Trivy command exits unsuccessfully. The image builds
and its browser/HTTP tests pass; those facts do not make its security gate pass.

This is a fresh advisory result, not evidence that an earlier passing CI run was
fabricated. The previous exact-SHA CI receipt does not substitute for today's
scanner result. Review the runtime dependency update and rerun the image/security
and HTTP checks before release. No dependency update was made during this audit.

### A02 — High: a full real Discussion does not complete within its run allowance

The earlier December 1 Phase 7 batch used the same audited application candidate.
Both variants of its five-source Discussion consumed about **241,000 input tokens**
against the **250,000 per-run limit**; the next reservation failed. Seven factual
checks were retained, but source C verification and the supporting case were
unavailable; the arbiter returned `case_unavailable`.

The cap is in
[jobs/repository.py](../../../../services/api/src/antagonist_api/jobs/repository.py).
This is separate from the removed local daily submission limit, Cloud IAM and
Vertex capacity. It is an existing run envelope exposed by the expanded durable
workflow, not an effect of Phase 7's polling optimization. See
[the timing and usage report](PHASE7_LATENCY_REPORT.md) and its original receipts.

Before claiming full Discussion readiness, choose a bounded budget/reservation
policy based on measured usage and rerun that exact end-to-end case. Preserve
accounting and completed evidence. This audit did not remove limits or rerun an
exhausted paid batch. A deliberately partial product could be released only with
that limitation explicitly accepted; it is not the full requested behavior.

### A03 — High: merging can start deployment before the full Tests result

The deployment workflows triggered by `main` do not depend on the full Tests
workflow. The API deploy invokes Pulumi after its own stack tests; the application
regression/security suite runs separately. This behavior is **inherited from
main**, but it matters now: an ordinary merge can roll out while a broader check
is still failing. See [.github/workflows](../../../../.github/workflows/).

Choose a release gate or an explicit deployment hold before merging. Passing the
branch's CI first is useful, but does not serialize the independent post-merge
deployments or replace the current failing security check.

### A04 — High for rollout: the new cloud workflow has not been accepted live

The current deployed API, worker, ERE and RAG all answered their inexpensive
authenticated health/readiness probes with HTTP 200. They still run the older
revisions listed below. That proves existing service access/liveness, not that
this candidate's preparation, reports, ERE v3 or reranker path works in Cloud Run.

New preparation/report/model-context features are default-off in cloud
configuration; RAG is currently off. The API/worker generation context is still
65,536 there, while the candidate config sets 131,072. Merging does not by itself
enable all locally demonstrated features. Follow the existing
[matched rollout runbook](../../../../infra/runbooks/phase6-model-rollout.md),
drain active jobs, deploy compatible readers/workers, then enable reviewed flags.
Verify authenticated submission, recovery, saved results, ERE success/refusal and
revision-specific logging before calling hosted acceptance complete.

### A05 — Medium/high, pending triage: backend runtime image advisories

The broader scans, beyond the existing web CI gate, report **66 API, 99 RAG and
59 ERE HIGH/CRITICAL package findings**. These are scanner package/advisory rows,
not that many unique CVEs or demonstrated exploits. OS and language-library
findings include both available fixes and findings without a listed fix.
The portable security inventory records severities, versions and available fixes.

These results require dependency/reachability triage and a documented release
decision. A clean backend security result is not claimed. The audit did not build
and scan main's runtime images with the same advisory database, so it does not
attribute every advisory to this branch. Base images/locks include inherited
dependencies; a passing web-only security job never established backend safety.

### A06 — Medium: active reranking is not generally justified by the evidence

Actual CPU weights passed the frozen numerical parity check. The repeated
24-case off/shadow/active diagnostic preserved documents and shadow order. Of 22
labeled cases, top-one matches were **9 baseline / 12 active**, with **five improved
and two regressed** (`gdp-real`, `alias`); four desired candidates were absent.
These reused diagnostic examples are not independent acceptance evidence.

Keep cloud promotion off/shadow pending review; ranking is not factual truth.
There is also an inherited local setup trap: `compose.yaml` defaults to **active**
when `RERANKER_MODE` is absent. The current local `.env` sets shadow. Because the
artifact now loads successfully, a fresh setup should set its intended mode
explicitly rather than assume the current developer override travels with Git.

### A07 — Medium: mixed-version rollout and unfinished-job compatibility

No old HTTP route was removed. However, new range enum values and ERE/model/report
envelopes cannot be assumed readable by an older strict frontend. Shared schemas,
generated types and current guards agree, but base Claim `schema_version` remains
`0.10.0`; it is not a guarantee that every old reader accepts every new field/value.

Use a matched API/worker/frontend release and review whether a contract-version
increment is appropriate for external strict consumers. Durable jobs bind runtime
configuration/prompt identities; changing workers during active jobs is unsafe.
Retain stores and historical readers, drain work and verify restore. Do not clear
saved sessions to make a rollout appear clean.

### A08 — Open product/acceptance limits, not new audit fixes

The [grounding failure register](PHASE3_GROUNDING_FAILURE_REGISTER.md) remains open.
Classification can be partial or uncertain; attribution failures must remain
visible. ERE does not estimate causality or a general correlation coefficient.
A fresh joint-predictor request correctly refused missing observations rather
than fabricating a fit. User wording can still require supported context or a
calculation that the engine does not implement.

Structural prompt/schema tests, fixtures, coverage and reused examples do not
establish independent semantic quality. The outstanding acceptance review must
not be silently reclassified as passed because the implementation is containerized.

### A09 — Medium/high: three inherited latency/cancellation defects remain

Fresh controlled probes reproduced all three; they are not inferred solely from
older audit notes:

- **Browser token acquisition:** `request()` awaits the token provider without
  racing the abort/deadline. A 10 ms timeout and, separately, cancellation remained
  pending after 80 ms; each rejected only after the synthetic token promise was
  resolved. No fetch occurred. A stalled sign-in can therefore look like a stuck
  analysis before the API is called. See
  [client.ts](../../../../apps/web/api/client.ts).
- **Discussion submission storage:** synchronous `repo().create()` runs inside an
  async endpoint. With a synthetic 250 ms store delay, a 10 ms event-loop timer
  fired at **268.6 ms**. New preparation actions also call synchronous repository
  methods from an async route. This can delay other requests under slow storage;
  it is not a measured cloud incident. See
  [discussions.py](../../../../services/api/src/antagonist_api/routes/discussions.py).
- **FRED response deadline:** the client sets an HTTP inactivity timeout from the
  remaining allowance but does not impose a whole-response deadline. A real
  loopback HTTP server sending a small chunk every 30 ms returned HTTP 200 after
  **371.1 ms**, despite an 80 ms absolute allowance. No FRED request or credential
  was involved. See [observations.py](../../../../services/api/src/antagonist_api/observations.py).

These require focused fixes/tests if the release promises bounded waits and
responsive cancellation. Phase 7's removed polling sleeps do not solve them.

### A10 — High for ERE accuracy: missing final stock observations can be hidden

In a fresh synthetic daily stock series, January 30 was 123 and January 31 was
missing. Both legacy `_aggregate()` and the new model's `aggregate_model()`
returned **123** for January under the last-observation policy. Pandas
`groupby.last()` skips the missing value. The final missing observation was not
preserved as missing. Source:
[live.py](../../../../ml/src/antagonist_ml/ere/live.py) and
[multivariate.py](../../../../ml/src/antagonist_ml/ere/multivariate.py).

The underlying aggregation code is unchanged from main; the new model also uses
it. This affects optional statistical context, not already computed Claim factual
verdicts. A strict terminal-observation rule and missing-value regression test are
needed before claiming this alignment path is sound.

### A11 — High: initial synchronous analysis can still lose completed evidence

A fresh recorded-provider probe let the real compiler/verifier complete the
first subclaim of `ARG-006` (`REFUTED`), then advanced only the synthetic pipeline
clock past its deadline before the next subclaim. `ArgumentPipeline.analyze()`
raised `DependencyUnavailable` and returned **no analysis response**, discarding
that completed result from the caller's view. The initial evidence-first Claim
flow still uses this pipeline. Source:
[argument_pipeline.py](../../../../services/api/src/antagonist_api/orchestration/argument_pipeline.py).

This is an inherited failure path, not evidence that the new durable recovery
receipt reuse was removed. Those new paths preserve completed checks in their
tested scenarios. The guarantee is nevertheless incomplete across the whole
system: preserve completed results when later work exceeds its deadline, with an
explicit unresolved/error result for the remaining work. Do not generalize the
passing durable tests into a claim that every initial request preserves evidence.

## Capability and regression review

| Area | What was checked | Result / boundary |
| --- | --- | --- |
| Existing routes | AST inventory across main/candidate | 19 to 32 route declarations; no removed method/path pair in that inventory. |
| Important names | Public routes, static Pulumi logical names, service identities | No removed static resource declaration found; actual previews below identify updates/replacements. |
| Shared helpers | Apparent removal of explicit-series functions | Functions moved to `configs/series_identifiers.py`; old import module re-exports them. No lost import path found. |
| Claim facts/gates | Current suite and main's unedited assertions | Deterministic facts, unresolved results and independent relationship gates retained. |
| ERE | v1/v2 compatibility, v3 numerical/contract tests, real HTTP | Legacy readers/pipeline retained; completed PCE→INDPRO fit, honest missing-data refusal. |
| Discussion entry | Browser and real HTTP tests | Paste batch plus separate entry; source/reply ownership retained. |
| Navigation/progress | Desktop/mobile workflows and production Nginx integration | Evidence-first progress, optional one recovery, continue-to-reports and refresh verified in controlled flows. |
| Evidence/UI removals | Main diff and Harel's recorded approvals | Claim evidence map intentionally removed; evidence cards/details retained. Option A assessment/case layout intentional. |
| Agents | Source/side context, computed denominators, citations, unavailable paths | Validated structurally; no claim of independent semantic correctness or guaranteed live availability. |
| Cancellation/reuse | Durable API tests, browser regressions and negative probes | Durable reuse is covered; A09/A11 expose gaps in token waiting and initial synchronous analysis. |
| Fixtures in production | Runtime file audit + import/source review | API/RAG/ERE/ML runtime images contain no first-party test/experiment/golden/credential payload; no production experiment/golden imports found. |
| Test changes | Removed assertion lines and baseline tests | Most apparent removals are formatting; copy/layout and error distinctions are intentional. No numeric truth assertion found replaced by a success stub. |

Before documentation relocation, the tracked main→candidate diff contained **no
deleted or renamed files**. This is not proof that no behavior changed; the tests
and source review above provide the additional evidence. The later Markdown moves
are recorded relocations, not lost capabilities.

## Fresh validation results

| Check | Result | What it establishes |
| --- | --- | --- |
| API locked Docker lane | 5,494 passed | Current API, contracts, preparation, durable jobs, agents and fixtures. |
| ERE service lane | 121 passed | Service/contracts and frozen/on-demand/model paths under controlled inputs. |
| RAG lane | 115 passed, 2 optional skips | Retrieval/ranking behavior under fixtures; separate real-weight check below. |
| ML / ML-ERE / Vertex pipeline | 7 / 55 / 248 passed | Export tools, numerical selection and retained pipeline steps. |
| Full frontend build gate | 188 tests passed; schemas, formatting, lint, types, build passed | Current frontend/code generation agreement. |
| Browser/visual suite | 78 passed, 4 opt-in live skips | Desktop/mobile controlled workflow and saved reference comparisons. |
| Production Nginx→API→ERE HTTP suite | 11 passed | Actual container HTTP/proxy/persistence with controlled provider responses. |
| Main API assertions on candidate | 5,300 passed, 7 failed | Independent compatibility probe; all seven classified below. |
| Real reranker | Parity passed; 24-case comparison completed | Actual weights and three execution modes; two diagnostic regressions retained. |
| Backend line-coverage gate | 93.01% backend; 91.90% extended runtime | Combined source-matched denominator, above existing 50% gate; not acceptance. |
| npm dependency policy | 5 low/moderate advisories, 0 unexcepted high/critical | Existing JavaScript dependency gate passes; not the container result. |
| Runtime builds | API, RAG, ERE, ML and web pass; RAG/ERE cloud targets pass | Locked packaging plus explicit model/bundle contexts. |
| Runtime payload audit | API 138 / RAG 21 / ERE 74 / ML 67 first-party files; zero violations | Serving images exclude fixture/research/credential payloads. |
| Container security | Web fails; backend findings recorded | See A01/A05. |
| Pulumi | 96 tests passed across seven stacks; three state previews completed | No apply/deployment performed. |
| Ruff/test-lane/data integrity | Passed on fixed pre-reorganization candidate | Exact source snapshot, not unrelated untracked local experiments. |

There were **6,413 passing current-candidate functional checks** across the listed
Python, frontend, browser, HTTP and Pulumi suites. This count excludes the separate
main-compatibility probe and real-weight diagnostic. It does not include security
failures as successes or convert skipped live checks into passes.

The two optional RAG skips are not silently counted as passes. A separate invocation
passed actual-weight parity but failed the external-evaluation test because the
operator supplied a Phase 6 dataset with a different schema (`dataset` missing).
That failed attempt is retained. The appropriate Phase 6 24-case diagnostic was
then run unchanged against the actual weights; it is reported separately, not as
a passing execution of the incompatible external-dataset test.

The initial baseline test harness also failed before collection because its script
was mounted at the filesystem root. The corrected invocation retained all main
assertions and added only the already-reviewed test-app cache cleanup. No original
assertion was modified to turn the seven compatibility failures green.
An initial lint invocation used an older Ruff version accidentally; the actual CI
pin, 0.17.6, passed without changing code. The evidence record preserves this
operator error rather than treating the older lint rules as a candidate failure.
Five focused negative probes reproduced A09–A11; these defects are not counted as
passing functional checks. Their inputs, observations and log identities are in
[the targeted probe receipt](../evidence/merge-audit-2026-12-01/targeted-probes.json).

### Main's seven failing assertions, individually explained

| Count | Failure | Assessment |
| --- | --- | --- |
| 1 | Exact old `VerificationCheck.kind` vocabulary | New `range_high`/`range_low` values; intentional addition, strict-reader concern A07. |
| 1 | Direct `classify_source` call with all dumped request fields | New optional request fields reach an internal function in the old test; the real `discussion_input` adapter excludes them. Current source-classification test preserves emoji/no-verification assertions. |
| 2 | Unsupported scope/calculation reason comparisons | Intentional distinction between unsupported calculation, unsupported scope and `no_schema`; not a false success. |
| 1 | Old test tree with candidate test-lane registry | Candidate registry refers to new `test_ere_multivariate.py`, absent from main's mounted tests; mixed-tree harness mismatch. |
| 2 | Sixth-submission error regex | Specific `DISCUSSION_DAILY_LIMIT` now replaces generic `DISCUSSION_CAPACITY`; admission still rejects correctly and retains counters. |

Reranker test assertions that appeared removed in a line diff were mostly expanded
formatting with the same expected arrays. Browser changes replace an assertion on
a transient input tab with the restored completed job, and update drawer wording;
source ownership and evidence assertions remain. This is targeted evidence against
the concern about hiding failures, not a guarantee that all regressions are impossible.

## Actual runtime and Pulumi observations

Fresh local production-service probes passed API health, preparation capability,
web health, RAG ready/search and ERE v1/v3 ready. Real FRED-backed PCE→INDPRO model
analysis completed; the joint PCE/UNRATE→INDPRO request returned
`unsupported / missing_data`; a same-target predictor request was rejected with
422. No Jev or Vertex generation was invoked in these probes. An initial RAG probe
used `text` instead of the required `query` field and was correctly rejected;
the corrected probe succeeded. Neither failure was patched away.

| Current cloud service | Observed revision | Cheap authenticated probe |
| --- | --- | --- |
| antagonist-api | antagonist-api-00021-nxk | 200 health |
| antagonist-api-discussion | antagonist-api-discussion-00001-gfz | 200 health |
| antagonist-ere | antagonist-ere-00008-45z | 200 v1 ready |
| antagonist-rag | antagonist-rag-00009-xjv | 200 ready; reranker off |

Pulumi login/read access worked as `hag046-g-harvard-edu`; Google account was
`hag046@g.harvard.edu`. Preview is read/planning evidence, not proof of every
deployment write permission. No image was promoted or resource applied.

- **API:** 3 updates, 48 unchanged; no delete/replace. Image and the two runtime
  service configurations change while existing identities stay.
- **ERE:** 4 updates, 1 replacement, 19 unchanged. Replacement is the generated
  **`pipeline-spec` bucket object**, whose content-addressed name depends on the
  new pipeline image; it is not a bucket/service deletion. Pipeline scheduler and
  images update. Preview skips builds with unknown inputs, so separate explicit
  cloud-target Docker builds were also run. Keep previous spec/bundle references
  available for rollback; review the final deployment preview again.
- **Web:** 2 replacements, 1 unchanged. The replaced resources are local `build`
  and `deploy` commands triggered by changed sources/paths. No Hosting site resource
  is deleted. Some path differences reflect this Windows checkout versus CI Linux.
- Previews used current stored configuration and `--refresh=false`. They do not
  establish zero out-of-band drift or the graph after enabling different feature
  flags. The ERE preview first stopped for missing local SDK dependencies; locked
  installation and a subsequent preview succeeded without editing the program.

## Documentation organization and preserved material

All 45 loose MS4 Markdown files moved to `documents/`; filenames were preserved.
A short root README, this audit, [change summary](CHANGE_SUMMARY.md) and
[document register](DOCUMENT_REGISTER.md) now provide the entry points. Relative
documentation links were repaired. Existing evidence/audit/preview/CI folders,
failed receipts, source data and research plans were retained. No Markdown was
deleted as “unnecessary”; superseded checkpoints are identified as historical.

Frozen experiment snapshots and dated publication manifests retain their original
context. The register records two historical utility paths to consult before
rerunning those scripts. Unrelated local untracked material was not staged or
silently added to the publication candidate.

The post-move check resolved **more than 1,800 relative Markdown file links**, with zero
missing file targets in the checked set. It does not validate remote URLs or every
Markdown heading anchor. Original source hashes confirm no production-code edits
during this audit. The data manifest gains only the new portable audit receipts;
existing data/evidence entries and frozen labels remain unchanged.

## Suggested order after Harel reviews this audit

1. Agree on the intended release scope and resolve the web security failure;
   triage backend image advisories with explicit acceptance/fix decisions.
2. Fix and regress the focused A09–A11 failures, reconcile Discussion verification/
   report reservations, then validate the full representative case under an
   approved bounded batch.
3. Establish deployment gating/hold and the matched flags, versions and rollout
   sequence; review the actual ERE pipeline-spec replacement.
4. Publish only the reviewed branch candidate, including the documentation moves,
   and obtain fresh CI on that exact SHA. Recheck security with current advisories.
5. After explicit release approval, merge/deploy in the reviewed order and complete
   hosted acceptance and log verification. Keep rollback revisions and data.

This sequence is a recommendation for the next decision. No implementation,
branch publication, main merge or cloud deployment was performed by this audit.
