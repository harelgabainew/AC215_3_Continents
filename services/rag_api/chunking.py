"""Sentence chunks and the expected IDs for the pinned metadata catalog."""

import yaml

from services.rag_api.catalog import PATH, RECORDS
from services.rag_api.cleaning import clean_notes

POLICY = yaml.safe_load(
    (PATH.parent / "chunking_policy.yaml").read_text(encoding="utf-8")
)
DOCUMENT_VERSION = POLICY["document_version"]
CHUNK_WORDS = POLICY["notes"]["max_words"]


def word_count(sentences: list[str]) -> int:
    return sum(len(sentence.split()) for sentence in sentences)


def chunk_sentences(sentences: list[str], max_words: int = CHUNK_WORDS) -> list[str]:
    """Keep sentences intact, overlapping by one sentence when it fits.

    A sentence longer than the limit gets its own chunk. Empty notes still
    produce one chunk so the series' title and fields remain searchable.
    """
    chunks = [[]]
    for sentence in sentences:
        if chunks[-1] and word_count(chunks[-1] + [sentence]) > max_words:
            previous = chunks[-1][-1]
            chunks.append(
                [previous] if word_count([previous, sentence]) <= max_words else []
            )
        chunks[-1].append(sentence)
    return [" ".join(chunk) for chunk in chunks]


def build_chunks(item: dict[str, object], max_words: int = CHUNK_WORDS) -> list[str]:
    header = [
        f"Units: {item['units']}." if item.get("units") else "",
        f"Frequency: {item['frequency']}." if item.get("frequency") else "",
        f"{item['seasonal_adjustment']}." if item.get("seasonal_adjustment") else "",
    ]
    notes = clean_notes(str(item.get("notes") or ""))
    return [
        f"title: {item['title']} | text: "
        + " ".join(part for part in [*header, chunk] if part)
        for chunk in chunk_sentences(notes, max_words)
    ]


EXPECTED_CHUNKS = {
    record["id"]: {
        f"{record['id']}#{number}" for number, _ in enumerate(build_chunks(record))
    }
    for record in RECORDS
}
EXPECTED_IDS = set().union(*EXPECTED_CHUNKS.values())
