# Argument golden set v1

[v1.json](v1.json) is the new frozen 50-example regression set for extracting
multiple economic statements and their asserted reasoning links. [CASES.md](CASES.md)
provides a readable view. The earlier single-claim golden dataset is unchanged.

There are five examples in each of ten families: independent claims, inference,
causation, joint premises, chains, conditionals, negation/contrast, context,
disjunction, and limits/Unicode. The 49 within-limit examples contain 118 statements
and 41 links. The fiftieth has seven statements and deliberately tests overflow,
bringing the total annotated statements to 125.

The coding agent authored these examples and semantic labels at Harel's request,
alongside the extractor, before observing provider outputs. They are **not
independently reviewed, held-out natural arguments, or numerical truth labels**.
Conditional and disjunctive clauses retain their scope; inference links describe
what the speaker asserts, not verified causation or logically warranted conclusions.
Dates and values are textual test inputs, not freshly fetched FRED evidence.

Each case includes source text, fixed reference date, exact half-open Unicode
code-point spans, assertion mode, type, negation, context references, directed
premise groups, inference kind/polarity, connective spans and expected limit status.
Annotations exclude surrounding punctuation/quotes and retain each proposition's
own explicit dates. Shared dates and subjects are recorded as references.
The JSON is authoritative; the readable view is derived from it.

Frozen SHA-256 (exact bytes):
`83ec381882fff5974a0777ced5259111d24e28e9ef3a0df3d0d2199e2cbfe757`.

See the [experiment and measured failures](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-2026-11-04/README.md)
for evaluation commands, the raw-versus-supplied-span distinction and full evidence.
Do not rewrite labels or rerun the dataset builder to improve a score. Review
ambiguous labels with the team and publish any changes as a new dataset version
with reasons, retaining this baseline. New tuning should be checked on fresh data.

## Additional frozen sets

[edge-v1.json](edge-v1.json) adds 50 zero-, one-, two-, three- and mixed-statement
edge cases, with a 30-development/20-reserved split and native grounding references.
[Read the cases](EDGE_CASES.md). A [separate reference correction](edge-reference-corrections-v1.json)
fixes one date-role authoring error before schema outputs; graph labels remain unchanged.

[natural-v1.json](natural-v1.json) adds twelve later frozen natural-language metric
probes, including two unsupported-qualifier controls. These sets are agent-authored
and not independently reviewed or family-disjoint. Results and stage-specific
limitations are in the [follow-up experiment](https://github.com/harelgabainew/AC215_3_Continents/blob/0dc571633e6d042c8a032e385db939a6a3936d94/experiments/harel/argument-decomposition-v2-2026-11-04/README.md).
