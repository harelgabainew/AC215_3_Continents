# Targeted calculation-display and relation correction

November 21, 2026. The prompt 5 example job
`ba2a70abbbd8935f9b05354904f969ce` remains preserved in its
[browser result](browser-live-example-v5-01/result.json). It completed the post's
two factual checks and the frozen ERE request: factual gate passed, ERE completed,
CPI predictor not retained. All 15 stages completed, but support was rejected with
`uncited_number_rejected`, oppose was rejected with `generation_truncated`, and
arbiter was unavailable with `case_unavailable`. No accepted three-role output
or completed semantic acceptance is claimed for that attempt.

The [raw support output](docker-roles-v5-01/generation-8e07a97f33ae43b2918da174ae933f3e.json)
reported that CPIAUCSL "rose by 0.48 percent", citing its calculation of
0.48475 percent. The earlier guard required an explicit approximation marker and
rejected the ordinary two-decimal display. An offline fixture retains the actual
record/raw output and their hashes at
[generation-rounding-v5.json](../../../../../../tests/fixtures/discussion/generation-rounding-v5.json).

`discussion-grounded-roles-6` permits a standard **two-decimal, half-up display of
a cited supported/refuted calculation.result**. It does not round arbitrary
observations, dates or source numbers, and performs no new economic arithmetic.
Full precision remains in the original evidence. A paragraph using "exactly" or
"precisely" cannot use this new display allowance and must retain the recorded
value. Wrong rounding, observation-only rounding and exactness claims about the
rounded value have negative tests. Existing explicit-approximation behavior is
unchanged. This is a narrow numerical-provenance allowance, not an entailment,
direction, causal, or general report-quality guarantee.

Independent review of the complete raw support report found A's own check still
unresolved, B correctly refuted under its own check, C correctly treated as a
value preference, and D retained as an uncertain question. The observed prompt 4
paragraph-citation gaps were absent. ERE was correctly described as frozen
in-sample context with CPI removed and no causal or submitted-period mechanism.
However, the global summary's "led to" and D's assessment of a "causal inference"
upgraded the original typed `asserted_inference` / `unspecified` relation. The
historical output is not retrospectively accepted on semantic grounds.

The generation evidence now includes each bound link's `relation`,
`inference_kind`, `premise_ids` and `conclusion_id`. Prompt 6 requires an unspecified
inference to be described as "infers", without upgrading it to "caused", "led to"
or a causal inference. A separate participant's causal question does not change
the original link type. Unbound links expose no attributed typed assertion.
There is no other report redesign or new provider call.

The paid-run owner is separately raising only the explicit local evaluation
provider-output allowance from 4,096 to 8,192 tokens after the recorded truncation.
The 32,768 per-job output budget and production defaults remain unchanged. This
review does not assume the larger reservation fits every future job; the durable
budget still controls admission to each call.

## Preserved finite budget continuation

[Policy v3](budget-policy-v3.json), using audited policy schema version 2, replaces
the exact active v2 hash. Its required starting snapshot is November 21 UTC,
15 jobs, 568 Jev calls, 32 FRED requests, 38 generation calls, 1,576,136 input tokens,
245,913 output tokens and zero active jobs. The additional five jobs produce a
finite ceiling of 20 jobs, 53 generation calls, 2,826,136 input tokens and 409,753
output tokens. Existing Jev/FRED caps remain. The reported cumulative Vertex
accounting is US$0.585963 under the same US$5 ledger, not a new allowance or final
provider billing.

Installation preserves both prior policies and counters, rejects stale snapshots
or active work, and requires the prior worker to stop before replacement. No
automatic retry or fresh store is authorized by this policy. The backend agent
prepared the policy and ran only offline tests; the paid-run owner applies it.

[Focused tests](backend-v6-focused-checks.txt) passed 73 checks covering domain,
policy and replay boundaries. Actual-raw numeric validation passes after the
allowance, while the documented semantic wording issue remains a separate reason
to require fresh output review. Prior attempts, failures and denominators remain
unchanged.

Stage-count correction from the final receipt audit: the prompt 5 example had
14/14 completed stages (ten classify/verify, assemble, three roles), not 15 as
the earlier prose above said. Its two rejected roles and unavailable arbiter are
unchanged; the raw stage array always contained 14 entries.
