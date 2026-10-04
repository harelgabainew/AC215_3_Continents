# TODO — Milestone 2
# Purpose: Data ingestion, preprocessing, versioning, and retrieval package for The Antagonist.
# Owner: Martin
#
# Eventual MS2 flow:
#   FRED API -> ingest -> normalize -> version snapshot -> metadata documents
#   -> embeddings -> Chroma -> top-K candidate series
#
# Tasks:
# - Importing this package must not trigger acquisition or indexing (Guide §4.3).
# 