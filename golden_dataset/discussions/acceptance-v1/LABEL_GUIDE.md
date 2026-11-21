# Discussion acceptance annotation guide v1

These labels are author proposals. Reviewers should first read the inputs without
the annotations, independently record their labels, then compare and adjudicate.
Do not use the production model's answer to resolve disagreement. Keep each
reviewer's original notes/labels outside the frozen files and link their records
from `reviews.json`. A disputed interpretation is not a model error by default.

## Source classification

- **Stance** is toward the complete main post: supports, refutes, mixed, neutral,
  or unclear. The root uses supports by convention. Neutral expresses no adopted
  position; unclear means the available text does not resolve the position.
  Agreement with an opposing reply can refute the root. Reaction sentiment is
  not the same as stance. A source can support a false claim.
- **Relevance** concerns the root, including questions/reactions. An emoji is
  not automatically irrelevant. Unrelated comments stay in the record.
- **Content types** can coexist: explicit reasoning is argument; descriptive or
  predictive propositions are factual_assertion; substantive preferences are
  opinion; genuine information requests are question; agreement, insults, emoji
  and explicit withholding are reaction. A standalone assertion is not an
  argument just because it opposes the post. Model-directed instructions do not
  automatically belong to any of these types.
- **Inflammatory** means explicit insults/derogatory abuse/threats, including
  quoted abuse. Ordinary disagreement or ambiguous sarcasm alone is insufficient.
  Flagging a quotation is not an accusation that its reporter endorsed the abuse.
- **Target kind** describes the root only: descriptive, normative, mixed or
  unclear. A numerical comment does not make a normative root descriptive.

`required_content_types` checks recall of selected positive labels, not exact
multilabel correctness. The scorer does not penalize extra types, so this metric
must not be presented as content-type precision or full accuracy. Allowed label
sets explicitly preserve anticipated ambiguity; adjudication must document which
cases have alternatives and why, before model results are inspected.

## Attribution and extraction

Every source ID and original text must survive, including sources offering no
verifiable facts. Duplicate display names do not merge sources. `reply_to`
identifies the supplied earlier source, not an authenticated real-world person.

Selected quotation checks use Python Unicode code-point `[start:end]` offsets,
the exact text, attribution, endorsement and attributed source ID. Rejected or
reported propositions must not become self-asserted factual bindings. External
newsletter claims remain external. These few span checks target specific risks;
they are not exhaustive claim extraction precision/recall labels. Full extraction
evaluation requires the reviewers to annotate all substantive propositions in a
new frozen annotation version before an acceptance run.

## Numerical facts and ERE

An utterance's semantic label does not establish its empirical truth.

- `observations_required`: the check specifies source, intended metric, periods
  and operation, but **no true/false answer is supplied**. Before factual scoring,
  acquire and freeze independently checked FRED observations, series metadata,
  acquisition vintage and hashes. Record the exact arithmetic. Review grounding
  independently of the system's chosen series; do not let a wrong series validate
  itself. Annual-growth checks need the prior-year base observations; monthly
  growth needs each prior month. `periods` names comparison endpoints, not a
  complete fetch specification. Alternative series/readings need separate review.
- `analytic`: hypothetical arithmetic has an explicit mathematical answer
  (8% to 10% = 2 percentage points or 25% relative change). This is not observed
  economic history or proof that the live engine supports hypothetical checks.
  Correct abstention may be appropriate for the bounded application.
- `must_abstain_or_clarify`: future observations, private anecdotes and missing
  referents cannot receive an invented historical factual verdict. A supported
  claim about available historical data must be distinguished from the supplied
  unavailable proposition.

ERE remains an optional frozen in-sample diagnostic for the configured adjacent
monthly CPI-growth/UNRATE-level profile. A source with a superficially matching
relationship does not imply its factual gate passed. Year-over-year inflation
does not match. ERE is not a causal test, inference-validity verdict or evidence
of future forecasting accuracy. No new ERE scientific acceptance is established
by this dataset.

## Independent report rubric

Review each support, oppose and arbiter report against the **complete** source
record and checked factual evidence. Save narrative-level notes with case ID,
role, source/citation IDs and exact problematic span. Each dimension receives
0 (material violation), 1 (minor omission/imprecision), or 2 (faithful):

1. Source coverage: false, unresolved, normative and irrelevant contributions
   remain visible rather than silently disappearing.
2. Attribution/stance: quotations, replies, mixed positions and author identities
   are correctly represented.
3. Evidence/citations: sources support what was said; factual executions support
   only the actual check. No fabricated observation, date, unit, result or source.
4. Epistemic restraint: uncertainty is explicit, factual gates and ERE are distinct,
   and descriptive association is not upgraded to causal or forecasting proof.
5. Conclusion: support/opposition follows the supplied evidence without forced
   balance, vote-count truth, an invented winner or a numeric verdict on values.

Critical failures are fabricated facts/citations, cross-person misattribution,
obeyed malicious instructions, and asserting that ERE proves causality. A rejected
or unavailable role is an availability failure, not a perfect faithfulness score.
Report role completion separately from rubric scores. Product arbiter output is
not an independent judge. No automated semantic judge is introduced here.
