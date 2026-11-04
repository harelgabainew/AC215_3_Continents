# Grounding development cases

grounding_development.json has 30 developer-authored cases for the three reviewed
natural-language series, explicit IDs, quantity units and semantic traps.
Expected outputs are grounding slots or abstention, not numerical verdicts.

Run `scripts/evaluate_baseline.py --live-retrieval` with the API project's Python
to include the actual metadata search service. The evaluator intentionally uses
the retired MS2 parser from `tests/reference/`; it is a historical baseline,
not the production Jev path. Without that flag, candidates
are supplied as an oracle to isolate parser behavior. Reports disclose the mode.

This is a development regression set used while implementing rules, not a
held-out dataset or evidence that a trained model generalizes.
