from unittest.mock import Mock
import pytest
from services.rag_api import ingest


@pytest.fixture
def store(monkeypatch):
    store = Mock()
    monkeypatch.setattr(ingest, "FredVectorStore", lambda: store)
    return store


def test_initial_build_indexes_all_metadata(store):
    store.collection.get.side_effect = [{"ids": []}, {"ids": list(ingest.IDS)}]
    ingest.main()
    records = [record for call in store.add.call_args_list for record in call.args[0]]
    assert {record["id"] for record in records} == ingest.IDS
    assert len(records) == 1000
    assert all(len(call.args[0]) <= 32 for call in store.add.call_args_list)


def test_existing_index_is_reused_without_write(store):
    store.collection.get.return_value = {"ids": list(ingest.IDS)}
    ingest.main()
    store.add.assert_not_called()


def test_partial_build_resumes_missing_records(store):
    existing = sorted(ingest.IDS)[:990]
    store.collection.get.side_effect = [{"ids": existing}, {"ids": list(ingest.IDS)}]
    ingest.main()
    rows = store.add.call_args.args[0]
    assert len(rows) == 10
    assert {row["id"] for row in rows} == ingest.IDS - set(existing)


def test_incomplete_build_fails(store):
    store.collection.get.return_value = {"ids": []}
    with pytest.raises(RuntimeError, match="does not match"):
        ingest.main()
