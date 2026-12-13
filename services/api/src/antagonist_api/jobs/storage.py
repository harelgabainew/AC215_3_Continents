"""Small transactional document interface with SQLite and Firestore REST adapters.

Each job is one bounded document, so expiry never leaves child documents behind.
Provider work never executes inside a database transaction.
"""
import json
import sqlite3
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from threading import Lock
from time import monotonic, sleep
from urllib.parse import quote

import httpx

MAX_DOCUMENT_BYTES = 700_000


class StoreUnavailable(Exception):
    pass


class DocumentTooLarge(StoreUnavailable):
    pass


def encode(value):
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    if len(text.encode("utf-8")) > MAX_DOCUMENT_BYTES:
        raise DocumentTooLarge("Job output exceeds the configured storage bound")
    return text


def decode(raw, extract=None):
    """Decode a stored document; malformed data is a storage failure, not a caller bug."""
    try:
        return json.loads(extract(raw) if extract else raw)
    except (ValueError, KeyError, TypeError):
        raise StoreUnavailable("Discussion storage returned invalid data") from None


def firestore_payload(response):
    return response.json()["fields"]["payload"]["stringValue"]


class SQLiteDocuments:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS documents (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")

    @contextmanager
    def connection(self):
        db = None
        try:
            db = sqlite3.connect(self.path, timeout=15)
            yield db
        except sqlite3.Error:
            raise StoreUnavailable("Discussion storage is unavailable") from None
        finally:
            if db is not None:
                db.close()

    def read(self, key):
        with self.connection() as db:
            row = db.execute("SELECT payload FROM documents WHERE id=?", (key,)).fetchone()
            return decode(row[0]) if row else None

    def transact(self, keys, change):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                values = {}
                for key in keys:
                    row = db.execute("SELECT payload FROM documents WHERE id=?", (key,)).fetchone()
                    values[key] = decode(row[0]) if row else None
                writes, result = change(deepcopy(values))
                for key, value in writes.items():
                    if key not in keys:
                        raise ValueError("Transaction wrote an unread document")
                    if value is None:
                        db.execute("DELETE FROM documents WHERE id=?", (key,))
                    else:
                        db.execute("INSERT INTO documents(id,payload) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload", (key, encode(value)))
                db.commit()
                return result
            except BaseException:
                db.rollback()
                raise

    def purge(self, now):
        with self.connection() as db:
            db.execute("DELETE FROM documents WHERE json_extract(payload,'$.expires_at') IS NOT NULL AND json_extract(payload,'$.expires_at') <= ?", (now,))
            db.commit()


class MetadataAccessToken:
    """Cloud Run and GKE workload identity. Credentials stay out of job documents."""
    EXPIRY_MARGIN_SECONDS = 60
    REFRESH_WAIT_SECONDS = 0.5

    def __init__(self, transport=None):
        self.transport = transport
        self.lock = Lock()
        self.value, self.until = None, 0

    @staticmethod
    def _fetch(client, timeout):
        response = client.get("http://metadata.google.internal/computeMetadata/v1/instance/service-accounts/default/token",
                              headers={"Metadata-Flavor": "Google"}, timeout=timeout)
        response.raise_for_status()
        body = response.json()
        token, ttl = body["access_token"], body["expires_in"]
        if not isinstance(token, str) or not token or type(ttl) is not int or ttl <= 0:
            raise ValueError("Invalid token response")
        return token, ttl

    def __call__(self):
        with self.lock:
            if self.value and monotonic() < self.until:
                return self.value
            try:
                with httpx.Client(transport=self.transport, follow_redirects=False) as client:
                    token, ttl = self._fetch(client, timeout=5)
                    if ttl <= self.EXPIRY_MARGIN_SECONDS:
                        # GKE can return a near-expiry token while refreshing it in
                        # the background. Retry only metadata, before any store or queue call.
                        sleep(self.REFRESH_WAIT_SECONDS)
                        token, ttl = self._fetch(client, timeout=1)
                        if ttl <= self.EXPIRY_MARGIN_SECONDS:
                            raise ValueError("Token too close to expiry")
                    self.value, self.until = token, monotonic() + min(ttl - self.EXPIRY_MARGIN_SECONDS, 3000)
                    return token
            except (httpx.HTTPError, ValueError, KeyError, TypeError):
                raise StoreUnavailable("Workload credentials are unavailable") from None


class FirestoreDocuments:
    def __init__(self, project, database, collection, *, token=None, transport=None):
        if not project or not collection or "/" in collection:
            raise ValueError("Firestore project and collection are required")
        self.base = f"https://firestore.googleapis.com/v1/projects/{quote(project, safe='')}/databases/{quote(database, safe='()')}/documents"
        self.collection = collection
        self.token = token or MetadataAccessToken()
        self.transport = transport

    def _name(self, key):
        return self.base.removeprefix("https://firestore.googleapis.com/v1/") + f"/{self.collection}/{quote(key, safe='')}"

    def _request(self, method, suffix, *, allowed=(), **kwargs):
        try:
            with httpx.Client(transport=self.transport, timeout=15, follow_redirects=False) as client:
                response = client.request(method, self.base + suffix, headers={"Authorization": "Bearer " + self.token()}, **kwargs)
                if response.status_code in allowed:
                    return response
                response.raise_for_status()
                return response
        except (httpx.HTTPError, ValueError):
            raise StoreUnavailable("Discussion storage is unavailable") from None

    def read(self, key):
        response = self._request("GET", f"/{self.collection}/{quote(key, safe='')}", allowed=(404,))
        if response.status_code == 404:
            return None
        return decode(response, firestore_payload)

    def transact(self, keys, change):
        for _attempt in range(4):
            transaction = self._request("POST", ":beginTransaction", json={}).json()["transaction"]
            committed = False
            try:
                values = {}
                aborted = False
                for key in keys:
                    # 409 ABORTED on a read means another transaction won a lock on
                    # this document; retry with a fresh transaction, as for a commit.
                    response = self._request("GET", f"/{self.collection}/{quote(key, safe='')}", params={"transaction": transaction}, allowed=(404, 409))
                    if response.status_code == 409:
                        aborted = True
                        break
                    values[key] = None if response.status_code == 404 else decode(response, firestore_payload)
                if aborted:
                    continue
                writes, result = change(deepcopy(values))
                operations = []
                for key, value in writes.items():
                    if key not in keys:
                        raise ValueError("Transaction wrote an unread document")
                    if value is None:
                        operations.append({"delete": self._name(key)})
                    else:
                        fields = {"payload": {"stringValue": encode(value)}}
                        if value.get("expires_at"):
                            fields["expires_at"] = {"timestampValue": value["expires_at"]}
                        operations.append({"update": {"name": self._name(key), "fields": fields}})
                response = self._request("POST", ":commit", json={"transaction": transaction, "writes": operations}, allowed=(409,))
                if response.status_code == 409:
                    continue
                committed = True
                return result
            finally:
                if not committed:
                    try:
                        self._request("POST", ":rollback", json={"transaction": transaction}, allowed=(400, 409))
                    except StoreUnavailable:
                        pass
        raise StoreUnavailable("Discussion storage is busy; retry shortly")
