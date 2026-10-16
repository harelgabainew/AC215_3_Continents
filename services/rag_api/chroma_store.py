from pathlib import Path

import chromadb
import torch
from sentence_transformers import SentenceTransformer

from services.rag_api.cleaning import clean_notes
from services.rag_api.catalog import FINGERPRINT, IDS, ALIASES

MODEL = "google/embeddinggemma-2"
REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
NOTES_MAX_WORDS = 150
INDEX_METADATA = {
    "embedding_revision": REVISION,
    "document_version": "title-fields-notes150-v1",
    "catalog_fingerprint": FINGERPRINT,
}
COLLECTION = f"fred_series_{FINGERPRINT[:16]}"


def build_document(item: dict[str, object]) -> str:
    fields = [
        f"Units: {item['units']}." if item.get("units") else "",
        f"Frequency: {item['frequency']}." if item.get("frequency") else "",
        f"{item['seasonal_adjustment']}." if item.get("seasonal_adjustment") else "",
        " ".join(clean_notes(str(item.get("notes") or "")).split()[:NOTES_MAX_WORDS]),
    ]
    return f"title: {item['title']} | text: " + " ".join(
        field for field in fields if field
    )


class FredVectorStore:
    def __init__(self, path: str | Path = Path(__file__).parent / "chroma") -> None:
        # Without these two settings the model also loads its unused vision and audio
        # weights (744M instead of 271M parameters) and runs in bfloat16.
        self.model = SentenceTransformer(
            MODEL,
            revision=REVISION,
            config_kwargs={"vision_config": None, "audio_config": None},
            model_kwargs={"torch_dtype": torch.float32},
        )
        self.collection = chromadb.PersistentClient(
            path=str(path)
        ).get_or_create_collection(
            name=COLLECTION,
            configuration={"hnsw": {"space": "cosine"}},
            metadata=INDEX_METADATA,
        )
        if self.collection.metadata != INDEX_METADATA:
            raise RuntimeError(
                "Incompatible index metadata; use a fresh index for this embedding revision."
            )

    def add(self, series: list[dict[str, object]]) -> None:
        documents = [build_document(item) for item in series]
        self.collection.upsert(
            ids=[str(item["id"]) for item in series],
            documents=documents,
            metadatas=[
                {
                    key: str(item[key])
                    for key in ("title", "units", "frequency", "seasonal_adjustment")
                    if item.get(key) is not None
                }
                for item in series
            ],
            embeddings=self.model.encode(documents, show_progress_bar=True),
        )

    def semantic_search(self, text: str, top_k: int = 5):
        count = self.collection.count()
        if not count:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }
        return self.collection.query(
            query_embeddings=self.model.encode_query([text]),
            n_results=min(top_k, count),
        )

    def search(self, text: str, top_k: int = 5):
        words = text.strip().split()
        token = (
            words[1] if words[0].lower() == "the" and len(words) > 1 else words[0]
        ).upper()
        if token in IDS:
            records = self.collection.get(
                ids=[token], include=["documents", "metadatas"]
            )
            return {
                "ids": [records["ids"]],
                "documents": [records["documents"]],
                "metadatas": [records["metadatas"]],
                "distances": [[0.0] * len(records["ids"])],
                "match_type": "exact_id",
            }
        count = self.collection.count()
        if count == 0:
            return {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }
        embedding = self.model.encode_query([text])
        results = self.collection.query(
            query_embeddings=embedding, n_results=min(top_k, count)
        )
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
        exact = self.collection.get(ids=[alias_id], include=["documents", "metadatas"])
        if not exact["ids"]:
            return results
        keep = [
            i for i, series_id in enumerate(results["ids"][0]) if series_id != alias_id
        ][: top_k - 1]
        combined = {
            key: [[exact[key][0]] + [results[key][0][i] for i in keep]]
            for key in ("ids", "documents", "metadatas")
        }
        combined["distances"] = [[0.0] + [results["distances"][0][i] for i in keep]]
        combined["match_types"] = [["reviewed_alias"] + ["semantic"] * len(keep)]
        return combined
