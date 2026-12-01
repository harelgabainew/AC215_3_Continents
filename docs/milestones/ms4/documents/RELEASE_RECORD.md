# MS4 release record — December 1, 2026

**Merged and deployed; bounded hosted checks completed.** Harel authorized audit
fixes, branch publication, merge to main, testing and Pulumi deployment. The base
release and activation passed exact-commit CI and all triggered deployments. The
original [merge audit](MERGE_READINESS_AUDIT.md) remains a dated
record of the failing candidate; this document records its follow-up.

## Fixed in the release candidate

- A01/A05: refresh available OS security updates, update PyJWT/certifi and the
  RAG Pillow/filelock/oauthlib locks, remove unused global pip/setuptools from
  Python runtimes, and update the web OpenSSL/nginx pins to available fixed builds.
- A02: new Discussion jobs receive a bounded source-count input allowance plus
  protected report input/output capacity. Existing usage and old-job limits stay
  intact. Daily limits and the separate cumulative validation-dollar ledger remain.
- A03: every Pulumi workflow requires successful full Tests for its exact current
  main SHA, before cloud authentication and immediately before apply. Scoped PR
  checks and an older successful run cannot authorize a failed/stale release.
- A06: local Compose defaults to reranker shadow mode. The 24-case diagnostic
  showed both gains and regressions; active promotion is not justified.
- A09: token acquisition respects cancellation/deadlines; async intake/continuation
  handlers offload blocking auth/storage; FRED uses the existing absolute-deadline
  HTTP transport, closes cancelled streams and preserves bounded ALFRED handling.
- A10: stock aggregation preserves a missing last observation rather than silently
  substituting the preceding non-null value, in both legacy and multivariate ERE.
- A11: a later timeout/provider allowance failure preserves completed subclaim
  results. Lost leases and cancellations still terminate the executor.

## Validation and honest limits

The first full API rerun exposed a legacy test transport hook; changing the hook
preserved all frozen expected outcomes. The subsequent run passed 5,517 tests.
Browser tests passed 78 with four explicit opt-in skips; ERE passed 121; RAG passed
115 with two real-weight opt-in skips. New gzip regression tests were added after
real FRED responses exposed double decoding in the first adapter candidate.
Final-source reruns and cloud checks are recorded below when complete.

**Final local rerun:** 5,520 API, 121 ERE, 115 RAG, seven ML export, 57 ML/ERE,
248 ERE pipeline, 188 web unit, 78 browser, 11 Nginx/API/ERE integration and 96
Pulumi tests passed. The real-weight reranker parity check also passed. Backend
line coverage is 93.02%; the broader runtime measure is 91.91%. The updated web
runtime has zero HIGH/CRITICAL findings. Both actual web/runtime and model-bearing
RAG cloud targets build. See [portable receipts](../evidence/release-2026-12-01/README.md).

The initial release live run failed FRED acquisition because of that adapter bug;
its receipts and costs are retained. The corrected run verified both PCE/INDPRO
Claim facts and completed its assessment. The five-source Discussion preserved
supported/refuted facts and completed cases beyond the former 250k input limit.
A transient FRED connection error affected one source; the arbiter's unsafe
inference wording was rejected by the existing semantic guard. Neither is presented
as a successful full semantic evaluation. See [batch boundaries](RELEASE_VALIDATION_BATCH.md).

A04/A07 rollout steps are complete: no active old work was present, stores were
retained, compatible ERE/API/worker/web images deployed, then new writers enabled.
Old strict clients
cannot be assumed to accept new enum members merely because the legacy envelope
number is unchanged. A08 remains an explicit product limitation: interpretation,
source stance and model-written prose can be wrong; independent evaluation and
held-out causal/forecast evidence are not manufactured by this release.

## Security findings without an upstream fix

Fresh API/ERE scans list 53 HIGH/CRITICAL package findings each after all listed
fixes are applied; RAG lists 57, including four Chroma advisories. No listed fixed
version remains in those scans. These are scanner findings, not 53 independent
exploitable application vulnerabilities. The full receipts are retained.

The new backend CI gate publishes every HIGH/CRITICAL finding and blocks every
available fix. It does not suppress unfixed findings or claim a clean scan. The
web gate still requires zero HIGH/CRITICAL findings.

