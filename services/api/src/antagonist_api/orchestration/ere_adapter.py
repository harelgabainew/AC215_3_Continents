"""Optional, bounded statistical context after independent factual verification.

The frozen pilot is only meaningful for its exact metric pair. Refusals and
operational failures are relationship metadata, never changes to factual results.
"""

import logging
from time import monotonic

from antagonist_contracts import EREResponse
from antagonist_contracts.argument import RelationshipAssessment
from antagonist_contracts.ere import (
    EREHistoricalAssessment,
    EREHistoricalRequest,
    EREHistoricalResponse,
)
from antagonist_contracts.ere_mapping import (
    EREMappingUnsupported,
    map_ere_request,
    map_historical_request,
)
from antagonist_contracts.ere_model import (
    EREModelAssessment,
    EREModelRequest,
    EREModelResponse,
)
from antagonist_contracts.ere_model_mapping import map_model_request

LOGGER = logging.getLogger(__name__)
# Fallback for clients without a numeric timeout; EREClient's configured
# timeout (ERE_TIMEOUT_SECONDS) is otherwise the shared stage budget.
STAGE_TIMEOUT_SECONDS = 10
REFERENCE_FIELDS = (
    "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id",
    "profile_id",
)


def _stage_budget(client):
    budget = getattr(client, "timeout", None)
    if isinstance(budget, bool) or not isinstance(budget, int | float) or not 0 < budget < float("inf"):
        return STAGE_TIMEOUT_SECONDS
    return budget


def _failure(request, code, message):
    if isinstance(request, EREModelRequest):
        return EREModelResponse(status="error", code=code, message=message)
    if isinstance(request, EREHistoricalRequest):
        return EREHistoricalResponse(status="error", code=code, message=message)
    return EREResponse(
        **{field: getattr(request, field) for field in REFERENCE_FIELDS},
        status="error", code=code, message=message,
    )


def _validate_response(response, request):
    """Treat even an injected/replaced client as an untrusted boundary."""
    if isinstance(request, EREModelRequest):
        body = response.model_dump() if isinstance(response, EREModelResponse) else response
        return EREModelAssessment(request=request, response=EREModelResponse.model_validate(body)).response
    if isinstance(request, EREHistoricalRequest):
        body = response.model_dump() if isinstance(response, EREHistoricalResponse) else response
        return EREHistoricalAssessment(
            request=request, response=EREHistoricalResponse.model_validate(body),
        ).response
    body = response.model_dump(mode="json") if isinstance(response, EREResponse) else response
    result = EREResponse.model_validate(body)
    if any(getattr(result, field) != getattr(request, field) for field in REFERENCE_FIELDS):
        raise ValueError("Response identity mismatch")
    report = result.result
    if report is not None and (
        report.target != request.target or report.predictor != request.predictor
        or report.sample.start > request.claim_window.start
        or report.sample.end < request.claim_window.end
    ):
        raise ValueError("Response metric or temporal mismatch")
    return result


def enrich_relationships(
    *, analysis_id, graph, results, assessments, client,
    deadline=None, cancel_event=None, clock=monotonic,
):
    """Attach ERE context to passed gates with one shared budget (the client timeout).

Only frozen v1 requests may share a response within the analysis. No factual
result or graph node is mutated, including when the optional service fails.
    """
    stage_deadline = clock() + _stage_budget(client)
    if deadline is not None:
        stage_deadline = min(stage_deadline, deadline)
    links = {link.id: link for link in graph.links}
    claims = {result.claim.claim_id: result.claim for result in results}
    cache, enriched = {}, []
    on_demand = getattr(client, "on_demand", False) is True
    model_context = getattr(client, "model_context", False) is True
    mapper = map_model_request if model_context else map_historical_request if on_demand else map_ere_request
    for assessment in assessments:
        if assessment.gate != "passed":
            LOGGER.info("ere_relationship_skipped", extra={"analysis_id": analysis_id,
                "link_id": assessment.link_id, "status": assessment.ere_status,
                "reason_code": "factual_gate_" + assessment.gate})
            enriched.append(assessment)
            continue
        request = mapper(
            analysis_id=analysis_id, link=links[assessment.link_id], claims=claims,
        )
        if isinstance(request, EREMappingUnsupported):
            LOGGER.info("ere_relationship_skipped", extra={"analysis_id": analysis_id,
                "link_id": assessment.link_id, "status": "unsupported", "reason_code": request.code})
            enriched.append(RelationshipAssessment.model_validate({
                **assessment.model_dump(), "ere_status": "unsupported",
                "ere_code": request.code, "ere_message": request.message,
            }))
            continue
        cache_key = None if on_demand or model_context else request.model_dump_json(exclude={
            "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id",
        })
        if cancel_event is not None and cancel_event.is_set():
            response = _failure(request, "cancelled", "Statistical context was cancelled.")
        elif clock() >= stage_deadline:
            response = _failure(request, "timeout", "Statistical context exceeded its time budget.")
        else:
            try:
                if cache_key is not None and cache_key in cache:
                    response = {
                        **cache[cache_key].model_dump(mode="json"),
                        **{field: getattr(request, field) for field in REFERENCE_FIELDS},
                    }
                else:
                    response = client.analyze(
                        request, deadline=stage_deadline, cancel_event=cancel_event,
                    )
                response = _validate_response(response, request)
                # A replacement client must not evade the total stage budget.
                if cancel_event is not None and cancel_event.is_set():
                    response = _failure(request, "cancelled", "Statistical context was cancelled.")
                elif clock() >= stage_deadline:
                    response = _failure(request, "timeout", "Statistical context exceeded its time budget.")
            except (ValueError, TypeError, KeyError, AttributeError):
                response = _failure(request, "invalid_response", "The statistical context response could not be validated.")
            except Exception:
                # This optional boundary must not discard completed factual work.
                # Provider exception text may contain credentials or request URLs.
                response = _failure(request, "service_failure", "The statistical context service could not complete the request.")
            if cache_key is not None:
                cache[cache_key] = response
        evidence = (
            {"ere_model": EREModelAssessment(request=request, response=response)} if model_context else
            {"ere_live": EREHistoricalAssessment(request=request, response=response)}
            if on_demand else {"ere_request": request, "ere_response": response}
        )
        enriched.append(RelationshipAssessment.model_validate({
            **assessment.model_dump(), "ere_status": response.status,
            "ere_code": response.code, "ere_message": response.message,
            **evidence,
        }))
        LOGGER.info("ere_relationship_completed", extra={
            "analysis_id": analysis_id, "link_id": assessment.link_id,
            "status": response.status, "reason_code": response.code,
            "route": "v3" if model_context else "v2" if on_demand else "v1",
        })
    return enriched
