# Phase 6 implementation and validation

December 1, 2026. **Local candidate; not committed, pushed, merged or deployed.**
Hosted v3/reranker acceptance and exact-commit GitHub CI remain pending publication
and an authorized rollout. Final local handoff status appears below.

## Changes

Martin's pinned origin/ERE commit 8787e1dd495e06fa63675d3421c25e0ad60bbc19 was
adapted against the full dirty Phase 5 candidate in isolation. The
[143-path disposition](PHASE6_ERE_BRANCH_REVIEW.md) preserves old readers,
research, bundles and cloud resources. No wholesale merge or resource retirement.

- ERE v3 accepts up to three source-owned predictors after a passed factual gate.
  It exposes actual transformations, history, lags, equation, retention and a
  scoped long-run quantity. Stability/denominator guards withhold unsafe values;
  aggregation is explicit and missing observations are never silently filled.
- Claim and each Discussion comment share the adapter. Recovery merges old/new
  facts before refreshing affected model context once; unchanged facts and model
  receipts remain intact. Optional failure cannot change factual verdicts.
- Contracts, generated readers and runtime guards changed together. V1/v2 results
  still load. Agent prompts are discussion-cases-13 / claim-assessment-5; output
  shapes remain case-3 / claim-assessment-2. Compact source-owned diagnostics reach
  all reports. The existing relationship panel displays model results separately
  from logical status. No input gate, new page or navigation redesign.
- An unused uncertain connective marker no longer blocks ERE when Jev confidently
  identifies no incoming link for that statement. Actual link/coverage uncertainty
  remains blocking; ignored decisions remain in provenance.
- Reranker compatibility reconstructs genuine legacy scoring documents while
  returning current v3 documents. [Measured results](PHASE6_RERANKER_COMPARISON.md)
  support shadow locally, not active promotion.
- Skipped/refused/executed work is logged. Compose/Pulumi expose independent
  switches. Five-source report generation required a larger conservative context
  allowance (131072); redundant coverage ID arrays were removed from prompts,
  with full stored evidence retained. Request/output and dollar caps remain.

## Actual provider and numerical evidence

| Case | Observed result |
| --- | --- |
| PCE falls >10%, therefore INDPRO falls, March-April 2020 | Both facts supported; model completed after marker fix; 8.41s full pipeline |
| Same statement as Discussion post/comment | Independent factual checks and source-owned model receipts |
| PCE and UNRATE jointly explain INDPRO | Jev produced two premise IDs; three facts supported; model refused missing history |
| False spending increase, therefore production falls | PCE refuted, INDPRO supported; failed gate stops ERE |
| Jobs-priority opinion | No numeric verdict or invented model result |
| CPIAUCSL -> UNRATE | Missing October 2025 observations in actual CPIAUCSL and UNRATE histories; explicit refusal |
| Paired GDP reranker off/active | Both returned no_schema; no demonstrated factual improvement |

The five-source Discussion took 38.24s in the domain/stage run. These individual
observations are not p50/p95 or guarantees. Live checks exercised the pipeline and
Discussion stages; durable transactions/recovery/browser transport were checked
separately with controlled providers.

PCE/INDPRO fitted 315 monthly observations, August 2000-October 2026, with two lags
and retained PCE long-run estimate **-0.1034149496755491**. Martin's pinned core and
the candidate produced identical coefficients, sample, lags, transformations and
retention on identical monthly data (declared rtol 1e-10 / atol 1e-12; maximum
difference zero). This is not causality, correlation or proof of the asserted
inference. Mixed-frequency/stability extensions were tested separately.

Seven actual report-provider calls used the existing persisted $5 Vertex cap.
Total accounted usage including prior phases is $1.766716, an estimate rather
than final billing. Six Jev sessions used 111 recorded calls on the separate Jev
account. No ledger reset. Final Claim/support/arbiter generation completed; the
empty opposing side used the honest deterministic no-assigned-case output.

