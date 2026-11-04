# Jev multi-claim extraction and schema population — November 4, 2026

This isolated follow-up improves the original argument experiment and actually
runs **argument → Jev decomposition → source-context resolution → RAG/reranker →
Jev per-statement interpretation → native ClaimSpec construction/eligibility**.
Production, the original argument golden set, and frozen single-claim sources are
unchanged. No FRED observations or factual verdicts were requested.

The final [reviewed-metric candidate](NATURAL_METRICS.md) additionally resolves the
natural-language inflation example. Its tested native-schema accuracy is 70/72
supported edge/natural statements versus 60/72 for the unchanged grounder on the
same inputs. That final choice is based on observed regression results; the
preselected-stage and reserved results below remain separately reported.

The selected graph variant improves the original strict complete-graph score from
**33/49 to 47/49**. Across the original 50 and 50 new edge cases it scores **93/98
ordinary graphs**, with both seven-statement overflow cases correctly handled.
The reserved edge cases score **16/19**, below the development score; this is a
substantial improvement, not evidence of perfect generalization.

The selected schema workflow scores **60/62 supported new statements**, compared
with **56/62 for the unchanged grounder using the same resolved text and candidates**.
Including four required abstentions and fourteen scope/type skips gives **78/80
versus 74/80**. These are interpretation scores, not economic truth checks.

See [summary.json](results/summary.json), [complete evidence](results/evidence.zip),
[archive hashes](results/evidence-manifest.json), the
[graph selection freeze](selection-freeze.json), and
[schema selection freeze](schema-selection-freeze.json).

## Data and evaluation boundaries

The [original 50](../../../golden_dataset/arguments/v1.json) remain byte-for-byte
unchanged. The new [edge-v1.json](../../../golden_dataset/arguments/edge-v1.json)
adds ten cases in each requested group: zero, one, two, three, and mixed difficult
inputs. The mixed group includes shared dates/subjects, a two-metric single
comparison, negation, repeated statements, relative dates, six statements and overflow.
See [the readable edge cases](../../../golden_dataset/arguments/EDGE_CASES.md).

Thirty edge cases were development examples; twenty were reserved until graph
selection. Both include related authored templates. This is **not an independently
reviewed, family-disjoint natural-language benchmark**. Labels were authored before
provider outcomes; no graph labels were changed to agree with predictions.

The edge data also contains explicit per-statement grounding references. A
[documented correction](../../../golden_dataset/arguments/edge-reference-corrections-v1.json)
fixes reversed date roles in EDGE-018's author annotation before any per-statement
schema results. The original dataset bytes remain unchanged and the correction
is a separate, hashed overlay. Original natural-language arguments have graph
labels, but no complete native-schema reference set: their construction counts
must not be presented as schema accuracy.

All 100 arguments remain accounted for. The 98 ordinary cases include ten inputs
with no proposition. Native-schema scoring covers all 80 statements in the 49
within-limit edge arguments, including missing alignments and safe skips; the
seven-statement overflow is reported separately.

## What was tested

| Graph variant | Original ordinary graphs | New development graphs |
| --- | ---: | ---: |
| Frozen previous experiment | 33/49 | Not run |
| Previous punctuation-only replay, post hoc | 42/49 | Not run |
| Boundary cleanup + zero-claim fix | Not run | 27/30 |
| Focused statement attributes + separate premise/type calls | 44/49 | 29/30 |
| Sequential start/end boundary calls | Not run | 29/30 |
| Refined joint relationship choice, selected | **47/49** | **30/30** |
| Extra relationship-review call | 45/49 | 30/30 |

An independent rerun of the selected variant again scored 47/49 on the original
set, but the failing details changed. Equal aggregate scores do not mean stable
per-case predictions. This is one repeat, not a confidence interval or broad
reliability study. Extra calls were not consistently better: sequential boundary
selection cost more without improving development accuracy, and the extra
relationship review regressed on the original set.

After selecting and freezing the graph variant, the twenty reserved cases yielded
16/19 correct ordinary graphs and one correctly handled overflow. No selected
graph prompt was tuned on those outcomes.

