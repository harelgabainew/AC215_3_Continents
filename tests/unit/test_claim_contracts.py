"""Unit tests for the claim and analysis contract models.

These pin the validation rules of ``antagonist_contracts.models`` that a
producer or consumer relies on: request limits, exact decimal text, explicit
nulls, timezone-aware timestamps, unresolved claim fields, enum vocabularies,
JSON round trips, closed (no extra fields) objects and agreement with the
published JSON schemas. Cross-statement argument rules, the discussion/ERE
envelopes and schema-equality drift are covered under ``tests/contracts``.
"""

import json
import math
from copy import deepcopy
from datetime import timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from antagonist_contracts import (
    SCHEMA_VERSION,
    AnalysisResponse,
    AnalyzeRequest,
    Calculation,
    ClaimResult,
    ClaimSpec,
    GroundingInfo,
    Observation,
    RerankingInfo,
    ResolvedPeriod,
    SeriesCandidate,
    TimeContext,
    VerificationCheck,
    VerificationMetric,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "packages/contracts/schemas"
EXAMPLES = ROOT / "packages/contracts/examples"
EXAMPLE_PATHS = sorted(EXAMPLES.glob("analysis_response.*.json"))
JEV_RESPONSES = ROOT / "tests/fixtures/jev/responses.json"


def load_schema(name):
    return json.loads((SCHEMAS / f"{name}.json").read_text(encoding="utf-8"))


RESPONSE_SCHEMA = load_schema("analysis_response")
REQUEST_SCHEMA = load_schema("analyze_request")


def single_error(excinfo):
    """Return the only error of a ValidationError as (location, type)."""
    errors = excinfo.value.errors()
    assert len(errors) == 1, errors
    return errors[0]["loc"], errors[0]["type"]


def schema_enum(definition, field):
    """Enum values of a (possibly nullable) property of a published $defs entry.

    ``definition=None`` addresses the root AnalysisResponse object.
    """
    schema = RESPONSE_SCHEMA if definition is None else RESPONSE_SCHEMA["$defs"][definition]
    prop = schema["properties"][field]
    for branch in prop.get("anyOf", [prop]):
        if "enum" in branch:
            return branch["enum"]
    raise AssertionError(f"{definition}.{field} has no enum in the schema")


def observation_data(**overrides):
    data = {
        "observation_id": "obs-1",
        "series_id": "UNRATE",
        "date": "2024-05-01",
        "value": "3.9",
        "units": "Percent",
        "source": "Synthetic test fixture",
        "provider": "Test fixture",
        "acquired_at": "2026-10-15T10:00:00Z",
    }
    data.update(overrides)
    return data


def claim_data(**overrides):
    data = {"claim_text": "Unemployment was higher in June.", "parser_version": "t-1"}
    data.update(overrides)
    return data


def result_data(**overrides):
    data = {
        "claim": claim_data(),
        "eligibility": "in_scope",
        "verdict": None,
        "explanation": "Nothing was verified.",
    }
    data.update(overrides)
    return data


def check_data(**overrides):
    data = {
        "kind": "compare",
        "left": {"series": ["UNRATE"]},
        "periods": ["2024-05"],
        "operator": "higher",
    }
    data.update(overrides)
    return data


def reranking_data(**overrides):
    data = {
        "status": "applied",
        "model_version": "reranker-1",
        "policy_version": "policy-1",
        "score": 0.5,
        "original_rank": 3,
        "rank": 1,
    }
    data.update(overrides)
    return data


def response_data(**overrides):
    data = {
        "analysis_id": "a-1",
        "execution_mode": "live",
        "submitted_text": "Text.",
        "claim_results": [],
    }
    data.update(overrides)
    return data


# --- AnalyzeRequest -------------------------------------------------------


@pytest.mark.parametrize("text", ["", " ", "\n\t \r\n", "  "])
def test_blank_request_text_is_rejected(text):
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text=text)
    assert single_error(excinfo) == (("text",), "string_too_short")


def test_request_text_limit_matches_published_schema_and_is_inclusive():
    limit = REQUEST_SCHEMA["properties"]["text"]["maxLength"]
    assert limit == 8000
    assert REQUEST_SCHEMA["properties"]["text"]["minLength"] == 1

    assert len(AnalyzeRequest(text="a" * limit).text) == limit
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text="a" * (limit + 1))
    assert single_error(excinfo) == (("text",), "string_too_long")


def test_request_text_is_stripped_before_length_is_checked():
    padded = AnalyzeRequest(text="  \n" + "a" * 8000 + "\t  ")
    assert padded.text == "a" * 8000

    # Padding never counts towards the limit, so it cannot cause a rejection.
    assert AnalyzeRequest(text="a" + " " * 9000).text == "a"
    # Interior whitespace is content and is preserved.
    assert AnalyzeRequest(text=" a  b\nc ").text == "a  b\nc"


