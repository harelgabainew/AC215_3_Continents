# Frozen Phase 3 development and reserved inputs

Frozen November 30, 2026, before the preparation implementation. The manifest
pins bytes, including UTF-8 and line endings; do not regenerate it during tuning.

- `development-inputs.json`: 24 real official excerpts in raw and explicitly
  supplied source-context variants (48 inputs), plus 10 authored boundary controls.
- `development-expectations.json`: separate analyst annotations. These are
  proposed interpretations, not independently reviewed gold answers or numerical
  verdicts. They must never enter inference or repair prompts.
- `reserved-inputs.json`: six materially different authored inputs reserved before
  tuning. They are not independently authored, blind or sufficient for acceptance.
  Freeze implementation before their final evaluation.

Record code/model/catalog versions, supplied context, reference date, evidence
vintage, actual retrieval, interpretations, questions, required observations,
receipts, latency and cumulative usage. Compare the same input/context under both
routes; do not mix raw and context-assisted readiness. Report wrong definitions,
lost predicates, literal/ownership errors and unnecessary questions alongside
readiness. A clear false assertion should reach the verifier and be refuted.
Unsupported operations and genuinely incomplete inputs can correctly abstain.

Historical saved Jev responses and current metadata retrieval are documented in
the MS4 diagnosis. They are not a fresh production-path baseline. Live runs need
the existing authorized budgets and must report skipped/budget-blocked cases.
No production module may import this directory or its annotations.
