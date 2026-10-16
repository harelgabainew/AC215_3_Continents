"""Build the pinned metadata index explicitly; numerical observations are never ingested."""

from services.rag_api.catalog import RECORDS, IDS
from services.rag_api.chroma_store import FredVectorStore


def main():
    store = FredVectorStore()
    existing = set(store.collection.get(include=[])["ids"])
    if existing == IDS:
        print(f"Reusing {len(IDS)} series; index unchanged.")
        return
    # This collection is tied to the metadata hash. Failed initial builds can resume;
    # the API requires the complete catalog before reporting ready.
    remaining = [record for record in RECORDS if record["id"] not in existing]
    for offset in range(0, len(remaining), 32):
        store.add(remaining[offset : offset + 32])
        print(
            f"Indexed {min(len(existing) + offset + 32, len(IDS))}/{len(IDS)} metadata records.",
            flush=True,
        )
    if set(store.collection.get(include=[])["ids"]) != IDS:
        raise RuntimeError("Index does not match the pinned catalog.")
    print(f"Ready: {len(IDS)} series indexed.")


if __name__ == "__main__":
    main()
