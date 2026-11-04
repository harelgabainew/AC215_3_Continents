# MS3 argument decomposition and asserted inference

**Proposed experiment plan · November 4, 2026.** Harel requested planning before
further experiments. No extractor, shared schema, logical evaluator or production
integration is implemented by this document. The [single-claim checkpoint](../SINGLE_CLAIM_BASELINE.md)
is frozen. This develops section 5 of the [active MS3 plan](../../../docs/milestones/ms3/PLAN_ms3_v2.md)
without replacing its broader engineering, ERE or cloud scope.

## Goal and division of responsibility

Take an argument, preserve its individual statements and the reasoning asserted
between them, then prepare each eligible historical statement for the existing
single-claim grounding/schema workflow. A separate component later acquires FRED
observations and verifies each numerical assertion. A separate link assessment
considers whether the asserted inference has an applicable rule and evidence.

For `inflation rose ...; therefore unemployment rose ...`, we need two statement
records and one directed inference record. Neither the connective nor two
supported numerical statements establishes the inference's validity.

The immediate experiment stops at faithful extraction, graph validation and a
per-statement grounding handoff. It must not judge economic causation, select an
ERE model, fetch FRED histories, implement a full reasoner or tune the frozen
single-claim adapters.

## How the paper informs the design

Modgil and Prakken's 2014 [ASPIC+ tutorial](https://journals.sagepub.com/doi/10.1080/19462166.2013.869766)
distinguishes premises, strict and defeasible inference rules, and attacks on
ordinary premises, defeasible conclusions or defeasible inference steps. Sections
3.2–3.3 define those structures; section 4 explains the application-specific
choices needed to instantiate them. It supplies a framework, not economic causal
rules or a natural-language extraction algorithm. The university's
[author manuscript](https://research-portal.uu.nl/ws/files/6251168/ASPICtutorial.pdf)
has the same DOI.

Our proposed application borrows that separation. It is **ASPIC+-inspired**, not
an implementation claiming its formal acceptability or consistency guarantees.
We do not need preference orderings, complete/preferred/stable extensions, or
exhaustive defeat computation for the first MS3 extraction experiment.

## What “logical operator” means here

Keep these concepts distinct in the representation:

| Concept | Proposed representation and behavior |
| --- | --- |
| A numerical comparison inside a claim | Existing `VerificationCheck`: for example `higher`, `below`, or a percentage change. It does not connect arguments. |
| Boolean grouping | An expression over statement IDs: conjunction, disjunction or negation. Grouping alone does not express a causal or evidential link. |
| The speaker's inference | A directed link from one or more premise IDs to a conclusion ID, with the original connective and source spans. |
| A rule that would justify the inference | A separately matched, versioned rule with conditions, evidence requirements and a strict/defeasible designation. Initially absent unless independently established. |

`P therefore Q` records an asserted inference from P to Q. Do not equate it with
the truth table of material implication, which would not answer whether the
speaker's reasoning is justified. `Therefore` alone does not establish that the
speaker intended a causal mechanism: record `inference_kind: unspecified` unless
the wording or explicit context supports a more specific interpretation.
`P caused Q` explicitly asserts a causal relation; the relation is still unassessed.

Do not automatically label every economic inference `defeasible`: that label
belongs to a reviewed rule, not merely to a connective. A missing bridge between
premise and conclusion remains a missing justification. A suggested assumption,
if later proposed, must be labeled as a system suggestion rather than user text.

## Proposed extraction envelope

An `ExtractedArgument` wraps statements and links; it does not overload the
existing `ClaimSpec` with an entire argument. Its proposed minimum fields are:

| Record | Fields and invariant |
| --- | --- |
| Argument | Schema/prompt/provider versions; echoed submitted text; shared time context; extraction status. |
| Statement | Stable request-local ID; exact source spans; verbatim text; assertion mode; statement type; separate normalized reading and unresolved fields. |
| Grounding handoff | Statement ID; source/context references; pending/succeeded/unsupported/failed status; nullable existing `ClaimSpec`. Successful objects use the statement's unique `claim_id`. |
| Asserted link | Stable ID; premise IDs/grouping; conclusion ID; source connective/spans; asserted relation kind and polarity; unresolved ambiguities. |
| Coverage | Processed/unhandled content spans, omissions, reasons and limit/partial status. Provider confidence alone cannot establish completeness. |
| Later link assessment | Link ID; matched rule ID or null; premise-result references; evidence references; assessment status and missing justification. |

Roles are link-relative: an intermediate statement may be the conclusion of one
link and a premise of another. Preserve shared premises, repeated mentions and
branching; do not assume the argument is a simple list or force a tree.

The existing request validator trims outer whitespace. Span coordinates must be
half-open Unicode code-point offsets into the exact server-echoed `submitted_text`.
Validate `submitted_text[start:end] == quote`; retain distinct editor text and
convert offsets deliberately for JavaScript. No normalization before span checks.

### Worked example: proposed shape, not a model result

```json
{
  "schema_version": "argument-extraction-draft-0.1",
  "submitted_text": "Inflation rose between January 2020 and January 2021; therefore, unemployment rose between March 2020 and March 2021.",
  "statements": [
    {
      "id": "C1",
      "text": "Inflation rose between January 2020 and January 2021",
      "source_spans": [{"start": 0, "end": 52}],
      "assertion_mode": "asserted",
      "statement_type": "historical_numeric",
      "grounding": {"status": "pending", "claim_spec": null}
    },
    {
      "id": "C2",
      "text": "unemployment rose between March 2020 and March 2021",
      "source_spans": [{"start": 65, "end": 116}],
      "assertion_mode": "asserted",
      "statement_type": "historical_numeric",
      "grounding": {"status": "pending", "claim_spec": null}
    }
  ],
  "links": [
    {
      "id": "L1",
      "premise_ids": ["C1"],
      "premise_combination": "all_of",
      "conclusion_id": "C2",
      "relation": "asserted_inference",
      "inference_kind": "unspecified",
      "polarity": "positive",
      "connective": {"text": "therefore", "start": 54, "end": 63}
    }
  ],
  "link_assessments": [
    {"link_id": "L1", "status": "not_assessed", "matched_rule_id": null}
  ]
}
```

This excerpt omits the time-context, provenance and coverage records for brevity;
it is not the full executable contract. No FRED series is silently assigned to
the ambiguous word `inflation`. Its definition, transformation and any alternatives
are resolved and recorded by the separate grounding stage.

Later, C1 and C2 each receive their own `ClaimSpec` and independent verification
result. Even if both results are `SUPPORTED`, L1 can remain `needs_justification`.
If causal wording is explicit, its causal assessment can remain `not_established`.
A refuted premise weakens this presented inference without automatically refuting
the conclusion. Failed grounding of one statement must not erase the other one.

## Proposed experiment stages

1. **Freeze examples and graph expectations.** Define statement boundaries,
   source references, asserted versus hypothetical scope, links, direction and
   grouping before provider predictions. Include faithful unresolved outputs.
2. **Diagnose link extraction with supplied clauses.** Give Jev reviewed clause
   candidates and request stable-ID relation choices. This isolates relation
   understanding; supplied spans are oracle input and must never be advertised as
   end-to-end extraction performance.
3. **Test actual clause extraction.** Generate bounded candidate spans from the
   original text, then let Jev select boundaries and roles. Candidate generation
   is a recall bottleneck; measure missing candidates separately from wrong model
   choices. Sentence splitting alone is insufficient.
4. **Resolve local references.** Preserve shared dates and phrases such as `this
   increase` with links to their explicit antecedents. Any normalized standalone
   subquery must cite where each inherited field came from. Unclear antecedents
   remain unresolved; do not invent dates or turn a price level into inflation.
5. **Extract asserted links using the selected statement IDs.** A later actual
   call sees the completed statement set. Prefer options spelling out the full
   directed relation, such as `C1 is offered as a reason for C2`, over independent
   first/second-operand questions. Allow no link and unresolved direction; never
   force one inference simply because two statements exist.
6. **Validate and hand off.** Check spans, IDs, grouping and coverage in code;
   pass eligible atomic statements to the frozen grounding adapter. Report
   extraction, native schema construction and execution eligibility independently.

Jev's Choice API selects among supplied options; it cannot recover an absent
candidate. If bounded candidate extraction fails, record that failure and compare
a suitable structured-text extractor in a separately planned arm. Do not change
provider or add another dependency silently. This document records planning only;
it does not start a new experiment run.

Start with two statements and one link, then joint premises, chains and shared
premises. The active MS3 plan proposes at most six substantive statements, twelve
links and 8,000 characters. Those are outer bounds, not measured capabilities.
Provider candidate/token limits also apply; exceedance must return partial
coverage/overflow, never silent truncation. Decide windowing and candidate caps
before claiming support for the full character limit.

## Cases that must remain distinct

| Input shape | Required extraction behavior |
| --- | --- |
| `P and Q` | Two assertions, no invented inference. The `and` inside `January and June` does not create two claims. |
| `P, therefore Q` / `Q because P` | Same directed premise/conclusion structure despite reversed source order. |
| `P and R, therefore Q` | Preserve jointly offered premises; do not invent independent sufficiency of P or R. |
| `P therefore Q therefore R` | Q is both an intermediate conclusion and a premise. |
| `If P, then Q` | Preserve conditional scope. Do not assert P and Q as historical facts merely because they appear as clauses. |
| `P or Q`, `not P`, `Q not because P` | Preserve disjunction, negation and relation polarity. Unsupported logical evaluation must not discard their wording. |
| `P, but Q` | Preserve contrast; do not automatically declare a contradiction or logical attack. |
| Repetition, cycles, missing dates, overflow | Preserve mentions/context and report an assessment limit or unresolved coverage. |

The first experiment need not evaluate conditionals, cycles or arbitrary Boolean
formulas. It must identify or retain their unsupported scope rather than emitting
a misleading fully grounded list of independent assertions.

## Rule assessment after extraction

Use the active plan's proposed `configs/argument_rules.yaml` when that later
stage is implemented. A reviewed entry needs an ID/version, permitted claim
shapes, premise grouping, required metric/unit/date alignment, conditions,
evidence requirements, rule strength and unsupported cases.

An initial strict example could be transitivity of exact comparisons of the same
metric, transform, units and compatible observation identities. The conditions
must be checked before applying it. This is a proposed rule, not enabled code.

An economic causal link has no default rule such as `inflation rises =>
unemployment rises`. Preserve its missing bridge or explicit stated mechanism.
Later ERE predictive evidence may inform a separately labeled assessment; improved
forecasting alone does not establish that one historical change caused another.
Jev's confidence is extraction confidence, not the probability that the inference
is valid. Do not compute a truth percentage for the whole argument.

## Evaluation and decision gate

Propose 48 short arguments covering six families: conjunction versus inference;
causal versus unspecified links; reversed wording and explicit references;
joint/chain/shared premises; negation/conditional/contrast; and incomplete or
overflow cases. Use 24 development and 24 frozen evaluation examples with distinct
wording templates. These would be authored test cases, not a natural-user sample.
Have the reference annotations reviewed before scoring where feasible; do not
claim an independent review that has not occurred.

Measure statement precision/recall, exact source-span validity, entity/date/amount
preservation, directed-link precision/recall, joint-premise grouping, assertion
scope, whole-graph exactness, invented links, omissions/coverage, latency and cost.
Score relations only after matching predicted statements to references; unstable
IDs must not hide a direction error. Report oracle-clause and end-to-end results
separately. Evaluate handoff with reference atomic inputs as well as extracted
inputs to distinguish downstream grounder limitations from decomposition errors.

Proposed gate, for discussion: every emitted span/reference valid; no invented
facts or causal links on designated negative controls; at least 95% statement
precision/recall and 90% graph exactness on the frozen evaluation set. With only
24 examples the latter means at least 22 exact graphs and is a smoke gate, not
proof of broad reliability. Keep partial/unresolved cases in the denominator.
Do not modify labels or lower the gate after inspecting predictions.

## Repository placement

First implement only in a new sibling experiment directory under
`experiments/harel/`, importing frozen helpers where necessary. Keep this plan
and previous experiment evidence intact. No provider calls or application edits
were made while preparing it.

After an explicit integration step, the existing MS3 proposal maps work to:

| Location | Responsibility |
| --- | --- |
| `packages/contracts/src/antagonist_contracts/models.py` | New argument envelope and link/assessment contracts, alongside existing single-claim contracts. |
| `services/api/src/antagonist_api/discussion/claim_extraction.py` | Extractor boundary, spans and coverage; currently a placeholder. |
| New `discussion/extraction_providers.py` | Chosen provider adapter and versioned prompts. |
| `discussion/claim_deduplication.py` | Repeated-mention grouping without losing provenance; currently a placeholder. |
| New `discussion/claim_grounding.py` | Per-statement handoff to existing grounding and schema validation. |
| `discussion/claim_relationships.py` | Asserted links versus separate rule assessments; currently a placeholder. |
| `discussion/evidence_graph.py` | IDs linking statements, inferences and evidence; no graph database required. |
| New `orchestration/discussion_pipeline.py` | Shared context, unique IDs, independent subclaim outcomes and partial failures. |

The live orchestration is `orchestration/analysis_pipeline.py`. Do not concatenate
independent `analyze()` responses, which allocate their own context/analysis IDs
and default `claim-1`. A future discussion pipeline needs one parent context and
explicit per-statement identities. The frontend currently expects one claim;
multi-claim display and regenerated contracts remain a later integration task.

## Recommended next action

Agree on the small envelope and the distinction between an asserted inference
and an assessed rule. Then implement and test two-clause extraction plus one
directed link before expanding to chains or an inference evaluator. The current
single-claim tuning remains deferred throughout that experiment.
