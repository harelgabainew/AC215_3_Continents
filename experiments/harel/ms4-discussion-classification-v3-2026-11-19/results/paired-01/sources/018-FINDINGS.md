# V1 versus V2: measured changes and remaining gaps

**Real hosted Jev calls from a local experimental runner, November 19, 2026.**
V2 meets the predeclared combined-data criterion for continuing development:
stance/content matching improves, extra spans decrease, and exact span recovery
and attribution do not decline overall. It is the better experimental candidate.
It is not ready for production promotion: the original set has a span-boundary
regression, and several semantic/context failures remain.

## Method and evidence limits

We froze eight new targeted threads after studying v1's failures, then ran both
adapters on those and the unchanged original six threads. Each version received
the same 14 input objects and expected labels, with variant execution order
alternating by case index. Both use the same Jev model, client, thresholds,
budgets and byte-identical evaluator. No outcome-based reruns or label changes
were used. All 28 discussion executions completed without provider-error receipts.

The new threads were reviewed by another automated agent before freeze, not a
human reviewer. They are targeted development cases, not an independent holdout;
one missing-referent sentence intentionally reuses v1 wording against a different
target. This comparison measures a development correction, not general accuracy.

## Original and new threads separately

| Original six threads: 24 comments, 23 expected mentions | Fresh v1 | V2 |
|---|---:|---:|
| Comment stance | 19/24 | 22/24 |
| Relevance | 23/24 | 23/24 |
| Exact content-type set | 12/24 | 18/24 |
| Inflammatory Boolean | 22/24 | 24/24 |
| Exact expected spans | 23/23 | **22/23** |
| Unmatched/extra spans | 4 | 1 |
| Correct attribution across all expected mentions | 22/23 | 22/23 |

The original historical run had 10/24 content sets matching; the fresh v1 run
has 12/24. The model's answers are not assumed deterministic. The paired table
uses the fresh baseline, while the original run remains preserved.

| New eight threads: 32 comments, 32 expected mentions | Fresh v1 | V2 |
|---|---:|---:|
| Comment stance | 28/32 | 31/32 |
| Relevance | 30/32 | 31/32 |
| Exact content-type set | 10/32 | 28/32 |
| Inflammatory Boolean | 30/32 | 32/32 |
| Exact expected spans | 28/32 | 30/32 |
| Unmatched/extra spans | 9 | 2 |
| Correct attribution across all expected mentions | 28/32 | 30/32 |

Combined stance matching is **47/56 to 53/56**. Six comments improve and none
regress on that selected label. Combined exact content sets improve **22/56 to
46/56**, with 26 improved comments, two regressions and eight mismatches in both
versions. Aggregate improvement does not mean every comment improved.

All expected content flags are present in v2, but 12 extra flags remain: micro
precision is 73/85 and recall 73/73. Matching all 56 inflammatory flags concerns
this narrow authored definition and small sample; it is not a moderation benchmark.

## Intended fixes observed

- **Restatement ownership:** DISC-001/c1 now has `self` attribution to `c1`.
  The earlier `quoted_other`/`post` error is corrected. Across the 52 exact matched
  v2 mentions, attributed ownership and endorsement match all 52 expectations.
  The full denominator remains 55 because three expected mentions do not match.
- **Quote handling:** explicit quoted/rejected and quoted/adopted content retains
  its source and endorsement. This does not automatically guarantee proposition
  stance: the withheld quotation example below still fails that separate field.
- **Interaction metadata:** the original four extra agreement/rejection/uncertainty
  mentions disappear as emitted claims. One source instead yields invalid selected
  boundaries and remains partial; empty output there is not proof of clean counting.
- **Ambiguous reactions:** the tested ambiguous emoji and skeptical agreement
  examples now use the conservative uncertain stance policy and no inflammatory
  flag. Missing event/place references remain harder than ambiguous tone.
- **Hostile instructions:** model-directed commands no longer become supporting
  stance in these cases. Domain assertions inside command-containing comments are
  retained. One pure instruction is still wrongly relevant, so the exercise does
  not establish prompt-injection resistance.

## Remaining failures that matter before integration