Chroma 1.5.9 has no published patched version for CVE-2026-45829/45830/45831/45833
in the reviewed [upstream report](https://github.com/chroma-core/chroma/issues/7909).
RAG uses Chroma as a client; its exposed FastAPI routes do not host the vulnerable
collection-administration/remote-model endpoints. Its encoder repository/revision
is fixed by code. The separate Chroma server remains private: no Compose host port,
no VM public IP, and VPC access restricted to tagged workloads. This reduces the
reachable attack surface; it is not a patch or a guarantee against a compromised
trusted workload. Preserve that boundary and review the upstream fix when available.

Remaining distro findings need vendor fixes and continuing review. Avoid replacing
core TLS/SQLite libraries with an untested source build solely to silence a scanner.

## Publication, deployment and rollback

Base release: [PR #33](https://github.com/harelgabainew/AC215_3_Continents/pull/33)
merged candidate `9737eb47fd3be93aa8e751eaa6d5bd48cf922e6e` into main as
`2d58e04b88980c08f427dda21143f89b732f3220`. Both the
[candidate CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46704062114)
and [exact main CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46705515406)
passed. All six base Pulumi workflows and their smoke checks passed: API, ERE, web,
RAG, auth/API and data/ingestion/RAG. New API and
worker readers were deployed with preparation/report/model writers still off.
Direct authenticated cloud ERE v3 fitting completed for PCE to INDPRO; the same
request without authentication was denied, and a duplicate-target request was
rejected. Every base workflow finished before activation was merged.

Activation [PR #34](https://github.com/harelgabainew/AC215_3_Continents/pull/34)
merged as `5e96dad2aff81a74db856d7caa2c0bf6ed8b8413`.
[Exact main CI](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46709458448),
[API deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46709458486)
and [RAG deployment](https://github.com/harelgabainew/AC215_3_Continents/actions/runs/46709458369)
passed. The activation configuration enables Claim/Discussion preparation, case reports,
Claim assessment and ERE model context together. RAG uses immutable image
`sha256:7b4aa74d8c6a3c4e7433ee286bd59cbdb6f1f00734bc1105bedf5db6b2d79977`,
manifest `a2bb6c11462ecee6cf96f3e23c8d97f9661f30a2a2e56a6c554dc72c5c5f47d1`
and original model `cross-encoder-16cd8f0835fdc919`, in **shadow** mode.
This image was built from the release's RAG sources and validated actual weights.
It changes no catalog or Chroma documents. Actual shadow inference was recorded
in Cloud Logging: proposed ranking differed while the applied order stayed intact.
Use the [matched rollout](../../../../infra/runbooks/phase6-model-rollout.md).
The original bundle, data volumes, Firestore jobs, counters and previous revisions
remain rollback assets. No service, database or bucket is renamed or retired.

## Observed hosted results

The [cloud receipt](../evidence/release-2026-12-01/cloud-validation-summary.json)
contains immutable images, run URLs, settings and hashed raw evidence. Ready cloud
revisions are API `00024-l2c`, worker `00004-2nz`, ERE `00009-b2s` and RAG `00011-dkg`.
API and worker use the same image and feature settings. Private RAG/ERE reject
unauthenticated requests. Ingestion execution `antagonist-ingest-jjw7c` completed.

- **Claim:** the PCE/industrial-production example verified both facts, passed the
  factual gate, completed ERE v3 context and generated its cited two-sentence
  assessment. The saved result reloaded successfully.
- **Discussion:** five sources produced four supported and one refuted factual
  checks, no unresolved factual check, an identified inflammatory comment and all
  three completed reports. The overall result remains **partial** because stance
  and span classifications carry uncertainty; some supportive content is retained
  as shared context rather than confidently assigned to a side.
- **Hosted UI:** saved Claim evidence/assessment and Discussion evidence/perspectives
  rendered with actual authenticated API responses. Desktop/mobile checks found no
  JavaScript errors; the 390-pixel mobile viewport had no horizontal overflow.
- **Cloud observability:** correlated worker/API/RAG/ERE logs show both actual
  application ERE calls completed, seven shadow-reranker events and all fourteen
  Discussion stages finished. Four internal worker HTTP 503 responses recovered
  through delivery retries; the exact transient cause is not established here.

These are operational examples, not an independent quality benchmark. Classification
and model-written prose remain fallible. In particular, the Claim prose uses
"long-run effect" for a conditional fitted quantity; this must not be read as a
causal conclusion. The structured model and UI still mark causation unestablished.
The separate CPI/UNRATE live probe correctly returned unsupported/missing-data;
data were not filled to manufacture a result.

Latency remains material: initial Claim evidence took **96.36 seconds**, including
about 64 seconds queued; its assessment took **25.27 seconds**. The five-source
Discussion took **196.63 seconds** including reports. The existing once-per-minute
reconciler and cold worker startup contribute to queue delay. This release does
not establish a latency SLA. The hosted batch used 63 Jev calls and four Vertex
calls. Measured Vertex text-generation cost was $0.072112, bringing the preserved
validation ledger to $2.095208 of its $5 cap; this excludes Jev and cloud resources.
