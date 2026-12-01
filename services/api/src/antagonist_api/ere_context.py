"""Compact agent view; saved numerical receipts retain the full report."""
from copy import deepcopy

MODEL_INSTRUCTIONS = """When ere-service-3.0 supplies a completed ere-model-fit-1, you may describe its recorded signed long_run_effect as a model estimate on the specified transformed inputs and fitted historical window, holding other model inputs fixed. Retention alone still supplies no direction. A null effect has no reported direction; preserve direction_reason. This is not measured correlation, causation, significance, a held-out forecast or validation of the submitted-period mechanism. Do not infer agreement with the claim's asserted direction. Prefer a brief qualitative explanation; detailed values, equation, units and limitations are displayed in evidence. Older v1/v2 receipts do not supply signed effects."""
MODEL_INSTRUCTIONS += """ If relevant completed model context is supplied, briefly report its qualitative result in the Claim assessment's second sentence or the Discussion case/arbiter conclusion, with the transformed-input and historical-model scope. Distinguish that executed statistical analysis from the unassessed validity of the author's reasoning. Do not say that the connection was not evaluated at all when a model was fitted. When some inputs have missing-data refusals, do not extend a completed model's result to those inputs."""


def agent_context(value):
    """Omit only the full serialized diagnostic log, retaining its immutable digest."""
    if isinstance(value,dict):
        return {key:agent_context(item) for key,item in value.items() if key != "report_json"}
    if isinstance(value,list):
        return [agent_context(item) for item in value]
    return deepcopy(value)
