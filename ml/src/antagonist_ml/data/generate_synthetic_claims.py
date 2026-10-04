# TODO — Milestone 2
# Purpose: Synthetic claim generation from approved snapshot records and logical forms.
# Owner: Harel; Martin reviews numerical/semantic audit
#
# Tasks:
# - Generate from real snapshot records + logical forms, never from an LLM inventing facts (Guide §5.4).
# - Each example keeps source snapshot, logical claim, expected series, temporal/operator fields, generator version, family ID (REQ-ML-001).
# - Re-execute every paraphrase/mutation through the verifier before labeling (REQ-ML-002).
# - Label origin = synthetic (REQ-ML-004).
