# Natural-language metric definitions — supplementary experiment

The initial improved schema pipeline still abstained on the original “inflation
rose … therefore unemployment rose …” example. RAG returned CPIAUCSL but omitted
the reviewed CPIAUCNS alternative. Jev selected `none` for the metric despite
recognizing the year-over-year calculation. Strong explicit-ID scores did not
resolve this natural-language gap.

[ground_natural.py](ground_natural.py) adds a separate experimental variant:

1. Find longest, nonoverlapping source phrases matching the existing
   [reviewed metric rules](../../../configs/metric_phrases.json). This mirrors the
   production convention for precedence of specific phrases over generic ones.
2. Fetch missing series named by those definitions through actual RAG lookups.
   Retain the original ranking, appended candidates and every extra search.
3. Give Jev the matched project conventions, their source phrase offsets,
   transformations and alternative readings. Explicitly require it to preserve
   additional population/geography qualifiers; a matching substring is insufficient.
4. Reuse the complete-context resolver, native schema compiler and static
   eligibility checks. This introduces domain conventions, not a numerical truth
   calculation or an expected answer from the benchmark.

The added conventions are supplied to both schema prompt arms; `frozen` refers
only to the v3 prompt base. It is not an unchanged end-to-end pipeline or a pure-LLM
solution. Source phrase detection, date candidates and typed assembly remain code.

## New frozen probe

[natural-v1.json](../../../golden_dataset/arguments/natural-v1.json) contains twelve
new agent-authored cases, frozen before this variant's grounding outcomes. They
cover headline/core/PCE inflation, unemployment, real GDP, consumer prices,
interest rates and oil prices. Ten are supported by the repository's reviewed
interpretations; two require abstention for unreviewed population/geography.
The [freeze record](natural-freeze.json) pins source and data identities. The
configuration supplies the intended project semantics; these labels are not
independently reviewed or a broad natural-language benchmark.

All twelve one-statement graphs were extracted correctly. Native-schema results:

| Method, same resolved query/candidate pool | Supported meanings | Required abstentions | All exact |
| --- | ---: | ---: | ---: |
| Jev, v3 prompt base plus reviewed conventions | 10/10 | 2/2 | 12/12 |
| Jev, additional full-argument focus prompt | 10/10 | 2/2 | 12/12 |
| Existing grounder | 4/10 | 2/2 | 6/12 |

The original ARG-006 inflation statement now constructs an eligible native check
with the reviewed CPI alternatives and year-over-year transformation; its
unemployment statement also constructs successfully. The original selected
pipeline's abstention is retained separately. See
[the before/after example](results/example-natural-ARG-006.json).

On the 118 statements from the original argument set, this variant constructs
74 eligible schemas, abstains on 21, and skips 23 hypothetical/alternative/future
statements with the v3 prompt base. Those **74 are coverage, not measured accuracy**:
this original set has graph annotations, not complete native-schema references.
The natural probe supplies exact schema references for only its twelve cases.

The final regression across the existing fifty edge cases is recorded separately
as `schema-natural-edges` in [summary.json](results/summary.json). These cases have
already been used for development or earlier validation; that regression is not
another untouched holdout. No natural-probe labels or prompts were changed after
the twelve-case outcomes.

The richer `targeted` arm retained **60/62 supported and 78/80 total edge outcomes**.
The shorter prompt got 59/62 supported: it additionally abstained on HOUST in the
six-statement case because of a weak field selection, despite a correct proposed
meaning. Across the edge and natural sets, the best tested candidate is therefore
`ground_natural.py`, arm `targeted`: **70/72 supported meanings and 90/92 total
outcomes**, versus 60/72 and 80/92 for the unchanged grounder on identical inputs.
This final candidate choice used the observed regression results; it has **no
new untouched holdout after that choice**. Keep the earlier preselected reserved
results distinct. Small per-case variation between calls remains a limitation.

## Boundaries

This is a promising improvement for reviewed domain phrases, not evidence of
unrestricted semantic understanding across the 1,000-series catalog. Only two new
unsupported-qualifier controls were tested. Arbitrary nested scope, unreviewed
definitions, relative-date expressions and causal validity remain separate gaps.
The pipeline still abstains where source selections, metadata, calendar or
execution eligibility cannot be established. No FRED histories were fetched.

The source and every actual request/response are retained in the main evidence
archive. `natural_graph.py` evaluates the twelve raw arguments;
`ground_natural.py --graphs GRAPH-TAG ... --tag NEW-NAME` runs the two actual schema
arms; `evaluate_natural.py` compiles and scores in the locked `ml` environment.
Use new output names; the saved runs refuse overwrite.
