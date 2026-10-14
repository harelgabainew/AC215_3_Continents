import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import torch

from data.metadata_ingestion.chroma_store import (
    MODEL,
    NOTES_MAX_WORDS,
    REVISION,
    FredVectorStore,
    build_document,
)

MODULE = "data.metadata_ingestion.chroma_store"


class ChromaStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        client_patch = patch(f"{MODULE}.chromadb.PersistentClient")
        model_patch = patch(f"{MODULE}.SentenceTransformer")
        self.client_factory = client_patch.start()
        self.model_factory = model_patch.start()
        self.addCleanup(client_patch.stop)
        self.addCleanup(model_patch.stop)
        self.store = FredVectorStore(Path("test_chroma"))
        self.collection = self.client_factory.return_value.get_or_create_collection.return_value
        self.model = self.model_factory.return_value

    def test_text_only_cpu_model_and_cosine_collection(self) -> None:
        self.model_factory.assert_called_once_with(
            MODEL,
            revision=REVISION,
            config_kwargs={"vision_config": None, "audio_config": None},
            model_kwargs={"torch_dtype": torch.float32},
        )
        self.client_factory.assert_called_once_with(path="test_chroma")
        self.client_factory.return_value.get_or_create_collection.assert_called_once_with(
            name="fred_series_embeddinggemma2",
            configuration={"hnsw": {"space": "cosine"}},
        )

    def test_upsert_stores_documents_metadata_and_vectors(self) -> None:
        series = [
            {
                "id": "UNRATE",
                "title": "Unemployment Rate",
                "notes": "Share of the labor force without work.",
                "units": "Percent",
                "frequency": "Monthly",
                "seasonal_adjustment": "Seasonally Adjusted",
            },
            {"id": "GDPC1", "title": "Real GDP", "units": None},
        ]
        documents = [
            "title: Unemployment Rate | text: Units: Percent. Frequency: Monthly. "
            "Seasonally Adjusted. Share of the labor force without work.",
            "title: Real GDP | text: ",
        ]
        vectors = np.ones((2, 768), dtype=np.float32)
        self.model.encode.return_value = vectors
        self.store.add(series)

        self.model.encode.assert_called_once_with(documents, show_progress_bar=True)
        kwargs = self.collection.upsert.call_args.kwargs
        self.assertEqual(kwargs["ids"], ["UNRATE", "GDPC1"])
        self.assertEqual(kwargs["documents"], documents)
        self.assertEqual(
            kwargs["metadatas"],
            [
                {
                    "title": "Unemployment Rate",
                    "units": "Percent",
                    "frequency": "Monthly",
                    "seasonal_adjustment": "Seasonally Adjusted",
                },
                {"title": "Real GDP"},
            ],
        )
        self.assertIs(kwargs["embeddings"], vectors)

    def test_document_truncates_notes_and_collapses_whitespace(self) -> None:
        notes = "word\n\n" * (NOTES_MAX_WORDS + 10)
        document = build_document({"title": "Long", "notes": notes})
        self.assertEqual(document, "title: Long | text: " + " ".join(["word"] * NOTES_MAX_WORDS))

    def test_search_uses_query_prompt_and_reuses_model(self) -> None:
        vector = np.ones((1, 768), dtype=np.float32)
        self.model.encode_query.return_value = vector
        self.collection.query.return_value = {"ids": [["UNRATE"]]}
        self.assertEqual(
            self.store.search("US unemployment rate", top_k=3),
            {"ids": [["UNRATE"]]},
        )
        self.model.encode_query.assert_called_once_with(["US unemployment rate"])
        self.assertIs(self.collection.query.call_args.kwargs["query_embeddings"], vector)
        self.assertEqual(self.collection.query.call_args.kwargs["n_results"], 3)
        self.model_factory.assert_called_once()

    def test_sdk_failure_is_not_silenced(self) -> None:
        self.model.encode.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.store.add([{"id": "UNRATE", "title": "Unemployment Rate"}])
        self.collection.upsert.assert_not_called()


if __name__ == "__main__":
    unittest.main()
