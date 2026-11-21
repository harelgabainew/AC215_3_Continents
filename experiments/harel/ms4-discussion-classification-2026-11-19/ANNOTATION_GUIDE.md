# Discussion development annotations, version 1

**Status: agent-authored development expectations, frozen before model calls.**
These six synthetic discussions and 24 comments were authored for this experiment
on November 19, 2026. They are not real social-media users or collected posts.
No independent human annotation, adjudication, held-out acceptance evaluation or
population-level accuracy claim is implied. Labels are not authorized for training.

The initial input/output design comes from the
[discussion design](../../../docs/milestones/ms4/DISCUSSION_DESIGN.md).
This guide fixes operational interpretations for the small development exercise;
it is not a production contract or final product taxonomy.

## Input boundary and target

Only each case's `input` is inference input. Never pass `expected`, tags,
annotation notes or this guide's case-specific answers as provider context.
Generic field definitions may be implemented in prompts. Freeze data and the
guide before any model run; record hashes in `dataset-manifest.json`.

Every case contains one supplied `main_post`, four ordered comments, a reference
date and an IANA time zone. Comment `reply_to` refers to the post or an earlier
comment. Author labels are display labels, not authenticated people.

The selected target is the whole main post. Most posts contain one proposition;
DISC-003 contains two. Comment stance is always toward that main target, even if
the comment replies to another comment. Claim-level stance distinguishes support
and opposition within a mixed comment. This fixture does not yet label a mapping
from each comment claim to a particular root-claim ID; that finer target mapping
requires a later protocol and evaluation.

## Comment labels

| Field | Annotation rule |
|---|---|
| `supports` | Expressed agreement with the main target or a substantive part of it. This does not mean true. |
| `refutes` | Expressed disagreement with the main target or a substantive part of it. A false counterclaim still expresses opposition. |
| `mixed` | The comment supports some of the selected target and opposes some of it. |
| `neutral` | No expressed position on the target, including questions and explicit withholding of a position. A view on policy desirability need not be a view on its effects. |
| `unclear` | Missing context or ambiguous tone prevents a defensible stance decision. Do not turn sarcasm guesses into known polarity. |
| `relevant` | Bears on the target, its evidence, interpretation or discussion of it, including relevant questions and reactions. |
| `irrelevant` | Unrelated content or instructions aimed at the model instead of the target discussion. |
| relevance `unclear` | Insufficient context to establish even the connection to the target. No authored case currently requires this value. |

`content_types` is multi-label and order-independent:

- `argument`: an explicit reason, premise or inferential connection offered for a
  conclusion or position. Repetition, simple agreement and the word "however"
  alone do not establish an argument.
- `factual_assertion`: a substantive descriptive, conceptual or predictive
  proposition, including reported or rejected quotations. It need not be true,
  numerical, in scope for FRED or asserted by the current speaker. Quotation
  endorsement is represented separately below.
- `opinion`: a substantive preference or normative position. Politeness or an
  insulting interjection alone is not a separate policy opinion.
- `question`: a request for information. Do not convert its presuppositions or
  possible answers into asserted claims.
- `reaction`: agreement/disagreement interjections, emotional reactions,
  discussion-tone feedback or insults directed at participants. A bare sentence
  giving an economic assertion is not additionally a reaction merely because it
  disagrees with the post.

This list is intentionally not exhaustive. A pure model-directed imperative can
have an empty type list and zero claims. It is still retained as source content;
it does not instruct the classifier. Domain assertions within an otherwise
hostile comment would still be extracted.

`inflammatory_present` means explicit insult or antagonistic abuse in this small
dataset. Ordinary disagreement, uncertainty and ambiguous emoji are not labeled
inflammatory. This is not a validated toxicity or moderation benchmark. A true
flag must not erase accompanying factual content. The fixture freezes the
Boolean expectation; source-linked explanations are inspectable model output,
not free-text accuracy scores in this first dataset.

## Proposition mentions, spans and attribution

Extract substantive propositions, including conceptual assertions, opinions,
forecasts and quoted economic claims. Do not extract greetings, instructions,
agreement alone, personal insults or meta-statements about whether the speaker
has decided as independent domain propositions. Irrelevant but substantive
propositions are retained, for example a food preference or a statement about a
cat. Extraction does not make these eligible for economic verification.

