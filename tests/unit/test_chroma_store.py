import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np
import torch

from services.rag_api.chroma_store import (
    CHUNK_WORDS,
    MODEL,
    REVISION,
    FredVectorStore,
    build_chunks,
    chunk_sentences,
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
        self.collection.delete.assert_called_once_with(where={"series_id": {"$in": ["UNRATE", "GDPC1"]}})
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
        self.assertEqual(chunk_sentences(["short.", long, "end."], max_words=5), ["short.", long, "end."])

    def test_every_chunk_repeats_the_series_header(self) -> None:
        notes = " ".join(f"Sentence number {i} is here." for i in range(60))
        chunks = build_chunks({"title": "Long", "units": "Percent", "notes": notes})
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertTrue(chunk.startswith("title: Long | text: Units: Percent. Sentence"))
            self.assertLessEqual(len(chunk.split()), CHUNK_WORDS + 6)  # + the header words

    def test_search_returns_top_k_distinct_series(self) -> None:
        self.collection.count.return_value = 100
        self.collection.query.return_value = {
            "ids": [["UNRATE#1", "UNRATE#0", "PAYEMS#0"]],
            "documents": [["unrate 1", "unrate 0", "payems 0"]],
            "metadatas": [[{"series_id": "UNRATE"}, {"series_id": "UNRATE"}, {"series_id": "PAYEMS"}]],
            "distances": [[0.1, 0.2, 0.3]],
        }
        results = self.store.search("jobs", top_k=2)
        self.assertEqual([r["id"] for r in results], ["UNRATE", "PAYEMS"])
        self.assertEqual(results[0]["chunk_id"], "UNRATE#1")
        self.assertEqual(self.collection.query.call_args.kwargs["n_results"], 8)
        self.model.encode_query.assert_called_once_with(["jobs"])

    def test_search_asks_for_more_chunks_until_it_has_top_k_series(self) -> None:
        self.collection.count.return_value = 100
        one_series = {"ids": [["A#0"]], "documents": [["a"]], "metadatas": [[{"series_id": "A"}]], "distances": [[0.1]]}
        two_series = {
            "ids": [["A#0", "B#0"]],
            "documents": [["a", "b"]],
            "metadatas": [[{"series_id": "A"}, {"series_id": "B"}]],
            "distances": [[0.1, 0.2]],
        }
        self.collection.query.side_effect = [one_series, two_series]
        self.assertEqual([r["id"] for r in self.store.search("jobs", top_k=2)], ["A", "B"])
        self.assertEqual([c.kwargs["n_results"] for c in self.collection.query.call_args_list], [8, 16])

    def test_search_on_empty_database_returns_nothing(self) -> None:
        self.collection.count.return_value = 0
        self.assertEqual(self.store.search("jobs"), [])
        self.collection.query.assert_not_called()

    def test_sdk_failure_is_not_silenced(self) -> None:
        self.model.encode.side_effect = RuntimeError("Embedding failed")
        with self.assertRaisesRegex(RuntimeError, "Embedding failed"):
            self.store.add([{"id": "UNRATE", "title": "Unemployment Rate"}])
        self.collection.add.assert_not_called()


if __name__ == "__main__":
    unittest.main()
