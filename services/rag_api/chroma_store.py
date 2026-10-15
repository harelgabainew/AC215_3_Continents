from pathlib import Path

import chromadb
import torch
from sentence_transformers import SentenceTransformer

from services.rag_api.cleaning import clean_notes

MODEL = "google/embeddinggemma-2"
REVISION = "914f7f89142e33e77833254d9c9b90c3cef7303b"
CHUNK_WORDS = 120


def word_count(sentences: list[str]) -> int:
    return sum(len(s.split()) for s in sentences)


def chunk_sentences(sentences: list[str], max_words: int = CHUNK_WORDS) -> list[str]:
    """Groups sentences into chunks of at most max_words. Each chunk starts with the last
    sentence of the previous one, if it fits. A longer sentence becomes its own chunk."""
    chunks = [[]]
    for sentence in sentences:
        if chunks[-1] and word_count(chunks[-1] + [sentence]) > max_words:
            previous = chunks[-1][-1]
            chunks.append([previous] if word_count([previous, sentence]) <= max_words else [])
        chunks[-1].append(sentence)
    return [" ".join(chunk) for chunk in chunks]


def build_chunks(item: dict[str, object], max_words: int = CHUNK_WORDS) -> list[str]:
    """The series' notes split into chunks, each starting with the title, units, frequency,
    and seasonal adjustment, so that every chunk says which series it describes."""
    header = [
        f"Units: {item['units']}." if item.get("units") else "",
        f"Frequency: {item['frequency']}." if item.get("frequency") else "",
        f"{item['seasonal_adjustment']}." if item.get("seasonal_adjustment") else "",
    ]
    notes = clean_notes(str(item.get("notes") or ""))
    return [
        f"title: {item['title']} | text: " + " ".join(part for part in [*header, chunk] if part)
        for chunk in chunk_sentences(notes, max_words)
    ]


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
        self.collection = chromadb.PersistentClient(path=str(path)).get_or_create_collection(
            name="fred_series_embeddinggemma2",
            configuration={"hnsw": {"space": "cosine"}},
        )

    def add(self, series: list[dict[str, object]]) -> None:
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
        # Replace the series' old chunks: notes that got shorter would leave stale ones behind.
        self.collection.delete(where={"series_id": {"$in": [str(item["id"]) for item in series]}})
        self.collection.add(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def search(self, text: str, top_k: int = 5) -> list[dict]:
        """The top_k closest series, each with its closest chunk."""
        embedding = self.model.encode_query([text])
        total = self.collection.count()
        if total == 0:
            return []
        n_results = top_k * 4
        while True:
            results = self.collection.query(query_embeddings=embedding, n_results=min(n_results, total))
            best = {}  # results come closest first, so the first chunk of each series is its best
            for chunk_id, document, metadata, distance in zip(
                results["ids"][0], results["documents"][0], results["metadatas"][0], results["distances"][0]
            ):
                best.setdefault(metadata["series_id"], {
                    "id": metadata["series_id"],
                    "chunk_id": chunk_id,
                    "document": document,
                    "metadata": metadata,
                    "distance": distance,
                })
            # Fewer than top_k series means a few series filled the results: ask for more chunks.
            if len(best) >= top_k or n_results >= total:
                return list(best.values())[:top_k]
            n_results *= 2
