"""Pure, conservative mapping from factual checks to an on-demand ERE request.

This module does not fetch observations, perform selection, or interpret prose.
The check used by deterministic verification is the authority for each series.
"""

from .ere_mapping import EREMappingUnsupported
from .ere_model import MAX_PREDICTORS, EREModelRequest


def _series(claims, sid):
    """The single resolved FRED series a factual statement checked, or None."""
    claim = claims.get(sid)
    if claim is None or claim.claim_id != sid or claim.temporal_issue or claim.unresolved_fields:
        return None
    check = claim.verification_check
    if (
        check is None or check.right is not None or len(check.left.series) != 1
        or claim.series_id not in (None, check.left.series[0])
    ):
        return None
    return check.left.series[0]


def map_model_request(*, analysis_id, link, claims):
    """Premises ("A and B") become explanatory series; the conclusion is the target."""
    if (
        link.premise_combination != "all_of"
        or link.relation != "asserted_inference" or link.polarity != "positive"
        or link.inference_kind == "predictive"
    ):
        return EREMappingUnsupported(
            "unsupported_structure",
            "Historical ERE requires jointly asserted premises and one historical conclusion.",
        )
    target = _series(claims, link.conclusion_id)
    resolved = {sid: _series(claims, sid) for sid in link.premise_ids}
    unresolved = [sid for sid, series in resolved.items() if series is None]
    if target is None:
        unresolved.append(link.conclusion_id)
    if unresolved:
        details = []
        for sid in unresolved:
            claim = claims.get(sid)
            check = claim.verification_check if claim else None
            if check and check.right is None and len(check.left.series) > 1:
                alternatives = " or ".join(check.left.series)
                details.append(f"{sid} ({alternatives})")
            else:
                details.append(sid)
        affected = ", ".join(details)
        return EREMappingUnsupported(
            "ambiguous_series",
            f"Statistical context needs one verified FRED series per statement. Specify one series ID for {affected}.",
        )
    # Premises that check the same series contribute it once, in premise order.
    predictors = list(dict.fromkeys(resolved.values()))
    if target in predictors:
        return EREMappingUnsupported(
            "ambiguous_series",
            "The conclusion needs a FRED series distinct from every premise series.",
        )
    if len(predictors) > MAX_PREDICTORS:
        return EREMappingUnsupported(
            "too_many_predictors", f"Historical ERE accepts at most {MAX_PREDICTORS} explanatory series.",
        )
    # Factual observation dates are not a model-estimation window.
    return EREModelRequest(
        analysis_id=analysis_id, link_id=link.id,
        premise_statement_ids=list(link.premise_ids), conclusion_statement_id=link.conclusion_id,
        predictors=predictors, target=target,
    )