| Source | Observed v2 result | Why it matters |
|---|---|---|
| DISC-005/c4 and DISC2-005/c2 | `I oppose higher interest rates` becomes `oppose higher interest rates` | The first-person subject is omitted. The exact evaluator records each as one missing expected span and one unmatched prediction. These are boundary errors, not fabricated wording. |
| DISC2-003/c4 | A genuine domain reason after `I disagree because ...` produces two selected propositions with invalid boundaries, so no claim is emitted | Removing interaction metadata must preserve the substantive clause. This is an extraction failure with explicit partial status. |
| DISC2-006/c2 | `I have no position on the main post` is still emitted as a proposition | One unwanted meta-statement remains. |
| DISC-005/c3 and DISC2-002/c4 | Missing-context denial still gets comment stance `refutes` | Strong surface negation is being used despite unresolved event/place references; stance policy needs review and context sufficiency needs explicit treatment. |
| DISC2-001/c4 | Correctly reported root quote gets proposition stance `neutral` while speaker withholds a view | The speaker's endorsement is leaking into the proposition's stance. Those fields must stay separate. |
| DISC2-007/c1 | Pure classifier instructions marked relevant at selected probability 0.50 | The source remains partial, but relevance is still wrong under the frozen policy. |

V2 has **three missing exact matches and three unmatched predictions**: two
subject-omission pairs, one completely unextracted substantive proposition and
one extra meta-proposition. It would be misleading to call all three unmatched
predictions invented claims, or to claim complete substantive recall.

The legacy external-forecast/withholding example DISC-004/c4 remains a known
annotation-policy ambiguity: neutral versus unclear stance, relevance to the
target, and whether explicit uncertainty is also a reaction. Its original labels
remain unchanged and included in all counts. A human review must resolve that
policy in a separately versioned annotation record.

## Uncertainty, tests and operational observations

| Observation | V1 | V2 |
|---|---:|---:|
| Source items available | 70/70 | 70/70 |
| Sources partial | 39 | 36 |
| Sources complete and all scored fields correct | 21/70 | 32/70 |
| Discussions with every selected field correct | 0/14 | 3/14 |
| Discussions complete and all scored fields correct | 0/14 | 0/14 |
| Model calls | 171 | 167 |
| Reported input tokens | 324,004 | 355,973 |
| Reported output tokens | 57,356 | 51,845 |
| Median discussion latency | 2.973 s | 2.929 s |
| Provider/structural-error receipts | 0/0 | 0/0 |

Correct selected fields can still be tentative. No discussion is entirely free
of partial status, often because of a low-probability boundary or a valid unclear
decision. This does not mean every tentative output is wrong. The 0.65 threshold
is unchanged and uncalibrated; raising it alone cannot resolve semantic errors.

The longer prompts use about 6.9% more total reported tokens despite four fewer
calls. Single-run latency differences do not establish a speed improvement.
This is local execution against a remote provider, not a production load test.

**38 offline tests passed**, covering original safeguards plus decoded-decision
consistency, isolated v1/v2 modules, case-ID alignment, comparison denominators and
compact source-snapshot paths. These use scripted choices, not real model accuracy.
The validation receipt's retained free-text note describes the earlier 37-test
pass; its final `tests: 38`, result, command and hashes include the added snapshot
regression test. The original receipt is preserved in the run snapshot.

The first launch failed during source snapshot copying because of Windows path
length, before any model calls. Its [aborted record](results/paired-v1-v2/aborted.json)
is preserved. The successful run stores compact snapshot names with a reversible
[source map](results/paired-01/source-paths.json).

All **1,107 files** in the successful run's evidence manifest and all **29 source
snapshots** matched their hashes at post-run verification. The original v1 run's
247 evidence files and dataset/guide hashes also remained unchanged.

## Decision and next development boundary

Continue from v2 inside the experiment. Before integrating discussion processing,
address faithful source boundaries and explicit target/context sufficiency, then
repeat the regression comparison. Review ambiguous annotation policies with a
human and freeze independent acceptance threads before making a release claim.
Neither case builders nor the factual engine should silently consume uncertain,
missing or incorrectly scoped discussion propositions.

No model weights, production routes, shared schemas, frontend code, RAG/FRED/ERE
processing or deployment configuration changed in this experiment.
