# Chroma store: chunking, cosine collection, embedding setup.
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

from services.rag_api.chroma_store import (
    COLLECTION,
    INDEX_METADATA,
    MODEL,
    REVISION,
    FredVectorStore,
    make_client,
)
from services.rag_api.chunking import CHUNK_WORDS, build_chunks, chunk_sentences

MODULE = "services.rag_api.chroma_store"


class ChromaStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        env_patch = patch.dict("os.environ")
        env_patch.start()
        self.addCleanup(env_patch.stop)
        os.environ.pop("CHROMA_URL", None)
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

    def test_add_stores_one_chunk_per_part_of_the_notes(self) -> None:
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
        self.collection.delete.assert_called_once_with(
            where={"series_id": {"$in": ["UNRATE", "GDPC1"]}}
        )
        kwargs = self.collection.add.call_args.kwargs
        self.assertEqual(kwargs["ids"], ["UNRATE#0", "GDPC1#0"])
        self.assertEqual(kwargs["documents"], documents)
        self.assertEqual(
            kwargs["metadatas"],
            [
                {
                    "series_id": "UNRATE",
                    "title": "Unemployment Rate",
                    "units": "Percent",
                    "frequency": "Monthly",
                    "seasonal_adjustment": "Seasonally Adjusted",
                },
                {"series_id": "GDPC1", "title": "Real GDP"},
            ],
        )
        self.assertIs(kwargs["embeddings"], vectors)

    def test_chunks_overlap_by_one_sentence_and_respect_the_limit(self) -> None:
        sentences = ["one two three.", "four five six.", "seven eight nine."]
        self.assertEqual(
            chunk_sentences(sentences, max_words=6),
            ["one two three. four five six.", "four five six. seven eight nine."],
        )

    def test_long_sentence_becomes_its_own_chunk(self) -> None:
        long = " ".join(["word"] * 10) + "."
        self.assertEqual(
            chunk_sentences(["short.", long, "end."], max_words=5),
            ["short.", long, "end."],
        )

    def test_every_chunk_repeats_the_series_header(self) -> None:
        notes = " ".join(f"Sentence number {i} is here." for i in range(60))
        chunks = build_chunks({"title": "Long", "units": "Percent", "notes": notes})
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertTrue(
                chunk.startswith("title: Long | text: Units: Percent. Sentence")
            )
            self.assertLessEqual(
                len(chunk.split()), CHUNK_WORDS + 6
            )  # + the header words

    def test_search_returns_top_k_distinct_series(self) -> None:
        self.collection.count.return_value = 100
        self.collection.query.return_value = {
            "ids": [["UNRATE#1", "UNRATE#0", "PAYEMS#0"]],
            "documents": [["unrate 1", "unrate 0", "payems 0"]],
            "metadatas": [
                [
                    {"series_id": "UNRATE"},
                    {"series_id": "UNRATE"},
                    {"series_id": "PAYEMS"},
                ]
            ],
            "distances": [[0.1, 0.2, 0.3]],
        }
        results = self.store.search("jobs", top_k=2)
        self.assertEqual([r["id"] for r in results], ["UNRATE", "PAYEMS"])
        self.assertEqual(results[0]["chunk_id"], "UNRATE#1")
        self.assertEqual(self.collection.query.call_args.kwargs["n_results"], 8)
        self.model.encode_query.assert_called_once_with(["jobs"])

    def test_search_asks_for_more_chunks_until_it_has_top_k_series(self) -> None:
        self.collection.count.return_value = 100
        one_series = {
            "ids": [["A#0"]],
            "documents": [["a"]],
            "metadatas": [[{"series_id": "A"}]],
            "distances": [[0.1]],
        }
        two_series = {
            "ids": [["A#0", "B#0"]],
            "documents": [["a", "b"]],
            "metadatas": [[{"series_id": "A"}, {"series_id": "B"}]],
            "distances": [[0.1, 0.2]],
        }
        self.collection.query.side_effect = [one_series, two_series]
        self.assertEqual(
            [r["id"] for r in self.store.search("jobs", top_k=2)], ["A", "B"]
        )
        self.assertEqual(
            [c.kwargs["n_results"] for c in self.collection.query.call_args_list],
            [8, 16],
        )

    def test_search_on_empty_database_returns_nothing(self) -> None:
        self.collection.count.return_value = 0
        self.assertEqual(self.store.search("jobs"), [])
        self.collection.query.assert_not_called()

    def test_sdk_failure_is_not_silenced(self) -> None:
        self.model.encode.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.store.add([{"id": "UNRATE", "title": "Unemployment Rate"}])
        self.collection.add.assert_not_called()


