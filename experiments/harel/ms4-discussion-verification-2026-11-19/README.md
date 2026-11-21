# MS4 discussion-to-verification experiment

Start with the maintained [progress table](STATUS.md) and measured
[findings](FINDINGS.md). Everything authored for
this task is inside this experiment folder. There is no production discussion
integration, frontend change, cloud deployment, new training or generated debate.

The experimental V3b classifier supplies author-owned propositions and stance.
This wrapper sends each selected source's unchanged full text to the existing
single-person API. The API performs Jev interpretation, metadata RAG/reranking,
FRED acquisition, deterministic checks, factual gates and optional ERE. Exact
source spans bind returned facts to their discussion mentions. A separate fresh
request with the same payload checks parity with standalone execution.

```mermaid
flowchart TD
  A[Supplied post and comments] --> B[Experimental V3b: source spans, ownership, stance]
  B --> C[Self asserted mention: candidate for engine]
  B --> H[Quotes and uncertain ownership: held visibly]
  C --> D[One unchanged source per existing single-person API request]
  D --> E[Jev interpretation, RAG/reranker, FRED, deterministic checks]
  E --> F[Exact source span and execution/result binding]
  F --> G[Report: comment stance and individual factual verdict separately]
  H --> G
  D --> J[Actual within-source relationship]
  J --> K[Existing factual gate then exact ERE profile]
  K --> L[Separate frozen statistical context or explicit status]
  L --> G
```

Supporting/refuting the post is not the same as a SUPPORTED/REFUTED numerical
claim. A neutral speaker may quote a supporting proposition without endorsing it.
Supplied author labels are metadata, not verified identities. Repeated claims
are not independent corroboration. ERE remains in-sample model-selection context,
not a causal assessment or a new truth verdict.

## Reproduce

From the repository root, offline preflight and safeguard tests:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-verification-2026-11-19/run_experiment.py
services/api/.venv/Scripts/python.exe -m unittest discover -s experiments/harel/ms4-discussion-verification-2026-11-19 -p 'test_*.py' -v
```

For a fresh real-provider run, use the configured local Compose stack, including
active RAG and optional ERE at API port 8002. The backend needs Jev/FRED keys; the
classifier reads Jev's key from the backend environment or root `.env` without
saving it. See the [API setup](../../../services/api/README.md) and
[ERE setup](../../../services/ere/README.md). Existing containers are reused.

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-verification-2026-11-19/run_experiment.py --live --output experiments/harel/ms4-discussion-verification-2026-11-19/results/my-new-run
```

The output path must be new and inside this folder. No automatic retries. Live
inference has cost; default execution only validates the frozen inputs. Each run
retains raw provider messages, unchanged API requests/responses, correlations,
source snapshots, full JSON and concise `c01/REPORT.md`, `c02/REPORT.md` tables.
Outputs are local authored development evidence, not cloud or human-reviewed
acceptance results. Consult [protocol](PROTOCOL.md) for budgets and scoring limits.

## Files

| File | Purpose |
|---|---|
| [STATUS.md](STATUS.md) | Progress and integration-status table, updated during work |
| [cases.json](cases.json), [annotation guide](ANNOTATION_GUIDE.md), [freeze](dataset-manifest.json) | Dated authored examples and held controls |
| [handoff.py](handoff.py) | Exact identity binding, ownership policy, comparisons and report |
| [run_experiment.py](run_experiment.py) | Opt-in real-provider runner; saves immutable run evidence |
| [evaluate_run.py](evaluate_run.py) | Post-inference expectations and independent arithmetic auditing |
| [test_handoff.py](test_handoff.py) | Offline boundary and report checks |
| [test_runner.py](test_runner.py) | Offline manifest, budget, transport-error and frozen-scoring checks |
| [run_diagnostics.py](run_diagnostics.py) | Separate bounded follow-up for the failed post and unsupported profile |
| [audit_experiment.py](audit_experiment.py), [main audit](audit-live-01.json) | Replays recorded decisions, checks immutable evidence and outside-folder scope |
| [diagnostic audit](audit-diagnostic-01.json) | Separately verifies the follow-up; original denominator preserved |
| [scope_guard.py](scope_guard.py) | Before/after tracked and ordinary untracked file audit outside this folder |

The production code does not import this experiment. Full-source API calls may
perform work on an additional statement or quotation; only exact-bound eligible
mentions are accepted as speaker evidence. Unbound statements remain inspectable.
Missing referents are not resolved from other authors by this wrapper. Strict
span equality can withhold valid results when the two extractors select different
boundaries; that is measured rather than silently corrected.
