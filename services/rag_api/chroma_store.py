from pathlib import Path

import chromadb
import torch
from sentence_transformers import SentenceTransformer

from services.rag_api.cleaning import clean_notes

MODEL = "google/embeddinggemma-2"
REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
NOTES_MAX_WORDS = 150


def build_document(item: dict[str, object]) -> str:
    fields = [
        f"Units: {item['units']}." if item.get("units") else "",
        f"Frequency: {item['frequency']}." if item.get("frequency") else "",
        f"{item['seasonal_adjustment']}." if item.get("seasonal_adjustment") else "",
        " ".join(clean_notes(str(item.get("notes") or "")).split()[:NOTES_MAX_WORDS]),
    ]
    return f"title: {item['title']} | text: " + " ".join(field for field in fields if field)


class FredVectorStore:
    # Default: <repository root>/data/chroma (also /app/data/chroma in the container).
    def __init__(self, path: str | Path = Path(__file__).parents[2] / "data" / "chroma") -> None:
        # Without these two settings the model also loads its unused vision and audio
        # weights (744M instead of 271M parameters) and runs in bfloat16.
        self.model = SentenceTransformer(
            MODEL,
            revision=REVISION,
            config_kwargs={"vision_config": None, "audio_config": None},
            model_kwargs={"torch_dtype": torch.float32},
        )
        self.collection = chromadb.PersistentClient(path=str(path)).get_or_create_collection(
            name="fred_series_embeddinggemma2",
            configuration={"hnsw": {"space": "cosine"}},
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

    def search(self, text: str, top_k: int = 5):
        embedding = self.model.encode_query([text])
        return self.collection.query(query_embeddings=embedding, n_results=top_k)
