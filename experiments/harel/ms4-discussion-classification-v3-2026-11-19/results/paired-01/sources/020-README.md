# MS4 discussion classification: v2 comparison

**Implemented and tested November 19, 2026. Preferred experimental candidate;
production integration remains pending.** V2 improves classification and source
attribution on the same development inputs, but still has extraction failures.

The [first experiment](../ms4-discussion-classification-2026-11-19/README.md) is
preserved unchanged. This folder contains the second adapter, eight new contrast
threads, a paired runner, 38 offline tests and a real Jev comparison.

## Result

Both versions received **14 identical discussions, 56 comments and 55 expected
proposition mentions**. V1 was rerun in the same comparison; these are not just
comparisons with an older saved response.

| Measurement | Fresh v1 | V2 |
|---|---:|---:|
| Comment stance matching | 47/56 | **53/56** |
| Relevance matching | 53/56 | **54/56** |
| Exact content-type set matching | 22/56 | **46/56** |
| Inflammatory flag matching | 52/56 | **56/56** |
| Expected proposition spans recovered exactly | 51/55 | **52/55** |
| Unmatched/extra predicted spans | 13 | **3** |
| Correct attribution, all expected mentions denominator | 50/55 | **52/55** |

Read [FINDINGS.md](FINDINGS.md) for the original/new split, remaining errors and
integration decision. These are **agent-authored development expectations** with
automated consistency review, not human-adjudicated ground truth or independent
acceptance accuracy. Tentative choices remain in label scores; partial status is
reported separately.

## What changed

- Aligned definitions of argument, opinion, reaction and inflammatory content.
- Made agreement/rejection/uncertainty metadata distinct from substantive claims.
- Distinguished independent restatements from explicit quotations or reports.
- Clarified target-specific stance, policy preference versus effects, and ambiguity.
- Added checks that decoded labels, spans and attributes equal recorded model
  choices. Valid IDs alone cannot establish that a decoded result matches Jev.
- Added paired comparison with identical frozen inputs, separate variant module
  state, error-inclusive denominators and compact Windows-compatible snapshots.

The model is still Jev 1.14.0; no weights were trained. The 0.65 uncertainty
threshold and request budgets are unchanged and are not calibrated for this task.
No production endpoint, shared contract, frontend, factual engine or cloud
deployment was changed. ERE and case-building agents are not called here.

## Run from the repository root

Offline preflight:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-v2-2026-11-19/run_experiment.py
```

Run the complete comparison against real Jev:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-v2-2026-11-19/run_experiment.py --live --output experiments/harel/ms4-discussion-classification-v2-2026-11-19/results/my-new-run
```

Use a fresh output directory. The command uses the existing API environment and
backend `JEV_API_KEY`, and makes external provider calls. No local Docker stack
or FRED key is needed for this isolated experiment. Output includes raw structured
choices, sanitized input requests, latency/usage, source hashes and comparisons.

Optional filters: `--dataset legacy`, `--dataset contrast`, `--variants v2`,
or `--case DISC2-001`. The default compares both versions on both datasets.

Offline checks:

```powershell
services/api/.venv/Scripts/python.exe -m unittest discover -s experiments/harel/ms4-discussion-classification-v2-2026-11-19 -p test_v2.py -v
```

## Evidence and implementation map

| File | Purpose |
|---|---|
| [PROTOCOL.md](PROTOCOL.md) | Hypotheses, definitions, budgets and comparison criteria fixed before calls |
| [cases.json](cases.json), [annotation guide](ANNOTATION_GUIDE.md), [freeze](dataset-manifest.json) | Eight targeted development threads; original six remain in v1 |
| [adapter.py](adapter.py) | V2 prompts, span/attribute decoding, uncertainty and validation |
| [run_experiment.py](run_experiment.py) | Independent v1/v2 imports, bounded provider recording and paired reports |
| [evaluate.py](evaluate.py) | Byte-identical copy of v1 evaluator used for both versions |
| [test_v2.py](test_v2.py), [validation.json](validation.json) | 38 passing offline checks and hashes; scripted answers are not semantic evidence |
| [comparison.json](results/paired-01/comparison.json) | Overall and split scores, paired improvements/regressions |
| [v1 scores](results/paired-01/v1/scores.json), [v2 scores](results/paired-01/v2/scores.json) | Per-source expected/actual labels and missing/extra spans |
| [run configuration](results/paired-01/run-config.json), [source map](results/paired-01/source-paths.json) | Exact versions, execution order and compact snapshot locations |
| [evidence manifest](results/paired-01/evidence-manifest.json) | Frozen run file hashes |
| [aborted startup](results/paired-v1-v2/aborted.json) | Earlier Windows snapshot-path failure; zero model calls |

The next development focus is faithful proposition boundaries and target/context
resolution. These remain necessary before discussion claims can safely feed the
existing factual engine and optional ERE.
