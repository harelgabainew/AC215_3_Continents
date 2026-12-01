"""Export schemas from the Python models; run with the API project's Python."""

import json
from pathlib import Path

from antagonist_contracts import (
    AnalysisResponse,
    AnalyzeRequest,
    DiscussionCapabilities,
    DiscussionJob,
    DiscussionRequest,
    DiscussionSourcePreparation,
    ERERequest,
    EREResponse,
    PreparationAction,
    PreparationAnswer,
    PreparationCapabilities,
    PreparationRequest,
    PreparationResult,
    PreparationSession,
)
from antagonist_contracts.discussion import DiscussionPreparationAction
from antagonist_contracts.ere_model import (
    EREModelAssessment,
    EREModelRequest,
    EREModelResponse,
)
from antagonist_contracts.preparation import ClaimRecoveryAction

root = Path(__file__).resolve().parents[1] / "packages/contracts/schemas"
for name, model in [
    ("analysis_response", AnalysisResponse),
    ("ere_model_assessment", EREModelAssessment),
    ("ere_model_request", EREModelRequest),
    ("ere_model_response", EREModelResponse),
    ("analyze_request", AnalyzeRequest),
    ("ere_request", ERERequest),
    ("ere_response", EREResponse),
    ("discussion_request", DiscussionRequest),
    ("discussion_job", DiscussionJob),
    ("discussion_capabilities", DiscussionCapabilities),
    ("discussion_source_preparation", DiscussionSourcePreparation),
    ("discussion_preparation_action", DiscussionPreparationAction),
    ("preparation_request", PreparationRequest),
    ("preparation_result", PreparationResult),
    ("preparation_answer", PreparationAnswer),
    ("preparation_session", PreparationSession),
    ("preparation_capabilities", PreparationCapabilities),
    ("preparation_action", PreparationAction),
    ("claim_recovery_action", ClaimRecoveryAction),
]:
    (root / f"{name}.json").write_text(
        json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8"
    )
