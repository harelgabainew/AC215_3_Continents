"""Export schemas from the Python models; run with the API project's Python."""

import json
from pathlib import Path

from antagonist_contracts import (
    AnalysisResponse,
    AnalyzeRequest,
    DiscussionCapabilities,
    DiscussionJob,
    DiscussionRequest,
    ERERequest,
    EREResponse,
)

root = Path(__file__).resolve().parents[1] / "packages/contracts/schemas"
for name, model in [
    ("analysis_response", AnalysisResponse),
    ("analyze_request", AnalyzeRequest),
    ("ere_request", ERERequest),
    ("ere_response", EREResponse),
    ("discussion_request", DiscussionRequest),
    ("discussion_job", DiscussionJob),
    ("discussion_capabilities", DiscussionCapabilities),
]:
    (root / f"{name}.json").write_text(
        json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8"
    )
