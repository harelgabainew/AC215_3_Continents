"""Fill the Chroma database with the most popular FRED series.

Run from the repository root (or as the container command), with FRED_API_KEY set:
    python -m services.rag_api.ingest --limit 1000
Stop the search API first: two processes must not open the same database.
"""

import argparse

from services.rag_api.chroma_store import FredVectorStore
from services.rag_api.fred import get_popular_series


def main(argv: list[str] | None = None) -> FredVectorStore:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, default=1000, help="number of series (FRED allows 1-1000)")
    args = parser.parse_args(argv)

    series = get_popular_series(args.limit)
    print(f"Fetched {len(series)} series from FRED.")
    store = FredVectorStore()
    store.add(series)
    print(f"The database now holds {store.collection.count()} chunks.")
    return store  # the notebook keeps using it, so the model loads only once


if __name__ == "__main__":
    main()