| Expected statement count | Cases across original + edge sets | Count handled correctly | Complete graphs exact |
| --- | ---: | ---: | ---: |
| Zero | 10 | 10 | 10 |
| One | 13 | 13 | 12 |
| Two | 48 | 48 | 45 |
| Three | 23 | 23 | 22 |
| Four | 2 | 2 | 2 |
| Six | 2 | 2 | 2 |
| Seven, over limit | 2 | Both overflow | Not expected to emit a graph |

There were no invented extra statements in these selected runs. This is observed
coverage, not a guarantee about arbitrary input. In particular, a single comparison
between two series remains one statement, while a date range is not split into
separate statements. The schema uses a variable-length statement list.

## Selected extraction design

[pipeline.py](pipeline.py), arm `refined`, imports frozen v1 utilities and changes
only the experiment's behavior:

1. Count economic propositions before allocating fields. Greetings, requests,
   questions without assertions and bare identifiers/dates may return `no_claims`.
   This corrects the previous zero-count-to-overflow path.
2. Select verbatim source spans. Deterministic edge-punctuation normalization
   preserves internal decimals, dates and negation; original text and offsets
   remain available. The selected arm does not apply the extra review arm's
   connective-prefix rewrite.
3. Ask focused questions for each statement's scope, type, negation, dates and
   subject. An omitted subject in a coordinated clause refers back to its source;
   logical negation differs from an affirmative decrease or denied causal link.
4. Classify premise group and relation together, with selected attributes available.
   An explicit OR-premise group differs from joint AND premises. A “reason for
   concluding” is not automatically a physical cause. Relations remain asserted,
   with `assessment_status: not_assessed`; no ASPIC+ validity proof is performed.

Limits remain six statements, twelve schema links, 240 source tokens, one incoming
premise group per conclusion and one disjunction group. Multiple independent
incoming arguments and arbitrary nested scope are not implemented. Non-overflow
graphs retain `partial` status because semantic completeness is not certified.

## Populating each native ClaimSpec

[ground_resolved.py](ground_resolved.py) is the selected edge-set workflow. Its
`frozen` arm reuses the v3 source/calculation prompts, not an entirely unchanged
pipeline. It adds source-context resolution, explicit-ID retrieval and narrowly
focused comparison-role checks. The alternate `targeted` arm additionally gives
the original argument and focus instructions to every question; it did not improve
the scored edge results and is retained as a comparison.

- Hypothetical, alternative and future statements keep their graph representation
  and are skipped for historical execution. An unresolved logical negation is not
  converted into the opposite comparison.
- Jev selects inherited subjects and complete date phrases from explicit source
  evidence. Each selected phrase records its original character offsets. A local
  renderer substitutes an anaphor or fills an omitted subject/date phrase using
  those selected words; it preserves the original statement and records the edits.
  Missing or ambiguous references stay unresolved.
- Actual RAG search and the trained active reranker run against the 1,000-series
  index. The search requests ten candidates; the production reranker scores at
  most its first five initial candidates. Missing explicitly named IDs anywhere
  in the resolved statement receive separate actual RAG lookups. No expected
  series from evaluation labels is injected.
- Jev first selects source fields; a second call sees those selected values and
  chooses the calculation. An uncertain comparison target gets a separate focused
  role question. Confidence thresholds are not simply lowered to improve coverage.
- The unchanged v4 layer helpers compile Jev's selections into existing production
  `ClaimSpec` / `VerificationCheck` types and separately evaluate static eligibility.
  They do not ask the regex grounder to supply Jev's answer. A parallel baseline
  runs the real existing grounder with exactly the same resolved query/candidates.

