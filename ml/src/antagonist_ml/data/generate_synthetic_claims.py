# TODO — Milestone 2
# Purpose: Synthetic claim generation from real FRED observations and logical forms.
# Owner: Harel; Martin reviews numerical/semantic audit
#
# Tasks:
# - Generate from real observations fetched through the RAG API (GET /data or services.rag_api.fred.get_data) + logical forms, never from an LLM inventing facts (Guide §5.4).
# - No local observation store exists (D14): each example stores the source values and their retrieval time, plus logical claim,
#   expected series, temporal/operator fields, generator version, family ID (REQ-ML-001).
# - Re-execute every paraphrase/mutation through the verifier before labeling (REQ-ML-002); re-check value-dependent labels before final reporting.
# - Label origin = synthetic (REQ-ML-004).
