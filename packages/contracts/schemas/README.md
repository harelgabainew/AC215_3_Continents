# Generated contract schemas

`analyze_request.json` and `analysis_response.json` are generated from the
executable Pydantic definitions in `../src/antagonist_contracts/models.py`.
Never edit them by hand. From the repository root:

```powershell
uv run --project services/api --locked python scripts/export_contract_schema.py
```

`tests/contracts/test_analysis_contract.py` checks that these exports equal the
models' schemas. Follow the [contract update workflow](../README.md) to regenerate
frontend types, run consumer checks, and commit all contract changes together.
Argument and ERE schemas remain planned until implemented and exported.
