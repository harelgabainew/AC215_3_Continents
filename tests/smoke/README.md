# Clean-checkout acceptance scaffold

`test_services_start.py` is comment-only and collects no tests. This directory
records intended clean-checkout acceptance; it does not currently automate it.
Starting containers with `make run` alone is not an acceptance result.

The executable live checks are in [scripts](../../scripts/README.md), including
`smoke_test.py` and `smoke_calculations.py`. The [startup runbook](../../infra/runbooks/startup.md)
distinguishes process health, completed ingestion and full API readiness;
`just smoke` runs the existing live smoke script.

The [recovery runbook](../../infra/runbooks/restore.md) records the limits of the
dated index restore rehearsal. A new independent full-stack setup and a dedicated
secret-sentinel rehearsal are not established by this scaffold. Record actual
results when those checks are performed.
