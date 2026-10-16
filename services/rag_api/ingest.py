"""Build the pinned metadata index explicitly; numerical observations are never ingested."""

from services.rag_api.catalog import RECORDS, IDS
from services.rag_api.chroma_store import FredVectorStore
from services.rag_api.chunking import EXPECTED_CHUNKS, EXPECTED_IDS


def main():
    store = FredVectorStore()
    existing = set(store.collection.get(include=[])["ids"])
    if existing == EXPECTED_IDS:
        print(f"Reusing {len(IDS)} series; index unchanged.")
        return store
    if existing - EXPECTED_IDS:
        raise RuntimeError(
            "Index does not match the pinned catalog: unexpected chunks."
        )
    # This collection is tied to the metadata hash. Failed initial builds can resume;
    # the API requires the complete catalog before reporting ready.
    remaining = [
        record for record in RECORDS if not EXPECTED_CHUNKS[record["id"]] <= existing
    ]
    complete = len(IDS) - len(remaining)
    for offset in range(0, len(remaining), 32):
        store.add(remaining[offset : offset + 32])
        print(
            f"Indexed {min(complete + offset + 32, len(IDS))}/{len(IDS)} series.",
            flush=True,
        )
    if set(store.collection.get(include=[])["ids"]) != EXPECTED_IDS:
        raise RuntimeError("Index does not match the pinned catalog.")
    print(f"Ready: {len(IDS)} series indexed.")
    return store


if __name__ == "__main__":
    main()
