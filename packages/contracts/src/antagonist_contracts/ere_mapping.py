"""Pure, conservative mapping from factual checks to the frozen ERE profile.

This module does not fetch observations, perform selection, or interpret prose.
The check used by deterministic verification is the authority for metric meaning.
Ordinary year-over-year inflation is never renamed monthly CPI growth.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from .ere import EREHistoricalRequest, EREMetric, ERERequest, EREWindow

if TYPE_CHECKING:
    from .argument import Link
    from .models import ClaimSpec, VerificationCheck


ERE_PROFILE_ID = "martin-monthly-cpi-unrate-diagnostic-v1"


@dataclass(frozen=True)
class EREMappingUnsupported:
    code: str
    message: str


def map_historical_request(*, analysis_id, link, claims):
    if (
        len(link.premise_ids) != 1 or link.premise_combination != "all_of"
        or link.relation != "asserted_inference" or link.polarity != "positive"
        or link.inference_kind == "predictive"
    ):
        return EREMappingUnsupported(
            "unsupported_structure", "Historical ERE requires one premise and one historical conclusion.",
        )
    premise_id, target_id = link.premise_ids[0], link.conclusion_id
    ids = []
    for sid in (premise_id, target_id):
        claim = claims.get(sid)
        if claim is None or claim.claim_id != sid or claim.temporal_issue or claim.unresolved_fields:
            break
        check = claim.verification_check
        if (
            check is None or check.right is not None or len(check.left.series) != 1
            or claim.series_id not in (None, check.left.series[0])
        ):
            break
        ids.append(check.left.series[0])
    if len(ids) != 2 or ids[0] == ids[1]:
        return EREMappingUnsupported(
            "ambiguous_series", "Historical ERE requires two distinct, resolved FRED series.",
        )
    # Factual observation dates are not a model-estimation window.
    return EREHistoricalRequest(
        analysis_id=analysis_id, link_id=link.id,
        premise_statement_id=premise_id, conclusion_statement_id=target_id,
        predictor=ids[0], target=ids[1],
    )


def _months(check: "VerificationCheck") -> tuple[date, date] | None:
    if len(check.periods) != 2 or any(
        re.fullmatch(r"\d{4}-\d{2}", value) is None for value in check.periods
    ):
        return None
    try:
        first, last = (date.fromisoformat(f"{value}-01") for value in check.periods)
    except ValueError:
        return None
    return (first, last) if first < last else None


def map_ere_request(
    *, analysis_id: str, link: "Link", claims: Mapping[str, "ClaimSpec"]
) -> ERERequest | EREMappingUnsupported:
    """Map one resolved factual premise/conclusion pair, or explain abstention.

    Callers still enforce the factual gate. This helper validates the supported
    relationship shape and check semantics; it does not establish factual truth.
    The inclusive claim window contains every month used by both factual checks.
    """
    if (
        len(link.premise_ids) != 1
        or link.premise_combination != "all_of"
        or link.relation != "asserted_inference"
        or link.polarity != "positive"
    ):
        return EREMappingUnsupported(
            "unsupported_structure",
            "This ERE profile supports one asserted premise and one conclusion.",
        )
    ids = [link.premise_ids[0], link.conclusion_id]
    if any(sid not in claims or claims[sid].claim_id != sid for sid in ids):
        return EREMappingUnsupported(
            "missing_factual_check", "Both statements need resolved factual checks."
        )
    pair = [claims[sid] for sid in ids]
    if any(
        claim.verification_check is None or claim.unresolved_fields or claim.temporal_issue
        for claim in pair
    ):
        return EREMappingUnsupported(
            "missing_factual_check", "Both statements need resolved factual checks."
        )
    premise, target = [claim.verification_check for claim in pair]
    checks = [premise, target]
    if any(len(check.left.series) != 1 for check in checks):
        return EREMappingUnsupported(
            "ambiguous_metric",
            "Alternative series do not identify the exact metric in this ERE profile.",
        )
    if (
        premise.left.series != ["CPIAUCSL"]
        or target.left.series != ["UNRATE"]
        or premise.kind != "change"
        or premise.measure != "percent"
        or target.kind != "compare"
        or any(
            check.left.transform != "level"
            or check.left.magnitude
            or check.left.daily is not None
            or check.right is not None
            or Decimal(check.scale) != 1
            for check in checks
        )
        or any(
            claim.series_id is not None and claim.series_id != check.left.series[0]
            for claim, check in zip(pair, checks)
        )
    ):
        return EREMappingUnsupported(
            "metric_mismatch",
            "This profile needs an explicit adjacent-month CPIAUCSL percentage change "
            "as the premise and a UNRATE level comparison as the conclusion; "
            "year-over-year inflation and other transformations are different metrics.",
        )
    windows = [_months(check) for check in checks]
    if any(window is None for window in windows):
        return EREMappingUnsupported(
            "unsupported_period", "Both factual checks must use two ordered, distinct months."
        )
    first, last = windows[0]
    if (last.year - first.year) * 12 + last.month - first.month != 1:
        return EREMappingUnsupported(
            "metric_mismatch", "CPI growth must be a percentage change between adjacent months."
        )
    dates = [month for window in windows for month in window]
    return ERERequest(
        analysis_id=analysis_id,
        link_id=link.id,
        premise_statement_id=ids[0],
        conclusion_statement_id=ids[1],
        profile_id=ERE_PROFILE_ID,
        target=EREMetric(series_id="UNRATE", transform="level"),
        predictor=EREMetric(series_id="CPIAUCSL", transform="monthly_percentage_change"),
        claim_window=EREWindow(start=min(dates), end=max(dates)),
    )
