"""Optional, bounded statistical context after independent factual verification.

The frozen pilot is only meaningful for its exact metric pair. Refusals and
operational failures are relationship metadata, never changes to factual results.
"""

import logging
from time import monotonic

from antagonist_contracts import EREResponse
from antagonist_contracts.argument import RelationshipAssessment
from antagonist_contracts.ere_mapping import EREMappingUnsupported, map_ere_request

LOGGER = logging.getLogger(__name__)
STAGE_TIMEOUT_SECONDS = 10
REFERENCE_FIELDS = (
    "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id",
    "profile_id",
)


def _failure(request, code, message):
    return EREResponse(
        **{field: getattr(request, field) for field in REFERENCE_FIELDS},
        status="error", code=code, message=message,
    )


def _validate_response(response, request):
    """Treat even an injected/replaced client as an untrusted boundary."""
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
    """Attach ERE context to passed gates with a single shared ten-second budget.

Identical profile/metric/window requests share one response within this analysis;
reference IDs are rebound and validated for every relationship. No factual result
or graph node is mutated, including when the optional service fails.
    """
    stage_deadline = clock() + STAGE_TIMEOUT_SECONDS
    if deadline is not None:
        stage_deadline = min(stage_deadline, deadline)
    links = {link.id: link for link in graph.links}
    claims = {result.claim.claim_id: result.claim for result in results}
    cache, enriched = {}, []
    for assessment in assessments:
        if assessment.gate != "passed":
            enriched.append(assessment)
            continue
        request = map_ere_request(
            analysis_id=analysis_id, link=links[assessment.link_id], claims=claims,
        )
        if isinstance(request, EREMappingUnsupported):
            enriched.append(RelationshipAssessment.model_validate({
                **assessment.model_dump(), "ere_status": "unsupported",
                "ere_code": request.code, "ere_message": request.message,
            }))
            continue
        cache_key = request.model_dump_json(exclude={
            "analysis_id", "link_id", "premise_statement_id", "conclusion_statement_id",
        })
        if cancel_event is not None and cancel_event.is_set():
            response = _failure(request, "cancelled", "Statistical context was cancelled.")
        elif clock() >= stage_deadline:
            response = _failure(request, "timeout", "Statistical context exceeded its time budget.")
        else:
            try:
                if cache_key in cache:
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
            cache[cache_key] = response
        enriched.append(RelationshipAssessment.model_validate({
            **assessment.model_dump(), "ere_status": response.status,
            "ere_code": response.code, "ere_message": response.message,
            "ere_request": request, "ere_response": response,
        }))
        LOGGER.info("ere_relationship_completed", extra={
            "analysis_id": analysis_id, "link_id": assessment.link_id,
            "status": response.status, "reason_code": response.code,
        })
    return enriched
