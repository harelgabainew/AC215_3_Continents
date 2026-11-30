"""Optional, bounded statistical context after independent factual verification.

Refusals and operational failures are relationship metadata, never changes to
factual results.
"""

import logging
from time import monotonic

from antagonist_contracts.argument import RelationshipAssessment
from antagonist_contracts.ere import (
    EREHistoricalAssessment,
    EREHistoricalResponse,
)
from antagonist_contracts.ere_mapping import (
    EREMappingUnsupported,
    map_historical_request,
)

LOGGER = logging.getLogger(__name__)
# Fallback for clients without a numeric timeout; EREClient's configured
# timeout (ERE_TIMEOUT_SECONDS) is otherwise the shared stage budget.
STAGE_TIMEOUT_SECONDS = 10


def _stage_budget(client):
    budget = getattr(client, "timeout", None)
    if isinstance(budget, bool) or not isinstance(budget, int | float) or not 0 < budget < float("inf"):
        return STAGE_TIMEOUT_SECONDS
    return budget


def _failure(code, message):
    return EREHistoricalResponse(status="error", code=code, message=message)


def _validate_response(response, request):
    """Treat even an injected/replaced client as an untrusted boundary."""
    body = response.model_dump() if isinstance(response, EREHistoricalResponse) else response
    return EREHistoricalAssessment(
        request=request, response=EREHistoricalResponse.model_validate(body),
    ).response


def enrich_relationships(
    *, analysis_id, graph, results, assessments, client,
    deadline=None, cancel_event=None, clock=monotonic,
):
    """Attach ERE context to passed gates with one shared budget (the client timeout).

    No factual result or graph node is mutated, including when the optional service fails.
    """
    stage_deadline = clock() + _stage_budget(client)
    if deadline is not None:
        stage_deadline = min(stage_deadline, deadline)
    links = {link.id: link for link in graph.links}
    claims = {result.claim.claim_id: result.claim for result in results}
    enriched = []
    for assessment in assessments:
        if assessment.gate != "passed":
            enriched.append(assessment)
            continue
        request = map_historical_request(
            analysis_id=analysis_id, link=links[assessment.link_id], claims=claims,
        )
        if isinstance(request, EREMappingUnsupported):
            enriched.append(RelationshipAssessment.model_validate({
                **assessment.model_dump(), "ere_status": "unsupported",
                "ere_code": request.code, "ere_message": request.message,
            }))
            continue
        if cancel_event is not None and cancel_event.is_set():
            response = _failure("cancelled", "Statistical context was cancelled.")
        elif clock() >= stage_deadline:
            response = _failure("timeout", "Statistical context exceeded its time budget.")
        else:
            try:
                response = _validate_response(
                    client.analyze(request, deadline=stage_deadline, cancel_event=cancel_event),
                    request,
                )
                # A replacement client must not evade the total stage budget.
                if cancel_event is not None and cancel_event.is_set():
                    response = _failure("cancelled", "Statistical context was cancelled.")
                elif clock() >= stage_deadline:
                    response = _failure("timeout", "Statistical context exceeded its time budget.")
            except (ValueError, TypeError, KeyError, AttributeError):
                response = _failure("invalid_response", "The statistical context response could not be validated.")
            except Exception:
                # This optional boundary must not discard completed factual work.
                # Provider exception text may contain credentials or request URLs.
                response = _failure("service_failure", "The statistical context service could not complete the request.")
        enriched.append(RelationshipAssessment.model_validate({
            **assessment.model_dump(), "ere_status": response.status,
            "ere_code": response.code, "ere_message": response.message,
            "ere_live": EREHistoricalAssessment(request=request, response=response),
        }))
        LOGGER.info("ere_relationship_completed", extra={
            "analysis_id": analysis_id, "link_id": assessment.link_id,
            "status": response.status, "reason_code": response.code,
        })
    return enriched
