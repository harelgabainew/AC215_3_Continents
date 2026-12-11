# Contract: ERE context is tied to the exact facts and cannot change the gate.
"""ERE context is bound to the exact factual checks and cannot change their gate."""

import pytest
from pydantic import ValidationError

from antagonist_contracts import AnalysisResponse, ERERequest
from antagonist_contracts.ere_mapping import EREMappingUnsupported, map_ere_request
from tests.contracts.test_ere_contracts import response_data


def analysis_data():
    texts = [
        "CPIAUCSL increased 0.2 percent from January to February 2001",
        "UNRATE increased from March to April 2001",
    ]
    text = " therefore ".join(texts)
    start = [0, len(texts[0]) + len(" therefore ")]
    statements, executions, claims = [], [], []
    for number, (statement, series, months) in enumerate(zip(
        texts, ["CPIAUCSL", "UNRATE"],
        [["2001-01", "2001-02"], ["2001-03", "2001-04"]],
    ), start=1):
        sid = f"C{number}"
        statements.append({
            "id": sid, "text": statement, "start": start[number - 1],
            "end": start[number - 1] + len(statement), "assertion_mode": "asserted",
            "statement_type": "historical_numeric", "negated": False,
            "date_context": "self", "subject_context": "self",
        })
        executions.append({
            "statement_id": sid, "status": "verified", "reason": "Fixture check",
            "resolved_text": statement, "result_id": sid,
        })
        claims.append({
            "claim": {
                "claim_id": sid, "claim_text": statement, "series_id": series,
                "parser_version": "fixture", "verification_check": {
                    "kind": "change" if number == 1 else "compare",
                    "left": {"series": [series]}, "periods": months,
                    "operator": "higher", "measure": "percent" if number == 1 else "absolute",
                    "quantity": "0.2" if number == 1 else None,
                },
            },
            "eligibility": "in_scope", "verdict": "SUPPORTED", "explanation": "Fixture check",
        })
    return {
        "analysis_id": "analysis-1", "execution_mode": "fixture", "submitted_text": text,
        "claim_results": claims, "executions": executions,
        "argument": {
            "submitted_text": text, "status": "complete", "statements": statements,
            "links": [{
                "id": "L1", "premise_ids": ["C1"], "conclusion_id": "C2",
                "premise_combination": "all_of", "relation": "asserted_inference",
                "inference_kind": "causal", "polarity": "positive", "connective": None,
            }],
            "disjunction": [], "coverage": {"model_assessment": "complete"}, "provenance": {},
        },
        "relationships": [{
            "link_id": "L1", "required_statement_ids": ["C1", "C2"],
            "gate": "passed", "reason": "Factual prerequisites supported",
            "ere_status": "unavailable",
        }],
    }


def mapped(data):
    response = AnalysisResponse.model_validate(data)
    return map_ere_request(
        analysis_id=response.analysis_id, link=response.argument.links[0],
        claims={r.claim.claim_id: r.claim for r in response.claim_results},
    )


def completed_data():
    data = analysis_data()
    request = mapped(data)
    response = response_data()
    data["relationships"][0].update(
        ere_status=response["status"], ere_code=response["code"], ere_message=response["message"],
        ere_request=request.model_dump(mode="json"), ere_response=response,
    )
    return data


