"""Cache the pinned embedding model: `python -m services.rag_api.prefetch_model`.

The Dockerfile's `cloudrun` stage runs this at build time so Cloud Run starts
offline. Loading through load_model() caches exactly the files the service reads.
"""

import logging

from services.rag_api.chroma_store import MODEL, REVISION, load_model
from services.rag_api.logger import setup_logging

LOGGER = logging.getLogger(__name__)


def main() -> None:
    setup_logging("prefetch_model")
    load_model()
    LOGGER.info("model_prefetched", extra={"model": MODEL, "revision": REVISION})


if __name__ == "__main__":
    main()
