# Claim preparation logic and provider boundaries.
"""Preparation semantics and provider boundaries; offline controlled execution."""

from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from antagonist_api.errors import DependencyUnavailable
from antagonist_api.orchestration.preparation import PreparationEngine, verify_prepared
from antagonist_contracts import Observation
from antagonist_contracts.argument import Argument, PreparedArgument
from antagonist_contracts.preparation import PreparationRequest, PreparationResult
from antagonist_ml.catalog import CATALOG
from antagonist_ml.inference.preparation import (
    assemble,
    review_decisions,
    review_request,
    validate_proposal,
)

TEXT = "The US unemployment rate rose by 0.2 percentage point to 3.9 percent in February 2024."


def test_proposal_vertex_wire_keeps_nullable_meaning_and_typed_provenance():
    from antagonist_api.discussion.generation import vertex_schema
    from antagonist_contracts.preparation import PreparationProposal

    wire = vertex_schema(PreparationProposal.model_json_schema())
    item = wire["properties"]["predicates"]["items"]["properties"]
    interpretation = item["interpretation"]["properties"]
    assert interpretation["metric"] == {"type": "string", "nullable": True}
    assert interpretation["quantity"]["nullable"] is True
    assert interpretation["direction"] == {"type": "integer"}
    assert set(item["field_sources"]["required"]) == {
        "metric",
        "periods",
        "quantity",
        "operation",
        "ownership",
        "context",
    }


def request(text=TEXT, context=()):
    return PreparationRequest(
        source={"id": "claim", "text": text},
        reference_date="2026-11-30",
        context=list(context),
    )


def proposal(text=TEXT):
    result = {
        "predicates": [
            {
                "quote": text,
                "interpretation": {
                    "description": "Unemployment rose by 0.2 percentage points",
                    "ownership": "asserted",
                    "metric": "UNRATE",
                    "operation": "change",
                    "periods": ["2024-01", "2024-02"],
                    "quantity": "0.2",
                    "quantity_quote": "0.2 percentage point",
                    "measure": "pp",
                    "operator": "about",
                },
            },
            {
                "quote": text,
                "interpretation": {
                    "description": "Unemployment was 3.9 percent",
                    "ownership": "asserted",
                    "metric": "UNRATE",
                    "operation": "value",
                    "periods": ["2024-02"],
                    "quantity": "3.9",
                    "quantity_quote": "3.9 percent",
                    "measure": "absolute",
                    "operator": "about",
                },
            },
        ]
    }
    for item in result["predicates"]:
        item["field_sources"] = {
            field: ["claim"]
            for field in (
                "metric",
                "periods",
                "quantity",
                "operation",
                "ownership",
                "context",
            )
        }
    return result


def response(payload, changes=None):
    picks = changes or {}
    return {
        "answers": {
            key: {
                "type": "choice",
                "choice": picks.get(key, "yes"),
                "confidence": 0.4,
                "probabilities": {
                    option: float(option == picks.get(key, "yes"))
                    for option in question["criteria"]
                },
            }
            for key, question in payload["questions"].items()
        },
        "usage": {"input_tokens": 50, "output_tokens": 30},
    }


def prepare(raw=None, source=None, decisions=None):
    source = source or request()
    raw = raw or proposal()
    for item in raw["predicates"]:
        item.setdefault(
            "field_sources",
            {
                field: ["claim"]
                for field in (
                    "metric",
                    "periods",
                    "quantity",
                    "operation",
                    "ownership",
                    "context",
                )
            },
        )
    plan = validate_proposal(source, raw, {"UNRATE", "PCEPI"})
    payload = review_request(source, plan)
    reviews = review_decisions(response(payload, decisions), payload)
    return assemble(source, plan, reviews, preparation_id="test", attempts=1)


