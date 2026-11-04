"""Cumulative ablations; only development outcomes may inform later revisions."""
ARM = "literals"
SEQUENTIAL = False
FIELD_THRESHOLDS = {}
ARMS = ("literals", "calculation", "precision", "series")

def enabled(feature):
    return ARMS.index(ARM) >= ARMS.index(feature)
