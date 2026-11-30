"""Pure, conservative mapping from factual checks to an on-demand ERE request.

This module does not fetch observations, perform selection, or interpret prose.
The check used by deterministic verification is the authority for each series.
"""

from dataclasses import dataclass

from .ere import MAX_PREDICTORS, EREHistoricalRequest


@dataclass(frozen=True)
class EREMappingUnsupported:
    code: str
    message: str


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


def map_historical_request(*, analysis_id, link, claims):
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
    resolved = [_series(claims, sid) for sid in link.premise_ids]
    # Premises that check the same series contribute it once, in premise order.
    predictors = list(dict.fromkeys(resolved))
    if target is None or None in predictors or target in predictors:
        return EREMappingUnsupported(
            "ambiguous_series",
            "Historical ERE requires resolved FRED series, with the conclusion's series distinct from every premise's.",
        )
    if len(predictors) > MAX_PREDICTORS:
        return EREMappingUnsupported(
            "too_many_predictors", f"Historical ERE accepts at most {MAX_PREDICTORS} explanatory series.",
        )
    # Factual observation dates are not a model-estimation window.
    return EREHistoricalRequest(
        analysis_id=analysis_id, link_id=link.id,
        premise_statement_ids=list(link.premise_ids), conclusion_statement_id=link.conclusion_id,
        predictors=predictors, target=target,
    )