def test_shared_source_predicates_compile_independently_and_legacy_stays_strict():
    result = prepare()
    assert result.status == "ready"
    assert [p.claim.verification_check.kind for p in result.predicates] == [
        "change",
        "value",
    ]
    assert result.predicates[0].evidence == result.predicates[1].evidence
    assert (
        PreparedArgument.model_validate(result.argument.model_dump()).schema_version
        == "argument-1.1"
    )
    legacy = result.argument.model_dump()
    legacy["schema_version"] = "argument-1.0"
    for s in legacy["statements"]:
        del s["interpretation_key"]
    with pytest.raises(ValidationError, match="overlapping"):
        Argument.model_validate(legacy)


def test_false_literal_is_not_repaired_to_truth_and_reaches_existing_verifier():
    source = request("The US unemployment rate was 95 percent in April 2020.")
    raw = {
        "predicates": [
            {
                "quote": source.source.text,
                "interpretation": {
                    "description": "Unemployment was 95 percent",
                    "ownership": "asserted",
                    "metric": "UNRATE",
                    "operation": "value",
                    "periods": ["2020-04"],
                    "quantity": "95",
                    "quantity_quote": "95 percent",
                },
            }
        ]
    }
    result = prepare(raw, source)
    assert result.predicates[0].claim.verification_check.quantity == "95"
    meta = CATALOG["series"]["UNRATE"]
    observation = Observation(
        observation_id="UNRATE:2020-04-01",
        series_id="UNRATE",
        date="2020-04-01",
        value="14.7",
        units=meta["units"],
        frequency=meta["frequency"],
        seasonal_adjustment=meta["seasonal_adjustment"],
        geography=meta["geography"],
        source="controlled test observation",
        provider="test",
        acquired_at="2026-11-30T10:00:00Z",
        realtime_start="2026-11-30",
        realtime_end="2026-11-30",
    )
    facts = verify_prepared(
        result, SimpleNamespace(observations=lambda claim: [observation]), Control()
    )
    assert facts["C1"].verdict == "REFUTED"


def test_missing_context_and_present_but_uncertain_quantity_are_different():
    raw = proposal()
    raw["predicates"][0]["interpretation"].update(periods=[], missing=["periods"])
    result = prepare(raw)
    assert result.status == "partial_ready"
    assert [q.field for q in result.questions] == ["periods"]
    result = prepare(decisions={"C1_quantity": "uncertain"})
    assert result.predicates[0].status == "blocked"
    assert not result.questions
    assert result.predicates[1].status == "ready"


def test_unsupported_calculation_is_retained_without_fake_date_question():
    raw = proposal()
    raw["predicates"][0]["interpretation"].update(operation="annualized")
    result = prepare(raw)
    assert result.predicates[0].issues[0].kind == "unsupported_calculation"
    assert not result.questions
    assert result.predicates[1].claim is not None


@pytest.mark.parametrize(
    "mutation", ["quote", "quantity", "candidate", "context", "duplicate"]
)
def test_proposals_cannot_invent_evidence_or_escape_candidates(mutation):
    raw = proposal()
    if mutation == "quote":
        raw["predicates"][0]["quote"] = "invented"
    if mutation == "quantity":
        raw["predicates"][0]["interpretation"]["quantity"] = "20"
    if mutation == "candidate":
        raw["predicates"][0]["interpretation"]["metric"] = "GDP"
    if mutation == "context":
        raw["predicates"][0]["context_ids"] = ["other-comment"]
    if mutation == "duplicate":
        raw["predicates"][1] = deepcopy(raw["predicates"][0])
    with pytest.raises(ValueError):
        validate_proposal(request(), raw, {"UNRATE"})


def test_coverage_failure_cannot_claim_complete_preparation():
    result = prepare(decisions={"coverage": "no"})
    assert result.status == "partial_ready"
    assert result.issues[0].code == "coverage_unconfirmed"


def test_no_execution_is_allowed_when_negation_or_ownership_is_unresolved():
    raw = proposal()
    raw["predicates"][0]["interpretation"]["negated"] = True
    result = prepare(raw)
    assert result.predicates[0].claim is None
    assert result.predicates[0].issues[-1].kind == "unsupported_calculation"


