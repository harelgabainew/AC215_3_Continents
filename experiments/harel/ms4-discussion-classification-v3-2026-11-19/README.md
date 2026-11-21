# MS4 discussion source preservation: V3 experiments

**November 19, 2026. Everything created or changed in this task stays in this
experiment folder. No application integration or deployment.**

The preferred follow-up is **V3b**, a narrower three-stage adapter. In the paired
development run it recovered **83/83 expected proposition spans**, compared with
79/83 for V2. All 83 matched attribution and endorsement. Three extra non-domain
statements and missing-context stance errors remain.

The first V3 design added a broad span-review stage and context override. It
regressed to 69/83 recovered spans and was rejected. Its code and live results
remain alongside the follow-up; the failed result was not overwritten.

## Follow-up comparison

Both versions received the same **20 discussions, 80 comments and 83 expected
proposition mentions**. V2 was rerun alongside V3b.

| Measurement | Fresh V2 | V3b |
|---|---:|---:|
| Exact expected spans recovered | 79/83 | **83/83** |
| Correct attribution, all expected mentions | 79/83 | **83/83** |
| Correct endorsement, all expected mentions | 79/83 | **83/83** |
| Extra/unmatched spans | 5 | **3** |
| Proposition-content stance matches | 75/83 | **79/83** |
| Comment stance matches | 76/80 | 76/80 |
| Exact content-type sets | 68/80 | 66/80 |

These are **agent-authored development expectations**, not independent human-
reviewed acceptance accuracy. All 100 classification requests were identical
between the follow-up arms; differing content selections show that repeated
provider answers are not guaranteed identical. The observed difference remains
in the scores. Tentative outputs are counted and partial status is reported.

**95 offline tests pass:** 49 for the original V3 path and 46 for V3b. These are
scripted-provider structural checks, separate from the real Jev measurements.
Read [FINDINGS.md](FINDINGS.md) for failures, tradeoffs and what remains unresolved.

## What V3b changes

1. Clarifies that a first-person subject inside a substantive preference belongs
   in its source span. No subject is inserted by code.
2. Retains an independently valid selected span when another proposed slot is
   duplicated, invalid or overlapping. Duplicate **intervals** are collapsed;
   separately occurring mentions are not merged just because their words match.
3. Assigns attributes to the retained final spans and records slot selection,
   exclusions and count mismatches.
4. Uses separate choices for proposition-content stance and speaker endorsement.
   A reported supporting quotation can retain supporting content stance while
   its current speaker remains neutral.

V3b uses classification → source spans → attributes. It does not use the failed
additional review or context override. It still cannot reliably resolve every
ambiguous target/reference, and an initial zero count can hide content. Neither
case builders nor factual verification are invoked by this experiment.

## Run the preferred follow-up

From the repository root, offline preflight:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-v3-2026-11-19/run_followup.py
```

One command for a new real-provider comparison:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-classification-v3-2026-11-19/run_followup.py --live --output experiments/harel/ms4-discussion-classification-v3-2026-11-19/results/my-new-run
```

The output directory must be **new and inside this experiment folder**. The
runner uses the existing API environment and backend `JEV_API_KEY`, without
recording credentials. Docker, FRED and the application frontend are not needed.
This calls the hosted Jev provider; the runner/evaluator execute locally.

Use `--dataset legacy`, `--dataset contrast`, or `--dataset targeted` to select
one of the three frozen groups. Default `all` includes all 20 threads. Optional
`--case DISC3-001` selects a named thread; `--variants v3b` runs only the candidate.
To reproduce the rejected original V3 approach, use `run_experiment.py` with a
separate new output directory; its original default comparison is V2 versus V3.

Run both offline suites:

```powershell
services/api/.venv/Scripts/python.exe -m unittest discover -s experiments/harel/ms4-discussion-classification-v3-2026-11-19 -p 'test_v3*.py' -q
```

## Files

| File | Purpose |
|---|---|
| [adapter_v3b.py](adapter_v3b.py), [run_followup.py](run_followup.py) | Preferred experimental adapter and paired runner |
| [FOLLOWUP_PROTOCOL.md](FOLLOWUP_PROTOCOL.md) | Narrower hypothesis and criteria recorded before follow-up outputs |
| [adapter.py](adapter.py), [PROTOCOL.md](PROTOCOL.md), [run_experiment.py](run_experiment.py) | Preserved first V3 design |
| [cases.json](cases.json), [annotation guide](ANNOTATION_GUIDE.md), [freeze](dataset-manifest.json) | Six new targeted threads; the original 14 remain in prior folders |
| [evaluate.py](evaluate.py) | Unchanged V2 evaluator, used identically for every comparison arm |
| [test_v3.py](test_v3.py), [test_v3b.py](test_v3b.py), [combined validation](validation-followup.json) | 95 passing offline checks and source hashes |
| [follow-up comparison](results/followup-01/comparison.json), [V3b source scores](results/followup-01/v3b/scores.json) | Selected candidate measurements and complete mismatch details |
| [first comparison](results/paired-01/comparison.json) | Preserved negative V3 result |
| [outside-scope baseline](outside-scope-before.json) | Hashes of tracked and ordinary untracked files outside this folder before work |
| [final audit](audit.json) | Verified 2,460 outside-folder files unchanged, all run hashes, input-only requests and saved provider decisions |

The development recommendation is to keep V3b as the source-extraction candidate
inside the experiment. Three extra meta-statements, ambiguous stance policy and
uncertainty handling still need review before any production promotion.