@pytest.mark.parametrize("text", [None, 5, ["claim"], {"text": "claim"}])
def test_request_text_must_be_a_string(text):
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text=text)
    assert single_error(excinfo)[0] == ("text",)


def test_request_requires_text_and_defaults_everything_else():
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest.model_validate({})
    assert single_error(excinfo) == (("text",), "missing")
    assert REQUEST_SCHEMA["required"] == ["text"]

    request = AnalyzeRequest(text="claim")
    assert request.input_type == "single_claim"
    assert request.reference_date is None
    assert request.time_zone == "UTC"


@pytest.mark.parametrize("value", REQUEST_SCHEMA["properties"]["input_type"]["enum"])
def test_request_input_type_accepts_published_values(value):
    assert AnalyzeRequest(text="claim", input_type=value).input_type == value


def test_request_input_type_vocabulary_is_closed():
    assert set(REQUEST_SCHEMA["properties"]["input_type"]["enum"]) == {
        "single_claim",
        "discussion",
    }
    for bad in ("Discussion", "argument", ""):
        with pytest.raises(ValidationError) as excinfo:
            AnalyzeRequest(text="claim", input_type=bad)
        assert single_error(excinfo) == (("input_type",), "literal_error")


@pytest.mark.parametrize("value", ["2026-11-23", "2024-02-29", "0001-01-01"])
def test_request_reference_date_accepts_real_calendar_dates(value):
    assert AnalyzeRequest(text="claim", reference_date=value).reference_date == value


@pytest.mark.parametrize(
    "value",
    [
        "2026-02-30",  # shaped like a date but not on the calendar
        "2025-02-29",  # not a leap year
        "2026-13-01",
        "2026-00-10",
        "2026-2-3",  # not zero padded
        "20261123",
        "2026-11-23T00:00:00",
        "2026-11-23\n",
        " 2026-11-23",
        "٢٠٢٦-٠١-٠١",  # non-ASCII digits
    ],
)
def test_request_reference_date_rejects_malformed_or_impossible_dates(value):
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text="claim", reference_date=value)
    assert single_error(excinfo)[0] == ("reference_date",)


def test_request_reference_date_is_not_coerced_from_numbers():
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text="claim", reference_date=20261123)
    assert single_error(excinfo) == (("reference_date",), "string_type")


@pytest.mark.parametrize("zone", ["UTC", "Asia/Jerusalem", "America/New_York"])
def test_request_time_zone_accepts_named_iana_zones(zone):
    assert AnalyzeRequest(text="claim", time_zone=zone).time_zone == zone


@pytest.mark.parametrize(
    "zone", ["", "Mars/Base", "../etc/passwd", "/", "Asia/Jerusalem/", "\x00"]
)
def test_request_time_zone_rejects_unknown_or_path_like_names(zone):
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text="claim", time_zone=zone)
    location, error_type = single_error(excinfo)
    assert location == ("time_zone",)
    assert error_type == "value_error"
    assert "IANA time zone" in excinfo.value.errors()[0]["msg"]


def test_request_time_zone_cannot_be_null():
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest(text="claim", time_zone=None)
    assert single_error(excinfo) == (("time_zone",), "string_type")


@pytest.mark.parametrize("field", ["timeZone", "referenceDate", "extra", "Text"])
def test_request_rejects_unknown_and_misspelled_fields(field):
    with pytest.raises(ValidationError) as excinfo:
        AnalyzeRequest.model_validate({"text": "claim", field: "x"})
    assert single_error(excinfo) == ((field,), "extra_forbidden")


def test_request_json_round_trip_is_lossless():
    request = AnalyzeRequest(
        text="  Unemployment rose.  ",
        input_type="discussion",
        reference_date="2026-11-23",
        time_zone="Asia/Jerusalem",
    )
    assert AnalyzeRequest.model_validate_json(request.model_dump_json()) == request
    assert json.loads(request.model_dump_json()) == {
        "text": "Unemployment rose.",
        "input_type": "discussion",
        "reference_date": "2026-11-23",
        "time_zone": "Asia/Jerusalem",
    }


def test_request_reference_date_published_pattern_agrees_with_model():
    prop = REQUEST_SCHEMA["properties"]["reference_date"]
    assert {"type": "null"} in prop["anyOf"]
    pattern = next(b["pattern"] for b in prop["anyOf"] if "pattern" in b)
    assert pattern == r"^\d{4}-\d{2}-\d{2}$"
    assert AnalyzeRequest(text="claim", reference_date=None).reference_date is None


# --- Observation ----------------------------------------------------------