def test_unknown_or_future_context_does_not_become_a_fact():
    raw = proposal()
    raw["predicates"][0]["interpretation"]["periods"] = ["2029-01", "2029-02"]
    result = prepare(raw)
    assert result.predicates[0].issues[-1].kind == "missing_context"
    assert result.predicates[0].claim is None


def test_contract_rejects_wrong_owner_span_question_or_ready_promotion():
    result = prepare().model_dump(mode="json")
    for mutate in (
        lambda d: d["predicates"][0].update(source_id="another"),
        lambda d: d["predicates"][0]["evidence"].update(text="fabricated"),
        lambda d: d["predicates"][0].update(claim=None),
        lambda d: d.update(
            questions=[
                dict(
                    id="q",
                    predicate_id="C999",
                    field="periods",
                    issue_code="x",
                    text="When?",
                )
            ]
        ),
    ):
        changed = deepcopy(result)
        mutate(changed)
        with pytest.raises(ValidationError):
            PreparationResult.model_validate(changed)


class Control:
    def __init__(self):
        self.calls = []

    def check(self):
        pass

    def begin_call(self, provider, reservations):
        self.calls.append((provider, reservations))
        return str(len(self.calls))

    def finish_call(self, call_id, usage):
        pass


class Generator:
    def __init__(self, raws):
        self.raws, self.calls = iter(raws), 0

    def generate(self, messages, schema, control):
        self.calls += 1
        value = next(self.raws)
        if isinstance(value, Exception):
            raise value
        return value, {}


class Jev:
    def __init__(self, decisions=None):
        self.decisions = decisions

    @contextmanager
    def session(self):
        yield lambda payload, stage: response(payload, self.decisions)


def engine(generator, *, decisions=None, control=None):
    return PreparationEngine(
        enabled=True,
        control=control or Control(),
        generator=generator,
        jev=Jev(decisions),
        retriever=SimpleNamespace(
            retrieve=lambda text, top_k: [SimpleNamespace(series_id="UNRATE")]
        ),
    )


def test_preparation_is_opt_in_and_reviews_are_budgeted():
    generator, control = Generator([proposal()]), Control()
    service = engine(generator, control=control)
    service.enabled = False
    with pytest.raises(DependencyUnavailable):
        service.prepare(request())
    assert generator.calls == 0
    service.enabled = True
    assert service.prepare(request()).status == "ready"
    assert control.calls[0][1]["output_tokens"] == 8192


def test_invalid_proposal_repairs_once_and_stops_after_two_attempts():
    generator = Generator([{"bad": "shape"}, {"bad": "shape"}])
    result = engine(generator).prepare(request())
    assert generator.calls == result.attempts == 2
    assert result.status == "failed" and result.issues[-1].code == "repair_exhausted"


def test_provider_failure_after_partial_preparation_preserves_valid_check():
    from antagonist_api.discussion.generation import GenerationError

    generator = Generator([proposal(), GenerationError("generation_unavailable")])
    result = engine(generator, decisions={"C1_operation": "uncertain"}).prepare(
        request()
    )
    assert result.status == "partial_ready"
    assert result.predicates[1].claim.verification_check.quantity == "3.9"
    assert result.issues[-1].kind == "provider_unavailable"
    assert result.attempts == 2


def test_quote_ownership_must_be_reviewed_before_it_can_be_skipped():
    raw = proposal()
    raw["predicates"][0]["interpretation"]["ownership"] = "quoted"
    assert prepare(raw).predicates[0].status == "skipped"
    assert (
        prepare(raw, decisions={"C1_ownership": "no"}).predicates[0].status == "blocked"
    )


def test_a_remembered_year_is_not_authorized_by_unanimous_model_review():
    text = TEXT.replace(" 2024", "")
    raw = proposal(text)
    result = prepare(raw, request(text))
    assert result.status == "needs_input"
    assert all(p.claim is None for p in result.predicates)
    assert all(q.field == "periods" for q in result.questions)
    # Explicitly attached answer supplies the date; the original quote stays exact.
    source = request(
        text,
        [
            dict(
                id="date_answer",
                source_id="claim",
                origin="user_answer",
                text="February 2024",
            )
        ],
    )
    for p in raw["predicates"]:
        p["context_ids"] = ["date_answer"]
        p["field_sources"]["periods"] = ["date_answer"]
    assert prepare(raw, source).status == "ready"


