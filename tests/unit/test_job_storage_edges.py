# Job store (SQLite/Firestore): size limits, atomic writes, 409 retry.
"""Failure, atomicity and boundary behavior of the job document stores.

The happy-path Firestore transaction and token caching are covered by
``test_discussion_cloud_adapters``; the repository suites exercise SQLite through
``JobRepository``. These tests pin the guards around them: sanitized storage
failures, all-or-nothing writes, deletion, expiry purge and the retry limit.
Everything runs against ``tmp_path`` or ``httpx.MockTransport``.
"""

import json
from pathlib import Path
from urllib.parse import unquote

import httpx
import pytest

from antagonist_api.jobs import storage
from antagonist_api.jobs.storage import (
    MAX_DOCUMENT_BYTES,
    DocumentTooLarge,
    FirestoreDocuments,
    MetadataAccessToken,
    SQLiteDocuments,
    StoreUnavailable,
    encode,
)

UNAVAILABLE = "Discussion storage is unavailable"


def store_at(tmp_path):
    return SQLiteDocuments(tmp_path / "nested" / "jobs.sqlite3")


def put(store, key, value):
    store.transact([key], lambda rows: ({key: value}, None))


# --- encode -----------------------------------------------------------------


def test_encode_is_compact_utf8_and_rejects_non_finite_numbers():
    assert encode({"b": [1, "é"], "a": None}) == '{"b":[1,"é"],"a":null}'
    with pytest.raises(ValueError):
        encode({"value": float("nan")})


def test_document_bound_counts_utf8_bytes_of_the_encoded_text_inclusive():
    assert len(encode("a" * (MAX_DOCUMENT_BYTES - 2)).encode()) == MAX_DOCUMENT_BYTES
    with pytest.raises(DocumentTooLarge, match="exceeds the configured storage bound"):
        encode("a" * (MAX_DOCUMENT_BYTES - 1))
    # Fewer characters than the bound, but more bytes once each is two bytes long.
    with pytest.raises(DocumentTooLarge):
        encode("é" * (MAX_DOCUMENT_BYTES // 2))


def test_oversized_documents_are_storage_unavailability_for_callers_that_catch_it():
    assert issubclass(DocumentTooLarge, StoreUnavailable)


# --- SQLite -----------------------------------------------------------------


def test_creates_missing_parent_directories_and_reads_absent_keys_as_none(tmp_path):
    store = store_at(tmp_path)
    assert (tmp_path / "nested").is_dir()
    assert store.read("missing") is None


def test_corrupt_database_file_is_reported_as_unavailable_without_its_path(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    path.write_bytes(b"this is not a sqlite database " * 100)
    with pytest.raises(StoreUnavailable) as error:
        SQLiteDocuments(path)
    assert str(error.value) == UNAVAILABLE
    assert str(path) not in str(error.value) and error.value.__cause__ is None


def test_database_that_cannot_even_be_opened_is_reported_as_unavailable(tmp_path):
    # A directory at the database path makes sqlite3.connect itself fail.
    with pytest.raises(StoreUnavailable) as error:
        SQLiteDocuments(tmp_path)
    assert str(error.value) == UNAVAILABLE


def test_database_failure_after_startup_is_sanitized_for_reads_and_transactions(tmp_path):
    store = store_at(tmp_path)
    put(store, "job", {"n": 1})
    Path(store.path).write_bytes(b"garbage" * 200)
    for call in (lambda: store.read("job"), lambda: store.transact(["job"], lambda rows: ({}, None)), lambda: store.purge("2026-01-01")):
        with pytest.raises(StoreUnavailable) as error:
            call()
        assert str(error.value) == UNAVAILABLE


def test_transaction_passes_current_values_and_returns_the_change_result(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"n": 1})
    seen = {}
    def change(rows):
        seen.update(rows)
        return {"a": {"n": rows["a"]["n"] + 1}}, "done"
    assert store.transact(["a", "absent"], change) == "done"
    assert seen == {"a": {"n": 1}, "absent": None}
    assert store.read("a") == {"n": 2}


def test_transaction_cannot_mutate_stored_state_through_the_values_it_is_given(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"items": [1]})
    def change(rows):
        rows["a"]["items"].append(2)
        return {}, None
    store.transact(["a"], change)
    assert store.read("a") == {"items": [1]}


def test_none_write_deletes_the_document_and_deleting_an_absent_one_is_harmless(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"n": 1})
    store.transact(["a", "never"], lambda rows: ({"a": None, "never": None}, None))
    assert store.read("a") is None and store.read("never") is None


