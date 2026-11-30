import hashlib
import json
import logging
import os
from pathlib import Path
from urllib.parse import urlsplit

import chromadb
import torch
from sentence_transformers import SentenceTransformer

from configs.series_identifiers import explicit_series_mentions
from services.rag_api.catalog import ALIASES, FINGERPRINT, IDS
from services.rag_api.chunking import DOCUMENT_VERSION, POLICY, build_chunks

MODEL = "google/embeddinggemma-2"
REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
INDEX_METADATA = {
    "embedding_revision": REVISION,
    "document_version": DOCUMENT_VERSION,
    "catalog_fingerprint": FINGERPRINT,
    "chunking_fingerprint": hashlib.sha256(
        json.dumps(POLICY, sort_keys=True).encode()
    ).hexdigest(),
}
# Policy and encoder changes get a separate collection; preserve old indexes.
INDEX_HASH = hashlib.sha256(
    json.dumps(INDEX_METADATA, sort_keys=True).encode()
).hexdigest()
COLLECTION = f"fred_series_{FINGERPRINT[:16]}_{INDEX_HASH[:16]}"
LOGGER = logging.getLogger(__name__)


def make_client(path: str | Path, url: str | None = None):
    """Chroma server at CHROMA_URL (e.g. http://chroma:8000); embedded at path if unset."""
    url = url or os.environ.get("CHROMA_URL")
    if not url:
        LOGGER.info("chroma_client", extra={"mode": "embedded", "path": str(path)})
        return chromadb.PersistentClient(path=str(path))
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise ValueError(f"CHROMA_URL must be http(s)://host[:port], got {url!r}")
    ssl = parts.scheme == "https"
    port = parts.port or (443 if ssl else 80)
    LOGGER.info(
        "chroma_client",
        extra={"mode": "server", "host": parts.hostname, "port": port, "ssl": ssl},
    )
    return chromadb.HttpClient(host=parts.hostname, port=port, ssl=ssl)


def load_model() -> SentenceTransformer:
    """The pinned text-only CPU encoder; prefetch_model caches the same files."""
    return SentenceTransformer(
        MODEL,
        revision=REVISION,
        config_kwargs={"vision_config": None, "audio_config": None},
        model_kwargs={"torch_dtype": torch.float32},
    )


class FredVectorStore:
    def __init__(
        self,
        path: str | Path = Path(__file__).parent / "chroma",
        url: str | None = None,
    ) -> None:
        self.model = load_model()
        self.collection = make_client(path, url).get_or_create_collection(
            name=COLLECTION,
            configuration={"hnsw": {"space": "cosine"}},
            metadata=INDEX_METADATA,
        )
        if self.collection.metadata != INDEX_METADATA:
            raise RuntimeError("Incompatible index metadata; build a fresh index.")

    def add(self, series: list[dict[str, object]]) -> None:
        if not series:
            return
        ids, documents, metadatas = [], [], []
        for item in series:
            metadata = {
                key: str(item[key])
                for key in ("title", "units", "frequency", "seasonal_adjustment")
                if item.get(key) is not None
            }
            for number, chunk in enumerate(build_chunks(item)):
                ids.append(f"{item['id']}#{number}")
                documents.append(chunk)
                metadatas.append({"series_id": str(item["id"]), **metadata})
        embeddings = self.model.encode(documents, show_progress_bar=True)
        # Encode before changing storage. Interrupted writes are repaired by ingestion.
        self.collection.delete(
            where={"series_id": {"$in": [str(item["id"]) for item in series]}}
        )
        self.collection.add(
            ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings
        )

    def semantic_search(self, text: str, top_k: int = 5) -> list[dict]:
        """Return distinct series, each represented by its closest metadata chunk."""
        total = self.collection.count()
        if total == 0:
            return []
        embedding = self.model.encode_query([text])
        n_results = top_k * 4
        while True:
            results = self.collection.query(
                query_embeddings=embedding, n_results=min(n_results, total)
            )
            best = {}
            for chunk_id, document, metadata, distance in zip(
                results["ids"][0],
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                best.setdefault(
                    metadata["series_id"],
                    {
                        "id": metadata["series_id"],
                        "chunk_id": chunk_id,
                        "document": document,
                        "metadata": metadata,
                        "distance": distance,
                        "match_type": "semantic",
                    },
                )
            if len(best) >= top_k or n_results >= total:
                return list(best.values())[:top_k]
            n_results *= 2

    def exact_series(self, series_id: str, match_type: str) -> list[dict]:
        # Every chunk repeats the metadata header. Use the first for a rule match.
        records = self.collection.get(
            ids=[f"{series_id}#0"], include=["documents", "metadatas"]
        )
        if not records["ids"]:
            return []
        return [
            {
                "id": series_id,
                "chunk_id": records["ids"][0],
                "document": records["documents"][0],
                "metadata": records["metadatas"][0],
                "distance": 0.0,
                "match_type": match_type,
            }
        ]

    def search(self, text: str, top_k: int = 5) -> list[dict]:
        words = text.strip().split()
        if not words:
            return []
        mentions = explicit_series_mentions(text, IDS)
        if mentions and mentions[0]["kind"] == "leading_id":
            return self.exact_series(mentions[0]["series_id"], "exact_id")
        results = self.semantic_search(text, top_k)
        normalized = " ".join(text.lower().split()).removeprefix("the ")
        alias_id = next(
            (
                series_id
                for alias, series_id in ALIASES.items()
                if normalized.startswith(alias + " ")
            ),
            None,
        )
        if not alias_id:
            return results
        exact = self.exact_series(alias_id, "reviewed_alias")
        return (
            (exact + [row for row in results if row["id"] != alias_id])[:top_k]
            if exact
            else results
        )