def test_empty_context_provenance_is_valid_only_for_self_contained_claims():
    raw = proposal()
    for p in raw["predicates"]:
        p["field_sources"]["context"] = []
    assert prepare(raw).status == "ready"


def test_non_executable_catalog_candidate_does_not_abort_known_metric():
    service = engine(Generator([proposal()]))
    service.retriever = SimpleNamespace(
        retrieve=lambda *a, **k: [
            SimpleNamespace(series_id="UNRATE"),
            SimpleNamespace(series_id="SUUR0000SA0"),
            SimpleNamespace(
                series_id="OTHER_ACTUAL_RAG_CANDIDATE", title="Outside executor catalog"
            ),
        ]
    )
    assert service.prepare(request()).status == "ready"


def test_full_enumerated_range_normalizes_without_losing_interior_checks():
    text = "Unemployment in March 2024 was the highest from January 2024 through March 2024."
    raw = proposal(text)
    raw["predicates"] = raw["predicates"][:1]
    raw["predicates"][0]["interpretation"].update(
        operation="range_high",
        periods=["2024-01", "2024-02", "2024-03"],
        quantity=None,
        quantity_quote=None,
        operator="higher",
        range_ties="allowed",
        measure="absolute",
    )
    result = prepare(raw, request(text))
    assert result.status == "ready"
    from antagonist_ml.inference.check_periods import required_observations

    check = result.predicates[0].claim.verification_check
    assert check.periods == ["2024-01", "2024-03"]
    assert len(required_observations(check, CATALOG["series"])) == 3
    raw["predicates"][0]["interpretation"]["periods"] = [
        "2024-01",
        "2024-03",
        "2024-04",
    ]
    with pytest.raises(ValidationError):
        prepare(raw, request(text))


@pytest.mark.parametrize("status", ["failed", "cancelled", "expired"])
def test_terminal_preparation_cannot_execute_retained_checks(status):
    result = prepare().model_dump()
    result["status"] = status
    with pytest.raises(ValueError, match="current state"):
        verify_prepared(
            result,
            SimpleNamespace(observations=lambda _: pytest.fail("must not fetch")),
            Control(),
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", "99"),
        ("scale", "1000"),
        ("periods", ["2020-01", "2020-02"]),
        ("kind", "compare"),
    ],
)
def test_executable_check_cannot_drift_from_reviewed_interpretation(field, value):
    result = prepare().model_dump()
    result["predicates"][0]["claim"]["verification_check"][field] = value
    with pytest.raises(ValidationError, match="prepared meaning"):
        PreparationResult.model_validate(result)


def test_field_provenance_and_answer_revision_are_validated():
    from antagonist_contracts.preparation import validate_answer_reference

    raw = proposal()
    raw["predicates"][0]["field_sources"]["periods"] = ["another-source"]
    with pytest.raises(ValueError, match="provenance"):
        prepare(raw)
    raw = proposal()
    raw["predicates"][0]["interpretation"].update(periods=[], missing=["periods"])
    result = prepare(raw)
    answer = dict(
        preparation_id=result.id,
        expected_revision=0,
        question_id=result.questions[0].id,
        text="February 2024",
    )
    assert validate_answer_reference(result, answer).text == "February 2024"
    for change in (
        {"expected_revision": 1},
        {"preparation_id": "other"},
        {"question_id": "other"},
    ):
        with pytest.raises(ValueError):
            validate_answer_reference(result, {**answer, **change})
    with pytest.raises(ValidationError, match="IANA"):
        PreparationRequest.model_validate(
            {**request().model_dump(), "time_zone": "Invalid/Zone"}
        )
