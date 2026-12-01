# MS4 release record — December 1, 2026

**In progress.** Harel authorized audit fixes, branch publication, merge to main,
testing and Pulumi deployment. Deployment and hosted acceptance are not yet
claimed here. The original [merge audit](MERGE_READINESS_AUDIT.md) remains a dated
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

A04/A07 remain deployment acceptance steps: drain old work, retain stores, deploy
compatible ERE/API/worker/web images, then enable new writers. Old strict clients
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

Pending: exact source commits, CI run URLs, previews/applies, immutable image
digests, hosted examples, Cloud Logging correlation and final smoke results.
Use the [matched rollout](../../../../infra/runbooks/phase6-model-rollout.md).
The original bundle, data volumes, Firestore jobs, counters and previous revisions
remain rollback assets. No service, database or bucket is renamed or retired.