def test_observation_null_value_stays_null_through_every_round_trip():
    observation = Observation(**observation_data(value=None))
    assert observation.value is None
    assert observation.model_dump()["value"] is None
    assert observation.model_dump(mode="json")["value"] is None

    wire = observation.model_dump_json()
    assert json.loads(wire)["value"] is None
    assert Observation.model_validate_json(wire).value is None


def test_observation_value_is_required_even_though_it_may_be_null():
    data = observation_data()
    del data["value"]
    with pytest.raises(ValidationError) as excinfo:
        Observation(**data)
    assert single_error(excinfo) == (("value",), "missing")

    schema = RESPONSE_SCHEMA["$defs"]["Observation"]
    assert "value" in schema["required"]
    assert {"type": "null"} in schema["properties"]["value"]["anyOf"]


@pytest.mark.parametrize("value", ["0", "-0.0", "4.10", "007", "-1.5", "1234567.890"])
def test_observation_value_text_is_preserved_verbatim(value):
    observation = Observation(**observation_data(value=value))
    assert observation.value == value
    assert json.loads(observation.model_dump_json())["value"] == value
    assert Observation.model_validate_json(observation.model_dump_json()).value == value


@pytest.mark.parametrize(
    "value", ["", "1.", ".5", "+1", "1,000", " 1", "1 ", "1\n", "--1", "1.2.3"]
)
def test_observation_value_rejects_non_decimal_text(value):
    # The empty string in particular must not stand in for a missing (null) value.
    with pytest.raises(ValidationError) as excinfo:
        Observation(**observation_data(value=value))
    assert single_error(excinfo) == (("value",), "string_pattern_mismatch")


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DecimalText uses \\d, which pydantic's Rust regex matches against all Unicode "
        "digits, so Observation(value='\u0661') validates although JSON-schema consumers "
        "(ECMAScript \\d is ASCII only) would reject the same published pattern"
    ),
)
def test_observation_value_rejects_non_ascii_digits():
    with pytest.raises(ValidationError):
        Observation(**observation_data(value="\u0661.\u0665"))


@pytest.mark.parametrize("value", [3, True, [], {}])
def test_observation_value_is_never_coerced_from_non_strings(value):
    with pytest.raises(ValidationError) as excinfo:
        Observation(**observation_data(value=value))
    assert single_error(excinfo)[0] == ("value",)


@pytest.mark.parametrize("stamp", ["2026-10-15T10:00:00", "2026-10-15T10:00:00.5"])
def test_observation_acquisition_time_must_be_timezone_aware(stamp):
    with pytest.raises(ValidationError) as excinfo:
        Observation(**observation_data(acquired_at=stamp))
    assert single_error(excinfo) == (("acquired_at",), "timezone_aware")


def test_observation_acquisition_time_keeps_its_offset_and_instant():
    utc = Observation(**observation_data(acquired_at="2026-10-15T10:00:00Z"))
    assert utc.acquired_at.utcoffset() == timedelta(0)
    assert json.loads(utc.model_dump_json())["acquired_at"] == "2026-10-15T10:00:00Z"

    shifted = Observation(**observation_data(acquired_at="2026-10-15T12:00:00+02:00"))
    assert shifted.acquired_at.utcoffset() == timedelta(hours=2)
    assert shifted.acquired_at == utc.acquired_at
    again = Observation.model_validate_json(shifted.model_dump_json())
    assert again.acquired_at.utcoffset() == timedelta(hours=2)
    assert again == shifted


def test_observation_optional_provenance_defaults_to_null_not_empty_text():
    observation = Observation(**observation_data())
    for field in (
        "realtime_start",
        "realtime_end",
        "frequency",
        "seasonal_adjustment",
        "geography",
        "source_url",
        "snapshot_id",
        "vintage_date",
    ):
        assert getattr(observation, field) is None, field


@pytest.mark.parametrize(
    "field",
    ["observation_id", "series_id", "date", "units", "source", "provider", "acquired_at"],
)
def test_observation_required_fields(field):
    data = observation_data()
    del data[field]
    with pytest.raises(ValidationError) as excinfo:
        Observation(**data)
    assert single_error(excinfo) == ((field,), "missing")


# --- ClaimSpec and verification checks -----------------------------------


UNRESOLVED_SEMANTIC_FIELDS = [
    "metric",
    "series_id",
    "geography",
    "period_a",
    "period_b",
    "aggregation",
    "operator",
    "claimed_quantity",
    "claimed_quantity_unit",
    "unit",
    "temporal_issue",
    "verification_check",
]


def test_claim_spec_does_not_invent_values_for_unresolved_fields():
    claim = ClaimSpec(**claim_data())
    for field in UNRESOLVED_SEMANTIC_FIELDS:
        assert getattr(claim, field) is None, field
    assert claim.unresolved_fields == []
    assert claim.resolved_periods == []


