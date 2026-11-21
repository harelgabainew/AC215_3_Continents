# Discussion v2: pre-run comparison protocol

**Experimental protocol, November 19, 2026. Prepared before this comparison's
provider calls.** V1 outcomes informed this candidate. Neither the original
examples nor the new contrast cases constitute independent acceptance data.

## Scope and hypothesis

The candidate keeps the structured three-call-per-source architecture and the
same output fields. It changes generic question definitions and strengthens
decision-to-output validation. It does not change model weights, use answer
annotations as input, filter outputs with case-specific keywords, or invoke
RAG/FRED/ERE, case generators, the arbiter or the live discussion route.

The hypotheses are that clearer definitions will reduce extra content flags and
interaction meta-statements; explicit ownership rules will distinguish restatement
from quotation; target/tone rules will improve stance and abstention. These are
to be measured, not assumed from passing scripted tests.

## Operational definitions

- **Argument:** an explicit premise, reason or inference. A bare opposite claim
  or contrast word is not automatically an argument.
- **Opinion:** a substantive preference, taste or normative position. Bare
  agreement, uncertainty, insults and emoji are interaction reactions.
- **Inflammatory:** explicit abuse, personal/group insult or threat. Ordinary
  disagreement or ambiguous emoji/sarcasm is insufficient.
- **Substantive proposition:** descriptive, conceptual, predictive or normative
  content, including quoted and irrelevant content. Agreement/rejection/uncertainty
  about another statement is metadata unless it contains a substantive clause.
- **Attribution:** an independently restated assertion is the current source's
  own assertion. Quoted/reported content retains explicit attributed origin.
  Matching words alone do not transfer ownership.
- **Stance:** toward the actual main target, separate from the reply target and
  sentiment. Policy desirability and economic effects differ. Missing target
  context or ambiguous tone can yield `unclear`. Explicitly withholding a view
  on the main target is `neutral`. Proposition stance precedes endorsement, so
  a rejected supporting quote can occur in a refuting comment.

These are provisional experiment rules, not human-adjudicated product policy.
Original frozen labels remain untouched. In particular, the original reported-
forecast/withholding example has a known neutral-versus-unclear ambiguity. It
stays in the reported denominator; no post-hoc relabeling hides disagreement.

## Comparison design

Run both adapters against exactly the same 14 complete discussions: the original
six plus eight newly authored contrast threads. Both use the same frozen labels,
evaluator code, Jev model, existing client, thresholds and budgets. Alternate
variant order by case index. Report original and new cases separately as well as
combined. Retain failed and partial results; do not rerun only unfavorable answers.

The original v1 historical run remains separately preserved. A fresh v1 run in
this comparison controls for execution timing better than treating an old output
as deterministic. This is one paired pass, not a repeatability or significance study.
Source, dataset, lock and provider-response hashes make the comparison inspectable.

Per-discussion budgets remain 180 seconds, 16 calls, 350,000 serialized request
bytes and 100,000 reported tokens. The reported-token cap can be crossed by one
response before stopping subsequent calls. The shared existing API client adds
response-size and request-time limits. No retries occur automatically.

## Evaluation and selection before seeing results

Use the unchanged v1 evaluator for both versions. Report comment stance,
relevance, exact content-type sets, inflammatory flags, expected/missing/extra
propositions and attributed ownership/endorsement/proposition stance. Field
scores include tentative selections; separately report partial status and
complete-and-correct sources. Appropriate `unclear` is a valid expected outcome;
maximizing the number marked complete is not a goal.

The candidate is worth continuing if the combined stance/content scores do not
decline, extra propositions decrease, and recovered expected spans and attribution
do not decline. Also examine per-source regressions and original/new splits;
an aggregate improvement does not excuse an ownership failure. This is a local
candidate comparison rule, not an agreed release threshold or team approval.

Any provider/protocol error is retained and investigated before interpreting a
quality difference. No independent human review or acceptance set is available
in this task. A favorable result therefore permits a recommendation for the next
development step, not automatic production promotion.

## Validation boundary

Offline checks exercise bounds, literal source preservation, quote/reply schema,
uncertainty, budgets, labels excluded from requests, and independent v1/v2 module
state. New mutation checks ensure the decoded result matches recorded model
selections. They do not establish that a selection is semantically correct.

The original experiment directory and its labels, source and live receipts remain
unchanged. This folder holds new code, data, tests, reports and immutable run
directories. Current application contracts and deployments remain unchanged.
