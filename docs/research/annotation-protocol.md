# Annotation protocol

**Status:** Proposed procedure, November 4, 2026; not evidence that annotation or
independent review has been completed. Preserves the original MS2-014/D05 and
REQ-ML-004/005 review gap. Harel and Martin share proposed MS3 dataset work.
See [argument evaluation design](../milestones/ms3/PLAN_ms3_v2.md#9-synthetic-argument-data-and-extraction-evaluation).

## Record each example

Keep a stable example ID, original text, origin (`synthetic`, `team_authored`, or
`natural`), author/generator version, source/context and permitted-use reference
where applicable, provenance-family ID, split and label-version history.
Natural means attributable source material; realistic synthetic wording does
not become natural data. Never fabricate a source or reviewer approval.

For arguments, label exact statement spans against the canonical submitted text,
qualifiers/negation, metric/geography/time/units, unresolved fields, and asserted
links with direction and premise/conclusion IDs. Preserve all mentions when
claims repeat. Mark valid alternative interpretations rather than forcing one
label when the text is ambiguous.

Structural extraction labels describe what the speaker asserted. They do not
establish historical truth or causality. If an expected numerical verdict is
included, attach independently checked observations, acquisition/realtime data,
calculation and policy identity. Synthetic causal phrasing supplies no causal
truth label. Label missing empirical justification explicitly.

## Review and disagreements

1. One author prepares the example and draft labels; the other independently
   reviews the original text and necessary evidence before comparing labels.
2. Record both reviews, disagreement fields and the resolution rationale.
   Unresolved cases remain marked ambiguous or excluded from a specific scored
   target with an explicit reason; do not delete inconvenient cases silently.
3. A model may suggest wording or analysis, but its own output is not independent
   label validation. Record any model-assisted step.
4. Correct labels through a new version with an explanation and affected IDs.
   Do not overwrite a previously reported dataset/report to improve its score.

## Freeze development and held-out families

Keep paraphrases, mutations and siblings from one logical/template/source family
in the same split. Freeze the held-out manifest before provider selection or
prompt tuning; use development only for those decisions. Record overlap checks,
counts by origin/type, data hashes, reviewers and generator/config versions.
A held-out set used for error-driven changes becomes development evidence for
that next iteration; reserve a new holdout before claiming a fresh evaluation.

The existing [30-case grounding set](../../ml/data/evaluation/README.md) and
[golden set](../../golden_dataset/README.md) remain development regressions.
New argument labels should be a separately versioned companion suite. Report
span/statement coverage, semantic slots, links, abstention and schema validity
separately. Include denominators, unresolved cases and errors; this procedure
alone establishes no accuracy or generalization claim.
