# Contract tests

These executable checks cover Pydantic models, exported JSON schemas, example
payloads, decimal strings and evidence references. Run from the repository root:

```powershell
uv run --project services/api --locked python -m pytest -q tests/contracts
```

The API Docker test target includes this suite. Frontend transport types are
generated separately from those schemas; `npm run contracts:check` in `apps/web`
detects drift, while its unit tests exercise runtime response guards and mapping.
See the [contract update workflow](../../packages/contracts/README.md).

Synthetic/legacy examples are compatibility fixtures, not live data and not an
API fallback.
