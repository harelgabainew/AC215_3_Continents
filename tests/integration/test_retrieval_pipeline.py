# TODO — Milestone 2
# Purpose: Integration test for snapshot -> documents -> embeddings -> Chroma -> retrieval.
# Owner: Martin; Pam reviews
#
# Comments only; contains no tests yet, so pytest collects nothing from this file.
#
# Tasks:
# - A real query retrieves context from the built Chroma collection with series, snapshot, score type, and embedding revision (AT-04).
# - Re-running indexing does not duplicate records (REQ-DAT-004, AT-03).
# - Embedding revision/dimension mismatch fails instead of continuing (REQ-RET-004, AT-11).
