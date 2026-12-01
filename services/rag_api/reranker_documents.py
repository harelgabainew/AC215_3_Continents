"""Reconstruct the checkpoint's pinned representation without modifying retrieval data.

v2/v3 differ in URL cleaning. Select the closest original v2 chunk by token-set
Jaccard similarity (first chunk wins ties). At most one document per candidate
is scored. This is a new explicit serving policy, not the old evaluation claim.
"""
import re

from services.rag_api.catalog import RECORDS
from services.rag_api.chunking import chunk_sentences
from services.rag_api.legacy_cleaning_v2 import clean_notes

LEGACY_VERSION = "sentence-notes120-overlap1-v2"
COMPATIBILITY_POLICY = "legacy-v2-nearest-chunk-1"


def legacy_chunks(item):
    header = [f"Units: {item['units']}." if item.get('units') else '',
        f"Frequency: {item['frequency']}." if item.get('frequency') else '',
        f"{item['seasonal_adjustment']}." if item.get('seasonal_adjustment') else '']
    return [f"title: {item['title']} | text: " + ' '.join(p for p in [*header,chunk] if p)
        for chunk in chunk_sentences(clean_notes(str(item.get('notes') or '')),120)]


DOCUMENTS = {item['id']:legacy_chunks(item) for item in RECORDS}

def scoring_document(record):
    document=record.get('document')
    if not isinstance(document,str) or not document:
        raise ValueError('Missing candidate document')
    choices=DOCUMENTS.get(record['id'])
    if not choices:
        raise ValueError('Candidate absent from the pinned checkpoint catalog')
    if document in choices:
        return document
    tokens=set(re.findall(r"\w+",document.lower()))
    def similarity(candidate):
        candidate_tokens=set(re.findall(r"\w+",candidate.lower()))
        return len(tokens & candidate_tokens)/max(1,len(tokens | candidate_tokens))
    return max(choices,key=similarity)
