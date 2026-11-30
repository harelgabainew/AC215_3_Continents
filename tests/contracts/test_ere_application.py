"""ERE context is bound to the exact factual series and cannot change their gate."""

import pytest
from pydantic import ValidationError

from antagonist_contracts import AnalysisResponse
from antagonist_contracts.ere import EREHistoricalRequest
from antagonist_contracts.ere_mapping import (
    EREMappingUnsupported,
    map_historical_request,
)
from tests.contracts.test_ere_contracts import fit_data, response_data


def analysis_data(premises=("CPIAUCSL",), target="UNRATE"):
    """"P1 ... and Pn therefore T": one link from every premise to the conclusion."""
    rows = [(series, True) for series in premises] + [(target, False)]
    texts = [
        f"{series} increased 0.2 percent from January to February 2001" if premise
        else f"{series} increased from March to April 2001"
        for series, premise in rows
    ]
    separators = [" and "] * (len(premises) - 1) + [" therefore "]
    text, starts = "", []
    for statement, separator in zip(texts, [*separators, ""], strict=True):
        starts.append(len(text))
        text += statement + separator
    statements, executions, claims = [], [], []
    for number, ((series, premise), statement, start) in enumerate(zip(rows, texts, starts, strict=True), 1):
        sid = f"C{number}"
        statements.append({
            "id": sid, "text": statement, "start": start, "end": start + len(statement),
            "assertion_mode": "asserted", "statement_type": "historical_numeric", "negated": False,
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
                    "kind": "change" if premise else "compare",
                    "left": {"series": [series]},
                    "periods": ["2001-01", "2001-02"] if premise else ["2001-03", "2001-04"],
                    "operator": "higher", "measure": "percent" if premise else "absolute",
                    "quantity": "0.2" if premise else None,
                },
            },
            "eligibility": "in_scope", "verdict": "SUPPORTED", "explanation": "Fixture check",
        })
    ids = [statement["id"] for statement in statements]
    return {
        "analysis_id": "analysis-1", "execution_mode": "fixture", "submitted_text": text,
        "claim_results": claims, "executions": executions,
        "argument": {
            "submitted_text": text, "status": "complete", "statements": statements,
            "links": [{
                "id": "L1", "premise_ids": ids[:-1], "conclusion_id": ids[-1],
                "premise_combination": "all_of", "relation": "asserted_inference",
                "inference_kind": "causal", "polarity": "positive", "connective": None,
            }],
            "disjunction": [], "coverage": {"model_assessment": "complete"}, "provenance": {},
        },
        "relationships": [{
            "link_id": "L1", "required_statement_ids": ids,
            "gate": "passed", "reason": "Factual prerequisites supported",
            "ere_status": "unavailable",
        }],
    }


def mapped(data, link=None):
    response = AnalysisResponse.model_validate(data)
    return map_historical_request(
        analysis_id=response.analysis_id, link=link or response.argument.links[0],
        claims={r.claim.claim_id: r.claim for r in response.claim_results},
    )


def completed_data(premises=("CPIAUCSL",)):
    data = analysis_data(premises)
    request = mapped(data)
    response = response_data(predictors=request.predictors)
    data["relationships"][0].update(
        ere_status=response["status"], ere_code=response["code"], ere_message=response["message"],
        ere_live={"request": request.model_dump(mode="json"), "response": response},
    )
    return data


def test_completed_context_preserves_facts_and_explicit_limits():
    response = AnalysisResponse.model_validate(completed_data())
    assert response.schema_version == "0.10.0"
    assert [r.verdict for r in response.claim_results] == ["SUPPORTED", "SUPPORTED"]
    relationship = response.relationships[0]
    assert (relationship.gate, relationship.assessment_status) == ("passed", "not_assessed")
    assert (relationship.ere_live.request.predictors, relationship.ere_live.request.target) == (["CPIAUCSL"], "UNRATE")
    assert relationship.ere_live.response.result.explanatory[0].direction == "negative"
    assert AnalysisResponse.model_validate_json(response.model_dump_json()) == response


def test_jointly_asserted_premises_become_explanatory_series_in_order():
    request = mapped(analysis_data(("CPIAUCSL", "INDPRO")))
    assert (request.predictors, request.target) == (["CPIAUCSL", "INDPRO"], "UNRATE")
    assert (request.premise_statement_ids, request.conclusion_statement_id) == (["C1", "C2"], "C3")
    response = AnalysisResponse.model_validate(completed_data(("CPIAUCSL", "INDPRO")))
    result = response.relationships[0].ere_live.response.result
    assert [item.series_id for item in result.explanatory] == ["CPIAUCSL", "INDPRO"]


def test_premises_that_check_the_same_series_enter_once():
    request = mapped(analysis_data(("CPIAUCSL", "CPIAUCSL")))
    assert (request.predictors, request.premise_statement_ids) == (["CPIAUCSL"], ["C1", "C2"])


def test_more_than_three_explanatory_series_are_refused():
    assert mapped(analysis_data(("CPIAUCSL", "INDPRO", "PCE", "RSAFS"))).code == "too_many_predictors"


def test_a_premise_using_the_conclusions_series_is_ambiguous():
    assert mapped(analysis_data(("CPIAUCSL", "UNRATE"))).code == "ambiguous_series"