def test_claim_spec_carries_unresolved_fields_alongside_null_values():
    claim = ClaimSpec(
        **claim_data(
            series_id="UNRATE",
            period_a="2024-05-01",
            unresolved_fields=["period_b", "operator"],
        )
    )
    assert claim.unresolved_fields == ["period_b", "operator"]
    assert claim.period_b is None
    assert claim.operator is None

    dumped = json.loads(claim.model_dump_json())
    assert dumped["unresolved_fields"] == ["period_b", "operator"]
    assert dumped["period_b"] is None
    assert dumped["operator"] is None
    assert ClaimSpec.model_validate(dumped) == claim


@pytest.mark.parametrize("field", ["claim_text", "parser_version"])
def test_claim_spec_requires_text_and_parser_version(field):
    data = claim_data()
    del data[field]
    with pytest.raises(ValidationError) as excinfo:
        ClaimSpec(**data)
    assert single_error(excinfo) == ((field,), "missing")


def test_claim_spec_transformation_and_basis_defaults_and_vocabularies():
    claim = ClaimSpec(**claim_data())
    assert claim.claim_id == "claim-1"
    assert claim.transformation == "absolute_change"
    assert claim.comparison_basis == "point"

    for value in schema_enum("ClaimSpec", "transformation"):
        assert ClaimSpec(**claim_data(transformation=value)).transformation == value
    for value in schema_enum("ClaimSpec", "comparison_basis"):
        assert ClaimSpec(**claim_data(comparison_basis=value)).comparison_basis == value
    for field, bad in (
        ("transformation", "percent_change"),
        ("comparison_basis", "yoy"),
    ):
        with pytest.raises(ValidationError) as excinfo:
            ClaimSpec(**claim_data(**{field: bad}))
        assert single_error(excinfo) == ((field,), "literal_error")


def test_claim_spec_claimed_quantity_is_decimal_text_not_a_float():
    assert ClaimSpec(**claim_data(claimed_quantity="-0.50")).claimed_quantity == "-0.50"
    with pytest.raises(ValidationError) as excinfo:
        ClaimSpec(**claim_data(claimed_quantity=0.5))
    assert single_error(excinfo) == (("claimed_quantity",), "string_type")
    for bad in ("1e3", "50%", "NaN", "$5"):
        with pytest.raises(ValidationError) as excinfo:
            ClaimSpec(**claim_data(claimed_quantity=bad))
        assert single_error(excinfo) == (("claimed_quantity",), "string_pattern_mismatch")


def test_claim_spec_with_nested_check_and_periods_survives_json_round_trip():
    claim = ClaimSpec(
        **claim_data(
            transformation="relative_percent_change",
            comparison_basis="year_over_year",
            claimed_quantity="2.50",
            resolved_periods=[
                {
                    "expression": "last year",
                    "start": "2025-01-01",
                    "end": "2025-12-31",
                    "granularity": "year",
                }
            ],
            temporal_issue="Relative date resolved from the submission date.",
            verification_check=check_data(
                kind="change",
                right={"series": ["CPIAUCSL", "CPILFESL"], "transform": "yoy"},
                periods=["2025-01", "2025-12"],
                measure="percent",
                quantity="2.50",
                scale="0.01",
                direction=-1,
            ),
        )
    )
    again = ClaimSpec.model_validate_json(claim.model_dump_json())
    assert again == claim
    assert again.claimed_quantity == "2.50"
    assert again.verification_check.scale == "0.01"
    assert again.verification_check.direction == -1
    assert again.resolved_periods[0].start.isoformat() == "2025-01-01"


def test_claim_spec_nested_models_also_reject_unknown_fields():
    data = claim_data(
        verification_check=check_data(left={"series": ["UNRATE"], "bogus": 1})
    )
    with pytest.raises(ValidationError) as excinfo:
        ClaimSpec(**data)
    assert single_error(excinfo) == (
        ("verification_check", "left", "bogus"),
        "extra_forbidden",
    )


@pytest.mark.parametrize("operator", schema_enum("VerificationCheck", "operator"))
def test_verification_check_accepts_every_published_operator(operator):
    assert VerificationCheck(**check_data(operator=operator)).operator == operator


