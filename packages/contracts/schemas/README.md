# Generated JSON schemas

The [export script](../../../scripts/export_contract_schema.py) names the Python models that produce these files. Follow the [contract update workflow](../README.md) to regenerate them and check the frontend. Manual edits will diverge from the next export.

| Boundary | Example exports |
| --- | --- |
| Analysis | [Request](analyze_request.json) and [response](analysis_response.json) |
| Claim session | [Capabilities](preparation_capabilities.json), [session](preparation_session.json) and [recovery](claim_recovery_action.json) |
| Discussion | [Request](discussion_request.json), [job](discussion_job.json) and [review action](discussion_preparation_action.json) |
| Statistical context | [Report](ere_response.json), [model request](ere_model_request.json) and [model response](ere_model_response.json) |

The [contract tests](../../../tests/contracts/README.md) also check constraints such as ownership and evidence references. Generated TypeScript alone cannot enforce those rules on a network response.
