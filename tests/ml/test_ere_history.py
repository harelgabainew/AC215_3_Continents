import json

import pytest

from antagonist_ml.ere.history import (
    MAX_RESPONSE_BYTES,
    SnapshotError,
    parse_history_response,
)

VINTAGE = "2026-11-06"


def payload(values=("4.0", ".", "4.2")):
    rows = [
        {"date": f"2020-{i:02}-01", "value": v, "realtime_start": VINTAGE, "realtime_end": VINTAGE}
        for i, v in enumerate(values, 1)
    ]
    return {"realtime_start": VINTAGE, "realtime_end": VINTAGE, "count": len(rows), "offset": 0, "observations": rows}


def parse(data, **options):
    raw = data if isinstance(data, bytes) else json.dumps(data).encode()
    return parse_history_response(raw, start="2020-01-01", end="2020-03-31", vintage=VINTAGE, **options)


def test_raw_decimals_are_kept_and_missing_values_become_none():
    assert parse(payload()) == [
        {"date": "2020-01-01", "value": "4.0"},
        {"date": "2020-02-01", "value": None},
        {"date": "2020-03-01", "value": "4.2"},
    ]


@pytest.mark.parametrize("change", ["duplicate", "unsorted", "outside", "vintage", "nan", "incomplete", "paged"])
def test_bad_observations_are_rejected(change):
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
    else:
        data["offset"] = 1
    with pytest.raises(SnapshotError):
        parse(data)


@pytest.mark.parametrize(("raw", "code"), [
    (b"x" * (MAX_RESPONSE_BYTES + 1), "response_too_large"),
    (b"not json", "invalid_response"),
    (b"[]", "invalid_response"),
], ids=["too_large", "not_json", "not_object"])
def test_malformed_responses_have_stable_codes(raw, code):
    with pytest.raises(SnapshotError) as error:
        parse(raw)
    assert error.value.code == code


def test_an_empty_window_is_refused_unless_allowed():
    empty = payload(values=())
    with pytest.raises(SnapshotError) as error:
        parse(empty)
    assert error.value.code == "invalid_observations"
    assert parse(empty, allow_empty=True) == []
