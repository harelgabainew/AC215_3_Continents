# TODO — Milestone 2
# Purpose: SeriesRetriever: query the built Chroma index for top-K candidate series.
# Owner: Martin; Harel reviews
#
# Tasks:
# - SeriesRetriever.retrieve(text, snapshot_id, top_k) -> SeriesCandidate[] (SRS §6.3).
# - Return scores with score type and provenance; a score is not a truth probability (REQ-RET-003).
# - Save at least one genuine query->context artifact with logs (MS2-013).
# - Serves as Baseline A for evaluation (Guide §5.2).