class IndexCompatibilityTests(unittest.TestCase):
    setUp = ChromaStoreTests.setUp

    def test_pce_price_index_does_not_shortcut_to_spending(self):
        self.collection.count.return_value = 0
        self.assertEqual(self.store.search("PCE price index rose 0.3 percent."), [])
        self.collection.get.assert_not_called()

    def test_rejects_incompatible_index(self):
        self.collection.metadata = {"embedding_revision": "old"}
        with self.assertRaisesRegex(RuntimeError, "Incompatible index"):
            FredVectorStore(Path("test_chroma"))

    def test_empty_search_does_not_encode(self):
        self.collection.count.return_value = 0
        self.assertEqual(self.store.search("jobs"), [])
        self.model.encode_query.assert_not_called()

    def test_explicit_id_uses_first_chunk_without_encoding(self):
        self.collection.get.return_value = {
            "ids": ["UNRATE#0"],
            "documents": ["national"],
            "metadatas": [{"series_id": "UNRATE"}],
        }
        result = self.store.search("The UNRATE increased from May 2024 to June 2024.")
        self.assertEqual(result[0]["id"], "UNRATE")
        self.assertEqual(result[0]["chunk_id"], "UNRATE#0")
        self.assertEqual(result[0]["match_type"], "exact_id")
        self.model.encode_query.assert_not_called()
        self.collection.get.assert_called_once_with(
            ids=["UNRATE#0"], include=["documents", "metadatas"]
        )

    def test_alias_priority_preserves_distinct_series_and_chunk_ids(self):
        self.collection.get.return_value = {
            "ids": ["UNRATE#0"],
            "documents": ["national"],
            "metadatas": [{"series_id": "UNRATE"}],
        }
        neighbors = [
            {"id": "PAYEMS", "chunk_id": "PAYEMS#2", "match_type": "semantic"},
            {"id": "UNRATE", "chunk_id": "UNRATE#1", "match_type": "semantic"},
            {"id": "CPIAUCSL", "chunk_id": "CPIAUCSL#0", "match_type": "semantic"},
        ]
        with patch.object(self.store, "semantic_search", return_value=neighbors):
            rows = self.store.search("The U.S. unemployment rate increased.", top_k=3)
        self.assertEqual([row["id"] for row in rows], ["UNRATE", "PAYEMS", "CPIAUCSL"])
        self.assertEqual(rows[0]["match_type"], "reviewed_alias")
        self.assertEqual(rows[1]["chunk_id"], "PAYEMS#2")


if __name__ == "__main__":
    unittest.main()


class ClientSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        env_patch = patch.dict("os.environ")
        env_patch.start()
        self.addCleanup(env_patch.stop)
        os.environ.pop("CHROMA_URL", None)
        http_patch = patch(f"{MODULE}.chromadb.HttpClient")
        local_patch = patch(f"{MODULE}.chromadb.PersistentClient")
        self.http = http_patch.start()
        self.local = local_patch.start()
        self.addCleanup(http_patch.stop)
        self.addCleanup(local_patch.stop)

    def test_embedded_when_url_unset(self):
        make_client(Path("test_chroma"))
        self.local.assert_called_once_with(path="test_chroma")
        self.http.assert_not_called()

    def test_server_from_env(self):
        os.environ["CHROMA_URL"] = "http://chroma:8000"
        make_client(Path("test_chroma"))
        self.http.assert_called_once_with(host="chroma", port=8000, ssl=False)
        self.local.assert_not_called()

    def test_https_defaults_to_443(self):
        make_client(Path("unused"), "https://chroma.example.com")
        self.http.assert_called_once_with(host="chroma.example.com", port=443, ssl=True)

    def test_rejects_url_without_scheme(self):
        with self.assertRaisesRegex(ValueError, "CHROMA_URL"):
            make_client(Path("unused"), "chroma:8000")
