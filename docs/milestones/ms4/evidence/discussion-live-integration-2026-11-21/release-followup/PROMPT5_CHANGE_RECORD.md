# Focused changes after the two prompt 4 attempts

November 21, 2026. This record precedes new prompt 5 paid output review. The two
prompt 4 jobs and their [semantic review](RELEASE_SEMANTIC_REVIEW.md) remain
unchanged. The original five-case batch stopped after two attempts; its three
unrun cases are not counted as successes or failures.

`discussion-grounded-roles-5` addresses the observed review findings:

- Global summaries and conclusions remain one to three paragraphs, now explicitly
  focused on one source or a necessary two-source comparison. Complete source
  coverage belongs in the contribution entries; globals need not compress every
  participant. Every participant, check, reaction or question mentioned in a
  paragraph requires its own relevant citation in that paragraph.
- Personal anecdotes, endorsements/reactions and questions receive non-factual
  scope descriptions. They must not be grouped with unsuccessful quantitative
  grounding or described as unverified facts. Refuting an endorsed proposition
  does not create a verdict for the reaction.
- Evidence packets include a deterministic `gate_interpretation` category and
  meaning. An unresolved gate requires review/clarification for its recorded
  reason; an unsupported gate represents an unsupported engine structure. Neither
  replaces the separate `assessment_status` or establishes logical validity.
- Concurrent observed movements must not be called an estimated correlation
  without a recorded statistical result. All existing ERE limitations remain.

Two additional narrow rejection checks target the actual observed language:
"unverified conversational reaction" / an anecdotal report said to remain
"ungrounded or unverified", and a solely cited unresolved relationship attributed
to "engine capability limit" or "structural engine limits". Proper scope wording,
unresolved numeric assertions, explicit denial of the reaction label, and actual
unsupported gates have positive tests. These limited checks do not establish
general citation entailment or semantic correctness. The source-local authority
guard, strict contracts, exact source coverage, numerical checks, and one provider
call per role remain unchanged.

## Audited allowance replacement

The paid-run owner reported the preserved November 21 admission ledger at 14 jobs,
523 Jev calls, 26 FRED requests, 36 generation calls, 1,445,690 input tokens and
224,069 output tokens, with zero active jobs. The cumulative Vertex ledger reports
US$0.543270 accounted against the unchanged US$5 cap; this is an accounting record,
not final provider billing or a Jev/infrastructure cost cap.

[The new policy](budget-policy-v2.json) names the exact original policy hash in
`supersedes_sha256`. Installation requires that policy to be active, the same UTC
day, exact current counters, zero active jobs and matching API/worker max jobs of
19. It preserves the full prior audit in the ledger's policy history and records
replacement time and successor hash. The new finite ceiling is 19 jobs,
51 generation calls, 2,695,690 input tokens and 387,909 output tokens; Jev/FRED
caps and all per-job limits remain. Usage and both databases are not reset.
The unused part of the former allowance is replaced, not added as another grant.

An old injected worker rejects the successor policy; a normal worker cannot
charge a policy-marked job. Restarting the same successor neither appends another
audit nor increases its ceiling. A sixth added job, stale snapshot, wrong policy
hash, day change, active job, or hosted store fails closed. Production defaults
remain unchanged. The evaluation harness includes prior policy history in its
manifest, in addition to the active policy and starting dollar ledger.

The backend implementation agent has not applied this policy to real stores or
made paid calls. The live-run owner must stop the prior worker before replacing
the policy and run the new fixed batch through the actual application. A new
runtime and passing offline tests are preparation; they do not replace review of
the next actual outputs under the existing acceptance criteria.
