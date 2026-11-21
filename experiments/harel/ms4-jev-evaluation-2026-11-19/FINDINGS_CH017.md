# CH017: supported facts, conservative relationship block

**Observed local live run, November 19, 2026. Investigation only; no production or label changes.**

The routing mismatch is real against the frozen expectation, but it is not evidence that the factual gate or ERE mapper violated their current contract. The gate correctly refused to advance a graph containing an extraction uncertainty. A narrower upstream issue is worth testing: an unused connective answer appears to add uncertainty that blocks an otherwise correctly extracted relationship.

## Observed evidence

Source: [live-v1/report.json](results/live-v1/report.json), case `MS4-CH-017`.

- Request ID: `64c03dc173c044b8ae53f6c687da980f`.
- Analysis ID: `65573afe-73d0-4452-992b-64c4331922ad`.
- Input: `Inflation fell from January 2020 to January 2021; therefore, UNRATE rose from March 2020 to March 2021.`
- The two statement spans, attributes, and `C1 -> C2` asserted-inference link match the frozen annotations. Coverage reports `model_assessment=complete`.
- The graph has `status=partial` and exactly one uncertainty: `joint_relation_C1:marker`.
- Both statements are `verified`, `in_scope`, and `SUPPORTED`. Both typed interpretations and both independent arithmetic audits pass.
- Relationship L1 returns `gate=unresolved`, `ere_status=blocked`, and `assessment_status=not_assessed`; no ERE request is emitted.
- The frozen expectation was `gate=passed`, `ere_status=unsupported`, so the case retains the recorded `annotated_relationship_outcome` failure. No score or reference was rewritten.

## Why the gate behaved this way

[`argument_gate.py`](../../../services/api/src/antagonist_api/orchestration/argument_gate.py) checks for unsupported relationship structures, then checks coverage, **any graph uncertainty**, and unresolved subject/date context before considering factual verdicts. A nonempty uncertainty list therefore yields `unresolved` even when both required facts are supported. That maps to ERE `blocked`.

[`ere_adapter.py`](../../../services/api/src/antagonist_api/orchestration/ere_adapter.py) enriches only passed gates, so the metric eligibility mapper is never reached. If the gate had passed, ordinary year-over-year inflation with alternative CPI readings would not satisfy the current explicit monthly CPIAUCSL percentage-change ERE profile. The expected unsupported state described that later branch but assumed extraction would carry no uncertainty.

The runtime behavior is conservative and consistent with the current gate contract. Removing the gate's uncertainty protection to make this case pass would not be justified.

## Narrow upstream candidate

[`argument_extraction.py`](../../../ml/src/antagonist_ml/inference/argument_extraction.py) calls `ask()` for every statement's incoming relation and marker. `ask()` unconditionally appends `tag:question` for every selected answer with probability below 0.65.

[`argument_prompts.py`](../../../ml/src/antagonist_ml/inference/argument_prompts.py), `envelope()`, ignores the marker whenever the same target's incoming `link` answer is `none`; it also skips unresolved incoming links, but records a separate unresolved-link uncertainty. The observed graph has no incoming link to C1 and has no `C1:unresolved incoming link` entry. The surviving `joint_relation_C1:marker` warning therefore appears to concern a question whose answer did not contribute an incoming link to the final graph.

This is an inference from source behavior and the saved structured response. The response does not preserve the raw C1 relation answer or exact probability, so it is not a raw-provider replay proof.

A safe experimental candidate is to omit **only** a low-confidence marker warning when that target's link choice is `none`. Preserve low-confidence link-choice warnings, all uncertainties for real or unresolved links, coverage warnings, and every other existing gate rule. Such a candidate needs focused negative tests and fresh live evaluation before any system promotion.

## Classification and evaluation consequence

- **Factual calculation defect:** not observed in this case.
- **ERE service or metric mapper defect:** not observed; the mapper was not reached.
- **Gate contract violation:** not observed; the gate followed its uncertainty rule.
- **Upstream uncertainty relevance issue:** plausible, narrow candidate supported by code inspection and response metadata.
- **Annotation limitation:** the fixed passed/unsupported expectation overconstrains an output that legitimately abstains under the current uncertainty policy. It remains useful as the desired end-to-end behavior for this clear authored argument, but its failure must be reported as an uncertainty-driven routing mismatch, not proof of unsafe ERE routing.

The current graph scorer compares statements, links and disjunction; it does not include `status`, coverage or uncertainties in its exactness check. Consequently, ?graph annotations matched? does not mean ?extraction fully ready for factual relationship gating.? Future reports should display graph uncertainty separately rather than silently equating those measures.

Keep frozen v1 and its live result unchanged. Review any candidate with cases where an actual link, connective, premise grouping, or coverage is uncertain; those must remain blocked. Obtain independently reviewed challenge data before claiming general accuracy or promoting a confidence-policy change.

## Fresh repeat, unchanged application

The [second live request](results/repeat-v2/report.json) for CH017 has no graph
uncertainties and returns `gate=passed`, `ere_status=unsupported`. Both individual
facts remain supported. This confirms observed variability across two requests,
not a successful code fix or a reliability estimate. The original unresolved
result remains in the first run's 32-case denominator.
