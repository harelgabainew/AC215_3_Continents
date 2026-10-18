# D18: Four-class verdict model, evaluated beside the verifier

**Superseded in part, October 18:** [D22](D22-active-reranking-and-model-retirement.md) removes both older classifiers and enables guarded candidate reranking. This dated decision remains history; deterministic calculations remain active.

2026-10-15. Harel clarified that the main learned prediction target must be the
verdict, not the selected series. Harel chose to keep the deterministic verifier
authoritative while evaluating the model. This supersedes the series-selector
target as the main modeling objective in D17 and the earlier milestone plan.
The existing selector remains an optional upstream helper.

The four model labels are SUPPORTED, REFUTED, NO_CONCLUSION and OUT_OF_SCOPE.
No conclusion means an interpretation or sufficient compatible evidence is
missing. Out of scope means the claim requires an unsupported capability, such
as causal inference or forecasting. Unknown wording alone is not proof that a
claim is out of scope. Operational failures still return HTTP 503.

The first baseline is a decision tree over structured claim, evidence-availability,
capability and arithmetic features. It receives neither the verifier's verdict
nor its explanation/reasons. It approximates a policy already implemented by
the verifier; it is not a learned natural-language inference model or evidence
that ML improves the exact calculations.

`claim_results[].verdict_model` records the prediction and artifact version in
shadow mode. `verdict`, `eligibility`, evidence and calculation remain the
deterministic result. The UI puts the model prediction in provenance, never in
place of the main verdict badge. There is no model-authoritative switch.

The small synthetic dataset, training, evaluation, portable inference and
Docker job are implemented. Independent human evaluation and team review remain
pending. See the [implementation and validation report](../milestones/ms2/verdict-model.md).
