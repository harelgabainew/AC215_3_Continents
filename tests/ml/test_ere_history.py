# ERE FRED snapshot hashing and provenance.
import json

import httpx
import pytest

from antagonist_ml.ere.history import SnapshotError, load_snapshot, prepare_snapshot

KEY = "test-only-fred-credential"
VINTAGE = "2026-11-06"


def payload(values=("4.0", ".", "4.2")):
    rows = [
        {"date": f"2020-{i:02}-01", "value": v, "realtime_start": VINTAGE, "realtime_end": VINTAGE}
        for i, v in enumerate(values, 1)
    ]
    return {"realtime_start": VINTAGE, "realtime_end": VINTAGE, "count": len(rows), "offset": 0, "observations": rows}


def acquire(tmp_path, responder, **options):
    return prepare_snapshot(
        tmp_path / "snapshot", api_key=KEY, series={"unemployment": "UNRATE"},
        start="2020-01-01", end="2020-03-31", vintage=VINTAGE,
        transport=httpx.MockTransport(responder), **options,
    )


def test_raw_bytes_provenance_roundtrip_and_no_secret(tmp_path):
    raw = json.dumps(payload(), indent=3).encode()
    seen = []
    def respond(request):
        seen.append(request)
        assert request.url.params["api_key"] == KEY
        assert request.url.params["realtime_start"] == VINTAGE
        assert request.url.params["realtime_end"] == VINTAGE
        assert "units" not in request.url.params
        assert "frequency" not in request.url.params
        return httpx.Response(200, content=raw)
    manifest = acquire(tmp_path, respond)
    assert len(seen) == 1
    saved = tmp_path / "snapshot"
    assert (saved / "UNRATE.json").read_bytes() == raw
    assert KEY not in (saved / "manifest.json").read_text()
    assert "api_key" not in json.dumps(manifest)
    reread, rows = load_snapshot(saved)
    assert reread == manifest
    assert rows["unemployment"][1] == {"date": "2020-02-01", "value": None}
    assert manifest["series"]["unemployment"]["missing_count"] == 1
    with pytest.raises(SnapshotError, match="already exists"):
        acquire(tmp_path, respond)
    assert len(seen) == 1


@pytest.mark.parametrize("failure", ["http", "transport", "redirect", "invalid-json"])
def test_failure_is_bounded_sanitized_and_does_not_commit(tmp_path, failure):
    seen = []
    def respond(request):
        seen.append(request)
        if failure == "transport":
            raise httpx.ConnectError(KEY + str(request.url), request=request)
        if failure == "invalid-json":
            return httpx.Response(200, content=KEY)
        return httpx.Response(302 if failure == "redirect" else 403, content=KEY, headers={"Location": "https://elsewhere.invalid/"})
    with pytest.raises(SnapshotError) as error:
        acquire(tmp_path, respond)
    assert KEY not in str(error.value)
    assert len(seen) == 1
    assert not (tmp_path / "snapshot").exists()


@pytest.mark.parametrize("change", ["duplicate", "unsorted", "outside", "vintage", "nan", "incomplete"])
def test_bad_observations_rejected_before_snapshot(tmp_path, change):
    data = payload()
    if change == "duplicate":
        data["observations"][1]["date"] = "2020-01-01"
    elif change == "unsorted":
        data["observations"].reverse()
    elif change == "outside":
        data["observations"][0]["date"] = "2019-12-01"
    elif change == "vintage":
        data["observations"][0]["realtime_end"] = "2026-11-05"
    elif change == "nan":
        data["observations"][0]["value"] = "NaN"
    elif change == "incomplete":
        data["count"] += 1
    with pytest.raises(SnapshotError):
        acquire(tmp_path, lambda request: httpx.Response(200, json=data))
    assert not (tmp_path / "snapshot").exists()


def test_hash_verification_detects_raw_change(tmp_path):
    acquire(tmp_path, lambda request: httpx.Response(200, json=payload()))
    path = tmp_path / "snapshot" / "UNRATE.json"
    path.write_bytes(path.read_bytes().replace(b'4.0', b'5.0'))
    with pytest.raises(SnapshotError) as error:
        load_snapshot(path.parent)
    assert error.value.code == "raw_hash_mismatch"


def test_manifest_identity_and_incomplete_snapshot_rejected(tmp_path):
    acquire(tmp_path, lambda request: httpx.Response(200, json=payload()))
    path = tmp_path / "snapshot" / "manifest.json"
    path.write_text(path.read_text().replace('"UNRATE"', '"OTHER"'))
    with pytest.raises(SnapshotError) as error:
        load_snapshot(path.parent)
    assert error.value.code == "manifest_hash_mismatch"
    path.unlink()
    with pytest.raises(SnapshotError) as error:
        load_snapshot(path.parent)
    assert error.value.code == "invalid_manifest"


def test_large_response_and_budget_rejected(tmp_path):
    with pytest.raises(SnapshotError) as error:
        acquire(tmp_path, lambda request: httpx.Response(200, content=b'x' * (4 * 1024 * 1024 + 1)))
    assert error.value.code == "response_too_large"
    with pytest.raises(SnapshotError) as error:
        acquire(tmp_path, lambda request: pytest.fail("must not fetch"), total_timeout=0)
    assert error.value.code == "invalid_budget"


def test_all_series_must_finish_before_any_snapshot_is_published(tmp_path):
    calls = []
    def respond(request):
        calls.append(request.url.params["series_id"])
        return httpx.Response(200, json=payload()) if len(calls) == 1 else httpx.Response(503)
    with pytest.raises(SnapshotError):
        prepare_snapshot(tmp_path / "snapshot", api_key=KEY, series={"a": "A", "b": "B"},
                         start="2020-01-01", end="2020-03-31", vintage=VINTAGE,
                         transport=httpx.MockTransport(respond))
    assert calls == ["A", "B"]
    assert not (tmp_path / "snapshot").exists()


def test_provider_echoed_credentials_are_never_persisted(tmp_path):
    data = payload()
    data["unexpected_echo"] = KEY
    with pytest.raises(SnapshotError) as error:
        acquire(tmp_path, lambda request: httpx.Response(200, json=data))
    assert error.value.code == "unsafe_response"
    assert KEY not in str(error.value)
    assert not (tmp_path / "snapshot").exists()
