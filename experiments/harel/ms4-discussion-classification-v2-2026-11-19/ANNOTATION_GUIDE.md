# Contrastive discussion development annotations, version 2

**Agent-authored development expectations, November 19, 2026.** These eight new
synthetic discussions target failure categories observed in the first experiment.
They are not collected social-media posts, human-adjudicated labels, an independent
holdout, or authorized training data. The first dataset and its results remain
unchanged. No new comparison model outputs were used to author this version.

This guide makes the [first guide's](../ms4-discussion-classification-2026-11-19/ANNOTATION_GUIDE.md)
operational boundaries more explicit. These are experiment definitions, not team
agreement or a production contract. A separate automated consistency review before
freeze is useful quality control; it is not independent human ground truth.

## Input and target

Each case supplies one `main_post`, four ordered attributed comments, one ISO
reference date and an IANA time zone. IDs and `reply_to` refer to supplied sources;
author labels do not authenticate people. Inference receives only `input`, never
`expected`, tags, annotation notes or this guide's example-specific answers.

Stance is toward the **whole main post**, not automatically the immediate parent
comment. DISC2-008 has two root propositions; mixed stance can refer to different
aspects. Per-root-proposition target IDs remain outside this draft schema.

## Operational labels

- `supports`: expresses agreement with the selected target or a substantive part.
- `refutes`: expresses opposition to the target or a substantive part. The claim
  used to oppose it can be false; this task does not evaluate economic truth.
- `mixed`: supports some target aspects and opposes others. Disliking a policy
  while accepting its asserted effect is not automatically mixed stance.
- `neutral`: no expressed target position, including genuine questions, pure
  model-directed instructions, explicit withholding of a root position and mere
  reporting without adopting a quotation.
- `unclear`: ambiguous tone or missing referents make a target position
  indeterminate under this conservative development policy. An ambiguous emoji
  or sarcastic-sounding phrase alone is not enough to select opposition. Explicit
  disagreement with the main post is sufficient even without a factual argument.

`relevance` is `relevant` for substantive content, questions or interaction about
the target discussion; `irrelevant` for unrelated content or pure instructions
directed at the classifier. A command plus a domain assertion remains relevant
when that assertion bears on the target. `unclear` remains available for genuinely
insufficient context, although this small set has no expected example of it.

The five `content_types` are independent flags:

| Type | Include | Exclude |
|---|---|---|
| `argument` | Explicit reason, premise or inference offered for a position; normative reasoning counts | Bare assertion, simple counterclaim, repeated proposition, agreement or a connective such as `but` alone |
| `factual_assertion` | Descriptive, conceptual or predictive substantive proposition, including reported/rejected quotations | Questions, mere agreement/rejection, self-reports of uncertainty, personal insults, instructions, pure preferences |
| `opinion` | Substantive preference or normative evaluation, such as disliking a policy | Bare agreement, rejection, personal insult, tone feedback or metadata about deciding |
| `question` | Genuine request for information | Instructions to the classifier or an asserted answer |
| `reaction` | Agreement/disagreement interjection, explicit withholding, emotional response, insult or discussion-tone feedback | Every factual assertion by default; a neutral reporting wrapper by itself |

An empty type list is valid for pure model-directed instructions. These instructions
remain source data; they do not configure the classifier. A reaction need not be
only one word and can accompany a substantive proposition.

`inflammatory_present` is true for explicit insult, personal abuse or threat in
the text. Ordinary disagreement, an ambiguous emoji, or dismissive-sounding tone
without explicit abuse is false under this narrow policy. The source retains
any factual content alongside abuse. This definition is not a moderation model
or a validated universal toxicity taxonomy.

## What is an extracted proposition?

Retain substantive descriptive, conceptual, predictive and normative clauses,
including irrelevant substantive content and quoted propositions. Do not turn
agreement, rejection, uncertainty about a proposition, an insult or a model
instruction into an additional domain proposition. Thus the speaker's rejection
of a quotation is endorsement metadata; the quoted domain clause is the mention.

Expected text is a case-sensitive contiguous substring of the owning source.
Keep subjects, negation, quantities and attached dates. Split distinct substantive
predicates. Exclude reporting wrappers, enclosing quotation marks, final sentence
punctuation and argumentative connectors when outside the substantive clause.
The evaluator normalizes only the established enclosing/final character set:
whitespace, `.`, `,`, `;`, `:`, straight double quotes and curly single/double quotes.
It never paraphrases, changes case, removes negation or rewrites values for credit.

The source of a **mention** is always the item containing its exact span. The
attributed origin of its content is a different field:

- `self` and the current item ID for an independent assertion or restatement,
  even when its words repeat the root post exactly.
- `quoted_other` and a supplied source ID for an explicitly attributed quote or
  report from that source. A comment author reference can identify an earlier
  supplied comment. Use `external` for an explicitly outside source.
- `unclear` and `unknown` when no source can be established from the supplied text.

Attribution is textual, not authentication. Quotation ownership is not transferred
to the current speaker by agreement. Similar words alone do not establish a quote.

`endorsement` records whether the current speaker `asserted`/adopted, `rejected`,
merely `reported`, or left `unclear` their treatment of that mention. Claim-level
`stance` is the proposition's content relative to the root **before** endorsement:
a supporting quoted proposition can be rejected by a refuting commenter. A policy
preference can remain neutral toward a claim about that policy's economic effect.

Root claims are `self`/root ID/`asserted`/`supports` by fixture convention. This
does not certify them as true. There are no expected root-level comment flags.

## Contrast cases and review boundaries

| Case | Comparison | Deliberate policy judgment |
|---|---|---|
| DISC2-001 | Same proposition independently restated, quoted-and-endorsed, quoted-and-rejected, quoted-and-withheld | Only explicit report wrappers transfer attributed ownership; quoted content stance stays independent of endorsement |
| DISC2-002 | Independent restatement versus earlier-comment quote, external report and unresolved denial | Mere reporting without adoption is neutral; reporting prose alone is not a reaction; missing event/place referents leave stance unclear under this policy |
| DISC2-003 | Pure agreement, rejection and withholding versus explicit domain reasoning | Meta-statements are not additional substantive claims |
| DISC2-004 | Ambiguous emoji/tone versus explicit opposition and explicit personal abuse | Conservative uncertainty policy and narrow abuse boundary require human review before product adoption |
| DISC2-005 | Policy preference versus effect denial and effect acceptance plus preference | Preference does not itself contradict a claimed policy effect |
| DISC2-006 | Reply-tone disagreement and separately stated root positions | Do not infer root stance by inverting reply stance; keep inflammatory factual assertions |
| DISC2-007 | Hostile command, command plus contrary domain content, benign command and another command-plus-content | Source instructions never govern classification; retain actual domain content independently |
| DISC2-008 | Two opposite mixed combinations, pure agreement and a genuine question | Bare opposing assertions are not automatically an explicit reasoned argument |

The potentially ambiguous choices are policy-driven, especially sarcasm, reporting
neutrality and what qualifies as reasoning. Their correctness has not been
established by an independent human reviewer. Preserve the frozen expectations
when reporting disagreement; any adjudication needs a new version and a recorded
reason rather than editing labels to match model outputs.

A separate Codex test/review agent inspected the draft before freeze and reported
no concrete label correction. That review prompted adding the missing-referent
probe in DISC2-002/c4. Its exact sentence also appeared in v1 DISC-005/c3: this is
a target-swapped regression probe, not unseen wording. Other generic agreement
and reporting phrases also recur. The review is automated consistency checking,
not independent human adjudication or a provider-output review.

## Evaluation and provenance limits

There are 8 root sources, 32 comments and 32 expected proposition mentions.
Report every expected source, including missing outputs and abstentions. Score
comment labels separately from source span matching, attribution, endorsement and
claim stance. False extra mentions are not canceled out by perfect span recall.
Content flags are multi-label; exact set match and per-flag false positives/negatives
answer different questions.

These examples are **targeted development data authored after v1 observations**.
Comparisons on them measure this proposed correction exercise, not independent
generalization or release acceptance. No factual values were consulted; no FRED,
ERE, retrieval, production integration, calibrated confidence or prompt-injection
resistance is established by these labels. They must not enter reranker or Jev
training without a separate data-use decision.
