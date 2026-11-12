# Generated contract schemas

`analyze_request.json` and `analysis_response.json` are generated from the
executable Pydantic definitions rooted in `../src/antagonist_contracts/models.py`,
including the argument and attached ERE types. `ere_request.json` and
`ere_response.json` export the standalone service types from
`../src/antagonist_contracts/ere.py`.
Never edit them by hand. From the repository root:

```powershell
uv run --project services/api --locked python scripts/export_contract_schema.py
```

`tests/contracts/test_analysis_contract.py` and
`tests/contracts/test_ere_contracts.py` check that these exports equal the
models' schemas. Follow the [contract update workflow](../README.md) to regenerate
frontend types, run consumer checks, and commit all contract changes together.
The analysis contract remains `0.10.0`; its `argument` uses `argument-1.0`.
The standalone ERE envelopes use `ere-service-1.0`. These exports are implemented
interfaces, not evidence that every argument or metric is supported.
