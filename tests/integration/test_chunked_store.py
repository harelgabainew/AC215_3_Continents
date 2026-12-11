# Integration: a real Chroma in a temporary folder.
"""Real Chroma persistence with an offline fake encoder; no FRED/model download."""

from unittest.mock import patch

import numpy as np

from services.rag_api.chroma_store import FredVectorStore

MODULE = "services.rag_api.chroma_store"


def test_real_chroma_replaces_chunks_and_returns_distinct_series(tmp_path):
    # Real Chroma storage/query boundary, offline deterministic embeddings.
    with patch(f"{MODULE}.SentenceTransformer") as model_factory:
        model = model_factory.return_value
        model.encode.side_effect = lambda docs, **kw: np.array(
            [[1.0, i / 100.0, 0.0] for i in range(len(docs))], dtype=np.float32
        )
        model.encode_query.return_value = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
        store = FredVectorStore(tmp_path)
        long_notes = " ".join(f"Sentence number {i} is here." for i in range(100))
        store.add(
            [
                {"id": "UNRATE", "title": "Unemployment Rate", "notes": long_notes},
                {"id": "PAYEMS", "title": "Payrolls"},
            ]
        )
        assert store.collection.count() > 2
        rows = store.semantic_search("work", top_k=2)
        assert {row["id"] for row in rows} == {"UNRATE", "PAYEMS"}
        assert len({row["id"] for row in rows}) == len(rows)
        store.add(
            [{"id": "UNRATE", "title": "Unemployment Rate", "notes": "Short notes."}]
        )
        assert set(store.collection.get(include=[])["ids"]) == {"UNRATE#0", "PAYEMS#0"}
        assert store.search("UNRATE")[0]["chunk_id"] == "UNRATE#0"
        assert len(store.semantic_search("work", top_k=20)) == 2