def test_one_unresolved_premise_refuses_the_whole_set():
    data = analysis_data(("CPIAUCSL", "INDPRO"))
    data["claim_results"][1]["claim"]["verification_check"]["left"]["series"] = ["INDPRO", "IPMAN"]
    assert mapped(data).code == "ambiguous_series"


@pytest.mark.parametrize("change", [
    {"left": {"series": ["CPIAUCSL", "CPIAUCNS"]}},
    {"right": {"series": ["PCEPI"]}},
])
def test_alternative_or_compared_series_are_ambiguous(change):
    data = analysis_data()
    data["claim_results"][0]["claim"]["verification_check"].update(change)
    mapping = mapped(data)
    assert isinstance(mapping, EREMappingUnsupported) and mapping.code == "ambiguous_series"


def test_inconsistent_or_repeated_series_are_ambiguous():
    data = analysis_data()
    data["claim_results"][0]["claim"]["series_id"] = "PCEPI"
    assert mapped(data).code == "ambiguous_series"
    data = analysis_data()
    data["claim_results"][1]["claim"]["series_id"] = "CPIAUCSL"
    data["claim_results"][1]["claim"]["verification_check"]["left"]["series"] = ["CPIAUCSL"]
    assert mapped(data).code == "ambiguous_series"


def test_mapping_binds_series_not_the_claims_transform_or_dates():
    data = analysis_data()
    check = data["claim_results"][0]["claim"]["verification_check"]
    check.update(periods=["1990-01", "1995-06"])
    check["left"]["transform"] = "yoy"
    assert mapped(data) == mapped(analysis_data())
    assert isinstance(mapped(data), EREHistoricalRequest)


@pytest.mark.parametrize("update", [
    {"premise_combination": "any_of"},
    {"inference_kind": "predictive"},
    {"polarity": "negative"},
])
def test_unsupported_link_structures_are_refused(update):
    data = analysis_data(("CPIAUCSL", "INDPRO"))
    link = AnalysisResponse.model_validate(data).argument.links[0].model_copy(update=update)
    assert mapped(data, link).code == "unsupported_structure"


@pytest.mark.parametrize("status", ["unavailable", "unsupported", "error"])
def test_service_failure_keeps_supported_factual_results(status):
    data = completed_data()
    item = data["relationships"][0]
    item["ere_status"] = item["ere_live"]["response"]["status"] = status
    item["ere_live"]["response"]["result"] = None
    response = AnalysisResponse.model_validate(data)
    assert response.relationships[0].gate == "passed"
    assert all(r.verdict == "SUPPORTED" for r in response.claim_results)


@pytest.mark.parametrize("gate", ["failed", "unresolved", "unsupported"])
def test_completed_context_requires_passed_gate(gate):
    data = completed_data()
    data["relationships"][0]["gate"] = gate
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize("field", ["ere_live", "ere_code", "ere_message"])
def test_completed_record_and_explanations_are_required_together(field):
    data = completed_data()
    data["relationships"][0][field] = None
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize("mutation", [
    lambda item: item.update(ere_status="error"),
    lambda item: item.update(ere_code="another_code"),
    lambda item: item.update(ere_message="A different explanation"),
    lambda item: item["ere_live"]["request"].update(link_id="other"),
    lambda item: item["ere_live"]["request"].update(analysis_id="other"),
    lambda item: item["ere_live"]["request"].update(premise_statement_ids=["C9", "C2"]),
    lambda item: item["ere_live"]["request"].update(premise_statement_ids=["C1"]),
    lambda item: item["ere_live"]["response"].update(result=fit_data(target="PAYEMS")),
    lambda item: item.update(assessment_status="supported"),
])
def test_record_and_assessment_cannot_disagree(mutation):
    data = completed_data(("CPIAUCSL", "INDPRO"))
    mutation(data["relationships"][0])
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


@pytest.mark.parametrize(("target", "predictors"), [("CPIAUCSL", ["UNRATE", "INDPRO"]), ("UNRATE", ["INDPRO", "CPIAUCSL"])])
def test_consistently_changed_series_cannot_redefine_the_factual_claims(target, predictors):
    data = completed_data(("CPIAUCSL", "INDPRO"))
    live = data["relationships"][0]["ere_live"]
    live["request"].update(target=target, predictors=predictors)
    live["response"]["result"] = fit_data(target=target, predictors=predictors)
    with pytest.raises(ValidationError, match="factual claims"):
        AnalysisResponse.model_validate(data)


def test_removed_frozen_report_fields_are_rejected():
    data = analysis_data()
    data["relationships"][0]["ere_request"] = None
    with pytest.raises(ValidationError):
        AnalysisResponse.model_validate(data)


def test_legacy_gate_without_diagnostic_remains_readable():
    data = analysis_data()
    data["schema_version"] = "0.9.0"
    response = AnalysisResponse.model_validate(data)
    assert response.schema_version == "0.9.0"
    assert response.relationships[0].ere_live is None
    assert response.relationships[0].ere_status == "unavailable"


def test_local_mapping_refusal_needs_no_fabricated_service_exchange():
    data = analysis_data()
    data["claim_results"][0]["claim"]["verification_check"]["left"]["series"] = ["CPIAUCSL", "CPIAUCNS"]
    refusal = mapped(data)
    data["relationships"][0].update(
        ere_status="unsupported", ere_code=refusal.code, ere_message=refusal.message,
    )
    response = AnalysisResponse.model_validate(data)
    assert response.relationships[0].gate == "passed"
    assert response.relationships[0].ere_live is None
