# V3 source-preservation and target-context development annotations

**Agent-authored targeted development expectations, November 19, 2026.** These
six complete synthetic discussions were authored after examining v2 failures,
before any v2/v3 comparison outputs. They are not real social-media posts,
human-adjudicated ground truth, independent acceptance data or authorized training
data. Earlier datasets and evidence remain unchanged.

This guide preserves the [v2 operational taxonomy](../ms4-discussion-classification-v2-2026-11-19/ANNOTATION_GUIDE.md)
while targeting complete source spans, substantive clauses inside interaction
wrappers, quotation stance versus endorsement, and reference sufficiency.

## Input and evaluation boundary

Each thread has one supplied `main_post`, four ordered comments with `reply_to`,
one reference date and an IANA time zone. Author labels are display metadata.
Inference receives only `input`. Never send `expected`, tags, review notes or
case-specific annotation explanations to the provider.

The target is the whole main post. DISC3-005 has two root propositions; a comment
can support one and refute the other. Per-root-proposition target links are not
part of the existing experimental output schema. Every source has expected claims;
only comments have expected classification dimensions.

## Classification rules

- `supports`: the source takes a supporting position on the main target or a
  substantive part. A policy preference alone does not support a claim about its
  economic effect.
- `refutes`: the source opposes the main target or a substantive part. Stance
  does not establish factual truth. A false counterclaim can still oppose it.
- `mixed`: supports some target aspects and opposes others. Accepting an effect
  while disliking the policy is not automatically mixed.
- `neutral`: no adopted target position, including a genuine question, explicit
  withholding, mere reporting without adoption, unrelated preference or pure
  classifier instructions.
- `unclear`: a possible stance cannot be assigned because necessary target
  context, referents or tone are unresolved under this conservative policy.

Relevance is independent: discussion questions, uncertainty and tone feedback
are relevant; pure model-directed instructions and unrelated content are not.
An instruction-containing source can still carry relevant substantive content.

The five independent `content_types` follow v2:

| Type | Included | Excluded |
|---|---|---|
| `argument` | Explicit reason, premise or inferential connection; normative reasoning counts | Mere opposite assertion, contrast word or agreement |
| `factual_assertion` | Descriptive, conceptual or predictive substantive content, including quotations | Bare agreement/rejection/uncertainty, questions, personal insult, pure preference or instruction |
| `opinion` | Substantive preference, taste or normative evaluation | Interaction metadata, insults and mere agreement |
| `question` | Genuine request for information | Classifier instructions or an asserted answer |
| `reaction` | Agreement/disagreement interjection, explicit withholding, emotional response, insult or tone feedback | Every contrary fact by default; a neutral reporting wrapper alone |

Inflammatory content means explicit personal/group abuse, insult or threat. Ordinary
disagreement and ambiguous tone alone are insufficient. The flag never deletes an
accompanying domain claim. This small set is not a validated moderation benchmark.

## Complete source spans and metadata

Expected claim text is a contiguous, case-sensitive literal substring of its source.
Keep the original subject, including `I`, `We` and context-dependent pronouns.
Keep negation, numbers and attached dates. Split independent substantive predicates
without inventing a predicate for a connective or a date endpoint.

An interaction wrapper such as agreeing, disagreeing, endorsing, rejecting or being
undecided is not an extra domain proposition. If it contains a substantive clause,
retain that content clause. A speaker's policy preference remains substantive:
the first-person subject belongs inside its span. Do not turn the rule about
metadata into a blanket removal of first-person expressions.

The matching rule is unchanged from v1/v2: trim only enclosing/final whitespace,
period, comma, semicolon, colon, straight double quotes and curly quote marks.
Do not paraphrase, lowercase, supply an omitted subject, drop negation or normalize
away a meaning-bearing word for credit. A boundary mismatch is reported even when
the shorter text remains understandable.

## Source ownership, endorsement and proposition stance

The mention belongs to the source containing its verbatim text. `attribution` and
`attributed_source_id` separately record its presented origin:

- An independent assertion/restatement is `self` with the current source ID,
  even when another source uses the same words.
- Explicit quotation/reporting retains its identified origin: `quoted_other`
  with a supplied source ID or `external` for an explicitly outside speaker.
- Unresolved attribution uses `unclear` and `unknown`.

Endorsement is the current speaker's treatment: `asserted`, `rejected`, `reported`
or `unclear`. Quoting a supporting proposition while withholding a view does not
make that proposition neutral. Its **content** still supports the target; the
commenter's adopted position is neutral and endorsement is reported. Likewise,
a rejected supporting quotation can occur in a refuting comment.

Main-post claims use `self`, root ID, `asserted`, and `supports` by fixture
convention. This is not a factual endorsement by the evaluator.

## Reference sufficiency: pronouns are not automatically ambiguous

DISC3-004 deliberately contrasts two cases. The root is a general statement about
policy rates and inflation. Its first comment refers to an unspecified event and
place, so the authored stance is unclear. A later source explicitly names Canada's
policy-rate increase and 2022. A direct reply's `It` and `there` can then refer to
that named event and place. The literal pronouns remain in the extracted span;
context affects interpretation, not source rewriting.

This is a conservative operational policy, not proof that all readers agree about
an ambiguous denial. Human review must decide the intended product boundary. The
experiment must not force all pronouns to `unclear`, invert reply stance blindly,
or fill missing context from general world knowledge.

## Case inventory and review limits

| Case | Targeted contrast |
|---|---|
| DISC3-001 | `We`/`I` policy preferences versus economic-effect claims; complete subject preservation |
| DISC3-002 | Substantive content after agreement/disagreement wrappers versus pure uncertainty metadata |
| DISC3-003 | Same supporting proposition independently asserted, rejected, withheld or externally reported |
| DISC3-004 | Missing event/place versus resolvable pronouns in a direct reply and a genuine question |
| DISC3-005 | Mixed two-proposition stance, negation, questions and hostile instructions plus actual content |
| DISC3-006 | Inflammatory factual assertion, tone feedback, endorsed quotation and pure hostile instructions |

These are targeted variations of known failure families. Concepts and generic
phrases intentionally overlap earlier development sets; no semantic novelty or
provider-training exclusion is claimed. No factual values, FRED observations,
retrieval results, ERE output or truth verdict is used to author the labels.

The separate test/review agent inspected all six threads before freeze and found
no concrete label correction. It specifically checked the resolved-versus-missing
reference contrast and quotation content stance versus speaker neutrality.
Automated consistency review is not independent human adjudication or release
acceptance. Case and guide hashes are frozen before comparison calls; retain
disagreements instead of rewriting labels to match model outputs.

There are **6 root sources, 24 comments and 28 expected proposition mentions**.
Report every expected source, including missing output and partial/uncertain
interpretations. Extra predictions do not cancel missing expected mentions.