def test_write_to_an_unread_document_rolls_back_earlier_writes_in_the_same_transaction(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"n": 1})
    with pytest.raises(ValueError, match="Transaction wrote an unread document"):
        store.transact(["a"], lambda rows: ({"a": {"n": 2}, "b": {"n": 3}}, None))
    assert store.read("a") == {"n": 1} and store.read("b") is None


def test_oversized_write_rolls_back_the_whole_transaction_and_releases_the_lock(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"n": 1})
    huge = "x" * MAX_DOCUMENT_BYTES
    with pytest.raises(DocumentTooLarge):
        store.transact(["a", "b"], lambda rows: ({"a": {"n": 2}, "b": {"text": huge}}, None))
    assert store.read("a") == {"n": 1} and store.read("b") is None
    put(store, "a", {"n": 3})  # BEGIN IMMEDIATE was not left holding the write lock
    assert store.read("a") == {"n": 3}


def test_exception_in_the_change_function_propagates_and_leaves_documents_untouched(tmp_path):
    store = store_at(tmp_path)
    put(store, "a", {"n": 1})
    class Boom(Exception):
        pass
    def change(rows):
        raise Boom
    with pytest.raises(Boom):
        store.transact(["a"], change)
    assert store.read("a") == {"n": 1}


def test_purge_removes_only_documents_whose_expiry_has_arrived(tmp_path):
    store = store_at(tmp_path)
    for key, value in {
        "expired": {"expires_at": "2026-11-20T00:00:00Z"},
        "at-now": {"expires_at": "2026-11-21T00:00:00Z"},
        "future": {"expires_at": "2026-11-22T00:00:00Z"},
        "no-expiry": {"text": "kept"},
        "null-expiry": {"expires_at": None},
    }.items():
        put(store, key, value)
    store.purge("2026-11-21T00:00:00Z")
    kept = {key for key in ("expired", "at-now", "future", "no-expiry", "null-expiry") if store.read(key) is not None}
    assert kept == {"future", "no-expiry", "null-expiry"}


# --- workload token ----------------------------------------------------------


def token_with(body=None, *, status=200, content=None):
    def serve(request):
        if content is not None:
            return httpx.Response(status, content=content)
        return httpx.Response(status, json=body)
    return MetadataAccessToken(httpx.MockTransport(serve))


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({"body": {"expires_in": 3600}}, id="missing-token"),
        pytest.param({"body": {"access_token": "t"}}, id="missing-ttl"),
        pytest.param({"body": {"access_token": "", "expires_in": 3600}}, id="empty-token"),
        pytest.param({"body": {"access_token": 123, "expires_in": 3600}}, id="non-string-token"),
        pytest.param({"body": {"access_token": "t", "expires_in": "3600"}}, id="string-ttl"),
        pytest.param({"body": {"access_token": "t", "expires_in": True}}, id="boolean-ttl"),
        pytest.param({"body": {"access_token": "t", "expires_in": 3600.0}}, id="float-ttl"),
        pytest.param({"body": {"access_token": "t", "expires_in": 60}}, id="ttl-at-skew-margin"),
        pytest.param({"body": {"access_token": "t", "expires_in": -1}}, id="negative-ttl"),
        pytest.param({"body": ["access_token"]}, id="body-not-an-object"),
        pytest.param({"content": b"<html>not json</html>"}, id="body-not-json"),
        pytest.param({"body": {}, "status": 403}, id="forbidden"),
    ],
)
def test_malformed_or_unusable_token_responses_are_sanitized(kwargs):
    with pytest.raises(StoreUnavailable) as error:
        token_with(**kwargs)()
    assert str(error.value) == "Workload credentials are unavailable" and error.value.__cause__ is None


def test_transport_failure_fetching_a_token_is_sanitized():
    def serve(request):
        raise httpx.ConnectError("metadata.google.internal refused")
    with pytest.raises(StoreUnavailable) as error:
        MetadataAccessToken(httpx.MockTransport(serve))()
    assert "metadata" not in str(error.value)