@pytest.mark.parametrize(
    "overrides,location,error_type",
    [
        ({"kind": "trend"}, ("kind",), "literal_error"),
        ({"operator": "greater"}, ("operator",), "literal_error"),
        ({"measure": "basis_points"}, ("measure",), "literal_error"),
        ({"periods": []}, ("periods",), "too_short"),
        ({"periods": ["2024-01", "2024-02", "2024-03"]}, ("periods",), "too_long"),
        ({"direction": 0}, ("direction",), "literal_error"),
        ({"quantity": "1e3"}, ("quantity",), "string_pattern_mismatch"),
        ({"scale": 1}, ("scale",), "string_type"),
        ({"left": {"series": []}}, ("left", "series"), "too_short"),
        ({"left": {"series": list("ABCDE")}}, ("left", "series"), "too_long"),
        ({"left": {"series": ["A"], "transform": "mom"}}, ("left", "transform"), "literal_error"),
    ],
)
def test_verification_check_rejects_out_of_range_values(overrides, location, error_type):
    with pytest.raises(ValidationError) as excinfo:
        VerificationCheck(**check_data(**overrides))
    assert single_error(excinfo) == (location, error_type)


def test_verification_check_defaults_and_boundaries():
    check = VerificationCheck(**check_data(periods=["2024-01", "2024-02"]))
    assert check.right is None
    assert (check.measure, check.scale, check.direction) == ("absolute", "1", 1)
    assert check.left == VerificationMetric(series=["UNRATE"])
    assert check.left.transform == "level"
    assert check.left.magnitude is False
    assert check.left.daily is None
    assert len(VerificationMetric(series=list("ABCD")).series) == 4
    assert VerificationCheck(**check_data(direction=-1)).direction == -1


# --- RerankingInfo and SeriesCandidate -----------------------------------


def test_applied_reranking_requires_model_and_score_provenance():
    reranking = RerankingInfo(**reranking_data())
    assert (reranking.original_rank, reranking.rank) == (3, 1)
    for missing in ({"model_version": None}, {"model_version": ""}, {"score": None}):
        with pytest.raises(ValidationError, match="model and score provenance"):
            RerankingInfo(**reranking_data(**missing))


@pytest.mark.parametrize("status", ["skipped", "unavailable", "busy", "failed"])
def test_non_applied_reranking_preserves_position_and_has_no_score(status):
    kept = RerankingInfo(**reranking_data(status=status, score=None, rank=3))
    assert kept.rank == kept.original_rank == 3
    assert kept.score is None
    with pytest.raises(ValidationError, match="preserve the original position"):
        RerankingInfo(**reranking_data(status=status, score=None, rank=1))
    with pytest.raises(ValidationError, match="preserve the original position"):
        RerankingInfo(**reranking_data(status=status, rank=3))


@pytest.mark.parametrize(
    "overrides,location",
    [
        ({"rank": 0}, ("rank",)),
        ({"original_rank": 0}, ("original_rank",)),
        ({"original_rank": 21}, ("original_rank",)),
        ({"policy_version": ""}, ("policy_version",)),
        ({"status": "pending"}, ("status",)),
        ({"score": math.nan}, ("score",)),
        ({"score": math.inf}, ("score",)),
    ],
)
def test_reranking_rejects_out_of_range_fields(overrides, location):
    with pytest.raises(ValidationError) as excinfo:
        RerankingInfo(**reranking_data(**overrides))
    assert single_error(excinfo)[0] == location


def test_reranking_accepts_rank_bounds():
    info = RerankingInfo(**reranking_data(original_rank=20, rank=1))
    assert info.original_rank == 20
    assert RerankingInfo(**reranking_data(original_rank=1, rank=20)).rank == 20


SERIES_CANDIDATE = {
    "series_id": "UNRATE",
    "title": "Unemployment Rate",
    "units": "Percent",
    "frequency": "Monthly",
    "seasonal_adjustment": "Seasonally Adjusted",
    "provider": "FRED",
    "chunk_id": "UNRATE",
    "score": 0.2,
    "score_type": "cosine distance",
    "embedding_revision": "rev",
}


def test_series_candidate_optional_fields_default_to_null():
    candidate = SeriesCandidate(**SERIES_CANDIDATE)
    assert candidate.reranking is None
    assert candidate.source_url is None
    assert candidate.snapshot_id is None


@pytest.mark.parametrize("score", [math.nan, math.inf, -math.inf])
def test_series_candidate_score_must_be_finite(score):
    with pytest.raises(ValidationError) as excinfo:
        SeriesCandidate(**{**SERIES_CANDIDATE, "score": score})
    assert single_error(excinfo) == (("score",), "finite_number")


# --- Calculation, grounding, time context --------------------------------


def test_calculation_result_is_exact_decimal_text():
    base = {
        "operation": "higher: b > a",
        "expression": "4.1 - 3.9",
        "unit": "percentage points",
        "evidence_ids": ["obs-1", "obs-2"],
        "interpretation": "June exceeds May.",
    }
    assert Calculation(**base, result="0.20").result == "0.20"
    for bad in ("0.2e0", "NaN", "Infinity", ".2"):
        with pytest.raises(ValidationError) as excinfo:
            Calculation(**base, result=bad)
        assert single_error(excinfo) == (("result",), "string_pattern_mismatch")
    with pytest.raises(ValidationError) as excinfo:
        Calculation(**base, result=0.2)
    assert single_error(excinfo) == (("result",), "string_type")


