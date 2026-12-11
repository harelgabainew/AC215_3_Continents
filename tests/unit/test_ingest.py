# Ingest: build, reuse, resume, fail if incomplete.
from unittest.mock import Mock

import pytest

from services.rag_api import ingest


@pytest.fixture
def store(monkeypatch):
    store = Mock()
    monkeypatch.setattr(ingest, "FredVectorStore", lambda: store)
    return store


def test_initial_build_indexes_all_metadata(store):
    store.collection.get.side_effect = [{"ids": []}, {"ids": list(ingest.EXPECTED_IDS)}]
    ingest.main()
    records = [record for call in store.add.call_args_list for record in call.args[0]]
    assert {record["id"] for record in records} == ingest.IDS
    assert len(records) == 1000
    assert all(len(call.args[0]) <= 32 for call in store.add.call_args_list)


def test_existing_index_is_reused_without_write(store):
    store.collection.get.return_value = {"ids": list(ingest.EXPECTED_IDS)}
    ingest.main()
    store.add.assert_not_called()


def test_partial_build_resumes_missing_records(store):
    series_ids = sorted(ingest.IDS)[:990]
    existing = set().union(*(ingest.EXPECTED_CHUNKS[key] for key in series_ids))
    store.collection.get.side_effect = [
        {"ids": existing},
        {"ids": list(ingest.EXPECTED_IDS)},
    ]
    ingest.main()
    rows = store.add.call_args.args[0]
    assert len(rows) == 10
    assert {row["id"] for row in rows} == ingest.IDS - set(series_ids)


def test_incomplete_build_fails(store):
    store.collection.get.return_value = {"ids": []}
    with pytest.raises(RuntimeError, match="does not match"):
        ingest.main()


def test_partially_written_series_is_rebuilt(store):
    series_id, chunks = next(
        (key, ids) for key, ids in ingest.EXPECTED_CHUNKS.items() if len(ids) > 1
    )
    existing = ingest.EXPECTED_IDS - {sorted(chunks)[-1]}
    store.collection.get.side_effect = [
        {"ids": list(existing)},
        {"ids": list(ingest.EXPECTED_IDS)},
    ]
    ingest.main()
    assert [row["id"] for row in store.add.call_args.args[0]] == [series_id]


def test_unknown_chunks_fail_without_writing(store):
    store.collection.get.return_value = {
        "ids": list(ingest.EXPECTED_IDS | {"UNKNOWN#0"})
    }
    with pytest.raises(RuntimeError, match="unexpected chunks"):
        ingest.main()
    store.add.assert_not_called()
