# Retired classifier pilots

On October 18, 2026, Harel authorized removal of the logistic-regression series
selector and decision-tree verdict classifier. MiniLM is the remaining
project-trained runtime model; the deterministic parser/verifier remain.
See [D22](../decisions/D22-active-reranking-and-model-retirement.md).

The full pre-removal source, training datasets, model-specific tests and commands
are versioned at commit `60acff1`. Reproduce them in a separate checkout, not by
copying old modules into the current application:

```powershell
git worktree add --detach ../the-antagonist-model-baseline 60acff1
```

Read that checkout's ML README and dated selector/verdict reports. It requires
its own dependencies and configuration. Local ignored old artifacts were retained
for rollback, but the current API neither mounts nor loads them. The current
Docker build excludes artifacts and experiments from the build context.

Removal includes the selector's `/embed` route, API environment settings and
artifact mount, training Compose jobs, ML sklearn extra, obsolete model-only
tests and generated contract/UI shadow-verdict consumers. Current model code
does not import archived research. The original experiment results and dated
reports remain history, not current runtime capabilities.

The old selector did affect coverage: the live phrase "U.S. overall civilian
jobless rate increased from May 2024 to June 2024" formerly selected UNRATE and
now needs clarification. Exact UNRATE and reviewed unemployment wording still
work. The verdict tree never supplied the authoritative displayed verdict.
The [before-removal audit](../../experiments/harel/semantic-grounding-2026-10/rag-recheck-2026-10-18.md)
records this distinction. Its model-role script requires the baseline checkout.
