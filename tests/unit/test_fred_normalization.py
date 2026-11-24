"""Edge-case checks for FRED metadata and observation normalization.

Complements test_fred.py and test_cleaning.py (happy paths) with malformed
payloads, request construction, missing-value handling, key hygiene and
note-cleaning edge cases. Offline: the HTTP layer is replaced in every test.
"""

import copy
import json
import logging
from datetime import UTC, date, datetime
from unittest.mock import MagicMock
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from services.rag_api import fred
from services.rag_api.cleaning import clean_notes

API_KEY = "k" * 32


def mock_response(payload: object = None, raw: bytes | None = None) -> MagicMock:
    response = MagicMock()
    body = json.dumps(payload).encode() if raw is None else raw
    response.__enter__.return_value.read.return_value = body
    return response


@pytest.fixture
def urlopen(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    mock = MagicMock(name="urlopen")
    monkeypatch.setattr(fred, "urlopen", mock)
    return mock


def observations_payload(observations: list[dict]) -> dict:
    return {
        "realtime_start": "2026-10-14",
        "realtime_end": "2026-10-14",
        "observations": observations,
    }


def fetch(urlopen: MagicMock, observations: list[dict]) -> dict:
    urlopen.return_value = mock_response(observations_payload(observations))
    return fred.get_data("DGS10", date(2024, 1, 1), date(2024, 1, 31), api_key=API_KEY)


def query_of(urlopen: MagicMock) -> dict[str, list[str]]:
    (url,) = urlopen.call_args.args
    return parse_qs(urlsplit(url).query)


# --- request construction ---------------------------------------------------


def test_request_always_uses_https_fred_host_and_json(urlopen: MagicMock) -> None:
    urlopen.return_value = mock_response({})
    fred.request("series", {"series_id": "UNRATE"}, API_KEY)
    (url,) = urlopen.call_args.args
    parts = urlsplit(url)
    assert (parts.scheme, parts.netloc) == ("https", "api.stlouisfed.org")
    assert query_of(urlopen)["file_type"] == ["json"]


def test_explicit_key_beats_environment_and_empty_key_falls_back(
    urlopen: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    urlopen.return_value = mock_response({})
    monkeypatch.setenv("FRED_API_KEY", "from-env")
    fred.request("series", {}, "explicit")
    assert query_of(urlopen)["api_key"] == ["explicit"]
    fred.request("series", {}, "")
    assert query_of(urlopen)["api_key"] == ["from-env"]


def test_empty_environment_key_is_rejected_without_a_request(
    urlopen: MagicMock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FRED_API_KEY", "")
    with pytest.raises(ValueError, match="FRED_API_KEY"):
        fred.get_series_metadata("UNRATE")
    urlopen.assert_not_called()


def test_caller_params_cannot_override_key_or_format(urlopen: MagicMock) -> None:
    urlopen.return_value = mock_response({})
    fred.request("series", {"api_key": "evil", "file_type": "xml"}, API_KEY)
    query = query_of(urlopen)
    assert query["api_key"] == [API_KEY]
    assert query["file_type"] == ["json"]


def test_series_id_and_key_are_url_encoded_not_injected(urlopen: MagicMock) -> None:
    urlopen.return_value = mock_response({"seriess": [{"id": "X"}]})
    fred.get_series_metadata("UNRATE&api_key=evil#frag", api_key="a&b=c d+/")
    query = query_of(urlopen)
    assert query["series_id"] == ["UNRATE&api_key=evil#frag"]
    assert query["api_key"] == ["a&b=c d+/"]
    assert set(query) == {"series_id", "api_key", "file_type"}


def test_get_data_accepts_iso_strings_and_formats_dates_as_iso(
    urlopen: MagicMock,
) -> None:
    urlopen.return_value = mock_response(observations_payload([]))
    fred.get_data("UNRATE", date(2024, 2, 9), "2024-03-01", api_key=API_KEY)
    query = query_of(urlopen)
    assert query["observation_start"] == ["2024-02-09"]
    assert query["observation_end"] == ["2024-03-01"]


def test_popular_series_default_limit_is_1000(urlopen: MagicMock) -> None:
    urlopen.return_value = mock_response({"seriess": []})
    assert fred.get_popular_series(api_key=API_KEY) == []
    assert query_of(urlopen)["limit"] == ["1000"]


def test_response_context_is_closed_after_parsing(urlopen: MagicMock) -> None:
    response = mock_response({"seriess": []})
    urlopen.return_value = response
    fred.request("series", {}, API_KEY)
    response.__exit__.assert_called_once()


# --- metadata records stay raw ---------------------------------------------


def test_metadata_passes_through_unchanged_with_unknown_and_absent_fields(
    urlopen: MagicMock,
) -> None:
    complete = {
        "id": "UNRATE",
        "title": "Unemployment Rate",
        "units": "Percent",
        "frequency": "Monthly",
        "seasonal_adjustment": "Seasonally Adjusted",
        "observation_start": "1948-01-01",
        "notes": "  raw   notes\nuntouched ",
        "brand_new_field": {"nested": [1, 2]},
    }
    sparse = {"id": "ODDBALL", "title": "No units here"}
    payload = {"seriess": [complete, sparse]}
    expected = copy.deepcopy(payload)
    urlopen.return_value = mock_response(payload)
    records = fred.get_popular_series(limit=2, api_key=API_KEY)
    assert records == expected["seriess"]
    # Absent fields are neither invented nor defaulted.
    assert "units" not in records[1]
    assert "frequency" not in records[1]


def test_metadata_returns_first_record_when_several_are_returned(
    urlopen: MagicMock,
) -> None:
    urlopen.return_value = mock_response({"seriess": [{"id": "A"}, {"id": "B"}]})
    assert fred.get_series_metadata("A", api_key=API_KEY) == {"id": "A"}


def test_metadata_with_no_records_raises_instead_of_fabricating(
    urlopen: MagicMock,
) -> None:
    urlopen.return_value = mock_response({"seriess": []})
    with pytest.raises(LookupError):
        fred.get_series_metadata("NOPE", api_key=API_KEY)


@pytest.mark.parametrize(
    "call",
    [
        lambda: fred.get_popular_series(api_key=API_KEY),
        lambda: fred.get_series_metadata("UNRATE", api_key=API_KEY),
    ],
    ids=["popular", "single"],
)
def test_error_payload_without_seriess_raises_instead_of_returning_records(
    urlopen: MagicMock, call
) -> None:
    urlopen.return_value = mock_response(
        {
            "error_code": 400,
            "error_message": "Bad Request. Variable api_key is not set.",
        }
    )
    with pytest.raises((KeyError, ValueError, LookupError)):
        call()


# --- observations: missing values and field preservation --------------------


def test_only_the_exact_dot_marker_becomes_none_and_real_zero_survives(
    urlopen: MagicMock,
) -> None:
    data = fetch(
        urlopen,
        [
            {"date": "2024-01-01", "value": "."},
            {"date": "2024-01-02", "value": "0"},
            {"date": "2024-01-03", "value": "0.0"},
            {"date": "2024-01-04", "value": "-0.50"},
            {"date": "2024-01-05", "value": None},
        ],
    )
    assert [o["value"] for o in data["observations"]] == [
        None,
        "0",
        "0.0",
        "-0.50",
        None,
    ]


def test_values_stay_exact_strings_never_floats(urlopen: MagicMock) -> None:
    data = fetch(
        urlopen,
        [
            {"date": "2024-01-01", "value": "4.10"},
            {"date": "2024-01-02", "value": "123456789.123456789"},
        ],
    )
    values = [o["value"] for o in data["observations"]]
    assert values == ["4.10", "123456789.123456789"]
    assert all(isinstance(v, str) for v in values)


def test_all_missing_series_is_all_none_not_dropped_or_zero(
    urlopen: MagicMock,
) -> None:
    rows = [{"date": f"2024-01-0{day}", "value": "."} for day in range(1, 6)]
    data = fetch(urlopen, rows)
    assert [o["date"] for o in data["observations"]] == [r["date"] for r in rows]
    assert [o["value"] for o in data["observations"]] == [None] * 5


def test_empty_observation_list_gives_empty_list_with_provenance(
    urlopen: MagicMock,
) -> None:
    data = fetch(urlopen, [])
    assert data["observations"] == []
    assert (data["series_id"], data["realtime_start"], data["realtime_end"]) == (
        "DGS10",
        "2026-10-14",
        "2026-10-14",
    )


def test_observation_order_and_dates_are_preserved(urlopen: MagicMock) -> None:
    rows = [
        {"date": "2024-03-01", "value": "3"},
        {"date": "2024-01-01", "value": "1"},
        {"date": "2024-02-01", "value": "."},
    ]
    data = fetch(urlopen, rows)
    assert data["observations"] == [
        {"date": "2024-03-01", "value": "3"},
        {"date": "2024-01-01", "value": "1"},
        {"date": "2024-02-01", "value": None},
    ]


def test_normalized_records_hold_only_date_and_value(urlopen: MagicMock) -> None:
    data = fetch(
        urlopen,
        [
            {
                "realtime_start": "2026-10-14",
                "realtime_end": "2026-10-14",
                "date": "2024-01-01",
                "value": "5.1",
            }
        ],
    )
    assert data["observations"] == [{"date": "2024-01-01", "value": "5.1"}]


def test_raw_payload_is_not_mutated_and_not_aliased(urlopen: MagicMock) -> None:
    payload = observations_payload(
        [{"date": "2024-01-01", "value": "."}, {"date": "2024-01-02", "value": "2"}]
    )
    pristine = copy.deepcopy(payload)
    urlopen.return_value = mock_response(payload)
    data = fred.get_data("DGS10", date(2024, 1, 1), date(2024, 1, 2), api_key=API_KEY)
    assert payload == pristine
    assert data["observations"] is not payload["observations"]
    data["observations"][0]["value"] = "changed"
    assert payload["observations"][0]["value"] == "."


def test_provenance_fields_are_copied_from_the_response(urlopen: MagicMock) -> None:
    urlopen.return_value = mock_response(
        {
            "realtime_start": "2020-05-01",
            "realtime_end": "2020-05-31",
            "observations": [],
        }
    )
    data = fred.get_data("  GDP  ", date(2020, 1, 1), date(2020, 4, 1), api_key=API_KEY)
    assert data["series_id"] == "GDP"
    assert (data["realtime_start"], data["realtime_end"]) == (
        "2020-05-01",
        "2020-05-31",
    )
    assert set(data) == {
        "series_id",
        "retrieved_at",
        "realtime_start",
        "realtime_end",
        "observations",
    }


def test_retrieved_at_is_utc_iso_timestamp_at_second_precision(
    urlopen: MagicMock,
) -> None:
    before = datetime.now(UTC).replace(microsecond=0)
    data = fetch(urlopen, [])
    after = datetime.now(UTC)
    stamp = datetime.fromisoformat(data["retrieved_at"])
    assert stamp.utcoffset() == UTC.utcoffset(None)
    assert stamp.microsecond == 0
    assert before <= stamp <= after


# --- malformed responses fail loudly ---------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {"realtime_end": "x", "observations": []},
        {"realtime_start": "x", "observations": []},
        {"realtime_start": "x", "realtime_end": "x"},
        observations_payload([{"date": "2024-01-01"}]),
        observations_payload([{"value": "1"}]),
    ],
    ids=["no-start", "no-end", "no-observations", "no-value", "no-date"],
)
def test_missing_keys_raise_instead_of_defaulting(
    urlopen: MagicMock, payload: dict
) -> None:
    urlopen.return_value = mock_response(payload)
    with pytest.raises((KeyError, ValueError, LookupError)):
        fred.get_data("DGS10", date(2024, 1, 1), date(2024, 1, 2), api_key=API_KEY)


@pytest.mark.parametrize("raw", [b"", b"<html>Bad Gateway</html>", b'{"seriess": ['])
def test_non_json_body_error_does_not_leak_the_api_key(
    urlopen: MagicMock, raw: bytes
) -> None:
    urlopen.return_value = mock_response(raw=raw)
    with pytest.raises(ValueError) as excinfo:
        fred.request("series", {}, API_KEY)
    assert API_KEY not in str(excinfo.value)


def test_transport_errors_propagate_unchanged(urlopen: MagicMock) -> None:
    failure = URLError("connection refused")
    urlopen.side_effect = failure
    with pytest.raises(URLError) as excinfo:
        fred.get_series_metadata("UNRATE", api_key=API_KEY)
    assert excinfo.value is failure


# Regression guard: the key sits in the request URL, so any future logging of
# URLs or requests must not emit it.
def test_key_is_not_written_to_logs_or_stdout(
    urlopen: MagicMock,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    caplog.set_level(logging.DEBUG)
    urlopen.return_value = mock_response(observations_payload([]))
    fred.get_data("DGS10", date(2024, 1, 1), date(2024, 1, 2), api_key=API_KEY)
    out = capsys.readouterr()
    assert API_KEY not in caplog.text
    assert API_KEY not in out.out + out.err


# --- note cleaning edge cases ----------------------------------------------


@pytest.mark.parametrize("notes", ["", "   ", "\n\n\t \n", "\ufffd\ufffd"])
def test_blank_or_replacement_only_notes_give_no_sentences(notes: str) -> None:
    assert clean_notes(notes) == []


def test_notes_that_are_only_boilerplate_give_no_sentences() -> None:
    notes = (
        "Copyright 2020, Example Corp. Reprinted with permission.\n\n"
        "For more information, please visit the source."
    )
    assert clean_notes(notes) == []


def test_boilerplate_matching_ignores_case() -> None:
    assert clean_notes(
        "COPYRIGHT 2020, Example. The index is seasonally adjusted."
    ) == ["The index is seasonally adjusted."]


def test_starting_in_is_dropped_only_at_the_start_of_a_sentence() -> None:
    notes = (
        "Starting in 1990, the series was revised. Data starting in 1990 are annual."
    )
    assert clean_notes(notes) == ["Data starting in 1990 are annual."]


def test_html_tags_are_removed_and_adjacent_paragraphs_still_split() -> None:
    notes = "<p>The rate is monthly.</p><p>It is <b>not</b> seasonally adjusted.</p>"
    assert clean_notes(notes) == [
        "The rate is monthly.",
        "It is not seasonally adjusted.",
    ]


def test_replacement_characters_tabs_and_nbsp_are_normalized() -> None:
    notes = "Index\ufffd of prices\tmeasured\u00a0 monthly\r\nand  quarterly."
    assert clean_notes(notes) == ["Index of prices measured monthly", "and quarterly."]


def test_line_breaks_split_sentences_without_terminal_punctuation() -> None:
    assert clean_notes("First line\n\nSecond line\nThird line") == [
        "First line",
        "Second line",
        "Third line",
    ]


def test_question_and_exclamation_marks_end_sentences() -> None:
    assert clean_notes("Is it seasonal? Yes it is! Adjusted monthly.") == [
        "Is it seasonal?",
        "Yes it is!",
        "Adjusted monthly.",
    ]


def test_decimals_and_lowercase_abbreviation_text_are_not_split() -> None:
    notes = "The rate rose 3.5 percent in Dec. 2020 versus the U.S. average."
    assert clean_notes(notes) == [notes]


def test_clean_notes_is_idempotent_and_returns_plain_strings() -> None:
    notes = (
        "First one here. Second (https://example.org/x) one.\n\nThird <i>one</i> here."
    )
    once = clean_notes(notes)
    assert once == ["First one here.", "Second one.", "Third one here."]
    assert clean_notes(" ".join(once)) == once
    assert all(type(sentence) is str for sentence in once)


def test_clean_notes_does_not_alter_the_raw_notes_input() -> None:
    raw = "Keep <b>me</b> raw.  Copyright 2020."
    snapshot = str(raw)
    clean_notes(raw)
    assert raw == snapshot


def test_descriptive_sentence_mentioning_price_data_is_kept() -> None:
    notes = "Consumer price data are collected monthly for 80 cities."
    assert clean_notes(notes) == [notes]


def test_ice_data_licensing_sentence_is_still_dropped() -> None:
    notes = "Measures crude output. Source: ICE Data Indices, LLC, used with permission."
    assert clean_notes(notes) == ["Measures crude output."]


@pytest.mark.xfail(
    strict=True,
    reason=(
        "A bare URL followed by a period swallows the period, so the sentence "
        "boundary is lost and the descriptive sentence merges with the next one."
    ),
)
def test_bare_url_before_a_period_does_not_merge_into_boilerplate() -> None:
    notes = "Measures total output, see https://example.org/a. Copyright 2020, Example."
    assert any(s.startswith("Measures total output") for s in clean_notes(notes))


@pytest.mark.xfail(
    strict=True,
    reason=(
        "LINKS_AND_TAGS stops a parenthesised link at the first ')', so a URL "
        "containing parentheses leaves a stray ')' in the cleaned sentence."
    ),
)
def test_parenthesised_link_with_nested_parentheses_is_fully_removed() -> None:
    notes = "The page (https://en.wikipedia.org/wiki/Foo_(bar)) explains it."
    assert clean_notes(notes) == ["The page explains it."]
