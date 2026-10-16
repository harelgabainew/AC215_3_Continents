import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import torch

from services.rag_api.chroma_store import (
    MODEL,
    INDEX_METADATA,
    COLLECTION,
    NOTES_MAX_WORDS,
    REVISION,
    FredVectorStore,
    build_document,
)

MODULE = "services.rag_api.chroma_store"


class ChromaStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        client_patch = patch(f"{MODULE}.chromadb.PersistentClient")
        model_patch = patch(f"{MODULE}.SentenceTransformer")
        self.client_factory = client_patch.start()
        self.model_factory = model_patch.start()
        self.addCleanup(client_patch.stop)
        self.addCleanup(model_patch.stop)
        self.collection = (
            self.client_factory.return_value.get_or_create_collection.return_value
        )
        self.collection.metadata = INDEX_METADATA
        self.store = FredVectorStore(Path("test_chroma"))
        self.collection.count.return_value = 50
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
            name=COLLECTION,
            configuration={"hnsw": {"space": "cosine"}},
            metadata=INDEX_METADATA,
        )

    def test_rejects_incompatible_index(self) -> None:
        self.collection.metadata = {"embedding_revision": "old"}
        with self.assertRaisesRegex(RuntimeError, "Incompatible index"):
            FredVectorStore(Path("test_chroma"))

    def test_empty_index_does_not_query(self) -> None:
        self.collection.count.return_value = 0
        self.assertEqual(self.store.search("jobs")["ids"], [[]])
        self.collection.query.assert_not_called()
        self.model.encode_query.assert_not_called()

    def test_search_clamps_to_available_records(self) -> None:
        self.collection.count.return_value = 1
        self.store.search("jobs", top_k=5)
        self.assertEqual(self.collection.query.call_args.kwargs["n_results"], 1)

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
        self.assertEqual(
            document, "title: Long | text: " + " ".join(["word"] * NOTES_MAX_WORDS)
        )

    def test_search_uses_query_prompt_and_reuses_model(self) -> None:
        vector = np.ones((1, 768), dtype=np.float32)
        self.model.encode_query.return_value = vector
        self.collection.query.return_value = {"ids": [["UNRATE"]]}
        self.assertEqual(
            self.store.search("labor market", top_k=3),
            {"ids": [["UNRATE"]]},
        )
        self.model.encode_query.assert_called_once_with(["labor market"])
        self.assertIs(
            self.collection.query.call_args.kwargs["query_embeddings"], vector
        )
        self.assertEqual(self.collection.query.call_args.kwargs["n_results"], 3)
        self.model_factory.assert_called_once()

    def test_sdk_failure_is_not_silenced(self) -> None:
        self.model.encode.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.store.add([{"id": "UNRATE", "title": "Unemployment Rate"}])
        self.collection.upsert.assert_not_called()

    def test_explicit_id_uses_exact_index_record(self) -> None:
        self.collection.get.return_value = {
            "ids": ["UNRATE"],
            "documents": ["doc"],
            "metadatas": [{}],
        }
        result = self.store.search("UNRATE increased from 2024-05-01 to 2024-06-01.")
        self.assertEqual(result["ids"], [["UNRATE"]])
        self.assertEqual(result["match_type"], "exact_id")
        self.model.encode_query.assert_not_called()

    def test_reviewed_alias_has_priority_over_semantic_neighbors(self) -> None:
        self.collection.get.return_value = {
            "ids": ["UNRATE"],
            "documents": ["national"],
            "metadatas": [{}],
        }
        self.collection.query.return_value = {
            "ids": [["A", "B", "C"]],
            "documents": [["a", "b", "c"]],
            "metadatas": [[{}, {}, {}]],
            "distances": [[0.1, 0.2, 0.3]],
        }
        result = self.store.search(
            "The U.S. unemployment rate increased from May 2024 to June 2024.", top_k=3
        )
        self.assertEqual(result["ids"], [["UNRATE", "A", "B"]])
        self.assertEqual(
            result["match_types"], [["reviewed_alias", "semantic", "semantic"]]
        )
        self.assertEqual(result["distances"], [[0.0, 0.1, 0.2]])
        self.model.encode_query.assert_called_once()


if __name__ == "__main__":
    unittest.main()