@pytest.mark.parametrize("implementation", schema_enum("GroundingInfo", "implementation"))
def test_grounding_accepts_published_implementations(implementation):
    info = GroundingInfo(implementation=implementation, version="1")
    assert info.model is None
    assert info.prompt_version is None


def test_grounding_rejects_retired_trained_model_implementation():
    # v0.7.0 removed the trained-model implementation; it must not come back silently.
    assert set(schema_enum("GroundingInfo", "implementation")) == {
        "rule_baseline",
        "fixture",
        "jev",
    }
    with pytest.raises(ValidationError) as excinfo:
        GroundingInfo(implementation="trained_model", version="1")
    assert single_error(excinfo) == (("implementation",), "literal_error")


def test_time_context_requires_aware_timestamp_and_fixes_its_policies():
    data = {
        "analyzed_at": "2026-11-23T09:30:00+02:00",
        "reference_date": "2026-11-23",
        "time_zone": "Asia/Jerusalem",
        "reference_source": "user_supplied",
    }
    context = TimeContext(**data)
    assert context.week_starts_on == "Monday"
    assert context.observation_policy == "exact_periods"
    assert context.analyzed_at.utcoffset() == timedelta(hours=2)
    assert TimeContext.model_validate_json(context.model_dump_json()) == context

    with pytest.raises(ValidationError) as excinfo:
        TimeContext(**{**data, "analyzed_at": "2026-11-23T09:30:00"})
    assert single_error(excinfo) == (("analyzed_at",), "timezone_aware")
    for field, bad in (
        ("reference_source", "inferred"),
        ("week_starts_on", "Sunday"),
        ("observation_policy", "latest_vintage"),
    ):
        with pytest.raises(ValidationError) as excinfo:
            TimeContext(**{**data, field: bad})
        assert single_error(excinfo) == ((field,), "literal_error")


@pytest.mark.parametrize("granularity", schema_enum("ResolvedPeriod", "granularity"))
def test_resolved_period_accepts_published_granularities(granularity):
    period = ResolvedPeriod(
        expression="x", start="2024-01-01", end="2024-01-31", granularity=granularity
    )
    assert period.granularity == granularity


def test_resolved_period_dates_must_exist_on_the_calendar():
    with pytest.raises(ValidationError) as excinfo:
        ResolvedPeriod(
            expression="x", start="2025-02-29", end="2025-03-01", granularity="day"
        )
    assert single_error(excinfo)[0] == ("start",)
    with pytest.raises(ValidationError) as excinfo:
        ResolvedPeriod(
            expression="x", start="2025-02-01", end="2025-02-28", granularity="decade"
        )
    assert single_error(excinfo) == (("granularity",), "literal_error")


# --- ClaimResult and AnalysisResponse ------------------------------------


def test_claim_result_verdict_is_required_but_nullable():
    result = ClaimResult(**result_data(verdict=None))
    assert result.verdict is None
    assert json.loads(result.model_dump_json())["verdict"] is None

    data = result_data()
    del data["verdict"]
    with pytest.raises(ValidationError) as excinfo:
        ClaimResult(**data)
    assert single_error(excinfo) == (("verdict",), "missing")

    schema = RESPONSE_SCHEMA["$defs"]["ClaimResult"]
    assert "verdict" in schema["required"]
    assert {"type": "null"} in schema["properties"]["verdict"]["anyOf"]


@pytest.mark.parametrize("verdict", schema_enum("ClaimResult", "verdict"))
def test_claim_result_accepts_published_verdicts(verdict):
    assert ClaimResult(**result_data(verdict=verdict)).verdict == verdict


@pytest.mark.parametrize("verdict", ["supported", "MAYBE", "", "TRUE"])
def test_claim_result_verdict_vocabulary_is_case_sensitive_and_closed(verdict):
    with pytest.raises(ValidationError) as excinfo:
        ClaimResult(**result_data(verdict=verdict))
    assert single_error(excinfo) == (("verdict",), "literal_error")


@pytest.mark.parametrize("eligibility", schema_enum("ClaimResult", "eligibility"))
def test_claim_result_accepts_published_eligibilities(eligibility):
    assert ClaimResult(**result_data(eligibility=eligibility)).eligibility == eligibility


def test_claim_result_eligibility_vocabulary_is_closed():
    assert set(schema_enum("ClaimResult", "eligibility")) == {
        "in_scope",
        "ambiguous",
        "out_of_scope",
        "not_verifiable",
    }
    with pytest.raises(ValidationError) as excinfo:
        ClaimResult(**result_data(eligibility="unsupported"))
    assert single_error(excinfo) == (("eligibility",), "literal_error")