This staged use follows the provider's [System One API](https://docs.typesafe.ai/api/system-one)
and [Choice primitive](https://docs.typesafe.ai/primitives/choice). Each dependent
stage is an actual API call; choices within one request are not falsely described
as seeing each other's answers. Exact requests/responses, including failed
variants, are in the archive. Local merged responses are explicitly identified.

## Schema experiments and end-to-end results

| Schema workflow | Supported development statements | All development outcomes |
| --- | ---: | ---: |
| Initial per-statement v3 prompts | 29/33 | 43/47 |
| First retrieval/context/role repair | 30/33 | 44/47 |
| Complete context phrases + source splicing + all explicit IDs, selected | **33/33** | **47/47** |
| Existing grounder with selected workflow's same inputs | 32/33 | 46/47 |

The first attempted repair did not recognize IDs outside the conservative
single-claim helper's allowed positions and still struggled with token-boundary
confidence. The final variant uses complete date-phrase choices and retrieves
source-explicit uppercase catalog identifiers throughout the resolved statement,
while longer reviewed natural phrases suppress misleading identifier matches.

After schema selection, reserved results were **27/29 supported and 31/33 total**
for both Jev prompt arms, versus **24/29 supported and 28/33 total** for the current
grounder on the same inputs. No aligned annotated reference was incorrectly accepted
as an executable meaning in these runs. This does not certify unannotated original
statements, missing alignments or arbitrary populations/qualifiers.

The strict full-argument measure requires both the correct graph and every
annotated native-schema outcome. It is **30/30 development arguments**, but
**15/19 reserved ordinary arguments**, plus correct reserved overflow. Ten of those
49 ordinary arguments have no claims; do not mistake these easy no-op cases for
successful multi-claim grounding.

## Remaining failures and representative outputs

- Original ARG-023: “Consequently” was classified as causal on an edge that the
  reference treats as unspecified inference.
- Original ARG-040: the first selected run included “This caused” in a statement
  span. The repeat corrected that boundary but missed a different relationship.
- Reserved EDGE-020: a leading date is outside the clause span rather than inside
  it. The source date is retained as context and the native interpretation is
  constructed, but strict source alignment fails. This is not a lost-date claim.
- Reserved EDGE-027: the contrast link is missing.
- Reserved EDGE-030: “hence” is classified as causal rather than unspecified support.
- Reserved EDGE-047: “last month compared with the month before” remains unresolved
  by the reused single-claim temporal extractor; it abstains rather than inventing dates.

Actual saved outputs: [shared date](results/example-EDGE-026.json),
[shared subject](results/example-EDGE-044.json),
[one claim comparing two series](results/example-EDGE-045.json),
[three statements with OR premises](results/example-EDGE-040.json), and
[relative-date failure](results/example-EDGE-047.json).

Most new supported edge cases name series IDs explicitly. The raw
[inflation → unemployment example](results/example-ARG-006.json) still contains
an inflation metric abstention in this selected workflow. The supplementary
natural-language test is recorded in [NATURAL_METRICS.md](NATURAL_METRICS.md);
it must not be silently folded into these frozen scores.

## Reproduction and runtime

Use the existing locked Jev SDK environment at
`../jev-grounding-v2-2026-11-04` (`typesafe-sdk==0.7.5`, `jev-1.14.0`). From repo root:

```bash
uv run --project experiments/harel/jev-grounding-v2-2026-11-04 --locked python -m pytest experiments/harel/argument-decomposition-v2-2026-11-04/test_pipeline.py experiments/harel/argument-decomposition-v2-2026-11-04/test_context.py experiments/harel/argument-decomposition-v2-2026-11-04/test_metric_context.py -q
```

Eleven new offline checks pass, covering zero-claim behavior, exact context provenance,
ambiguous references, token limits, decimal/negation preservation and dataset shape.
The old twelve-test experiment is unchanged. These checks do not replace model
evaluation. Native schema compilation uses the separate locked `ml` environment.

`experiment.py --arm refined --cohort old|development|reserved --tag NEW-NAME`
creates a new immutable run directory. `ground_resolved.py --graphs GRAPH-TAG ...
--tag NEW-NAME` consumes actual predicted graphs, uses local RAG, and runs both
schema prompt arms. `evaluate_grounding.py --tag NAME` runs offline in `ml` and
refuses to overwrite its evaluation file. `package_results.py` verifies frozen
identities and packages evidence without provider calls. Extract archived `runs/`
to inspect the saved data; choose new names for new paid runs. Do not rebuild
golden labels during evaluation. The key is read locally from `.env` and excluded
from persisted evidence.

The two disposable experiment containers use the preserved isolated index copy,
read-only encoder cache and read-only trained-reranker mount from the
[prior RAG setup](../jev-grounding-v2-2026-11-04/RAG_RUNTIME.md). Production containers,
source index and model files are not modified. See [runtime lifecycle](runtime.json).
Token usage and the cost estimate for every attempted variant are recorded in
`results/summary.json`; estimates assume $0.042/million input tokens and free output,
not a verified billing statement. No commit or push is performed by this experiment.
