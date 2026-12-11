# The API ERE step: shared time budget, dedupe, isolation.
"""Relationship isolation, deduplication and the overall optional-stage budget."""

from copy import deepcopy
from threading import Event

import pytest

from antagonist_api.ere_client import EREClient
from antagonist_api.orchestration.argument_gate import assess_relationships
from antagonist_api.orchestration.ere_adapter import enrich_relationships
from antagonist_contracts.argument import Argument
from tests.integration.test_argument_ere import NOW, completed_response, ere_pipeline


class Client:
    def __init__(self, reply=completed_response):
        self.reply, self.calls = reply, []

    def analyze(self, request, **kwargs):
        self.calls.append((request, kwargs))
        return self.reply(request)


def context(extra=0, distinct=False):
    pipeline, text = ere_pipeline(ere_client=EREClient())
    response = pipeline.analyze(text, now=NOW)
    graph = response.argument.model_dump(mode="json")
    results = [result.model_copy(deep=True) for result in response.claim_results]
    for index in range(extra):
        sid = f"C{index + 3}"
        statement = deepcopy(graph["statements"][1])
        graph["submitted_text"] += " " + statement["text"]
        statement.update(
            id=sid, start=len(graph["submitted_text"]) - len(statement["text"]),
            end=len(graph["submitted_text"]),
        )
        graph["statements"].append(statement)
        link = deepcopy(graph["links"][0])
        link.update(id=f"L{index + 2}", conclusion_id=sid)
        graph["links"].append(link)
        result = results[1].model_copy(deep=True)
        result.claim.claim_id = sid
        if distinct:
            result.claim.verification_check.periods = [f"2024-{index + 7:02d}", f"2024-{index + 8:02d}"]
        results.append(result)
    argument = Argument.model_validate(graph)
    return argument, results, assess_relationships(argument, results)


def run(graph, results, assessments, client, **kwargs):
    return enrich_relationships(
        analysis_id="analysis-ere-adapter", graph=graph, results=results,
        assessments=assessments, client=client, **kwargs,
    )


def test_equivalent_metric_windows_share_one_call_with_independent_ids():
    graph, results, assessments = context(extra=1)
    before = [result.model_dump_json() for result in results]
    client = Client()
    actual = run(graph, results, assessments, client)
    assert len(client.calls) == 1
    assert [item.ere_status for item in actual] == ["completed", "completed"]
    assert [item.ere_response.link_id for item in actual] == ["L1", "L2"]
    assert [item.ere_response.conclusion_statement_id for item in actual] == ["C2", "C3"]
    assert actual[0].ere_response.result == actual[1].ere_response.result
    assert actual[0].ere_response is not actual[1].ere_response
    assert [result.model_dump_json() for result in results] == before
    assert all(item.ere_request is None for item in assessments)


def test_on_demand_equivalent_pairs_never_share_a_response():
    graph, results, assessments = context(extra=1)

    def reply(request):
        if request.link_id == "L2":
            return {
                "status": "unavailable", "code": "busy",
                "message": "On-demand ERE is at capacity.",
            }
        return completed_response(request)  # A v1 response must not pass as v2.

    client = Client(reply)
    client.on_demand = True
    actual = run(graph, results, assessments, client)
    assert [request.link_id for request, _ in client.calls] == ["L1", "L2"]
    assert [item.ere_code for item in actual] == ["invalid_response", "busy"]
    assert all(item.ere_live is not None and item.gate == "passed" for item in actual)
    assert all(result.verdict == "SUPPORTED" for result in results)


def test_links_share_one_ten_second_budget_and_expired_links_make_no_call():
    graph, results, assessments = context(extra=2, distinct=True)
    current = [0.0]

    def slow(request):
        current[0] += 6
        return completed_response(request)

    client = Client(slow)
    actual = run(graph, results, assessments, client, clock=lambda: current[0])
    assert len(client.calls) == 2
    assert [kwargs["deadline"] for _, kwargs in client.calls] == [10, 10]
    assert [item.ere_code for item in actual] == ["diagnostic_completed", "timeout", "timeout"]
    assert all(item.gate == "passed" for item in actual)


def test_stage_deadline_respects_remaining_overall_argument_budget():
    graph, results, assessments = context()
    current = [100.0]

    def slow(request):
        current[0] = 104
        return completed_response(request)

    client = Client(slow)
    actual = run(graph, results, assessments, client, clock=lambda: current[0], deadline=103)
    assert client.calls[0][1]["deadline"] == 103
    assert actual[0].ere_code == "timeout" and actual[0].ere_response.result is None


@pytest.mark.parametrize("cancel", [True, False])
def test_preexisting_cancel_or_deadline_preserves_facts_without_service(cancel):
    graph, results, assessments = context()
    cancelled = Event()
    if cancel:
        cancelled.set()
    client = Client()
    actual = run(graph, results, assessments, client, cancel_event=cancelled, deadline=1, clock=lambda: 1)
    assert not client.calls
    assert actual[0].ere_code == ("cancelled" if cancel else "timeout")
    assert all(result.verdict == "SUPPORTED" for result in results)


@pytest.mark.parametrize("wrong", ["analysis", "link", "statement", "metric", "sample"])
def test_invalid_client_payload_cannot_poison_the_analysis(wrong):
    graph, results, assessments = context()

    def reply(request):
        response = completed_response(request)
        if wrong == "analysis":
            response["analysis_id"] = "another-analysis"
        elif wrong == "link":
            response["link_id"] = "another-link"
        elif wrong == "statement":
            response["premise_statement_id"] = "another-premise"
        elif wrong == "metric":
            response["result"]["predictor"]["series_id"] = "CPIAUCNS"
        else:
            response["result"]["sample"] = {"start": "2000-01-01", "end": "2024-04-01", "nobs": 292}
            for step in response["result"]["selection_history"]:
                step["nobs"] = 292
        return response

    actual = run(graph, results, assessments, Client(reply))
    assert actual[0].ere_status == "error" and actual[0].ere_code == "invalid_response"
    assert actual[0].ere_response.result is None
    assert actual[0].ere_response.analysis_id == "analysis-ere-adapter"
    assert [result.verdict for result in results] == ["SUPPORTED", "SUPPORTED"]


def test_service_unsupported_reason_is_distinct_from_failed_factual_gate():
    graph, results, assessments = context()

    def reply(request):
        response = completed_response(request)
        response.update(status="unsupported", code="period_out_of_scope", message="Outside the frozen sample.", result=None)
        return response

    actual = run(graph, results, assessments, Client(reply))
    assert actual[0].gate == "passed" and actual[0].ere_status == "unsupported"
    assert actual[0].ere_code == "period_out_of_scope"
    assert actual[0].ere_request is not None and actual[0].ere_response is not None


def test_nonpassed_gate_preserves_its_identity_and_never_calls_ere():
    graph, results, assessments = context()
    for gate, status in [("failed", "blocked"), ("unresolved", "blocked"), ("unsupported", "unsupported")]:
        assessment = assessments[0].model_copy(update={"gate": gate, "ere_status": status})
        client = Client()
        actual = run(graph, results, [assessment], client)
        assert not client.calls
        assert actual == [assessment] and actual[0] is assessment
