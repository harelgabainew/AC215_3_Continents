from pathlib import Path

import chromadb
import torch
from chromadb.api.types import QueryResult
from sentence_transformers import SentenceTransformer

MODEL = "google/embeddinggemma-2"
REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"


class FredVectorStore:
    def __init__(self, path: str | Path = Path(__file__).parent.parent / "chroma") -> None:
        self.model = SentenceTransformer(
            MODEL,
            revision=REVISION,
            device="cpu",
            config_kwargs={"vision_config": None, "audio_config": None},
            model_kwargs={"torch_dtype": torch.float32},
        )
        self.collection = chromadb.PersistentClient(path=str(path)).get_or_create_collection(
            name="fred_series_embeddinggemma2",
            metadata={"model": MODEL, "revision": REVISION},
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine"}},
        )

    def add(self, series: list[dict[str, object]]) -> None:
        documents = [
            f"title: {item['title']} | text: {item.get('notes', '')}" for item in series
        ]
        metadatas = [
            {
                key: str(item[key])
                for key in ("title", "units", "frequency", "seasonal_adjustment")
                if item.get(key) is not None
            }
            for item in series
        ]
        embeddings = self.model.encode(
            documents, prompt="", batch_size=8, normalize_embeddings=True
        )
        self.collection.upsert(
            ids=[str(item["id"]) for item in series],
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )

    def search(self, text: str, top_k: int = 5) -> QueryResult:
        embedding = self.model.encode_query([text], normalize_embeddings=True)
        return self.collection.query(query_embeddings=embedding, n_results=top_k)
