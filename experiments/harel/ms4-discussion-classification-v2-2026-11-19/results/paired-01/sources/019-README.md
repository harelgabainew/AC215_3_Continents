# MS4 discussion classification and attribution experiment

**Implemented and run locally, November 19, 2026. Not ready for production promotion.**
The first real Jev run completed all six discussions without provider errors.
It recovered all 23 expected proposition spans, but produced four extra mentions,
one attribution error and substantial content-label disagreement.

This implements the first checkpoint in the [MS4 discussion design](../../../docs/milestones/ms4/DISCUSSION_DESIGN.md).
The people are the authors supplied in the discussion input. Jev interprets their
comments; it does not invent participants. Supporting/opposing case builders and
the arbiter are later steps. The live application is unchanged by this experiment.

## Read the result

Start with [FINDINGS.md](FINDINGS.md), then the [machine-readable scores](results/live-v1/summary.json).
These measurements compare against **agent-authored development labels**, frozen
before inference. They are not independently reviewed or held-out accuracy results.

| Measurement | First real Jev run |
|---|---:|
| Discussions / comments / source items | 6 / 24 / 30 |
| Comment stance matching the selected expected label | 19 / 24 |
| Relevance matching | 23 / 24 |
| Entire content-type set matching | 10 / 24 |
| Inflammatory Boolean matching | 22 / 24 |
| Expected proposition spans recovered | 23 / 23 |
| Extra proposition mentions | 4 |
| Correct attribution among expected propositions | 22 / 23 |
| Entire discussions matching every scored field | 0 / 6 |
| Offline tests | 27 passed |

Selected-label scores include tentative choices. Sixteen of 30 sources were
marked partial. All 30 passed structural source validation; this did **not**
prevent the semantic attribution error. Model scores are not truth probabilities.

## Run it

Run from the repository root using the existing locked API environment. No new
root Python installation or dependency project is added. If the environment is
missing, follow the [component environment guide](../../../docs/engineering/environment-setup.md).

Offline preflight, with no provider calls:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-2026-11-19/run_experiment.py
```

Run all six discussions against real Jev in one command:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-2026-11-19/run_experiment.py --live --output experiments/harel/ms4-discussion-classification-2026-11-19/results/my-new-run
```

Choose a **new output directory each time**; overwriting is rejected. `--case DISC-004`
selects one discussion and can be repeated to select several. This makes external
provider calls and uses `JEV_API_KEY` from the environment or root `.env`, without
printing or storing it. FRED, Docker, the frontend and cloud deployments are not
required for this isolated classifier run. The provider is hosted externally;
the runner and evaluation execute locally.

Offline structural/evaluator checks:

```powershell
services/api/.venv/Scripts/python.exe -m unittest discover -s experiments/harel/ms4-discussion-classification-2026-11-19 -p test_experiment.py -v
```

The run command prints operational progress and final field counts. A completed
run or exit code zero is not a model-quality acceptance decision. Inspect its
`summary.json`, `scores.json` and source-level `receipt.json` files.

## Files and connections

| File | Responsibility |
|---|---|
| [cases.json](cases.json), [annotation guide](ANNOTATION_GUIDE.md) | Six frozen synthetic discussions, expected labels and known ambiguity |
| [dataset-manifest.json](dataset-manifest.json) | Dataset/guide hashes recorded before model calls |
| [PROTOCOL.md](PROTOCOL.md) | Flow diagram, draft fields, bounds, uncertainty and scoring rules |
| [adapter.py](adapter.py) | Classify sources, select verbatim spans, identify attribution/endorsement and validate structure |
| [run_experiment.py](run_experiment.py) | Share budgets, call the existing Jev client, record sanitized requests/results and freeze sources |
| [evaluate.py](evaluate.py) | Read expected labels after inference, score every expected source and count missing/extra claims |
| [test_experiment.py](test_experiment.py), [validation.json](validation.json) | Offline checks and recorded outcome |
| [results/live-v1](results/live-v1) | First live run, source/lock snapshots, calls, receipts, scores and hashes |

The adapter imports existing Jev choice/token/probability helpers from `ml`.
The runner uses the existing backend `JevClient`. Dependencies follow the API uv
lock. **No production code imports this experiment.** Its input/output draft has
not been promoted into shared contracts or generated frontend types.

## Next action

Keep this first run unchanged. Align the content/abuse definitions and review the
ambiguous labels, then test a separately versioned adapter focused on quotation
ownership, extra meta-statements and appropriate abstention. Use new development
threads and an independently reviewed acceptance set before integration. Reuse of
the factual engine and eligible ERE comes after that checkpoint.
