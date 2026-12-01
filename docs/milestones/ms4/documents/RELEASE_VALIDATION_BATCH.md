# Release validation — December 1, 2026

Harel authorized fixing the merge audit, merging, testing and deploying with
Pulumi. This batch verifies that release; it does not reopen Phase 7's batch.

- First run: the existing five-source discussion and PCE → INDPRO Claim through
  real routes, isolated storage and durable workers, using the configured Jev,
  FRED, RAG, ERE and Vertex providers. Request the three cases and Claim assessment.
- One additional local correction/recovery session is reserved if a concrete
  defect requires it. No automatic full-session retries. At most 120 Jev and
  eight Vertex calls across local release sessions.
- After deployment: one authenticated Claim and one authenticated Discussion,
  at most 120 Jev and eight Vertex calls, with the same numerical and ownership
  checks. Check private RAG/ERE readiness, actual requests and correlated logs.
- Retain the original populated Vertex ledger and its cumulative **$5** ceiling.
  Reserve cloud generation conservatively before submission and reconcile only
  measured usage. Unknown/failed calls keep their reservation. Never reset saved
  user jobs, daily usage or historical validation costs.
- Preserve failures and report partial grounding honestly. A successful request
  is not proof that every source was grounded correctly, or that ERE is causal.
- Reuse the existing Phase 7 real-worker driver for the first two sessions, in a
  new release evidence directory. Its `baseline_commit` field identifies the
  driver's historical timing reference; this is release acceptance, not a new
  before/after latency study. The original Phase 7 evidence remains unchanged.

Raw receipts: `artifacts/release-2026-12-01/`. Publish only reviewed, non-secret
summaries under the release evidence directory after the checks finish.

**Correction after the first local run:** that run caught double decoding of
gzip responses in the newly added FRED adapter. Its failed receipts and charges
are retained. Compressed success/ALFRED-error tests and a direct real-FRED request
now pass. Repeat the same Discussion and Claim once after this concrete fix,
raising the local ceiling to 200 Jev / eight Vertex calls (no increase to the
cumulative $5 ledger). This is covered by Harel's fix-and-test authorization.

**Hosted batch completed:** one Claim and one five-source Discussion used 63 Jev
and four Vertex calls, within the cloud ceiling. Both saved results reloaded;
all four requested reports completed. The Discussion remains partial for
classification uncertainty. The measured Vertex increment was $0.072112 and the
preserved cumulative ledger is $2.095208. See the
[cloud receipt](../evidence/release-2026-12-01/cloud-validation-summary.json) for
timings, logs, provider usage and explicit limits. No remaining reservation in
this batch authorizes an automatic new session.