def test_token_is_refreshed_after_its_clamped_lifetime_and_never_cached_on_failure(monkeypatch):
    clock = [1000.0]
    monkeypatch.setattr(storage, "monotonic", lambda: clock[0])
    responses = iter([
        httpx.Response(200, json={"access_token": "first", "expires_in": 7200}),
        httpx.Response(500),
        httpx.Response(200, json={"access_token": "second", "expires_in": 7200}),
    ])
    token = MetadataAccessToken(httpx.MockTransport(lambda request: next(responses)))
    assert token() == "first"
    clock[0] += 2999  # lifetime is capped at 3000 seconds even for a two hour token
    assert token() == "first"
    clock[0] += 2
    with pytest.raises(StoreUnavailable):  # expired entry is refetched; the failure is not masked by the stale token
        token()
    assert token() == "second"


# --- Firestore ---------------------------------------------------------------


class FakeFirestore:
    """Minimal in-memory Firestore REST double that records the traffic."""

    def __init__(self, *, commit_statuses=(), rollback_status=200, documents=None, begin_status=200, transactional_read_statuses=()):
        self.documents = dict(documents or {})
        self.commit_statuses = list(commit_statuses)
        self.transactional_read_statuses = list(transactional_read_statuses)
        self.rollback_status = rollback_status
        self.begin_status = begin_status
        self.requests, self.commits, self.rollbacks, self.begins = [], [], [], 0

    def __call__(self, request):
        self.requests.append(request)
        path = unquote(request.url.path)
        if path.endswith(":beginTransaction"):
            self.begins += 1
            return httpx.Response(self.begin_status, json={"transaction": f"txn-{self.begins}"})
        if path.endswith(":rollback"):
            self.rollbacks.append(json.loads(request.content))
            return httpx.Response(self.rollback_status, json={})
        if path.endswith(":commit"):
            self.commits.append(json.loads(request.content))
            status = self.commit_statuses.pop(0) if self.commit_statuses else 200
            return httpx.Response(status, json={})
        return self.documents_get(request, path.rsplit("/documents/", 1)[1])

    def documents_get(self, request, name):
        if "transaction" in request.url.params and self.transactional_read_statuses:
            status = self.transactional_read_statuses.pop(0)
            if status != 200:
                return httpx.Response(status, json={"error": {"status": "ABORTED"}})
        document = self.documents.get(name)
        if document is None:
            return httpx.Response(404, json={})
        if isinstance(document, httpx.Response):
            return document
        return httpx.Response(200, json=document)


def firestore(fake, **kwargs):
    return FirestoreDocuments("proj", "(default)", "jobs", token=lambda: "tok", transport=httpx.MockTransport(fake), **kwargs)


def stored(value):
    return {"fields": {"payload": {"stringValue": json.dumps(value)}}}


@pytest.mark.parametrize(
    "project,collection",
    [("", "jobs"), ("proj", ""), ("proj", "a/b"), (None, "jobs")],
)
def test_firestore_requires_a_project_and_a_single_segment_collection(project, collection):
    with pytest.raises(ValueError, match="Firestore project and collection are required"):
        FirestoreDocuments(project, "(default)", collection)


def test_firestore_ids_are_percent_encoded_into_the_request_path():
    fake = FakeFirestore(documents={"jobs/a/b c": stored({"n": 1})})
    store = FirestoreDocuments("my proj/x", "(default)", "jobs", token=lambda: "tok", transport=httpx.MockTransport(fake))
    assert store.read("a/b c") == {"n": 1}
    raw = str(fake.requests[0].url)
    assert raw == "https://firestore.googleapis.com/v1/projects/my%20proj%2Fx/databases/(default)/documents/jobs/a%2Fb%20c"


def test_firestore_read_of_a_missing_document_is_none():
    assert firestore(FakeFirestore()).read("absent") is None


@pytest.mark.parametrize("status", [401, 403, 500, 503])
def test_firestore_http_errors_are_sanitized_and_do_not_leak_the_token(status):
    fake = FakeFirestore(documents={"jobs/a": httpx.Response(status, text="Bearer tok upstream secret")})
    with pytest.raises(StoreUnavailable) as error:
        firestore(fake).read("a")
    assert str(error.value) == UNAVAILABLE and error.value.__cause__ is None