Limits remain: a false source had uncertain stance and was not forced onto a side;
opinion relevance was imperfect. Final summaries include model context, but some
headlines still emphasize unassessed reasoning. This is not perfect or independent
semantic acceptance. Scientific held-out/ECM studies remain separate research.

## Verification

[Evidence and screenshots](../evidence/phase6-2026-12-01/README.md).

- ERE lane 121 passed; ML-ERE 55 passed.
- RAG 116 passed, one optional evaluation skip; separate checkpoint comparison
  actually executed all 24 frozen cases.
- Linux frontend gate: 188 unit tests, contracts, format, lint, types and build.
  Browser: 78 passed, four opt-in live tests skipped.
- Production path: 11 passed, including actual browser -> Nginx -> API -> v3 ERE
  HTTP with controlled providers; old v1/v2 tests also pass.
- Pulumi: API seven and ERE 27 passed. No preview/apply or IAM mutation.
- Ruff and lane assignment passed. Dependency audit: no unexcepted high/critical
  findings; five existing low/moderate advisories remain.
- Full API lane: **5484 passed**, complete offline Docker run within a 3GB limit.
- ML export lane: seven passed. ERE/RAG cloud targets and the local runtime
  images built; the actual RAG cloud image loaded/scored its checkpoint offline.

Earlier API attempts exhausted Docker memory and were **not passes**. An operator
shard wrapper incorrectly returned zero for [0,-9]; raw logs retain the failure.
FastAPI callable caches retained test app closures and their schema validators.
Ten app constructions grew about 162MB -> 504MB. Clearing these caches released
all weak-referenced apps and stabilized the probe at about 162MB. Test teardown
now clears them, including the golden tests outside the tests directory;
production caching is unchanged. A separate frozen-fixture error
was CRLF conversion in the isolated checkout; original exact Git bytes restored.

## Cloud and remaining acceptance

Fresh sign-in as hag046@g.harvard.edu permitted Cloud Run/Cloud Logging reads in
the-antagonist-513806. Existing v1 success events correlate API/worker and ERE.
Cloud still uses older images and RAG is off. V3 and reranker logging is tested
locally, **not yet demonstrated in Cloud Logging**. Hosted failure/rollback probes,
new charts/alerts and deployment permissions remain rollout checks. No deployment.

See [ordered rollout/rollback](../../../../infra/runbooks/phase6-model-rollout.md).
No infrastructure deletion or invented correlation threshold.

## Final local handoff

The Phase 6 delta was brought back with baseline hash checks and no conflicts.
All replaced files and a consistent SQLite backup were saved under artifacts/phase6.
No active local jobs existed at the upgrade boundary. Runtime images were rebuilt
from this checkout and are running at http://127.0.0.1:5175. API/ERE/RAG/web
health checks passed; the Claim polling worker is running (it intentionally has
no HTTP healthcheck). The API and both workers have ERE_MODEL_CONTEXT=true and
matching 131072 context settings. RAG loaded the real checkpoint in shadow mode,
executed a real metadata query and emitted the structured comparison event.
All **48 saved sessions remain byte-for-byte unchanged**. Unlimited local daily
usage remains enabled. No new paid model batch ran during this startup check.
The earlier combined Compose --wait command rejected the polling worker because
it has no healthcheck; the healthchecked-services run then exited zero, and the
polling worker was verified separately. Isolated test services were stopped.
UI/copy review and publication/deployment remain Harel's next decisions.

## Publication scope note

PHASE6_PUBLICATION_FILES.txt is the Phase 6 delta, not a replacement for the
existing Phase 3-5 candidate. The local data manifest inventories all currently
non-ignored evidence/experiments. For a selective publication, prepare an isolated
checkout containing the intended files and refresh its inventory there; do not
push manifest entries for deliberately excluded local experiments. No files were
staged or published during this work.

The existing untracked audit github-checks.jsonl was UTF-16 and failed the JSONL
inventory parser. Its 19 records were preserved exactly while normalizing to
UTF-8; original bytes remain in artifacts/phase6/github-checks-original-utf16.bin.
Historical tracked JSON evidence was unchanged.