def test_claim_result_collections_default_to_empty_and_optionals_to_null():
    result = ClaimResult(**result_data())
    assert result.reasons == []
    assert result.observations == []
    assert result.calculation is None
    assert result.selected_series is None
    assert result.grounding is None
    assert ClaimResult(**result_data()).reasons is not result.reasons


def test_minimal_analysis_response_defaults_and_requirements():
    response = AnalysisResponse(**response_data())
    assert response.schema_version == SCHEMA_VERSION
    assert response.argument is None
    assert response.time_context is None
    assert response.executions == []
    assert response.relationships == []
    assert response.warnings == []
    for field in ("snapshot_id", "model_version", "verifier_version", "catalog_version"):
        assert getattr(response, field) is None, field

    for field in ("analysis_id", "execution_mode", "submitted_text", "claim_results"):
        data = response_data()
        del data[field]
        with pytest.raises(ValidationError) as excinfo:
            AnalysisResponse(**data)
        assert single_error(excinfo) == ((field,), "missing")
    assert RESPONSE_SCHEMA["required"] == [
        "analysis_id",
        "execution_mode",
        "submitted_text",
        "claim_results",
    ]


def test_schema_version_constant_matches_model_default_and_published_schema():
    assert RESPONSE_SCHEMA["properties"]["schema_version"]["default"] == SCHEMA_VERSION
    assert AnalysisResponse(**response_data()).schema_version == SCHEMA_VERSION
    assert (
        json.loads(AnalysisResponse(**response_data()).model_dump_json())["schema_version"]
        == SCHEMA_VERSION
    )


@pytest.mark.parametrize("mode", schema_enum(None, "execution_mode"))
def test_response_accepts_published_execution_modes(mode):
    assert AnalysisResponse(**response_data(execution_mode=mode)).execution_mode == mode


def test_response_execution_mode_vocabulary_is_closed():
    assert RESPONSE_SCHEMA["properties"]["execution_mode"]["enum"] == [
        "disabled",
        "fixture",
        "snapshot",
        "live",
    ]
    with pytest.raises(ValidationError) as excinfo:
        AnalysisResponse(**response_data(execution_mode="demo"))
    assert single_error(excinfo) == (("execution_mode",), "literal_error")


@pytest.mark.parametrize("field", ["warnings", "claim_results", "executions", "relationships"])
def test_response_lists_cannot_be_null(field):
    with pytest.raises(ValidationError) as excinfo:
        AnalysisResponse(**response_data(**{field: None}))
    assert single_error(excinfo) == ((field,), "list_type")


def test_response_rejects_argument_records_without_an_argument():
    raw = deepcopy(json.loads(JEV_RESPONSES.read_text(encoding="utf-8"))["ARG-006"])
    assert raw["executions"], "fixture must carry executions for this check"
    raw["argument"] = None
    raw["relationships"] = []
    with pytest.raises(ValidationError, match="Argument records require an argument"):
        AnalysisResponse.model_validate(raw)


@pytest.mark.parametrize("path", EXAMPLE_PATHS, ids=lambda p: p.name)
def test_example_responses_round_trip_through_json_without_loss(path):
    original = AnalysisResponse.model_validate_json(path.read_text(encoding="utf-8"))
    again = AnalysisResponse.model_validate_json(original.model_dump_json())
    assert again == original
    assert again.model_dump(mode="json") == original.model_dump(mode="json")


