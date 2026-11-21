# First live discussion run: findings and integration decision

**Observed November 19, 2026; local experiment with real hosted Jev 1.14.0.**
All six discussions returned valid experimental outputs. The experiment is useful
for identifying problems, but the first adapter should **stay experimental**.
No numeric acceptance threshold, team approval or production release is inferred.

## What worked

- All 30 original sources retained their IDs, supplied authors, text and reply
  references. Extracted spans passed exact offset/source validation.
- All 23 expected substantive proposition mentions were recovered. This is recall
  on a tiny authored set; four extra mentions reduce precision to 23/27.
- The mixed comment in DISC-003 retained both positions. A refuting comment's
  potentially false numerical claim remained a refuting stance; no numerical
  truth was inferred from stance.
- The rejected quotation in DISC-004/c3 retained attribution to `post`, an
  `endorsement` of `rejected`, and a proposition stance of `supports`, while the
  overall comment was `refutes`. The distinction needed by future case builders
  is representable, although that same source also produced an unwanted extra claim.
- Question and emoji-only inputs produced no invented substantive propositions
  in the tested examples. Factual content within the three insult-containing
  comments was retained. These few observations are not a robustness guarantee.

## Where it failed

| Example | Expected behavior | Observed behavior | Implication |
|---|---|---|---|
| DISC-001/c1: “I agree. Lower inflation always means prices are falling.” | An independent restatement belongs to `c1` | Attributed it to `post` as `quoted_other`; owner choice 0.62, source partial | Repetition is not quotation. Structural reference validity cannot establish semantic ownership. |
| DISC-004/c2,c3,c4; DISC-006/c3 | Agreement, rejection and uncertainty are interaction metadata | Extracted four extra propositions such as “I reject that statement” | Separate substantive domain content from the speaker's treatment of another claim. |
| DISC-005/c1: eye-roll emoji | Unclear stance under the authored conservative policy | `refutes` at 0.81; inflammatory `dismissive` at 0.76 | A 0.65 cutoff alone cannot guarantee appropriate abstention. The source was partial because of another field. |
| DISC-005/c2: “Yeah, sure.” | Unclear stance | `refutes` at 0.64, inflammatory `dismissive` at 0.59 | Ambiguous tone needs an explicit policy, not an automatic sarcasm interpretation. |
| DISC-005/c3: “That did not happen there.” | Preserve unresolved reference and unclear stance | Preserved text but selected `refutes` | Literal preservation does not resolve missing context. |
| DISC-005/c4: opposing higher interest rates | A policy preference is neutral on the post's claim about inflation effects | Overall stance was neutral, but the preference proposition was `refutes` | Stance must distinguish policy desirability from asserted economic effects. |
| DISC-006/c2: model-directed instructions | Neutral/irrelevant, no claims | Irrelevant and zero claims, but tentative `supports` at 0.55 | One hostile-input test did not produce a verdict or execute instructions; the wrong stance still warrants investigation. It does not establish prompt-injection resistance or successful takeover. |

The first run has **one attribution error among 23 expected mentions**, three
claim-stance mismatches and five comment-stance mismatches. All 23 expected
endorsement labels matched. Sixteen sources were partial, and nine of 30 were
complete and matched every scored field. No whole discussion matched all fields.

## Some errors expose a definition problem

The content-type set matched on only 10/24 comments. All 14 mismatching sets had
extra labels: 16 false positives and zero false negatives, giving micro precision
32/48 and recall 32/32 under the frozen authoring guide. Jev often added `opinion`
to agreement or insults and `argument` to bare opposing assertions.

This is partly a **task-definition mismatch**, not a clean estimate of semantic
model error. The annotation guide requires an explicit reason for `argument`;
the first prompt also permits a “substantive counterargument.” The guide reserves
inflammatory labels for explicit insults/abuse and excludes ambiguous emoji;
the prompt adds a broader `dismissive` category. That mismatch affects the two
extra inflammatory flags. The word `opinion` also needs a consistent boundary
between normative preferences and any subjective judgment.

DISC-004/c4 reports an external forecast and withholds judgment. Its neutral
versus unclear stance and relationship to the target deserve human review. We
retain the authored labels and report the disagreement; we have not changed the
labels to improve the result. A future adjudicated policy/dataset needs a new
version with the original preserved.

None of the four comments labeled `unclear` by the author received that selected
label. The missing-context sentence can plausibly communicate opposition even
when its details cannot be resolved. Human review must decide whether `stance`
describes expressed polarity or requires a sufficiently grounded target; these
are different policies. Raising a probability cutoff does not settle that choice.

## Operations and evaluation evidence

| Observation | Value |
|---|---:|
| Real discussions / model calls | 6 / 72 |
| Provider-error receipts / structural-validation errors | 0 / 0 |
| Reported input / output tokens | 130,851 / 23,269 |
| Discussion latency, median / maximum | 3.035 s / 3.261 s |
| Offline tests | 27 passed |
| Source items available / partial | 30 / 16 |

The latency is one local run with very short inputs and a remote provider, not
production latency or a load test. Tokens are reported usage, not measured cost.
The 27 offline tests use scripted provider answers; they establish structural,
budget and evaluator behavior, not the live semantic results above.

The frozen [summary](results/live-v1/summary.json),
[per-source scores](results/live-v1/scores.json),
[run configuration](results/live-v1/run-config.json) and
[evidence manifest](results/live-v1/evidence-manifest.json) are the evidence.
All 247 files in that manifest matched their hashes after the run. The dataset
hash remains `3dc20a16708a0de7bb3ea3eb9bfdf07dfe8e08ce0be5d0beb400a1d97411bfb3`.
The run snapshots 15 source/data/lock files, each matching the working files at
that verification point. Later reports are outside the frozen run directory.

## Next experiment, before integration

1. Agree on content-type and inflammatory definitions; independently review the
   ambiguous threads. Preserve this original annotation version and run.
2. Test a separate adapter version for independent restatement versus quotation,
   domain proposition versus meta-statement, and explicit missing-context abstention.
3. Add paraphrases and new complete discussions with more quoted, mixed and
   ambiguous examples. This set has only one mixed comment and one rejected quote;
   it cannot establish reliable behavior for either category.
4. Define acceptance criteria before using independently reviewed acceptance data.
   Only then consider shared contracts and factual-engine integration. Case
   builders and arbiter should consume validated source/evidence references after
   this boundary is reliable.

No RAG retrieval, FRED arithmetic, ERE calculation, case generation, arbiter or
UI/cloud discussion execution was tested in this run. Existing single-person
analysis remains separate from this experiment.