def test_firestore_connection_failures_are_sanitized():
    def serve(request):
        raise httpx.ConnectTimeout("firestore.googleapis.com timed out")
    store = FirestoreDocuments("proj", "(default)", "jobs", token=lambda: "tok", transport=httpx.MockTransport(serve))
    with pytest.raises(StoreUnavailable) as error:
        store.read("a")
    assert str(error.value) == UNAVAILABLE


def test_token_failure_surfaces_as_unavailable_credentials_not_a_raw_error():
    def no_token():
        raise StoreUnavailable("Workload credentials are unavailable")
    store = FirestoreDocuments("proj", "(default)", "jobs", token=no_token, transport=httpx.MockTransport(FakeFirestore()))
    with pytest.raises(StoreUnavailable, match="Workload credentials are unavailable"):
        store.read("a")


@pytest.mark.parametrize(
    "document",
    [
        pytest.param({}, id="no-fields"),
        pytest.param({"fields": {}}, id="no-payload"),
        pytest.param({"fields": {"payload": {}}}, id="no-string-value"),
        pytest.param({"fields": {"payload": {"stringValue": "{not json"}}}, id="payload-not-json"),
        pytest.param({"fields": {"payload": {"stringValue": 7}}}, id="payload-not-a-string"),
        pytest.param([], id="document-not-an-object"),
    ],
)
def test_firestore_read_of_a_malformed_document_is_reported_as_invalid_data(document):
    store = firestore(FakeFirestore(documents={"jobs/a": document}))
    with pytest.raises(StoreUnavailable) as error:
        store.read("a")
    assert str(error.value) == "Discussion storage returned invalid data"


def test_firestore_delete_and_ttl_less_write_use_the_expected_wire_operations():
    fake = FakeFirestore(documents={"jobs/old": stored({"n": 1})})
    store = firestore(fake)
    writes = {"old": None, "plain": {"n": 2}, "empty-expiry": {"n": 3, "expires_at": ""}}
    assert store.transact(["old", "plain", "empty-expiry"], lambda rows: (writes, "ok")) == "ok"
    name = "projects/proj/databases/(default)/documents/jobs/"
    assert fake.commits == [{
        "transaction": "txn-1",
        "writes": [
            {"delete": name + "old"},
            {"update": {"name": name + "plain", "fields": {"payload": {"stringValue": '{"n":2}'}}}},
            {"update": {"name": name + "empty-expiry", "fields": {"payload": {"stringValue": '{"n":3,"expires_at":""}'}}}},
        ],
    }]
    assert fake.rollbacks == []


def test_firestore_transaction_reads_use_the_open_transaction_and_pass_values_to_the_change():
    fake = FakeFirestore(documents={"jobs/a": stored({"n": 1})})
    seen = {}
    firestore(fake).transact(["a", "absent"], lambda rows: (seen.update(rows) or {}, None))
    assert seen == {"a": {"n": 1}, "absent": None}
    reads = [r for r in fake.requests if r.method == "GET"]
    assert [r.url.params["transaction"] for r in reads] == ["txn-1", "txn-1"]


def test_firestore_write_to_an_unread_document_aborts_without_committing_and_rolls_back():
    fake = FakeFirestore()
    with pytest.raises(ValueError, match="Transaction wrote an unread document"):
        firestore(fake).transact(["a"], lambda rows: ({"a": {"n": 1}, "b": {"n": 2}}, None))
    assert fake.commits == [] and fake.rollbacks == [{"transaction": "txn-1"}]


def test_failed_rollback_never_masks_the_original_error():
    fake = FakeFirestore(rollback_status=500)
    with pytest.raises(ValueError, match="Transaction wrote an unread document"):
        firestore(fake).transact(["a"], lambda rows: ({"b": {"n": 2}}, None))
    assert len(fake.rollbacks) == 1


@pytest.mark.parametrize("status", [400, 409])
def test_rollback_conflict_responses_are_tolerated(status):
    fake = FakeFirestore(rollback_status=status)
    with pytest.raises(RuntimeError, match="from the change"):
        firestore(fake).transact(["a"], lambda rows: (_ for _ in ()).throw(RuntimeError("from the change")))
    assert len(fake.rollbacks) == 1


