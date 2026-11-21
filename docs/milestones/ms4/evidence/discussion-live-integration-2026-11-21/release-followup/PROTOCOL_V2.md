# Follow-up correction batch

November 21, 2026. This amendment is written after the two prompt-4 runs and before
the next paid batch. It does not replace their results or relax the acceptance
criteria in [PROTOCOL.md](PROTOCOL.md).

Both prompt-4 jobs completed all three roles and retained all sources and factual
statuses. Review found missing paragraph-local citations, imprecise explanation
of an unresolved relationship gate, and non-factual reactions/anecdotes described
as unverified. The UI also omitted nested extraction uncertainty. The example's
ERE remained blocked because its relationship required extraction review.
See [semantic review](RELEASE_SEMANTIC_REVIEW.md) and [UI review](LIVE_UI_REVIEW.md).

Correct those observed issues with focused prompt/evidence guidance, narrow
validated rejection checks and complete uncertainty disclosure. Keep factual gates,
binding thresholds and ERE eligibility unchanged. The example now uses the exact
main text and reference date of the prior positive ERE development run; other four
comments remain unchanged. This is an explicitly revised demo input, not an
independent benchmark or a claim that arbitrary equivalent wording always works.

The next fixed batch is [cases-v2.json](cases-v2.json): the corrected UI example,
the descriptive regression, and the mixed, normative and ERE cases not run in the
first follow-up batch. Use a distinct new output directory for every submission,
one actual UI POST each, no automatic retries, and independent agent review of
published results and exact source/citation status. Preserve rejected outcomes.

Reuse the same job database and US$5 ledger. Before this batch, the exact daily
usage is 14 jobs, 36 generation calls, 523 Jev calls, 26 FRED requests, 1,445,690
input tokens and 224,069 output tokens; no jobs are active. Vertex validation has
US$0.543270 accounted. Persist a dated superseding policy with the previous policy
hash and its complete audit history. Do not reset usage or modify old jobs.
The finite ceiling becomes 19 jobs, 51 generation calls, 2,695,690 input tokens
and 387,909 output tokens; Jev/FRED and per-job limits stay unchanged. This is five
additional jobs, including the three deferred cases. Production defaults and the
aggregate US$5 Vertex cap remain unchanged.

The cloud project remains the team's existing project. Deployment cannot proceed
through the existing Pulumi state from this account without team access; Google
permissions for the required IAM/database operations are also missing. Continue
local release preparation and preserve the exact owner-run handoff rather than
creating a parallel state or claiming cloud acceptance.