@pytest.mark.parametrize("path", EXAMPLE_PATHS, ids=lambda p: p.name)
def test_example_response_wire_form_is_lossless_for_supplied_values(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    dumped = json.loads(AnalysisResponse.model_validate(raw).model_dump_json())
    assert len(dumped["claim_results"]) == len(raw["claim_results"])
    for raw_result, result in zip(raw["claim_results"], dumped["claim_results"]):
        assert len(result["observations"]) == len(raw_result["observations"])
        assert result["verdict"] == raw_result["verdict"]
        assert result["eligibility"] == raw_result["eligibility"]
        assert result["claim"]["unresolved_fields"] == raw_result["claim"]["unresolved_fields"]
        assert [o["value"] for o in result["observations"]] == [
            o["value"] for o in raw_result["observations"]
        ]
        if raw_result.get("calculation"):
            assert result["calculation"]["result"] == raw_result["calculation"]["result"]


def test_unresolved_claim_fields_survive_a_full_response_round_trip():
    claim = claim_data(unresolved_fields=["period_b"], period_a="2024-05-01")
    response = AnalysisResponse(
        **response_data(
            claim_results=[
                result_data(
                    claim=claim,
                    eligibility="ambiguous",
                    verdict=None,
                    observations=[observation_data(value=None)],
                )
            ]
        )
    )
    wire = json.loads(response.model_dump_json())
    result = wire["claim_results"][0]
    assert result["claim"]["unresolved_fields"] == ["period_b"]
    assert result["claim"]["period_b"] is None
    assert result["verdict"] is None
    assert result["observations"][0]["value"] is None
    assert AnalysisResponse.model_validate(wire) == response


@pytest.mark.parametrize(
    "path,mutate",
    [
        (("surprise",), lambda raw: raw.update(surprise=1)),
        (
            ("claim_results", 0, "surprise"),
            lambda raw: raw["claim_results"][0].update(surprise=1),
        ),
        (
            ("claim_results", 0, "claim", "surprise"),
            lambda raw: raw["claim_results"][0]["claim"].update(surprise=1),
        ),
        (
            ("claim_results", 0, "observations", 0, "surprise"),
            lambda raw: raw["claim_results"][0]["observations"][0].update(surprise=1),
        ),
        (
            ("claim_results", 0, "calculation", "surprise"),
            lambda raw: raw["claim_results"][0]["calculation"].update(surprise=1),
        ),
        (
            ("claim_results", 0, "selected_series", "surprise"),
            lambda raw: raw["claim_results"][0]["selected_series"].update(surprise=1),
        ),
        (
            ("claim_results", 0, "grounding", "surprise"),
            lambda raw: raw["claim_results"][0]["grounding"].update(surprise=1),
        ),
    ],
    ids=lambda value: "/".join(map(str, value)) if isinstance(value, tuple) else None,
)
def test_response_rejects_unknown_fields_at_every_level(path, mutate):
    raw = json.loads((EXAMPLES / "analysis_response.supported.json").read_text("utf-8"))
    AnalysisResponse.model_validate(raw)  # the unmodified example is valid
    mutate(raw)
    with pytest.raises(ValidationError) as excinfo:
        AnalysisResponse.model_validate(raw)
    assert single_error(excinfo) == (path, "extra_forbidden")


# --- Published JSON schemas ----------------------------------------------


def test_published_schemas_close_every_object_to_extra_properties():
    objects = [("analyze_request", REQUEST_SCHEMA)]
    objects.append(("analysis_response", RESPONSE_SCHEMA))
    objects.extend((f"$defs/{name}", d) for name, d in RESPONSE_SCHEMA["$defs"].items())
    assert len(objects) > 20
    for name, definition in objects:
        assert definition.get("type") == "object", name
        assert definition.get("additionalProperties") is False, name


def test_published_schema_decimal_fields_share_the_model_pattern():
    pattern = r"^-?\d+(\.\d+)?$"
    defs = RESPONSE_SCHEMA["$defs"]

    def patterns(prop):
        return [b["pattern"] for b in prop.get("anyOf", [prop]) if "pattern" in b]

    assert patterns(defs["Observation"]["properties"]["value"]) == [pattern]
    assert patterns(defs["Calculation"]["properties"]["result"]) == [pattern]
    assert patterns(defs["ClaimSpec"]["properties"]["claimed_quantity"]) == [pattern]
    assert patterns(defs["VerificationCheck"]["properties"]["quantity"]) == [pattern]
    assert patterns(defs["VerificationCheck"]["properties"]["scale"]) == [pattern]
    # No decimal-bearing field is published as a JSON number.
    for definition, field in (("Observation", "value"), ("Calculation", "result")):
        prop = defs[definition]["properties"][field]
        assert all(b.get("type") != "number" for b in prop.get("anyOf", [prop]))


def test_published_schema_enum_vocabularies_are_complete():
    # A value the model accepts but the schema omits would break generated clients,
    # so pin the full published vocabularies the frontend narrows against.
    expected = {
        ("VerificationCheck", "operator"): {
            "higher", "lower", "same", "above", "below", "equal", "about", "more", "less",
        },
        ("VerificationCheck", "kind"): {"compare", "cross", "value", "change"},
        ("VerificationCheck", "measure"): {"absolute", "percent", "pp", "percent_or_pp"},
        ("VerificationMetric", "transform"): {"level", "yoy"},
        ("RerankingInfo", "status"): {
            "applied", "skipped", "unavailable", "busy", "failed",
        },
        ("ResolvedPeriod", "granularity"): {
            "day", "month", "year", "week", "rolling_days",
        },
        ("TimeContext", "reference_source"): {"submission", "user_supplied"},
        ("ClaimResult", "verdict"): {"SUPPORTED", "REFUTED", "INSUFFICIENT_EVIDENCE"},
    }
    for (definition, field), values in expected.items():
        assert set(schema_enum(definition, field)) == values, (definition, field)
    assert RESPONSE_SCHEMA["$defs"]["VerificationCheck"]["properties"]["direction"][
        "enum"
    ] == [-1, 1]