def test_firestore_gives_up_after_four_conflicting_commits_and_rolls_each_back():
    fake = FakeFirestore(commit_statuses=[409] * 5)
    calls = []
    def change(rows):
        calls.append(rows)
        return {"a": {"n": len(calls)}}, "never returned"
    with pytest.raises(StoreUnavailable, match="Discussion storage is busy; retry shortly"):
        firestore(fake).transact(["a"], change)
    assert (fake.begins, len(fake.commits), len(calls)) == (4, 4, 4)
    assert [r["transaction"] for r in fake.rollbacks] == ["txn-1", "txn-2", "txn-3", "txn-4"]


def test_firestore_retries_a_conflict_with_a_fresh_transaction_and_recomputed_change():
    fake = FakeFirestore(commit_statuses=[409, 409, 200])
    attempts = []
    def change(rows):
        attempts.append(1)
        return {"a": {"n": len(attempts)}}, len(attempts)
    assert firestore(fake).transact(["a"], change) == 3
    assert [c["transaction"] for c in fake.commits] == ["txn-1", "txn-2", "txn-3"]
    assert json.loads(fake.commits[-1]["writes"][0]["update"]["fields"]["payload"]["stringValue"]) == {"n": 3}


def test_firestore_retries_a_lock_conflict_on_a_transactional_read_with_a_fresh_transaction():
    # A status poll that loses a lock to the worker's write gets 409 ABORTED on a read.
    fake = FakeFirestore(documents={"jobs/a": stored({"n": 1})}, transactional_read_statuses=[409, 409, 200])
    seen = []
    def change(rows):
        seen.append(rows)
        return {"a": {"n": 2}}, "done"
    assert firestore(fake).transact(["a"], change) == "done"
    assert seen == [{"a": {"n": 1}}], "the change runs only once every read succeeded"
    assert fake.begins == 3 and [c["transaction"] for c in fake.commits] == ["txn-3"]
    assert [r["transaction"] for r in fake.rollbacks] == ["txn-1", "txn-2"]


def test_firestore_gives_up_after_four_aborted_transactional_reads():
    fake = FakeFirestore(documents={"jobs/a": stored({"n": 1})}, transactional_read_statuses=[409] * 5)
    with pytest.raises(StoreUnavailable, match="Discussion storage is busy; retry shortly"):
        firestore(fake).transact(["a"], lambda rows: ({}, None))
    assert (fake.begins, fake.commits, len(fake.rollbacks)) == (4, [], 4)


def test_firestore_other_transactional_read_errors_are_not_retried():
    fake = FakeFirestore(documents={"jobs/a": stored({"n": 1})}, transactional_read_statuses=[500])
    with pytest.raises(StoreUnavailable) as error:
        firestore(fake).transact(["a"], lambda rows: ({}, None))
    assert str(error.value) == UNAVAILABLE and fake.begins == 1


def test_firestore_begin_transaction_failure_is_sanitized():
    with pytest.raises(StoreUnavailable) as error:
        firestore(FakeFirestore(begin_status=503)).transact(["a"], lambda rows: ({}, None))
    assert str(error.value) == UNAVAILABLE


def test_firestore_transaction_reports_a_malformed_stored_document_as_unavailable():
    store = firestore(FakeFirestore(documents={"jobs/a": {"fields": {}}}))
    with pytest.raises(StoreUnavailable):
        store.transact(["a"], lambda rows: ({}, None))


@pytest.mark.parametrize("payload", ["{not json", "", b"\xff"])
def test_sqlite_transaction_reports_a_corrupt_stored_payload_as_unavailable(tmp_path, payload):
    import sqlite3

    store = SQLiteDocuments(tmp_path / "jobs.sqlite3")
    with sqlite3.connect(store.path) as db:
        db.execute("INSERT INTO documents(id,payload) VALUES(?,?)", ("a", payload))
    calls = []
    with pytest.raises(StoreUnavailable) as error:
        store.transact(["a"], lambda rows: calls.append(rows) or ({}, None))
    assert str(error.value) == "Discussion storage returned invalid data"
    assert error.value.__cause__ is None
    assert calls == []


@pytest.mark.parametrize("payload", ["{not json", "", b"\xff"])
def test_sqlite_read_reports_a_corrupt_stored_payload_as_unavailable(tmp_path, payload):
    import sqlite3

    store = SQLiteDocuments(tmp_path / "jobs.sqlite3")
    with sqlite3.connect(store.path) as db:
        db.execute("INSERT INTO documents(id,payload) VALUES(?,?)", ("a", payload))
    with pytest.raises(StoreUnavailable, match="returned invalid data"):
        store.read("a")