def test_completed_context_preserves_facts_and_explicit_limits():
    response = AnalysisResponse.model_validate(completed_data())
    assert response.schema_version == "0.10.0"
    assert [r.verdict for r in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    relationship = response.relationships[0]
    assert relationship.gate == "passed"
    assert relationship.assessment_status == "not_assessed"
    assert relationship.ere_response.result.causal_status == "not_established"
    assert relationship.ere_response.result.context_only is True
    assert relationship.ere_request.claim_window.model_dump(mode="json") == {
        "start": "2001-01-01", "end": "2001-04-01",
    }
    assert AnalysisResponse.model_validate_json(response.model_dump_json()) == response


@pytest.mark.parametrize(("change", "code"), [
    ({"left": {"series": ["CPIAUCSL", "CPIAUCNS"]}}, "ambiguous_metric"),
    ({"left": {"series": ["CPIAUCSL"], "transform": "yoy"}}, "metric_mismatch"),
    ({"left": {"series": ["CPIAUCSL"], "magnitude": True}}, "metric_mismatch"),
    ({"left": {"series": ["CPIAUCSL"], "daily": "close"}}, "metric_mismatch"),
    ({"kind": "compare"}, "metric_mismatch"),
    ({"measure": "pp"}, "metric_mismatch"),
    ({"periods": ["2001-01", "2001-03"]}, "metric_mismatch"),
    ({"periods": ["2001-02", "2001-01"]}, "unsupported_period"),
    ({"periods": ["2001", "2002"]}, "unsupported_period"),
    ({"periods": ["2001-01-01", "2001-02-01"]}, "unsupported_period"),
    ({"periods": ["2001-01", "2001-13"]}, "unsupported_period"),
    ({"scale": "100"}, "metric_mismatch"),
    ({"right": {"series": ["PCEPI"]}}, "metric_mismatch"),
])
def test_mapping_never_silently_changes_the_verified_metric(change, code):
    data = analysis_data()
    data["claim_results"][0]["claim"]["verification_check"].update(change)
    mapping = mapped(data)
    assert isinstance(mapping, EREMappingUnsupported)
    assert mapping.code == code


def test_mapping_accepts_numeric_one_scale_and_keeps_all_claim_months():
    data = analysis_data()
    data["claim_results"][0]["claim"]["verification_check"]["scale"] = "1.0"
    data["claim_results"][1]["claim"]["verification_check"]["periods"] = ["2000-01", "2002-05"]
    request = mapped(data)
    assert isinstance(request, ERERequest)
    assert str(request.claim_window.start) == "2000-01-01"
    assert str(request.claim_window.end) == "2002-05-01"


@pytest.mark.parametrize("claim_number", [0, 1])
def test_decline_predicate_keeps_the_same_signed_metric(claim_number):
    data = analysis_data()
    check = data["claim_results"][claim_number]["claim"]["verification_check"]
    check.update(direction=-1, operator="less" if claim_number == 0 else "lower")
    request = mapped(data)
    assert isinstance(request, ERERequest)
    assert request.predictor.transform == "monthly_percentage_change"
    assert request.target.transform == "level"


def test_multipremise_diagnostic_and_inconsistent_claim_series_are_unsupported():
    data = analysis_data()
    response = AnalysisResponse.model_validate(data)
    link = response.argument.links[0].model_copy(update={"premise_ids": ["C1", "C3"]})
    assert map_ere_request(analysis_id=response.analysis_id, link=link, claims={}).code == "unsupported_structure"
    data["claim_results"][0]["claim"]["series_id"] = "PCEPI"
    assert mapped(data).code == "metric_mismatch"


@pytest.mark.parametrize("status", ["unavailable", "unsupported", "error"])
def test_service_failure_keeps_supported_factual_results(status):
    data = completed_data()
    item = data["relationships"][0]
    item["ere_status"] = item["ere_response"]["status"] = status
    item["ere_response"]["result"] = None
    response = AnalysisResponse.model_validate(data)
    assert response.relationships[0].gate == "passed"
    assert all(r.verdict == "SUPPORTED" for r in response.claim_results)


@pytest.mark.parametrize("gate", ["failed", "unresolved", "unsupported"])
def test_completed_diagnostic_requires_passed_gate(gate):
    data = completed_data()
    data["relationships"][0]["gate"] = gate
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize("field", ["ere_request", "ere_response", "ere_code", "ere_message"])
def test_completed_envelopes_and_explanations_are_required_together(field):
    data = completed_data()
    data["relationships"][0][field] = None
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize("field", ["analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id", "profile_id"])
def test_response_cannot_attach_another_relationship_or_profile(field):
    data = completed_data()
    data["relationships"][0]["ere_response"][field] = "other"
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize("mutation", [
    lambda item: item.update(ere_status="error"),
    lambda item: item.update(ere_code="another_code"),
    lambda item: item.update(ere_message="A different explanation"),
    lambda item: item["ere_response"]["result"]["target"].update(series_id="PCEPI"),
    lambda item: item["ere_response"]["result"]["predictor"].update(transform="yoy"),
    lambda item: item["ere_request"]["claim_window"].update(end="2002-01-01"),
    lambda item: item["ere_request"].update(analysis_id="other"),
    lambda item: item.update(assessment_status="supported"),
])
def test_result_request_and_assessment_cannot_disagree(mutation):
    data = completed_data()
    mutation(data["relationships"][0])
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


def test_consistently_changed_envelopes_still_cannot_redefine_factual_metric():
    data = completed_data()
    item = data["relationships"][0]
    item["ere_request"]["predictor"]["transform"] = "yoy"
    item["ere_response"]["result"]["predictor"]["transform"] = "yoy"
    with pytest.raises(ValidationError, match="factual claims"):
        AnalysisResponse.model_validate(data)


def test_sample_must_contain_every_month_from_the_factual_checks():
    data = completed_data()
    sample = data["relationships"][0]["ere_response"]["result"]["sample"]
    sample.update(start="2002-01-01", end="2011-12-01")  # Still a valid 120-month sample.
    with pytest.raises(ValidationError, match="sample must cover"):
        AnalysisResponse.model_validate(data)


def test_legacy_gate_without_diagnostic_remains_readable():
    data = analysis_data()
    data["schema_version"] = "0.9.0"
    response = AnalysisResponse.model_validate(data)
    assert response.schema_version == "0.9.0"
    assert response.relationships[0].ere_response is None
    assert response.relationships[0].ere_status == "unavailable"


def test_local_mapping_refusal_needs_no_fabricated_service_exchange():
    data = analysis_data()
    check = data["claim_results"][0]["claim"]["verification_check"]
    check["left"]["transform"] = "yoy"
    refusal = mapped(data)
    data["relationships"][0].update(
        ere_status="unsupported", ere_code=refusal.code, ere_message=refusal.message,
    )
    response = AnalysisResponse.model_validate(data)
    assert response.relationships[0].gate == "passed"
    assert response.relationships[0].ere_response is None