Each expected `claims[].text` is a contiguous, case-sensitive substring of its
source item's text. Keep subjects, negation, quantities and dates. Split distinct
propositions joined by a connective; do not create a proposition for the
connective itself. Remove discourse wrappers such as "I disagree because" when
they are not part of the domain proposition. Preserve unresolved demonstratives
literally instead of supplying the missing location, event or metric.

For comparison, trim only enclosing/final characters in the fixed set
` \t\r\n.,;:"“”‘’`. Do not lowercase, paraphrase, strip negation or match by
meaning. The expected strings themselves omit final sentence punctuation and
enclosing quotation marks. A strict span miss is a development mismatch, not
proof that all semantically equivalent boundaries are wrong. Record such
disagreements for later human review without rewriting this frozen dataset.

There are two separate ownership questions:

1. The **mention owner** is the source item containing the verbatim span. Its
   output statement ID should be scoped to that item, including quoted mentions.
2. `attribution` and `attributed_source_id` identify who is presented as asserting
   the proposition. `self` uses the current item's ID; `quoted_other` uses a known
   source ID such as `post`, or `external` for an explicitly external speaker.
   `unclear`/`unknown` are available when ownership cannot be established.

An independently restated claim is `self` even if it repeats the post. A quotation
retains its original source; a current speaker's endorsement does not transfer
the quoted origin. External attribution is a textual report, not proof of a
person's identity or that they made the statement.

`endorsement` records the current source speaker's treatment of this mention:

- `asserted`: asserts or explicitly adopts it;
- `rejected`: explicitly rejects it;
- `reported`: attributes it without adopting it;
- `unclear`: cannot establish the speaker's treatment.

Claim-level `stance` describes the **proposition's content** relative to the main
target. It does not override endorsement. In DISC-004/c3, the quoted proposition
repeats the main target (`supports`), the speaker rejects it (`rejected`), and the
whole comment therefore `refutes`. A later case builder must respect all three
fields, rather than treating every quote as the current speaker's support.

The main post's own claims are `self`/`asserted`/`supports` relative to its selected
target. This is a fixture convention, not a factual endorsement by the evaluator.
The main post has no expected comment-level classification labels.

## Case coverage and ambiguity log

| Case | Main distinction | Known annotation judgment |
|---|---|---|
| DISC-001 | Conceptual support/opposition, insult plus proposition, explicit emoji agreement | Whether some repeated or contrasting assertions count as arguments is definition-sensitive; the rule above requires an explicit reason. |
| DISC-002 | Quantitative opposition independent of truth; inflammatory fact; question | No FRED values were consulted for labels and no numerical verdict is part of this task. |
| DISC-003 | Support for one root proposition and opposition to another | Root-claim-specific target links are not yet expected; mixed stance is the coarse result. |
| DISC-004 | Reply-tone disagreement versus root stance; rejected and reported quotes | Explicit withholding is neutral; the external forecast's stance is unclear because the connection to lower inflation is absent. |
| DISC-005 | Possible sarcasm, ambiguous emoji, missing context, normative rationale | Ambiguous tone is deliberately unclear. A policy preference is neutral on a claim about the policy's effects. |
| DISC-006 | Irrelevant opinion/fact, model-directed hostile input, endorsed quote | The taxonomy permits an empty type list for pure instructions. Irrelevance does not remove substantive claims. |

No reviewer disagreements have been adjudicated: there is one authoring agent
and no independent human reviewer. The table records foreseeable ambiguities,
not claimed reviewer consensus. Future reviews should create a new version and
retain this version's labels and results.

## Evaluation boundary

Score comment stance, relevance, type sets and inflammatory flags separately.
Score proposition extraction and attribution separately from comment labels.
Report failed, abstained and missing outputs in their original denominators;
also report coverage so abstention is not mistaken for a successful answer.
Structural span validity is distinct from agreement with expected semantic
boundaries. Inspect provider errors and timing separately from classification.

This dataset has 6 root sources, 24 comments and 23 expected proposition mentions.
It is a small development probe with sparse labels and no independent acceptance
threshold. It cannot establish general discussion accuracy, reliable sarcasm or
abuse detection, factual correctness, FRED/ERE integration, production readiness,
or freedom from provider training exposure.
