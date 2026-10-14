# TODO — Milestone 2
# Purpose: Acquisition job: fetch catalog series **metadata**, clean it, and write it to the Chroma index.
# Owner: Martin
#
# Tasks:
# - Metadata only; no observations, raw files, normalized files, or manifests (D14).
# - A failed run raises an error rather than reporting success (REQ-DAT-006).
# - Idempotent re-runs: upsert by series ID (REQ-DAT-004).
