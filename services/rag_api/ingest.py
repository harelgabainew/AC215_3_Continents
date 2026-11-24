"""Build the pinned metadata index explicitly; numerical observations are never ingested."""

import logging
from time import perf_counter

from services.rag_api.catalog import IDS, RECORDS
from services.rag_api.chroma_store import COLLECTION, FredVectorStore
from services.rag_api.chunking import EXPECTED_CHUNKS, EXPECTED_IDS
from services.rag_api.logger import elapsed_ms, setup_logging

LOGGER = logging.getLogger(__name__)


def main():
    started = perf_counter()
    store = FredVectorStore()
    existing = set(store.collection.get(include=[])["ids"])
    if existing == EXPECTED_IDS:
        LOGGER.info(
            "ingest_reused",
            extra={"collection": COLLECTION, "series": len(IDS), "chunks": len(existing)},
        )
        return store
    if existing - EXPECTED_IDS:
        LOGGER.error(
            "ingest_unexpected_chunks", extra={"count": len(existing - EXPECTED_IDS)}
        )
        raise RuntimeError(
            "Index does not match the pinned catalog: unexpected chunks."
        )
    # This collection is tied to the metadata hash. Failed initial builds can resume;
    # the API requires the complete catalog before reporting ready.
    remaining = [
        record for record in RECORDS if not EXPECTED_CHUNKS[record["id"]] <= existing
    ]
    complete = len(IDS) - len(remaining)
    LOGGER.info(
        "ingest_started",
        extra={"collection": COLLECTION, "series": len(IDS), "remaining": len(remaining)},
    )
    for offset in range(0, len(remaining), 32):
        store.add(remaining[offset : offset + 32])
        LOGGER.info(
            "ingest_progress",
            extra={"indexed": min(complete + offset + 32, len(IDS)), "series": len(IDS)},
        )
    if set(store.collection.get(include=[])["ids"]) != EXPECTED_IDS:
        LOGGER.error("ingest_incomplete", extra={"collection": COLLECTION})
        raise RuntimeError("Index does not match the pinned catalog.")
    LOGGER.info(
        "ingest_completed",
        extra={"series": len(IDS), "duration_ms": elapsed_ms(started)},
    )
    return store


if __name__ == "__main__":
    setup_logging("ingest")
    main()
