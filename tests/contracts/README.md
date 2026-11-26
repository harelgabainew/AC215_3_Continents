# Contract tests

These executable checks cover Pydantic models, exported JSON schemas, example
payloads, decimal strings and evidence references. Run from the repository root:

```powershell
uv run --project services/api --locked python -m pytest -q tests/contracts
```

The `api` test lane includes this suite except `test_ere_contracts.py`, which the
`ere` lane runs in the ERE service image
([lane definitions](../README.md#lint-test-lanes-and-local-gates)). Model-level
validation rules for the claim and analysis contracts are in
`tests/unit/test_claim_contracts.py`. Frontend transport types are
generated separately from those schemas; `npm run contracts:check` in `apps/web`
detects drift, while its unit tests exercise runtime response guards and mapping.
See the [contract update workflow](../../packages/contracts/README.md).

Synthetic/legacy examples are compatibility fixtures, not live data and not an
API fallback.
