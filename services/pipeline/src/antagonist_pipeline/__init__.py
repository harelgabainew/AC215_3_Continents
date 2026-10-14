# TODO — Milestone 2
# Purpose: Metadata ingestion, preprocessing, and retrieval package for The Antagonist,
# plus the analysis-time FRED observation client imported by the API.
# Owner: Martin
#
# Eventual MS2 flow (D14: metadata only; observations are never stored):
#   FRED metadata API -> ingest -> clean -> metadata documents
#   -> embeddings -> Chroma -> top-K candidate series
#   At analysis time: ObservationClient -> FRED observations endpoint -> Observation[]
#
# Tasks:
# - Importing this package must not trigger acquisition or indexing (Guide §4.3).
